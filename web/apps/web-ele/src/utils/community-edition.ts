/** 社区版功能裁剪辅助 */

import { ElMessage } from 'element-plus';

import { $t } from '#/locales';

const WORKFLOW_MESSAGE_LINK_TYPES = new Set([
  'workflow_instance',
  'workflow_task',
]);

export function isWorkflowMessageLink(linkType?: null | string): boolean {
  return !!linkType && WORKFLOW_MESSAGE_LINK_TYPES.has(linkType);
}

export function notifyWorkflowUnavailable(): void {
  ElMessage.warning(
    $t('common.communityWorkflowUnavailable', '社区版已移除审批流功能'),
  );
}
