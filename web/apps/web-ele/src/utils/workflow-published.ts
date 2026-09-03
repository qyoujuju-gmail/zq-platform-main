/** 流程定义中用于读取「已发布」内容的字段 */
export interface WorkflowPublishedSource {
  flow_definition?: Record<string, any>;
  form_code?: string;
  published_flow_definition?: Record<string, any>;
  published_form_code?: string;
}

/** 发起流程 / 运行时展示：优先使用已发布流程定义 */
export function getPublishedFlowDefinition(
  workflow?: null | WorkflowPublishedSource,
): Record<string, any> {
  const published = workflow?.published_flow_definition;
  if (published?.nodes) {
    return published;
  }
  return workflow?.flow_definition || {};
}

/** 发起流程：优先使用已发布表单编码 */
export function getPublishedFormCode(
  workflow?: null | WorkflowPublishedSource,
): string {
  return workflow?.published_form_code || workflow?.form_code || '';
}
