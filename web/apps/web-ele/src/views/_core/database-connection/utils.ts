import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

export function showConnectionTestSuccess(message?: string) {
  ElMessage.success(message || $t('database-connection.testSuccess'));
}

export function showConnectionTestError(message?: string) {
  ElMessage.error({
    message: message || $t('database-connection.testFailed'),
    duration: 8000,
    showClose: true,
  });
}

export function resolveConnectionTestError(error: unknown, fallback?: string) {
  if (error && typeof error === 'object') {
    const err = error as {
      message?: string;
      response?: { data?: { detail?: string; message?: string } };
    };
    const responseData = err.response?.data;
    if (typeof responseData?.detail === 'string' && responseData.detail.trim()) {
      return responseData.detail;
    }
    if (typeof responseData?.message === 'string' && responseData.message.trim()) {
      return responseData.message;
    }
    if (typeof err.message === 'string' && err.message.trim()) {
      return err.message;
    }
  }
  return fallback || $t('database-connection.testFailed');
}
