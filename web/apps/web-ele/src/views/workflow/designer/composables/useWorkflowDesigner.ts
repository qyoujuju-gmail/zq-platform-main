/**
 * 工作流设计器状态管理 composable
 */
import { ref, computed } from 'vue';
import type { FlowDefinition, FlowNode } from '../types';

export function useWorkflowDesigner() {
  const definition = ref<FlowDefinition>({ nodes: [], schemaVersion: 1 });
  const selectedNodeId = ref<string | null>(null);
  const loading = ref(false);
  const dirty = ref(false);

  const selectedNode = computed(() => {
    if (!selectedNodeId.value) return null;
    return definition.value.nodes.find((n) => n.id === selectedNodeId.value) || null;
  });

  function selectNode(id: string | null) {
    selectedNodeId.value = id;
  }

  function addNode(type: FlowNode['type'], afterNodeId?: string) {
    const id = `node_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    const sort = afterNodeId
      ? (definition.value.nodes.find((n) => n.id === afterNodeId)?.sort ?? 0) + 1
      : definition.value.nodes.length;

    const newNode: FlowNode = {
      id,
      type,
      name: getDefaultName(type),
      sort,
      config: getDefaultConfig(type),
    };

    definition.value.nodes.push(newNode);
    definition.value.nodes.sort((a, b) => a.sort - b.sort);
    dirty.value = true;
    selectedNodeId.value = id;
  }

  function removeNode(id: string) {
    const node = definition.value.nodes.find((n) => n.id === id);
    if (!node || node.type === 'start' || node.type === 'end') return;
    definition.value.nodes = definition.value.nodes.filter((n) => n.id !== id);
    dirty.value = true;
    if (selectedNodeId.value === id) selectedNodeId.value = null;
  }

  function updateNode(id: string, updates: Partial<FlowNode>) {
    const node = definition.value.nodes.find((n) => n.id === id);
    if (!node) return;
    Object.assign(node, updates);
    dirty.value = true;
  }

  function setDefinition(def: FlowDefinition) {
    definition.value = def;
    dirty.value = false;
    selectedNodeId.value = null;
  }

  return {
    definition,
    selectedNodeId,
    selectedNode,
    loading,
    dirty,
    selectNode,
    addNode,
    removeNode,
    updateNode,
    setDefinition,
  };
}

function getDefaultName(type: FlowNode['type']): string {
  const map: Record<string, string> = {
    start: '开始',
    end: '结束',
    approval: '审批节点',
    copy: '抄送节点',
    condition: '条件分支',
    parallel: '并行分支',
    notification: '通知节点',
    email: '邮件节点',
    data_create: '新增数据',
    data_update: '更新数据',
    data_read_single: '获取单条',
    data_read_multi: '获取多条',
    data_delete: '删除数据',
  };
  return map[type] || type;
}

function getDefaultConfig(type: FlowNode['type']): FlowNode['config'] {
  const base: FlowNode['config'] = {};
  if (type === 'condition') {
    base.branches = [
      { branchId: 'b1', name: '分支1', nextNodeIds: [], isDefault: false },
      { branchId: 'b_default', name: '默认分支', nextNodeIds: [], isDefault: true },
    ];
  }
  if (type === 'parallel') {
    base.parallelBranches = [
      { branchId: 'pb1', name: '分支1' },
      { branchId: 'pb2', name: '分支2' },
    ];
    base.mergeNodeId = '';
  }
  if (type === 'approval') {
    base.approveMode = 'or';
    base.approvers = [];
    base.fieldPermissions = [];
    base.operationButtons = [
      { key: 'approve', name: '同意', enabled: true, opinionRequired: 'optional' },
      { key: 'reject', name: '拒绝', enabled: true, opinionRequired: 'optional' },
      { key: 'return', name: '驳回', enabled: false, opinionRequired: 'optional' },
      { key: 'transfer', name: '转交', enabled: false, opinionRequired: 'none' },
      { key: 'add_sign', name: '加签', enabled: false, opinionRequired: 'none' },
    ];
    base.advanced = { timeout: 0, timeoutAction: 'notify_only', need_signature: false };
  }
  return base;
}
