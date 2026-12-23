import { requestClient } from '#/api/request';

/**
 * 表单公开分享 API（无需登录）
 */

export interface FormPublicViewConfig {
  submitPolicy: 'once_per_browser' | 'once_per_user' | 'unlimited';
  accessMode: 'login' | 'public';
  shareToken?: string;
  shareExpireMode?: 'fixed' | 'never';
  shareExpiresAt?: string;
  successTitle: string;
  successMessage: string;
  hideBackButton: boolean;
  afterSubmitAction: 'continueAdd' | 'success';
}

export interface FormPublicShareSchema {
  form_id: string;
  form_code: string;
  form_name: string;
  form_description?: string;
  view_id: string;
  view_name: string;
  form_config: Record<string, any>;
  view_config: FormPublicViewConfig;
  submit_policy: FormPublicViewConfig['submitPolicy'];
}

export interface FormPublicSubmittedResult {
  submitted: boolean;
  submit_policy: FormPublicViewConfig['submitPolicy'];
}

const CLIENT_ID_STORAGE_PREFIX = 'zq_form_public_client_id:';
const SUBMITTED_STORAGE_PREFIX = 'zq_form_public_submitted:';

const publicRequestConfig = {
  skipTokenRefresh: true,
  skipErrorMessage: true,
} as const;

function createStableClientId(): string {
  return typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
    ? crypto.randomUUID()
    : `${Date.now().toString(36)}${Math.random().toString(36).slice(2)}`;
}

function readStoredClientId(key: string): string | null {
  try {
    return localStorage.getItem(key) || sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStoredClientId(key: string, id: string) {
  try {
    localStorage.setItem(key, id);
    return;
  } catch {
    // ignore
  }
  try {
    sessionStorage.setItem(key, id);
  } catch {
    // ignore
  }
}

/** 获取或创建浏览器端客户端标识（用于 once_per_browser） */
export function getOrCreateFormPublicClientId(token: string): string {
  const key = `${CLIENT_ID_STORAGE_PREFIX}${token}`;
  const existing = readStoredClientId(key);
  if (existing) return existing;
  const id = createStableClientId();
  writeStoredClientId(key, id);
  return id;
}

/** 本地标记已提交（Redis 不可用时的兜底） */
export function markFormPublicSubmittedLocally(token: string) {
  try {
    localStorage.setItem(`${SUBMITTED_STORAGE_PREFIX}${token}`, '1');
  } catch {
    // ignore
  }
}

export function isFormPublicSubmittedLocally(token: string): boolean {
  try {
    return localStorage.getItem(`${SUBMITTED_STORAGE_PREFIX}${token}`) === '1';
  } catch {
    return false;
  }
}

function publicHeaders(token: string): Record<string, string> {
  return {
    'X-Form-Client-Id': getOrCreateFormPublicClientId(token),
  };
}

/** 获取公开分享表单配置 */
export async function getFormPublicShareApi(token: string) {
  return requestClient.get<FormPublicShareSchema>(
    `/api/online_dev/form-public/${token}`,
    publicRequestConfig,
  );
}

/** 查询是否已提交 */
export async function getFormPublicSubmittedApi(token: string) {
  return requestClient.get<FormPublicSubmittedResult>(
    `/api/online_dev/form-public/${token}/submitted`,
    {
      ...publicRequestConfig,
      headers: publicHeaders(token),
    },
  );
}

/** 公开提交 */
export async function submitFormPublicShareApi(
  token: string,
  data: { main: Record<string, any>; sub_tables?: Record<string, any[]> },
) {
  return requestClient.post<Record<string, any>>(
    `/api/online_dev/form-public/${token}/submit`,
    data,
    {
      ...publicRequestConfig,
      headers: publicHeaders(token),
    },
  );
}
