/**
 * 工作流对话输出通道静态冲突检测（前端）
 */

const VAR_PATTERN = /\{\{\s*([^}]+?)\s*\}\}/g;

function parseTemplateVars(template: string): string[] {
  if (!template) return [];
  const vars: string[] = [];
  let match = VAR_PATTERN.exec(template);
  while (match) {
    vars.push((match[1] || '').trim());
    match = VAR_PATTERN.exec(template);
  }
  VAR_PATTERN.lastIndex = 0;
  return vars;
}

function templateReferencesVariable(
  template: string,
  nodeId: string,
  varName: string,
): boolean {
  const name = (varName || '').trim();
  if (!name) return false;
  return parseTemplateVars(template).some((ref) => {
    if (ref === name) return true;
    if (ref === `${nodeId}.${name}`) return true;
    if (ref.endsWith(`.${name}`)) return true;
    return false;
  });
}

function getLlmStreamToChat(data: Record<string, any>): boolean {
  if (data.stream_to_chat !== undefined) {
    return Boolean(data.stream_to_chat);
  }
  return Boolean(data.use_streaming);
}

function buildAdjacency(edges: Array<{ source?: string; target?: string }>) {
  const adj: Record<string, string[]> = {};
  for (const edge of edges) {
    const source = edge.source || '';
    const target = edge.target || '';
    if (!source || !target) continue;
    if (!adj[source]) adj[source] = [];
    adj[source].push(target);
  }
  return adj;
}

function collectReachableEndNodes(
  startId: string,
  adj: Record<string, string[]>,
  nodeMap: Record<string, any>,
): string[] {
  const visited = new Set<string>();
  const queue = [startId];
  const endNodes: string[] = [];
  while (queue.length > 0) {
    const nodeId = queue.shift()!;
    if (visited.has(nodeId)) continue;
    visited.add(nodeId);
    const node = nodeMap[nodeId];
    if (!node) continue;
    if (node.type === 'end') {
      endNodes.push(nodeId);
      continue;
    }
    for (const next of adj[nodeId] || []) {
      if (!visited.has(next)) queue.push(next);
    }
  }
  return endNodes;
}

export function detectChatOutputConflicts(
  nodes: Array<{ id: string; type?: string; data?: Record<string, any> }>,
  edges: Array<{ source?: string; target?: string }>,
): string[] {
  const warnings: string[] = [];
  const nodeMap = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const adj = buildAdjacency(edges);

  for (const node of nodes) {
    if (node.type !== 'llm') continue;
    const llmData = node.data || {};
    if (!getLlmStreamToChat(llmData)) continue;
    const outputVar = (llmData.output_variable || 'llm_response').trim();
    for (const endId of collectReachableEndNodes(node.id, adj, nodeMap)) {
      const endNode = nodeMap[endId];
      const endData = endNode?.data || {};
      const mode = endData.chat_output_mode || 'auto';
      const template = (endData.output || '').trim();
      if (!template) continue;
      if (
        (mode === 'emit' || mode === 'auto') &&
        templateReferencesVariable(template, node.id, outputVar)
      ) {
        const llmLabel = llmData.label || node.id;
        const endLabel = endData.label || endId;
        warnings.push(
          `LLM「${llmLabel}」与结束「${endLabel}」可能重复输出到对话；运行时将自动去重，建议结束节点设为「仅保存结果」`,
        );
      }
    }
  }
  return warnings;
}
