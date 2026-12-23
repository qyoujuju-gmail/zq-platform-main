import { get, post } from '../utils/request'

const BASE_URL = '/api/online_dev/workflow'

// ============ 流程定义 ============

/**
 * 获取已发布流程列表（发起审批用）
 */
export function getPublishedWorkflowsApi(params) {
  return get(`${BASE_URL}/list`, { ...params, status: 'published', allApps: true, page: 1, pageSize: 1000 })
}

/**
 * 根据编码获取流程详情
 */
export function getWorkflowByCodeApi(code) {
  return get(`${BASE_URL}/code/${code}`)
}

/** 发起流程：优先使用已发布表单编码 */
export function getPublishedFormCode(workflow) {
  return workflow?.published_form_code || workflow?.form_code || ''
}

/** 发起流程：优先使用已发布流程定义 */
export function getPublishedFlowDefinition(workflow) {
  const published = workflow?.published_flow_definition
  if (published?.nodes) {
    return published
  }
  return workflow?.flow_definition || {}
}

// ============ 流程实例 ============

/**
 * 发起流程
 */
export function startWorkflowApi(data) {
  return post(`${BASE_URL}/instance/start`, data)
}

/**
 * 获取我发起的流程列表
 */
export function getMyInitiatedApi(params) {
  return get(`${BASE_URL}/instance/my-initiated`, params)
}

/**
 * 获取流程实例详情
 */
export function getInstanceDetailApi(instanceId) {
  return get(`${BASE_URL}/instance/${instanceId}`)
}

/**
 * 获取流程实例的表单数据
 */
export function getInstanceFormDataApi(instanceId) {
  return get(`${BASE_URL}/instance/${instanceId}/form-data`)
}

/**
 * 撤回流程
 */
export function cancelInstanceApi(instanceId) {
  return post(`${BASE_URL}/instance/${instanceId}/cancel`)
}

/**
 * 催办
 */
export function urgeInstanceApi(instanceId) {
  return post(`${BASE_URL}/instance/${instanceId}/urge`)
}

/**
 * 获取流程日志
 */
export function getInstanceLogsApi(instanceId) {
  return get(`${BASE_URL}/instance/${instanceId}/logs`)
}

/**
 * 获取流程进度
 */
export function getInstanceProgressApi(instanceId) {
  return get(`${BASE_URL}/instance/${instanceId}/progress`)
}

/**
 * 获取流程实例的待处理任务（当前审批人）
 */
export function getInstancePendingTasksApi(instanceId) {
  return get(`${BASE_URL}/instance/${instanceId}/pending-tasks`)
}

// ============ 任务 ============

/**
 * 获取我的待办任务
 */
export function getMyPendingTasksApi(params) {
  return get(`${BASE_URL}/task/pending`, params)
}

/**
 * 获取待办任务数量
 */
export function getPendingCountApi() {
  return get(`${BASE_URL}/task/pending/count`)
}

/**
 * 获取我的已办任务
 */
export function getMyHandledTasksApi(params) {
  return get(`${BASE_URL}/task/handled`, params)
}

/**
 * 获取抄送给我的任务
 */
export function getMyCopyTasksApi(params) {
  return get(`${BASE_URL}/task/cc`, params)
}

/**
 * 获取任务详情（含表单数据）
 */
export function getTaskDetailApi(taskId) {
  return get(`${BASE_URL}/task/${taskId}`, { include_form: true })
}

/**
 * 审批任务（通过/驳回/退回）
 */
export function approveTaskApi(taskId, data) {
  return post(`${BASE_URL}/task/${taskId}/approve`, data)
}

/**
 * 办理任务
 */
export function handleTaskApi(taskId, data) {
  return post(`${BASE_URL}/task/${taskId}/handle`, data)
}

/**
 * 转办任务
 */
export function transferTaskApi(taskId, data) {
  return post(`${BASE_URL}/task/${taskId}/transfer`, data)
}

/**
 * 委派任务
 */
export function delegateTaskApi(taskId, data) {
  return post(`${BASE_URL}/task/${taskId}/delegate`, data)
}

/**
 * 加签任务
 */
export function addSignTaskApi(taskId, data) {
  return post(`${BASE_URL}/task/${taskId}/add-sign`, data)
}

/**
 * 标记抄送已读
 */
export function markCopyReadApi(taskId) {
  return post(`${BASE_URL}/task/${taskId}/read`)
}

/**
 * 修改并重新提交（驳回后）
 */
export function reviseTaskApi(taskId, data) {
  return post(`${BASE_URL}/task/${taskId}/revise`, data)
}

// ============ 单据 ============

/**
 * 获取流程实例关联的单据列表
 */
export function getInstanceDocumentsApi(instanceId) {
  return get(`${BASE_URL}/instance/${instanceId}/documents`)
}

/**
 * 生成流程实例单据
 */
export function generateInstanceDocumentsApi(instanceId) {
  return post(`${BASE_URL}/instance/${instanceId}/generate-documents`)
}
