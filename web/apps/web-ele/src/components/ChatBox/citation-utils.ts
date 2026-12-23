import type { KnowledgeCitation } from './types';

const CONTENT_PREVIEW_MAX_LEN = 200;

export function truncateCitationPreview(
  text?: string,
  maxLen = CONTENT_PREVIEW_MAX_LEN,
): string {
  const content = (text || '').trim();
  if (content.length <= maxLen) {
    return content;
  }
  return `${content.slice(0, maxLen)}...`;
}

export function extractRetrievalResultContent(item: Record<string, any>): string {
  const parentContent = item.parent_content;
  if (typeof parentContent === 'string' && parentContent.trim()) {
    return parentContent;
  }
  const content = item.content;
  if (typeof content === 'string' && content.trim()) {
    return content;
  }
  const preview = item.content_preview;
  if (typeof preview === 'string' && preview.trim()) {
    return preview;
  }
  return '';
}

/** 从助手回复中提取引用序号 [N] */
export function extractCitationIndices(
  content: string,
  maxIndex: number,
): number[] {
  if (!content || maxIndex <= 0) {
    return [];
  }

  const normalized = content.replace(/\(参考\s*\[(\d+)\]\)/g, '[$1]');
  const indices: number[] = [];
  const seen = new Set<number>();
  const regex = /(?<!\[)\[(\d+)\](?!\()/g;
  let match = regex.exec(normalized);
  while (match) {
    const value = Number(match[1]);
    if (value >= 1 && value <= maxIndex && !seen.has(value)) {
      seen.add(value);
      indices.push(value);
    }
    match = regex.exec(normalized);
  }
  return indices;
}

/** 按实际引用序号过滤来源卡片；无引用时返回空列表 */
export function filterCitationsByUsage(
  citations: KnowledgeCitation[],
  usedIndices?: number[],
): KnowledgeCitation[] {
  if (!usedIndices?.length) {
    return [];
  }
  const usedSet = new Set(usedIndices);
  return citations.filter((citation) => usedSet.has(citation.index || 0));
}

export interface DisplayCitationResult {
  citations: KnowledgeCitation[];
  /** 检索序号 -> 展示序号，仅在过滤并重排后存在 */
  indexRemap: Record<number, number>;
}

/** 过滤已引用来源并连续编号，避免底部出现 1、2、4 跳号 */
export function buildDisplayCitations(
  citations: KnowledgeCitation[],
  usedIndices?: number[],
): DisplayCitationResult {
  if (!usedIndices?.length) {
    return { citations: [], indexRemap: {} };
  }

  const filtered = filterCitationsByUsage(citations, usedIndices);
  const indexRemap: Record<number, number> = {};
  const displayCitations = filtered.map((citation, idx) => {
    const originalIndex = citation.index || idx + 1;
    const displayIndex = idx + 1;
    indexRemap[originalIndex] = displayIndex;
    return {
      ...citation,
      index: displayIndex,
      source_index: originalIndex,
    };
  });
  return { citations: displayCitations, indexRemap };
}

export interface CitationContextResult {
  allCitations: KnowledgeCitation[];
  usedIndices?: number[];
  activeStepIndex: number;
}

/** 从 reasoning_steps 解析引用上下文（优先 citations_used，默认取最后一批检索结果） */
export function resolveCitationContext(
  steps: Array<{ type?: string; results?: KnowledgeCitation[]; citations_used?: number[] }> | undefined,
  content?: string,
): CitationContextResult {
  const retrievalSteps = (steps || []).filter(
    (step) =>
      step.type === 'knowledge_retrieval' || step.type === 'annotation_reply',
  );
  if (!retrievalSteps.length) {
    return { allCitations: [], usedIndices: undefined, activeStepIndex: -1 };
  }

  let activeStepIndex = retrievalSteps.length - 1;
  for (let index = retrievalSteps.length - 1; index >= 0; index -= 1) {
    if (retrievalSteps[index]?.citations_used?.length) {
      activeStepIndex = index;
      break;
    }
  }

  const activeStep = retrievalSteps[activeStepIndex]!;
  const allCitations = (activeStep.results || []).map((result, index) => ({
    ...result,
    index: result.index || index + 1,
  }));

  let usedIndices = activeStep.citations_used;
  if (
    (!usedIndices || usedIndices.length === 0) &&
    content &&
    allCitations.length > 0
  ) {
    usedIndices = extractCitationIndices(content, allCitations.length);
  }

  return {
    allCitations,
    usedIndices,
    activeStepIndex,
  };
}

/** 去除与 knowledge_retrieval 重复的 node_complete 步骤 */
export function getDisplayReasoningSteps<
  T extends {
    type?: string;
    node_id?: string;
    node_type?: string;
  },
>(steps?: T[]): T[] {
  if (!steps?.length) {
    return [];
  }

  const retrievalNodeIds = new Set(
    steps
      .filter(
        (step) => step.type === 'knowledge_retrieval' && step.node_id,
      )
      .map((step) => step.node_id as string),
  );

  return steps.filter((step) => {
    if (
      step.type === 'node_complete' &&
      step.node_type === 'knowledge_retrieval' &&
      step.node_id &&
      retrievalNodeIds.has(step.node_id)
    ) {
      return false;
    }
    return true;
  });
}

export function serializeRetrievalResults(
  results: Array<Record<string, any>>,
): KnowledgeCitation[] {
  return results.map((item, index) => ({
    index: item.index || index + 1,
    segment_id: item.segment_id,
    paragraph_id: item.paragraph_id,
    document_id: item.document_id,
    document_name: item.document_name || '',
    file_id: item.file_id,
    file_type: item.file_type,
    knowledge_base_id: item.knowledge_base_id,
    knowledge_base_name: item.knowledge_base_name || '',
    score: item.score ?? 0,
    content_preview: item.content_preview
      ? String(item.content_preview)
      : truncateCitationPreview(extractRetrievalResultContent(item)),
    match_source: item.match_source || item.metadata?.type,
  }));
}

const RETRIEVAL_STEP_TYPES = new Set(['knowledge_retrieval', 'annotation_reply']);

function mergeCitationResults(
  existing?: KnowledgeCitation[],
  incoming?: KnowledgeCitation[],
): KnowledgeCitation[] {
  if (!incoming?.length) {
    return existing || [];
  }
  if (!existing?.length) {
    return incoming;
  }

  return incoming.map((item, index) => {
    const prev =
      existing.find(
        (candidate) =>
          (item.segment_id &&
            candidate.segment_id &&
            candidate.segment_id === item.segment_id) ||
          (item.index && candidate.index === item.index) ||
          index === (candidate.index || 0) - 1,
      ) || existing[index];
    if (!prev?.content_preview?.trim()) {
      return item;
    }
    if (!item.content_preview?.trim()) {
      return {
        ...item,
        content_preview: prev.content_preview,
      };
    }
    return item;
  });
}

/** 合并 complete 时后端 reasoning_steps 与流式步骤，保留节点执行过程 */
export function mergeCompletionReasoningSteps<
  T extends {
    type?: string;
    node_id?: string;
    query?: string;
    content?: string;
    results?: KnowledgeCitation[];
    citations_used?: number[];
  },
>(streamingSteps: T[] | undefined, backendSteps?: T[]): T[] {
  const streaming = streamingSteps || [];
  const backend = backendSteps || [];

  if (!backend.length) {
    return [...streaming];
  }
  if (!streaming.length) {
    return [...backend];
  }

  const merged = [...streaming];
  const matchedRetrievalIndices = new Set<number>();

  for (const backendStep of backend) {
    if (!RETRIEVAL_STEP_TYPES.has(backendStep.type || '')) {
      continue;
    }

    let matchIndex = -1;
    if (backendStep.node_id) {
      matchIndex = merged.findIndex(
        (step, index) =>
          !matchedRetrievalIndices.has(index) &&
          RETRIEVAL_STEP_TYPES.has(step.type || '') &&
          step.node_id === backendStep.node_id,
      );
    }
    if (matchIndex < 0 && backendStep.query) {
      matchIndex = merged.findIndex(
        (step, index) =>
          !matchedRetrievalIndices.has(index) &&
          RETRIEVAL_STEP_TYPES.has(step.type || '') &&
          step.query === backendStep.query &&
          (!backendStep.node_id ||
            !step.node_id ||
            step.node_id === backendStep.node_id),
      );
    }

    if (matchIndex >= 0) {
      matchedRetrievalIndices.add(matchIndex);
      const existing = merged[matchIndex]!;
      const mergedResults = mergeCitationResults(
        existing.results,
        backendStep.results,
      );
      merged[matchIndex] = {
        ...existing,
        ...backendStep,
        results: mergedResults.length ? mergedResults : existing.results,
      };
    } else {
      merged.push(backendStep);
    }
  }

  for (const backendStep of backend) {
    if (RETRIEVAL_STEP_TYPES.has(backendStep.type || '')) {
      continue;
    }
    const exists = merged.some(
      (step) =>
        step.type === backendStep.type &&
        step.node_id === backendStep.node_id &&
        step.content === backendStep.content,
    );
    if (!exists) {
      merged.push(backendStep);
    }
  }

  return merged;
}

/** 为 reasoning_steps 写入 citations_used（与后端 attach_citations_to_steps 一致） */
export function attachCitationsToReasoningSteps<
  T extends {
    type?: string;
    results?: KnowledgeCitation[];
    citations_used?: number[];
  },
>(steps: T[] | undefined, answer: string): T[] {
  const list = steps || [];
  if (!list.length || !answer?.trim()) {
    return list;
  }

  const retrievalTypes = new Set(['knowledge_retrieval', 'annotation_reply']);
  let targetIndex = -1;
  for (let index = list.length - 1; index >= 0; index -= 1) {
    const step = list[index];
    if (!retrievalTypes.has(step?.type || '')) {
      continue;
    }
    if (step?.results?.length) {
      targetIndex = index;
      break;
    }
  }

  if (targetIndex < 0) {
    return list;
  }

  const targetStep = list[targetIndex]!;
  const maxIndex = targetStep.results?.length || 0;
  const citationsUsed = extractCitationIndices(answer, maxIndex);
  if (!citationsUsed.length) {
    return list;
  }

  if (targetStep.citations_used?.length) {
    return list;
  }

  const updated = [...list];
  updated[targetIndex] = {
    ...targetStep,
    citations_used: citationsUsed,
  };
  return updated;
}

/** 从工作流 knowledge_retrieval 节点输出提取引用 */
export function buildCitationsFromWorkflowOutput(
  output: Record<string, any> | null | undefined,
): KnowledgeCitation[] {
  const results = output?.results;
  if (!Array.isArray(results) || results.length === 0) {
    return [];
  }
  return serializeRetrievalResults(results);
}
