/** 社区版桩：业务工作流已移除 */

export interface WorkflowListItem {
  id: string;
  name: string;
  code: string;
}

export async function getWorkflowsByFormApi(_formCode: string) {
  return [] as WorkflowListItem[];
}

export async function getInstancesByFormDataApi(
  _formCode: string,
  _formDataId: string,
) {
  return [];
}

export async function startWorkflowApi(..._args: unknown[]) {
  throw new Error('社区版不支持工作流');
}
