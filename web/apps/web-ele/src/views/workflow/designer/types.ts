/**
 * 工作流设计器类型定义
 */

export type NodeType =
  | 'start'
  | 'end'
  | 'approval'
  | 'copy'
  | 'condition'
  | 'parallel'
  | 'notification'
  | 'email'
  | 'data_create'
  | 'data_update'
  | 'data_read_single'
  | 'data_read_multi'
  | 'data_delete';

export type ApproveMode = 'or' | 'and' | 'sequential';

export interface ApproverSource {
  type: 'user' | 'role' | 'dept' | 'submit_user' | 'submit_leader' | 'form_field';
  value: string[];
}

export interface OperationButton {
  key: string;
  name: string;
  enabled: boolean;
  opinionRequired: 'required' | 'optional' | 'none';
  batch?: boolean;
}

export interface FieldPermission {
  fieldKey: string;
  access: 'editable' | 'readonly' | 'hidden';
}

export interface ConditionBranch {
  branchId: string;
  name: string;
  condition?: {
    logic: 'AND' | 'OR';
    conditions: Array<{
      field: string;
      operator: string;
      value: any;
    }>;
  };
  nextNodeIds: string[];
  isDefault?: boolean;
}

export interface ParallelBranch {
  branchId: string;
  name: string;
}

export interface NodeAdvancedConfig {
  timeout?: number;
  timeoutAction?: 'auto_approve' | 'auto_reject' | 'notify_only';
  need_signature?: boolean;
}

export interface FlowNode {
  id: string;
  type: NodeType;
  name: string;
  sort: number;
  config: {
    approvers?: ApproverSource[];
    approveMode?: ApproveMode;
    matrix_code?: string;
    branches?: ConditionBranch[];
    parallelBranches?: ParallelBranch[];
    mergeNodeId?: string;
    copyUsers?: string[];
    template?: string;
    targets?: string[];
    channels?: string[];
    subject?: string;
    body?: string;
    tableName?: string;
    fieldMap?: Record<string, string>;
    where?: Record<string, string>;
    fieldPermissions?: FieldPermission[];
    operationButtons?: OperationButton[];
    advanced?: NodeAdvancedConfig;
  };
}

export interface FlowDefinition {
  nodes: FlowNode[];
  schemaVersion: number;
}

/** 节点类型样式映射 */
export const NODE_STYLE_MAP: Record<NodeType, { icon: string; color: string; label: string }> = {
  start: { icon: 'Play', color: '#52c41a', label: '开始' },
  end: { icon: 'Stop', color: '#ff4d4f', label: '结束' },
  approval: { icon: 'User', color: '#3370ff', label: '审批' },
  copy: { icon: 'CopyDocument', color: '#722ed1', label: '抄送' },
  condition: { icon: 'Branch', color: '#faad14', label: '条件' },
  parallel: { icon: 'Connection', color: '#13c2c2', label: '并行分支' },
  notification: { icon: 'Bell', color: '#1890ff', label: '通知' },
  email: { icon: 'Message', color: '#eb2f96', label: '邮件' },
  data_create: { icon: 'Plus', color: '#52c41a', label: '新增数据' },
  data_update: { icon: 'Edit', color: '#1890ff', label: '更新数据' },
  data_read_single: { icon: 'View', color: '#722ed1', label: '获取单条' },
  data_read_multi: { icon: 'List', color: '#13c2c2', label: '获取多条' },
  data_delete: { icon: 'Delete', color: '#ff4d4f', label: '删除数据' },
};
