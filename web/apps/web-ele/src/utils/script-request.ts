import { $t } from '@vben/locales';

/** 校验脚本 HTTP 请求路径：仅允许平台相对路径 /api/... */
export function normalizeScriptRequestUrl(url: string): string {
  const trimmed = (url || '').trim();
  if (!trimmed) {
    throw new Error($t('form-design.scriptRuntime.requestInvalidUrl'));
  }
  if (/^https?:\/\//i.test(trimmed) || trimmed.startsWith('//')) {
    throw new Error($t('form-design.scriptRuntime.requestExternalUrl'));
  }
  if (!trimmed.startsWith('/api/')) {
    throw new Error($t('form-design.scriptRuntime.requestPathOnly'));
  }
  return trimmed;
}
