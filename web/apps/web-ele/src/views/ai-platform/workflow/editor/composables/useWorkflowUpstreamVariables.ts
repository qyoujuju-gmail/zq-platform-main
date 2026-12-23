import type { Edge, Node } from '@vue-flow/core';

import { computed, toValue, type MaybeRefOrGetter } from 'vue';

import { useVueFlow } from '@vue-flow/core';

import {
  getNodeOutputVariables,
  type WorkflowNodeVariable,
} from '../utils/workflowNodeVariables';

export interface UpstreamNodeGroup {
  id: string;
  label: string;
  type: string;
  variables: WorkflowNodeVariable[];
}

export interface FlatUpstreamVariable {
  key: string;
  label: string;
  nodeId: string;
  nodeLabel: string;
  nodeType: string;
}

function getParentLoopNode(nodeId: string, nodes: Node[]): Node | null {
  const currentNode = nodes.find((n) => n.id === nodeId);
  if (currentNode?.parentNode) {
    const parentNode = nodes.find((n) => n.id === currentNode.parentNode);
    if (parentNode?.type === 'loop') {
      return parentNode;
    }
  }
  return null;
}

export function getUpstreamNodeIds(
  nodeId: string,
  nodes: Node[],
  edges: Edge[],
  visited = new Set<string>(),
): Set<string> {
  const incomingEdges = edges.filter((e) => e.target === nodeId);

  for (const edge of incomingEdges) {
    const sourceId = edge.source;
    if (!visited.has(sourceId)) {
      visited.add(sourceId);
      getUpstreamNodeIds(sourceId, nodes, edges, visited);
    }
  }

  const parentLoop = getParentLoopNode(nodeId, nodes);
  if (parentLoop && !visited.has(parentLoop.id)) {
    visited.add(parentLoop.id);
    getUpstreamNodeIds(parentLoop.id, nodes, edges, visited);
  }

  return visited;
}

export function useWorkflowUpstreamVariables(
  currentNodeId: MaybeRefOrGetter<string>,
) {
  const { nodes, edges } = useVueFlow();

  const upstreamNodeGroups = computed<UpstreamNodeGroup[]>(() => {
    const nodeId = toValue(currentNodeId);
    if (!nodeId) return [];

    const upstreamIds = getUpstreamNodeIds(nodeId, nodes.value, edges.value);

    return nodes.value
      .filter((n) => upstreamIds.has(n.id) && n.type !== 'end')
      .map((node) => ({
        id: node.id,
        label: String(node.data?.label || node.label || node.id),
        type: String(node.type || ''),
        variables: getNodeOutputVariables(node),
      }))
      .filter((group) => group.variables.length > 0);
  });

  const flatUpstreamVariables = computed<FlatUpstreamVariable[]>(() => {
    const result: FlatUpstreamVariable[] = [];
    for (const group of upstreamNodeGroups.value) {
      for (const variable of group.variables) {
        if (variable.key === '*') continue;
        result.push({
          key: variable.key,
          label: variable.label,
          nodeId: group.id,
          nodeLabel: group.label,
          nodeType: group.type,
        });
      }
    }
    return result;
  });

  return {
    upstreamNodeGroups,
    flatUpstreamVariables,
    /** 与 VariableSelector 中 availableNodes 结构一致 */
    availableNodes: upstreamNodeGroups,
  };
}
