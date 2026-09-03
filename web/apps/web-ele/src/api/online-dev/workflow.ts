import { requestClient } from '#/api/request';
import { resolveFormListApplicationIdParam } from '#/utils/form-list-application-id';

/**
 * 工作流管理 API
 */

// ============ 类型定义 ============

/** 流程状态 */
export type WorkflowStatus = 'disabled' | 'draft' | 'published';

/** 流程类型 */
export type WorkflowType =
  | 'admin'
  | 'application'
  | 'approval'
  | 'business'
  | 'finance'
  | 'hr'
  | 'other';

/** 流程元数据 */
export interface WorkflowMeta {
  id: string;
  application_id?: string;
  name: string;
  code: string;
  workflow_type: WorkflowType;
  icon: string;            // P2-L2: 图标
  icon_bg_color: string;   // P2-L2: 图标背景色
  category: string;        // P2-L2: 分类
  description: string;
  form_code: string;
  form_name: string;
  document_template_codes: string[];
  status: WorkflowStatus;
  version: number;
  published_version?: null | number;
  published_at?: null | string; // P2-L2: 最后发布时间
  has_unpublished_changes?: boolean;
  sort: number;
  definition: Record<string, any>;
  published_definition?: Record<string, any>;
  published_form_code?: string;
  sys_create_datetime: string;
}

/** 流程列表项 */
export interface WorkflowListItem {
  id: string;
  application_id?: string;
  application_name?: string;
  name: string;
  code: string;
  workflow_type: WorkflowType;
  icon: string;
  icon_bg_color: string;
  category: string;
  description: string;
  form_code: string;
  form_name: string;
  published_form_code?: string;
  status: WorkflowStatus;
  version: number;
  published_version?: null | number;
  has_unpublished_changes?: boolean;
  sort: number;
  sys_create_datetime: string;
}

/** 流程版本历史项 */
export interface WorkflowDefinitionVersion {
  id: string;
  workflow_id: string;
  version: number;
  form_code: string;
  document_template_codes: string[];
  description: string;
  published_by_id?: null | string;
  published_by_name?: string;
  published_at?: null | string;
}

/** 流程版本详情 */
export interface WorkflowDefinitionVersionDetail extends WorkflowDefinitionVersion {
  definition: Record<string, any>;
}

/** 创建流程请求 */
export interface WorkflowCreateInput {
  application_id?: string;
  name: string;
  code: string;
  workflow_type?: WorkflowType;
  icon?: string;
  icon_bg_color?: string;
  category?: string;
  description?: string;
  form_code: string;
  document_template_codes?: string[];
  definition?: Record<string, any>;
  sort?: number;
}

/** 更新流程请求 */
export interface WorkflowUpdateInput {
  name?: string;
  workflow_type?: WorkflowType;
  icon?: string;
  icon_bg_color?: string;
  category?: string;
  description?: string;
  form_code?: string;
  document_template_codes?: string[];
  definition?: Record<string, any>;
  sort?: number;
}

/** 列表查询参数 */
export interface WorkflowListParams {
  page?: number;
  page_size?: number;  // P2-L4: 对齐后端 snake_case
  applicationId?: string;
  allApps?: boolean;
  name?: string;
  code?: string;
  workflowType?: WorkflowType;
  category?: string;
  status?: WorkflowStatus;
  form_code?: string;
}

/** 分页响应 — 对齐后端 PaginatedResponse（仅 items + total） */
interface PaginatedResponse<T> {
  items: T[];
  total: number;
}

// ============ API 接口 ============

const BASE_URL = '/api/online_dev/workflow';

/**
 * 获取流程列表（分页）
 */
export async function getWorkflowListApi(params?: WorkflowListParams) {
  return requestClient.get<PaginatedResponse<WorkflowListItem>>(
    `${BASE_URL}/list`,
    { params },
  );
}

/**
 * 获取分类列表
 */
export async function getWorkflowCategoriesApi() {
  return requestClient.get<string[]>(`${BASE_URL}/categories`);
}

/**
 * 获取流程详情
 */
export async function getWorkflowDetailApi(id: string) {
  return requestClient.get<WorkflowMeta>(`${BASE_URL}/${id}`);
}

/**
 * 根据编码获取流程
 */
export async function getWorkflowByCodeApi(code: string) {
  return requestClient.get<WorkflowMeta>(`${BASE_URL}/code/${code}`);
}

/**
 * 创建流程
 */
export async function createWorkflowApi(data: WorkflowCreateInput) {
  return requestClient.post<WorkflowMeta>(BASE_URL, data);
}

/**
 * 更新流程
 */
export async function updateWorkflowApi(id: string, data: WorkflowUpdateInput) {
  return requestClient.put<WorkflowMeta>(`${BASE_URL}/${id}`, data);
}

/**
 * 删除流程
 */
export async function deleteWorkflowApi(id: string) {
  return requestClient.delete(`${BASE_URL}/${id}`);
}

/**
 * 批量删除流程
 */
export async function batchDeleteWorkflowApi(ids: string[]) {
  return requestClient.delete<{ count: number }>(`${BASE_URL}/batch/delete`, {
    params: { ids },
  });
}

/**
 * 发布流程
 */
export async function publishWorkflowApi(id: string, description: string = '') {
  return requestClient.post<WorkflowMeta>(`${BASE_URL}/${id}/publish`, {
    description,
  });
}

/**
 * 获取流程版本历史
 */
export async function getWorkflowDefinitionVersionsApi(
  id: string,
  params?: { page?: number; pageSize?: number },
) {
  return requestClient.get<PaginatedResponse<WorkflowDefinitionVersion>>(
    `${BASE_URL}/${id}/versions`,
    { params },
  );
}

/**
 * 获取流程指定版本详情
 */
export async function getWorkflowDefinitionVersionApi(
  id: string,
  version: number,
) {
  return requestClient.get<WorkflowDefinitionVersionDetail>(
    `${BASE_URL}/${id}/versions/${version}`,
  );
}

/**
 * 回滚历史版本到草稿
 */
export async function rollbackWorkflowDefinitionApi(id: string, version: number) {
  return requestClient.post<WorkflowMeta>(`${BASE_URL}/${id}/rollback`, null, {
    params: { version },
  });
}

/**
 * 还原历史版本并发布（对新发起的流程立即生效）
 */
export async function restorePublishWorkflowApi(
  id: string,
  version: number,
  description: string = '',
) {
  return requestClient.post<WorkflowMeta>(`${BASE_URL}/${id}/restore-publish`, {
    description,
  }, {
    params: { version },
  });
}

/**
 * 停用流程
 */
export async function disableWorkflowApi(id: string) {
  return requestClient.post<WorkflowMeta>(`${BASE_URL}/${id}/disable`);
}

/**
 * 复制流程
 */
export async function copyWorkflowApi(
  id: string,
  newCode: string,
  newName?: string,
) {
  return requestClient.post<WorkflowMeta>(`${BASE_URL}/${id}/copy`, null, {
    params: { new_code: newCode, new_name: newName },
  });
}

/** 导入流程请求 */
export interface WorkflowImportInput {
  application_id?: string;
  name: string;
  code: string;
  workflow_type?: WorkflowType;
  icon?: string;
  icon_bg_color?: string;
  category?: string;
  description?: string;
  form_code: string;
  document_template_codes?: string[];
  definition?: Record<string, any>;
  sort?: number;
}

export interface WorkflowImportCheckInput {
  code: string;
}

export interface WorkflowImportCheckResult {
  code_exists: boolean;
  can_import: boolean;
}

/** 导出流程配置 */
export async function exportWorkflowConfigApi(id: string) {
  return requestClient.get<Blob>(`${BASE_URL}/${id}/export`, {
    responseType: 'blob',
  });
}

/** 导入预检查 */
export async function checkImportWorkflowApi(data: WorkflowImportCheckInput) {
  return requestClient.post<WorkflowImportCheckResult>(
    `${BASE_URL}/import/check`,
    data,
  );
}

/** 导入流程配置 */
export async function importWorkflowConfigApi(data: WorkflowImportInput) {
  return requestClient.post<WorkflowMeta>(`${BASE_URL}/import`, data);
}

/** 获取可关联表单列表参数 */
export interface AvailableFormsParams {
  formType?: 'normal' | 'workflow';
  /** 所属应用 ID；子应用传当前应用 ID，主应用不传（仅主应用表单） */
  applicationId?: string;
}

/**
 * 获取可关联的表单列表
 * @param params 表单类型与应用过滤
 */
export async function getAvailableFormsApi(
  params: AvailableFormsParams = {},
) {
  const { formType = 'workflow', applicationId } = params;
  const resolvedApplicationId = resolveFormListApplicationIdParam(applicationId);
  return requestClient.get<
    Array<{
      application_id?: string;
      application_name?: string;
      code: string;
      name: string;
    }>
  >(
    `${BASE_URL}/available-forms`,
    {
      params: {
        form_type: formType,
        applicationId: resolvedApplicationId,
      },
    },
  );
}

/**
 * 获取表单关联的已发布流程
 */
export async function getWorkflowsByFormApi(formCode: string) {
  return requestClient.get<WorkflowListItem[]>(
    `${BASE_URL}/by-form/${formCode}`,
  );
}

// ============ 流程实例 API ============

/** 流程实例 */
export interface WorkflowInstance {
  id: string;
  instance_no: string;
  title: string;
  status: 'approved' | 'cancelled' | 'pending' | 'rejected' | 'returned'; // P2-L3: +returned
  workflow_id?: string;
  workflow_name: string;
  workflow_code?: string;
  form_code?: string;
  form_data_id?: string;
  current_node_id?: string;
  current_node_name: string;
  initiator_id?: string;
  initiator_name: string;
  workflow_version?: null | number;
  definition?: Record<string, any>;
  started_at: string;
  completed_at?: string;
}

/** 流程实例列表项 */
export interface WorkflowInstanceListItem {
  id: string;
  instance_no: string;
  title: string;
  status: string;
  workflow_name: string;
  application_name?: string;
  current_node_name: string;
  initiator_name: string;
  started_at: string;
  completed_at?: string;
  has_document_templates?: boolean;
}

/** 发起流程参数 */
export interface StartWorkflowInput {
  workflow_code: string;
  title: string;
  form_data: Record<string, any>;
}

/**
 * 发起流程
 */
export async function startWorkflowApi(data: StartWorkflowInput) {
  return requestClient.post<WorkflowInstance>(
    `${BASE_URL}/instance/start`,
    data,
  );
}

/**
 * 获取我发起的流程列表
 */
export async function getMyInitiatedApi(params?: {
  page?: number;
  page_size?: number;  // P2-L4: 对齐后端 snake_case
  status?: string;
  title?: string;
  workflow_name?: string;
}) {
  return requestClient.get<PaginatedResponse<WorkflowInstanceListItem>>(
    `${BASE_URL}/instance/my-initiated`,
    { params },
  );
}

/**
 * 获取全部流程实例列表（需 workflow:instance:list 权限）
 */
export async function getInstanceListApi(params?: {
  page?: number;
  pageSize?: number;
  status?: string;
  title?: string;
  workflowName?: string;
  instanceNo?: string;
  initiatorId?: string;
  initiatorName?: string;
  workflowId?: string;
  applicationId?: string;
}) {
  return requestClient.get<PaginatedResponse<WorkflowInstanceListItem>>(
    `${BASE_URL}/instance/list`,
    { params },
  );
}

/**
 * 获取流程实例详情
 */
export async function getInstanceDetailApi(instanceId: string) {
  return requestClient.get<WorkflowInstance>(
    `${BASE_URL}/instance/${instanceId}`,
  );
}

/**
 * 获取流程实例的表单数据
 */
export async function getInstanceFormDataApi(instanceId: string) {
  return requestClient.get<Record<string, any>>(
    `${BASE_URL}/instance/${instanceId}/form-data`,
  );
}

/**
 * 取消流程
 */
export async function cancelInstanceApi(instanceId: string) {
  return requestClient.post(`${BASE_URL}/instance/${instanceId}/cancel`);
}

/**
 * 催办
 */
export async function urgeInstanceApi(instanceId: string) {
  return requestClient.post(`${BASE_URL}/instance/${instanceId}/urge`);
}

/**
 * 获取流程日志
 */
export async function getInstanceLogsApi(instanceId: string) {
  return requestClient.get<WorkflowLog[]>(
    `${BASE_URL}/instance/${instanceId}/logs`,
  );
}

/**
 * 获取流程实例当前待办任务
 */
export async function getInstancePendingTasksApi(instanceId: string) {
  return requestClient.get<WorkflowTaskListItem[]>(
    `${BASE_URL}/instance/${instanceId}/pending-tasks`,
  );
}

// ============ 流程干预 API ============

/** 可跳转节点 */
export interface InterventionTargetNode {
  id: string;
  name: string;
  type: string;
}

export async function getInterventionTargetNodesApi(instanceId: string) {
  return requestClient.get<InterventionTargetNode[]>(
    `${BASE_URL}/instance/${instanceId}/intervene/target-nodes`,
  );
}

export async function getInterventionLogsApi(instanceId: string) {
  return requestClient.get<WorkflowLog[]>(
    `${BASE_URL}/instance/${instanceId}/intervene/logs`,
  );
}

export async function interveneTerminateApi(
  instanceId: string,
  comment: string,
) {
  return requestClient.post<WorkflowInstance>(
    `${BASE_URL}/instance/${instanceId}/intervene/terminate`,
    { comment },
  );
}

export async function interveneUrgeApi(
  instanceId: string,
  comment?: string,
) {
  return requestClient.post<{ message: string }>(
    `${BASE_URL}/instance/${instanceId}/intervene/urge`,
    { comment: comment || '' },
  );
}

export async function interveneReassignApi(
  instanceId: string,
  data: { comment: string; task_id: string; to_user_id: string },
) {
  return requestClient.post<WorkflowTask>(
    `${BASE_URL}/instance/${instanceId}/intervene/reassign`,
    data,
  );
}

export async function interveneProxyApproveApi(
  instanceId: string,
  data: {
    action: 'approve' | 'reject';
    comment: string;
    task_id: string;
  },
) {
  return requestClient.post<WorkflowTask>(
    `${BASE_URL}/instance/${instanceId}/intervene/proxy-approve`,
    data,
  );
}

export async function interveneJumpApi(
  instanceId: string,
  data: { comment: string; target_node_id: string },
) {
  return requestClient.post<WorkflowInstance>(
    `${BASE_URL}/instance/${instanceId}/intervene/jump`,
    data,
  );
}

// ============ 流程进度 API ============

/** 处理人信息 */
export interface ProgressHandler {
  user_id: string;
  user_name: string;
  status: string; // pending/approved/rejected/transferred/delegated/waiting
  action: string; // approve/reject/transfer/delegate/add_sign
  comment: string;
  handled_at: string;
  label_key?: string;
  label_params?: Record<string, unknown>;
}

/** 额外操作（加签、转交等） */
export interface ProgressExtraAction {
  type: string; // add_sign/reduce_sign/transfer/delegate/return
  from_user_id: string;
  from_user_name: string;
  to_user_id: string;
  to_user_name: string;
  sign_type: string; // before/after/parallel
  status: string;
  time: string;
  comment: string;
}

/** 进度节点 */
export interface ProgressNode {
  id: string;
  name: string;
  type: string; // start/approval/handle/copy/condition/parallel/delay/notify/service/subflow/end
  status: string; // completed/active/pending/skipped/rejected
  completed_at: string;
  handlers: ProgressHandler[];
  extra_actions: ProgressExtraAction[];
  condition_result?: string;
  branches?: any[];
  delay_until?: string;
}

/** 驳回记录 */
export interface ProgressReturn {
  from_node_id: string;
  from_node_name: string;
  to_node_id: string;
  to_node_name: string;
  operator_name: string;
  reason: string;
  time: string;
}

/** 流程进度 */
export interface FlowProgress {
  instance_id: string;
  instance_status: string;
  current_node_id: string;
  nodes: ProgressNode[];
  returns: ProgressReturn[];
}

/**
 * 获取流程实例执行进度
 */
export async function getInstanceProgressApi(instanceId: string) {
  return requestClient.get<FlowProgress>(
    `${BASE_URL}/instance/${instanceId}/progress`,
  );
}

/** 流程实例关联的单据 */
export interface InstanceDocument {
  id: string;
  template_id: string;
  template_code?: string;
  template_name?: string;
  document_name: string;
  document_no?: string;
  file_id: string;
  file_size: number;
  page_count: number;
  generate_type: string;
  generator_id?: string;
  generator_name?: string;
  sys_create_datetime?: string;
}

/**
 * 获取流程实例关联的单据
 */
export async function getInstanceDocumentsApi(instanceId: string) {
  return requestClient.get<InstanceDocument[]>(
    `${BASE_URL}/instance/${instanceId}/documents`,
  );
}

/**
 * 生成流程实例单据
 */
export async function generateInstanceDocumentsApi(instanceId: string) {
  return requestClient.post<{ count: number; message: string }>(
    `${BASE_URL}/instance/${instanceId}/generate-documents`,
  );
}

/** 流程日志 */
export interface WorkflowLog {
  id: string;
  node_id: string;
  node_name: string;
  action: string;
  operator_id: string;
  operator_name: string;
  comment: string;
  extra_data?: {
    [key: string]: any;
    signature_file_id?: string;
  };
  sys_create_datetime: string;
}

// ============ 任务 API ============

/** 任务 */
export interface WorkflowTask {
  id: string;
  instance_id: string;
  instance_no: string;      // P2-L1: 实例编号
  instance_title: string;   // P2-L1: 实例标题
  node_id: string;
  node_name: string;
  task_type: 'approval' | 'copy';
  status: 'approved' | 'pending' | 'read' | 'rejected' | 'transferred';
  assignee_id: string;
  assignee_name: string;
  comment: string;
  handled_at?: string;
  created_at: string;
  workflow_name: string;    // P2-L1: 流程名称
  initiator_name: string;   // P2-L1: 发起人姓名
  started_at?: string;
}

/** 任务列表项 */
export interface WorkflowTaskListItem {
  id: string;
  instance_id: string;
  instance_no: string;
  instance_title: string;
  instance_status?: string;
  node_name: string;
  task_type: string;
  status: string;
  assignee_id?: string;
  assignee_name?: string;
  workflow_name: string;
  initiator_name: string;
  started_at?: string;
  created_at: string;
  sys_create_datetime?: string;
  has_document_templates?: boolean;
  // 超时相关字段
  timeout_at?: string;
  timeout_action?: string;
  is_timeout?: boolean;
}

/**
 * 获取我的待办任务
 */
export async function getMyPendingTasksApi(params?: {
  instance_title?: string;
  page?: number;
  page_size?: number;  // P2-L4: 对齐后端 snake_case
  workflow_name?: string;
}) {
  return requestClient.get<PaginatedResponse<WorkflowTaskListItem>>(
    `${BASE_URL}/task/pending`,
    { params },
  );
}

/**
 * 获取我的已办任务
 */
export async function getMyHandledTasksApi(params?: {
  instance_title?: string;
  page?: number;
  page_size?: number;  // P2-L4: 对齐后端 snake_case
  workflow_name?: string;
}) {
  return requestClient.get<PaginatedResponse<WorkflowTaskListItem>>(
    `${BASE_URL}/task/handled`,
    { params },
  );
}

/**
 * 获取抄送给我的任务
 */
export async function getMyCopyTasksApi(params?: {
  instance_title?: string;
  page?: number;
  page_size?: number;  // P2-L4: 对齐后端 snake_case
  workflow_name?: string;
}) {
  return requestClient.get<PaginatedResponse<WorkflowTaskListItem>>(
    `${BASE_URL}/task/cc`,
    { params },
  );
}

/**
 * 获取抄送给我的任务（别名）
 */
export const getCopyToMeApi = getMyCopyTasksApi;

/**
 * 获取待办任务数量
 */
export async function getPendingCountApi() {
  return requestClient.get<{ count: number }>(`${BASE_URL}/task/pending/count`);
}

/** 操作权限 */
export interface ActionPermission {
  action:
    | 'add_sign'
    | 'approve'
    | 'delegate'
    | 'reduce_sign'
    | 'reject'
    | 'return'
    | 'transfer';
  enabled: boolean;
  label: string;
}

/** 任务详情（包含表单数据） */
/** 驳回记录 */
export interface ReturnLog {
  operator_name: string;
  comment: string;
  created_at: string;
}

/** 任务详情（审批处理页/进度查看）— 对齐后端 WorkflowTaskDetailResponse */
export interface WorkflowTaskDetail extends WorkflowTask {
  sys_update_datetime?: string; // P1-6.3 乐观锁基准值，审批提交时以 updated_at 回传
  form_data_snapshot?: any; // { formData, formConfig }，供 FormRenderer 渲染
  field_auth_json?: Record<string, string>; // 字段权限: editable/hidden/readonly
  operation_auth_json?: Record<string, boolean>; // 操作按钮: pass/reject/return 等
  need_opinion_reject?: boolean;
  need_opinion_pass?: boolean;
  need_sign?: boolean;
  definition_version?: number;
}

/**
 * 获取任务详情
 */
export async function getTaskDetailApi(taskId: string) {
  return requestClient.get<WorkflowTaskDetail>(`${BASE_URL}/task/${taskId}`);
}

/**
 * 审批任务
 */
export async function approveTaskApi(
  taskId: string,
  data: {
    action: 'approve' | 'reject' | 'return';
    comment?: string;
    form_data?: Record<string, any>;
    return_to?: string; // 驳回目标: 'initiator' 或节点ID
    signature?: string; // 签名数据（base64格式）
    idempotency_key?: string; // P0-4.1 幂等键(UUID)，防重复提交
    updated_at?: string; // P1-6.3 乐观锁：任务详情返回的 sys_update_datetime
  },
) {
  return requestClient.post(`${BASE_URL}/task/${taskId}/approve`, data);
}

/**
 * 办理任务
 */
export async function handleTaskApi(
  taskId: string,
  data: { comment?: string; form_data?: Record<string, any> },
) {
  return requestClient.post(`${BASE_URL}/task/${taskId}/handle`, data);
}

/**
 * 转交任务
 */
export async function transferTaskApi(
  taskId: string,
  data: { comment?: string; to_user_id: string },
) {
  return requestClient.post(`${BASE_URL}/task/${taskId}/transfer`, data);
}

/**
 * 委派任务
 */
export async function delegateTaskApi(
  taskId: string,
  data: { comment?: string; to_user_id: string },
) {
  return requestClient.post(`${BASE_URL}/task/${taskId}/delegate`, data);
}

/**
 * 加签任务
 * @param sign_type - before: 前加签, after: 后加签, parallel: 并行加签
 */
export async function addSignTaskApi(
  taskId: string,
  data: {
    comment?: string;
    sign_type: 'after' | 'before' | 'parallel';
    to_user_ids: string[];
  },
) {
  return requestClient.post(`${BASE_URL}/task/${taskId}/add-sign`, data);
}

/**
 * 标记抄送已读
 */
export async function markCopyReadApi(taskId: string) {
  return requestClient.post(`${BASE_URL}/task/${taskId}/read`);
}

/**
 * 修改并重新提交（驳回后）
 */
export async function reviseTaskApi(
  taskId: string,
  data: { comment?: string; form_data: Record<string, any> },
) {
  return requestClient.post(`${BASE_URL}/task/${taskId}/revise`, data);
}

// ============ 审批矩阵 API ============

/** 审批矩阵状态 */
export type ApprovalMatrixStatus = 'disabled' | 'draft' | 'published';

/** 审批矩阵列表项 */
export interface ApprovalMatrixListItem {
  id: string;
  application_id?: string;
  name: string;
  code: string;
  description: string;
  status: ApprovalMatrixStatus;
  version: number;
  sort: number;
  rule_count: number;
  sys_create_datetime?: string;
  sys_update_datetime?: string;
}

/** 审批矩阵详情 */
export interface ApprovalMatrixMeta {
  id: string;
  application_id?: string;
  name: string;
  code: string;
  description: string;
  status: ApprovalMatrixStatus;
  version: number;
  rules: Record<string, any>[];
  gridView: Record<string, any>;
  matchStrategy: string;
  noMatchAction: string;
  fallback: Record<string, any>;
  sort: number;
  sys_create_datetime?: string;
  sys_update_datetime?: string;
}

/** 创建审批矩阵 */
export interface ApprovalMatrixCreateInput {
  application_id?: string;
  name: string;
  code: string;
  description?: string;
  rules?: Record<string, any>[];
  gridView?: Record<string, any>;
  matchStrategy?: string;
  noMatchAction?: string;
  fallback?: Record<string, any>;
  sort?: number;
}

/** 更新审批矩阵 */
export interface ApprovalMatrixUpdateInput {
  name?: string;
  description?: string;
  rules?: Record<string, any>[];
  gridView?: Record<string, any>;
  matchStrategy?: string;
  noMatchAction?: string;
  fallback?: Record<string, any>;
  sort?: number;
}

/** 审批矩阵列表查询参数 */
export interface ApprovalMatrixListParams {
  page?: number;
  pageSize?: number;
  applicationId?: string;
  name?: string;
  code?: string;
  status?: ApprovalMatrixStatus;
}

/**
 * 获取审批矩阵列表（分页）
 */
export async function getMatrixListApi(params?: ApprovalMatrixListParams) {
  return requestClient.get<PaginatedResponse<ApprovalMatrixListItem>>(
    `${BASE_URL}/matrix/list`,
    { params },
  );
}

/**
 * 获取已发布审批矩阵（选择器）
 */
export async function getPublishedMatrixListApi(applicationId?: string) {
  return requestClient.get<ApprovalMatrixListItem[]>(
    `${BASE_URL}/matrix/published`,
    {
      params: applicationId ? { applicationId } : undefined,
    },
  );
}

/**
 * 获取审批矩阵详情
 */
export async function getMatrixDetailApi(id: string) {
  return requestClient.get<ApprovalMatrixMeta>(`${BASE_URL}/matrix/${id}`);
}

/**
 * 创建审批矩阵
 */
export async function createMatrixApi(data: ApprovalMatrixCreateInput) {
  return requestClient.post<ApprovalMatrixMeta>(`${BASE_URL}/matrix`, data);
}

/**
 * 更新审批矩阵
 */
export async function updateMatrixApi(
  id: string,
  data: ApprovalMatrixUpdateInput,
) {
  return requestClient.put<ApprovalMatrixMeta>(`${BASE_URL}/matrix/${id}`, data);
}

/**
 * 删除审批矩阵
 */
export async function deleteMatrixApi(id: string) {
  return requestClient.delete(`${BASE_URL}/matrix/${id}`);
}

/**
 * 发布审批矩阵
 */
export async function publishMatrixApi(id: string) {
  return requestClient.post<ApprovalMatrixMeta>(
    `${BASE_URL}/matrix/${id}/publish`,
  );
}

/**
 * 停用审批矩阵
 */
export async function disableMatrixApi(id: string) {
  return requestClient.post<ApprovalMatrixMeta>(
    `${BASE_URL}/matrix/${id}/disable`,
  );
}
