/**
 * 流式事件处理器
 *
 * 统一处理工作流和 Agent 的流式事件
 */

import type { Ref } from 'vue';

import type {
  AiChatPanelEmits,
  AiChatPanelProps,
  Attachment,
  ChatMessage,
  DesignPreviewData,
  ReasoningStep,
  StreamEvent,
} from '../types';

import { $t } from '@vben/locales';

import {
  attachCitationsToReasoningSteps,
  buildCitationsFromWorkflowOutput,
  mergeCompletionReasoningSteps,
} from '#/components/ChatBox/citation-utils';

/** 从 word_generate 节点输出中提取可展示附件 */
function extractWordGenerateAttachments(outputs: any): Attachment[] {
  if (!outputs || typeof outputs !== 'object') return [];

  const candidates: any[] = [];
  if (outputs.output && typeof outputs.output === 'object') {
    candidates.push(outputs.output);
  }
  const vars = outputs.output_variables;
  if (vars && typeof vars === 'object') {
    for (const value of Object.values(vars)) {
      if (value && typeof value === 'object') {
        candidates.push(value);
      }
    }
  }
  // 兼容直接把 payload 放在 outputs 根上
  if (outputs.file_id) {
    candidates.push(outputs);
  }

  const seen = new Set<string>();
  const attachments: Attachment[] = [];
  for (const item of candidates) {
    const fileId = String(item?.file_id || '').trim();
    if (!fileId || seen.has(fileId)) continue;
    const fileName = String(item?.file_name || item?.name || 'document.docx');
    const mime = String(item?.mime_type || '');
    const lower = fileName.toLowerCase();
    const looksLikeWord =
      item?.generate_mode != null ||
      lower.endsWith('.docx') ||
      lower.endsWith('.doc') ||
      mime.includes('wordprocessingml') ||
      mime.includes('msword');
    if (!looksLikeWord) continue;
    seen.add(fileId);
    attachments.push({
      id: fileId,
      file_id: fileId,
      type: 'file',
      name: fileName,
      url: item?.file_url || item?.url || '',
      size: Number(item?.file_size || item?.size || 0) || undefined,
      mime_type: mime || undefined,
    });
  }
  return attachments;
}

/** 合并 Word 附件到消息（去重） */
function mergeWordAttachments(
  existing: Attachment[] | undefined,
  incoming: Attachment[],
): Attachment[] {
  if (!incoming.length) return existing || [];
  const mergedIds = new Set(
    (existing || [])
      .map((att) => att.file_id || att.id)
      .filter(Boolean) as string[],
  );
  return [
    ...(existing || []),
    ...incoming.filter((att) => att.file_id && !mergedIds.has(att.file_id)),
  ];
}

/** 从 reasoning_steps / 事件 attachments 兜底提取 Word 附件 */
function collectWordAttachmentsFallback(
  msg: ChatMessage | undefined,
  event: StreamEvent,
): Attachment[] {
  const fromEvent = Array.isArray((event as any).attachments)
    ? ((event as any).attachments as any[])
        .map((att) => {
          const fileId = String(att?.file_id || att?.id || '').trim();
          if (!fileId) return null;
          return {
            id: fileId,
            file_id: fileId,
            type: 'file' as const,
            name: att?.name || att?.file_name || 'document.docx',
            url: att?.url || att?.file_url || '',
            size: Number(att?.size || att?.file_size || 0) || undefined,
            mime_type: att?.mime_type || undefined,
          };
        })
        .filter(Boolean)
    : [];

  const fromSteps: Attachment[] = [];
  const steps = (msg?.reasoning_steps || []) as ReasoningStep[];
  for (const step of steps) {
    if (step.node_type !== 'word_generate') continue;
    fromSteps.push(...extractWordGenerateAttachments(step.output));
  }

  return mergeWordAttachments(fromEvent as Attachment[], fromSteps);
}

/** 事件处理器配置 */
interface EventHandlerConfig {
  props: AiChatPanelProps;
  emit: AiChatPanelEmits;
  messages: Ref<ChatMessage[]>;
  currentSteps: Ref<ReasoningStep[]>;
  currentRunId: Ref<string>;
  currentAssistantMsgId: Ref<null | string>;
  waitingForInput: Ref<boolean>;
  waitingConfig: Ref<any>;
  running: Ref<boolean>;
  conversationId: Ref<null | string>;
  // 设计预览回调
  onDesignPreview?: (data: DesignPreviewData) => void;
}

/** 生成消息 ID */
const generateId = () =>
  `msg-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;

/**
 * 创建事件处理器
 */
export function useEventHandler(config: EventHandlerConfig) {
  const {
    props,
    emit,
    messages,
    currentSteps,
    currentRunId,
    currentAssistantMsgId,
    waitingForInput,
    waitingConfig,
    running,
    onDesignPreview,
  } = config;

  /** chat 模式下主回答走 assistant_message，避免与 llm_chunk 重复更新 */
  let primaryStreamViaAssistantMessage = false;

  const appendKnowledgeRetrievalStep = (
    msgId: string,
    step: ReasoningStep,
  ) => {
    const existingIndex = currentSteps.value.findIndex(
      (item) =>
        item.type === step.type &&
        item.node_id === step.node_id &&
        item.query === step.query &&
        item.loop_iteration === step.loop_iteration,
    );

    if (existingIndex === -1) {
      currentSteps.value.push(step);
    } else {
      currentSteps.value[existingIndex] = {
        ...currentSteps.value[existingIndex]!,
        ...step,
      };
    }

    updateAssistantMessage(msgId, {
      reasoning_steps: [...currentSteps.value],
    });
  };

  /** 更新助手消息 */
  const updateAssistantMessage = (
    msgId: string,
    updates: Partial<ChatMessage>,
  ) => {
    const index = messages.value.findIndex((m) => m.id === msgId);
    if (index !== -1) {
      const currentMsg = messages.value[index];
      if (currentMsg) {
        messages.value[index] = { ...currentMsg, ...updates } as ChatMessage;
      }
    }
  };

  /** 获取等待提示文本 */
  const getWaitingPrompt = (waitConfig: any): string => {
    if (!waitConfig) return '等待输入...';
    switch (waitConfig.type) {
      case 'choice': {
        return waitConfig.question || '请选择：';
      }
      case 'confirm': {
        return `**${waitConfig.title || '确认'}**\n\n${waitConfig.content || '请确认是否继续？'}`;
      }
      case 'question': {
        return waitConfig.question || '请输入：';
      }
      default: {
        return '等待输入...';
      }
    }
  };

  /** 处理设计预览事件 */
  const handleDesignPreview = (
    event: StreamEvent,
    msgId: string,
    configData: any,
  ) => {
    const previewType = configData.preview_type;
    const previewData: DesignPreviewData = {
      type: previewType,
      title: configData.title || '设计预览',
      data: configData.data || {},
      nodeId: event.node_id || '',
      form_fields: configData.form_fields,
      table_configs: configData.table_configs,
      layoutOptions: configData.layoutOptions,
      themeOptions: configData.themeOptions,
    };

    // 调用设计预览回调
    onDesignPreview?.(previewData);

    // 显示提示消息
    const waitingContent = `**${configData.title}**\n\n${configData.message || '请在右侧面板中确认或编辑设计'}`;
    const initialMsg = messages.value.find((m) => m.id === msgId);
    if (initialMsg && !initialMsg.content?.trim()) {
      updateAssistantMessage(msgId, {
        status: 'completed',
        content: waitingContent,
      });
    } else {
      const newMsg: ChatMessage = {
        id: generateId(),
        role: 'assistant',
        content: waitingContent,
        timestamp: new Date(),
        status: 'completed',
      };
      messages.value.push(newMsg);
    }
  };

  /** 处理普通对话流交互 */
  const handleDialogFlowInteraction = (msgId: string, configData: any) => {
    const waitingContent = getWaitingPrompt(configData);

    const initialMsg = messages.value.find((m) => m.id === msgId);
    if (initialMsg && !initialMsg.content?.trim()) {
      updateAssistantMessage(msgId, {
        status: 'completed',
        content: waitingContent,
        interaction: configData,
      });
    } else {
      const newMsg: ChatMessage = {
        id: generateId(),
        role: 'assistant',
        content: waitingContent,
        timestamp: new Date(),
        status: 'completed',
        interaction: configData,
      };
      messages.value.push(newMsg);
    }
  };

  /** 获取节点显示名称（优先从前端 nodes 中获取） */
  const getNodeLabel = (
    nodeId?: string,
    nodeType?: string,
    fallbackLabel?: string,
  ) => {
    if (nodeId && props.nodes?.length) {
      const node = props.nodes.find((n) => n.id === nodeId);
      const dataLabel = node?.data?.label;
      if (typeof dataLabel === 'string' && dataLabel.trim()) {
        return dataLabel.trim();
      }
      const topLabel = (node as { label?: string })?.label;
      if (typeof topLabel === 'string' && topLabel.trim()) {
        return topLabel.trim();
      }
    }
    if (fallbackLabel && fallbackLabel.trim() && fallbackLabel !== nodeType) {
      return fallbackLabel.trim();
    }
    return fallbackLabel || nodeType || '';
  };

  const resolveNodeStepLabel = (
    nodeId?: string,
    nodeType?: string,
    fallbackLabel?: string,
    existingContent?: string,
  ) => {
    const candidates = [
      getNodeLabel(nodeId, nodeType, fallbackLabel),
      existingContent,
      fallbackLabel,
    ]
      .map((value) => String(value || '').trim())
      .filter((value) => value && value !== nodeType);
    if (candidates.length > 0) {
      return candidates[0]!;
    }
    return getNodeLabel(nodeId, nodeType, fallbackLabel);
  };

  /** 处理流式事件 */
  const handleStreamEvent = (event: StreamEvent, msgId: string) => {
    switch (event.type) {
      // ========== Agent 特有事件 ==========
      case 'action': {
        currentSteps.value.push({
          type: 'action',
          content: String(event.content || event.tool || ''),
          tool: event.tool,
          params: event.params,
          status: 'completed',
          timestamp: new Date().toISOString(),
        });
        updateAssistantMessage(msgId, {
          reasoning_steps: [...currentSteps.value],
        });
        break;
      }

      case 'tool_start': {
        currentSteps.value.push({
          type: 'tool_call',
          content: String(event.content || event.tool || ''),
          tool: event.tool || event.content,
          params: event.arguments || event.params,
          arguments: event.arguments || event.params,
          status: 'running',
          timestamp: new Date().toISOString(),
        });
        updateAssistantMessage(msgId, {
          reasoning_steps: [...currentSteps.value],
        });
        break;
      }

      case 'tool_result': {
        const toolName = String(event.tool || event.content || '');
        const lastIdx = [...currentSteps.value]
          .map((s, i) => ({ s, i }))
          .reverse()
          .find(
            ({ s }) =>
              s.type === 'tool_call' &&
              (s.tool === toolName || s.content === toolName) &&
              s.status === 'running',
          )?.i;
        if (lastIdx != null) {
          currentSteps.value[lastIdx] = {
            ...currentSteps.value[lastIdx]!,
            result: event.result,
            status: 'completed',
          };
        } else {
          currentSteps.value.push({
            type: 'tool_call',
            content: toolName,
            tool: toolName,
            result: event.result,
            status: 'completed',
            timestamp: new Date().toISOString(),
          });
        }
        updateAssistantMessage(msgId, {
          reasoning_steps: [...currentSteps.value],
        });
        break;
      }

      case 'annotation_reply':
      case 'knowledge_retrieval': {
        appendKnowledgeRetrievalStep(msgId, {
          type: event.type,
          content: event.content || '',
          query: event.query,
          results: event.results,
          status: 'completed',
          timestamp: new Date().toISOString(),
        });
        break;
      }

      case 'answer': {
        const initialMsg = messages.value.find((m) => m.id === msgId);
        const answerContent = event.content || '';
        if (initialMsg && !initialMsg.content?.trim()) {
          updateAssistantMessage(msgId, {
            status: 'completed',
            content: answerContent,
          });
        } else if (
          initialMsg &&
          initialMsg.content?.trim() &&
          answerContent.trim() === initialMsg.content.trim()
        ) {
          // 结束节点/消息节点重复输出与流式内容相同，更新现有消息即可
          updateAssistantMessage(msgId, {
            status: 'completed',
            content: initialMsg.content,
          });
        } else {
          const answerMsg: ChatMessage = {
            id: generateId(),
            role: 'assistant',
            content: answerContent,
            timestamp: new Date(),
            status: 'completed',
          };
          messages.value.push(answerMsg);
        }
        break;
      }

      case 'complete': {
        const chatMode = Boolean((event as any).chat_mode);
        let endOutput = '';
        if (
          !chatMode &&
          event.outputs &&
          typeof event.outputs.output === 'string' &&
          event.outputs.output.trim()
        ) {
          endOutput = event.outputs.output;
        } else if (
          chatMode &&
          typeof (event as any).streamed_content === 'string' &&
          (event as any).streamed_content.trim()
        ) {
          endOutput = (event as any).streamed_content;
        }

        const initialMsg = messages.value.find((m) => m.id === msgId);
        const fallbackWordFiles = collectWordAttachmentsFallback(
          initialMsg,
          event,
        );
        const mergedAttachments = mergeWordAttachments(
          initialMsg?.attachments,
          fallbackWordFiles,
        );
        const initialMsgHasContent = initialMsg?.content?.trim();
        const answerContent = endOutput || initialMsg?.content || '';
        const completionExtras: Partial<ChatMessage> = {};
        if (mergedAttachments.length > 0) {
          completionExtras.attachments = mergedAttachments;
          if (!initialMsgHasContent && !endOutput) {
            completionExtras.content = $t(
              'ai-platform.workflow.panels.word_generate.chatGeneratedHint',
            );
          }
        }

        const baseSteps = mergeCompletionReasoningSteps(
          currentSteps.value,
          Array.isArray(event.reasoning_steps)
            ? (event.reasoning_steps as ReasoningStep[])
            : undefined,
        );

        if (baseSteps.length > 0) {
          const stepsWithCitations = attachCitationsToReasoningSteps(
            baseSteps,
            answerContent || String(completionExtras.content || ''),
          );
          completionExtras.reasoning_steps = stepsWithCitations;
          currentSteps.value = stepsWithCitations;
        }

        if (endOutput && !chatMode) {
          if (initialMsg) {
            // 流式已有内容时，结束节点输出通常是同一结果，避免重复消息
            updateAssistantMessage(msgId, {
              status: 'completed',
              content: initialMsgHasContent ? initialMsg.content : endOutput,
              elapsed_time: event.elapsed_time,
              tokens_used: event.tokens_used || event.total_tokens,
              ...completionExtras,
            });
          } else {
            const endMsg: ChatMessage = {
              id: generateId(),
              role: 'assistant',
              content: endOutput,
              timestamp: new Date(),
              status: 'completed',
              elapsed_time: event.elapsed_time,
              tokens_used: event.tokens_used || event.total_tokens,
              ...completionExtras,
            };
            messages.value.push(endMsg);
          }
        } else if (chatMode && initialMsg) {
          const updates: Partial<ChatMessage> = {
            status: 'completed',
            elapsed_time: event.elapsed_time,
            tokens_used: event.tokens_used || event.total_tokens,
            ...completionExtras,
          };
          if (endOutput && !initialMsgHasContent) {
            updates.content = endOutput;
          }
          updateAssistantMessage(msgId, updates);
        } else if (!initialMsgHasContent && mergedAttachments.length === 0) {
          const otherAssistantMessages = messages.value.filter(
            (m) =>
              m.role === 'assistant' && m.id !== msgId && m.content?.trim(),
          );
          if (otherAssistantMessages.length > 0) {
            const initialMsgIndex = messages.value.findIndex(
              (m) => m.id === msgId,
            );
            if (initialMsgIndex !== -1) {
              messages.value.splice(initialMsgIndex, 1);
            }
          } else {
            updateAssistantMessage(msgId, {
              status: 'completed',
              elapsed_time: event.elapsed_time,
              tokens_used: event.tokens_used || event.total_tokens,
              content: '工作流执行完成',
              ...completionExtras,
            });
          }
        } else if (initialMsg) {
          // 流式输出已有内容，只更新状态和统计信息
          updateAssistantMessage(msgId, {
            status: 'completed',
            elapsed_time: event.elapsed_time,
            tokens_used: event.tokens_used || event.total_tokens,
            ...completionExtras,
          });
        }

        running.value = false;

        // 触发消息完成事件，用于刷新对话列表（更新标题）
        emit('message-complete', config.conversationId.value);
        break;
      }

      case 'error': {
        updateAssistantMessage(msgId, {
          status: 'failed',
          error_message: event.message || event.content || '执行失败',
        });
        running.value = false;
        break;
      }

      case 'assistant_message': {
        const streamContent = event.accumulated_content || event.content || '';
        const isIntermediate = event.source === 'intermediate';
        const isFinished = event.node_is_finish !== false;

        if (!isIntermediate && event.source === 'primary') {
          primaryStreamViaAssistantMessage = true;
        }

        if (isIntermediate) {
          const intermediateMsg: ChatMessage = {
            id: generateId(),
            role: 'assistant',
            content: streamContent,
            timestamp: new Date(),
            status: 'completed',
          };
          messages.value.push(intermediateMsg);
          break;
        }

        const initialMsg = messages.value.find((m) => m.id === msgId);
        if (initialMsg) {
          updateAssistantMessage(msgId, {
            content: streamContent,
            status: isFinished ? 'completed' : 'streaming',
          });
        } else {
          const streamMsg: ChatMessage = {
            id: msgId,
            role: 'assistant',
            content: streamContent,
            timestamp: new Date(),
            status: isFinished ? 'completed' : 'streaming',
          };
          messages.value.push(streamMsg);
        }

        if (props.enableNodeEvents) {
          emit('node-streaming', {
            node_id: event.node_id,
            content: event.content,
            accumulated_content: event.accumulated_content,
          });
        }
        break;
      }

      case 'llm_chunk': {
        if (primaryStreamViaAssistantMessage) {
          if (props.enableNodeEvents) {
            emit('node-streaming', {
              node_id: event.node_id,
              content: event.content,
              accumulated_content: event.accumulated_content,
            });
          }
          break;
        }
        // 更新助手消息内容（流式输出）
        const initialMsg = messages.value.find((m) => m.id === msgId);
        if (initialMsg) {
          updateAssistantMessage(msgId, {
            content: event.accumulated_content || event.content || '',
            status: 'streaming',
          });
        } else {
          // 如果消息不存在，创建新消息
          const streamMsg: ChatMessage = {
            id: msgId,
            role: 'assistant',
            content: event.accumulated_content || event.content || '',
            timestamp: new Date(),
            status: 'streaming',
          };
          messages.value.push(streamMsg);
        }

        if (props.enableNodeEvents) {
          emit('node-streaming', {
            node_id: event.node_id,
            content: event.content,
            accumulated_content: event.accumulated_content,
          });
        }
        break;
      }

      // ========== 循环事件 ==========
      case 'loop_complete': {
        const loopEvent = event as any;
        const outputVar = loopEvent.output_variable || 'loop_results';
        const outputs: Record<string, any> = {
          total_iterations: loopEvent.total_iterations,
          results_count: loopEvent.results_count,
        };
        if (loopEvent.loop_results) {
          outputs[outputVar] = loopEvent.loop_results;
        }

        if (props.enableNodeEvents) {
          emit('node-complete', {
            node_id: loopEvent.node_id,
            node_type: 'loop',
            status: 'success',
            elapsed_time: 0,
            tokens_used: 0,
            outputs,
          });
        }
        break;
      }

      case 'loop_iteration_complete': {
        if (props.enableNodeEvents) {
          emit('loop-iteration', {
            node_id: event.node_id,
            type: 'complete',
            iteration: event.iteration,
            total: event.total,
            output: event.output,
          });
        }
        break;
      }

      case 'loop_iteration_error': {
        if (props.enableNodeEvents) {
          emit('loop-iteration', {
            node_id: event.node_id,
            type: 'error',
            iteration: event.iteration,
            total: event.total,
            error: event.error,
          });
        }
        break;
      }

      case 'loop_iteration_start': {
        if (props.enableNodeEvents) {
          emit('loop-iteration', {
            node_id: event.node_id,
            type: 'start',
            iteration: event.iteration,
            total: event.total,
            item: event.item,
          });
        }
        break;
      }

      case 'node_complete': {
        const existingIndex = currentSteps.value.findIndex(
          (s) => s.node_id === event.node_id && s.type === 'node_start',
        );
        const existingContent =
          existingIndex >= 0 ? currentSteps.value[existingIndex]?.content : '';
        const completeLabel = resolveNodeStepLabel(
          event.node_id,
          event.node_type,
          event.node_label,
          existingContent,
        );
        if (existingIndex === -1) {
          currentSteps.value.push({
            type: 'node_complete',
            content: completeLabel,
            node_id: event.node_id,
            node_type: event.node_type,
            node_label: completeLabel,
            output: event.outputs,
            status: 'completed',
            timestamp: new Date().toISOString(),
          });
        } else {
          currentSteps.value[existingIndex] = {
            ...currentSteps.value[existingIndex]!,
            type: 'node_complete',
            content: completeLabel,
            node_label: completeLabel,
            output: event.outputs,
            status: 'completed',
          };
        }
        updateAssistantMessage(msgId, {
          reasoning_steps: [...currentSteps.value],
        });

        if (event.node_type === 'knowledge_retrieval') {
          const nodeOutput = event.outputs?.output || event.outputs;
          const citations = buildCitationsFromWorkflowOutput(nodeOutput);
          if (citations.length > 0) {
            appendKnowledgeRetrievalStep(msgId, {
              type: 'knowledge_retrieval',
              content: $t('ai-platform.agent.citation.retrievalStep'),
              query: nodeOutput?.query || '',
              results: citations,
              node_id: event.node_id,
              node_type: event.node_type,
              node_label: completeLabel,
              loop_iteration: event.loop_iteration,
              status: 'completed',
              timestamp: new Date().toISOString(),
            });
          }
        }

        if (event.node_type === 'word_generate' && event.status !== 'failed') {
          const wordFiles = extractWordGenerateAttachments(event.outputs);
          if (wordFiles.length > 0) {
            const currentMsg = messages.value.find((m) => m.id === msgId);
            const merged = mergeWordAttachments(
              currentMsg?.attachments,
              wordFiles,
            );
            const updates: Partial<ChatMessage> = { attachments: merged };
            // 无正文时给一句提示，避免气泡只剩执行过程
            if (!currentMsg?.content?.trim()) {
              updates.content = $t(
                'ai-platform.workflow.panels.word_generate.chatGeneratedHint',
              );
            }
            updateAssistantMessage(msgId, updates);
          }
        }

        if (props.enableNodeEvents) {
          emit('node-complete', {
            node_id: event.node_id,
            node_type: event.node_type,
            status: event.status,
            elapsed_time: event.elapsed_time,
            tokens_used: event.tokens_used,
            error_message: event.error_message,
            outputs: event.outputs,
            inputs: event.inputs,
            loop_iteration: event.loop_iteration,
            warnings: event.warnings,
          });
        }
        break;
      }

      case 'node_event': {
        const nodeEvent = event.event;
        if (nodeEvent?.type === 'message') {
          const initialMsg = messages.value.find((m) => m.id === msgId);
          const messageContent = nodeEvent.content || '';
          if (initialMsg && !initialMsg.content?.trim()) {
            updateAssistantMessage(msgId, {
              status: 'completed',
              content: messageContent,
            });
          } else if (
            initialMsg &&
            initialMsg.content?.trim() &&
            messageContent.trim() === initialMsg.content.trim()
          ) {
            updateAssistantMessage(msgId, {
              status: 'completed',
              content: initialMsg.content,
            });
          } else {
            const newMsg: ChatMessage = {
              id: generateId(),
              role: 'assistant',
              content: messageContent,
              timestamp: new Date(),
              status: 'completed',
            };
            messages.value.push(newMsg);
          }
        }
        break;
      }

      // ========== 节点事件 ==========
      case 'node_start': {
        const existingIndex = currentSteps.value.findIndex(
          (s) => s.node_id === event.node_id,
        );
        const startLabel = resolveNodeStepLabel(
          event.node_id,
          event.node_type,
          event.node_label,
        );
        if (existingIndex === -1) {
          currentSteps.value.push({
            type: 'node_start',
            content: startLabel,
            node_id: event.node_id,
            node_type: event.node_type,
            node_label: startLabel,
            status: 'running',
            timestamp: new Date().toISOString(),
          });
        }
        updateAssistantMessage(msgId, {
          reasoning_steps: [...currentSteps.value],
        });

        if (props.enableNodeEvents) {
          emit('node-start', {
            node_id: event.node_id,
            node_type: event.node_type,
            node_label: event.node_label,
            inputs: event.inputs,
            loop_iteration: event.loop_iteration,
          });
        }
        break;
      }

      // ========== 通用事件 ==========
      case 'resume': {
        primaryStreamViaAssistantMessage = false;
        if (event.run_id) {
          currentRunId.value = event.run_id;
        }
        break;
      }

      case 'start': {
        primaryStreamViaAssistantMessage = false;
        currentRunId.value = event.run_id || '';
        if (event.message_id) {
          const msgIndex = messages.value.findIndex((m) => m.id === msgId);
          if (msgIndex !== -1 && messages.value[msgIndex]?.id !== event.message_id) {
            messages.value[msgIndex] = {
              ...messages.value[msgIndex]!,
              id: event.message_id,
            };
            currentAssistantMsgId.value = event.message_id;
          }
        }
        break;
      }

      // ========== 对话流交互事件 ==========
      case 'waiting_input': {
        waitingForInput.value = true;
        waitingConfig.value = event.waiting_config || event.config;

        const configData = event.waiting_config || (event as any).config;

        if (configData?.type === 'design_preview') {
          handleDesignPreview(event, msgId, configData);
        } else {
          handleDialogFlowInteraction(msgId, configData);
        }

        running.value = false;
        break;
      }
    }
  };

  return {
    handleStreamEvent,
    updateAssistantMessage,
    getWaitingPrompt,
    generateId,
  };
}
