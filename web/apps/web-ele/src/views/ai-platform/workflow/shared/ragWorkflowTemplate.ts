import type { WorkflowDefinition } from './types';

/**
 * 知识库问答工作流模板：开始 → 知识库检索 → LLM → 结束
 * 与自主规划 Agent 的 RAG 链路对齐（检索 + 自动注入引用规范）
 */
export function buildRagWorkflowTemplate(
  labels: {
    knowledgeRetrieval: string;
    llm: string;
    start: string;
    end: string;
  },
): WorkflowDefinition {
  return {
    nodes: [
      {
        id: 'start-1',
        type: 'start',
        label: labels.start,
        position: { x: 80, y: 220 },
        data: { label: labels.start },
      },
      {
        id: 'kb-1',
        type: 'knowledge_retrieval',
        label: labels.knowledgeRetrieval,
        position: { x: 320, y: 200 },
        data: {
          label: labels.knowledgeRetrieval,
          knowledge_base_ids: [],
          query: '{{user_input}}',
          top_k: 5,
          score_threshold: 0.5,
          retrieval_mode: '',
          output_variable: 'knowledge_results',
          context_variable: 'knowledge_context',
        },
      },
      {
        id: 'llm-1',
        type: 'llm',
        label: labels.llm,
        position: { x: 600, y: 200 },
        data: {
          label: labels.llm,
          model_id: '',
          system_prompt: '',
          user_prompt: '{{user_input}}',
          output_variable: 'llm_response',
          output_mode: 'text',
          use_streaming: true,
          stream_to_chat: true,
          use_conversation_history: true,
          rag_context_variable: 'knowledge_context',
          auto_inject_rag_instructions: true,
          strip_history_citations: true,
        },
      },
      {
        id: 'end-1',
        type: 'end',
        label: labels.end,
        position: { x: 880, y: 220 },
        data: { label: labels.end, output: '{{llm-1.llm_response}}', chat_output_mode: 'result_only' },
      },
    ],
    edges: [
      {
        id: 'e-start-kb',
        source: 'start-1',
        target: 'kb-1',
      },
      {
        id: 'e-kb-llm',
        source: 'kb-1',
        target: 'llm-1',
      },
      {
        id: 'e-llm-end',
        source: 'llm-1',
        target: 'end-1',
      },
    ],
  };
}
