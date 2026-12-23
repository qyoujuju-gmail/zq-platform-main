import { baseRequestClient, requestClient } from '#/api/request';

import {
  encryptLoginPassword,
  type LoginPublicKeyInfo,
} from '#/utils/login-password-crypto';

export namespace AuthApi {
  /** 登录接口参数 */
  export interface LoginParams {
    password?: string;
    username?: string;
    captcha_id?: string;
    captcha_code?: string;
  }

  export interface LoginCaptchaStatusResult {
    captchaRequired: boolean;
  }

  export type LoginPublicKeyResult = LoginPublicKeyInfo;

  /** 登录接口返回值 */
  export interface LoginResult {
    accessToken: string;
    refreshToken: string;
  }

  export interface RefreshTokenResult {
    data: LoginResult;
    status: number;
  }

  export interface CaptchaResult {
    captchaId: string;
    imageBase64: string;
  }

  export interface SmsSendCodeParams {
    mobile: string;
    captcha_id?: string;
    captcha_code?: string;
  }

  export interface SmsLoginParams {
    mobile: string;
    code: string;
  }
}

/**
 * 获取登录密码加密公钥
 */
export async function getLoginPublicKeyApi() {
  return requestClient.get<AuthApi.LoginPublicKeyResult>(
    '/api/core/auth/login/public-key',
    { skipTokenRefresh: true },
  );
}

/**
 * 按需加密登录密码后提交
 */
export async function prepareLoginPassword(password: string): Promise<string> {
  let keyInfo: AuthApi.LoginPublicKeyResult;
  try {
    keyInfo = await getLoginPublicKeyApi();
  } catch {
    throw new Error('LOGIN_PUBLIC_KEY_MISSING');
  }
  if (!keyInfo?.enabled) {
    return password;
  }
  if (!keyInfo.publicKey) {
    throw new Error('LOGIN_PUBLIC_KEY_MISSING');
  }
  try {
    return await encryptLoginPassword(password, keyInfo.publicKey);
  } catch (error: any) {
    if (
      error?.message === 'WEB_CRYPTO_UNAVAILABLE' ||
      error?.message === 'PASSWORD_TOO_LONG_FOR_ENCRYPT'
    ) {
      throw error;
    }
    throw new Error('LOGIN_PASSWORD_ENCRYPT_FAILED');
  }
}

/**
 * 登录
 */
export async function loginApi(data: AuthApi.LoginParams) {
  const password = data.password
    ? await prepareLoginPassword(data.password)
    : data.password;
  return requestClient.post<AuthApi.LoginResult>(
    '/api/core/login',
    { ...data, password },
    {
      skipTokenRefresh: true,
      skipErrorMessage: true,
    },
  );
}

/**
 * 获取密码复杂度策略
 */
export async function getPasswordPolicyApi() {
  return requestClient.get<PasswordPolicyResult>(
    '/api/core/auth/password-policy',
  );
}

export interface PasswordPolicyResult {
  enableLoginPasswordEncrypt?: boolean;
  enablePasswordComplexity?: boolean;
  minLength?: number;
  maxLength?: number;
  requireUppercase?: boolean;
  requireLowercase?: boolean;
  requireDigit?: boolean;
  requireSpecialChar?: boolean;
  forbidUsername?: boolean;
}

/**
 * 获取图形验证码
 */
export async function getCaptchaApi() {
  return requestClient.get<AuthApi.CaptchaResult>('/api/core/auth/captcha');
}

/**
 * 查询账号登录是否需要图形验证码
 */
export async function getLoginCaptchaRequiredApi(username: string) {
  return requestClient.get<AuthApi.LoginCaptchaStatusResult>(
    '/api/core/auth/login/captcha-required',
    { params: { username } },
  );
}

/**
 * 发送短信验证码
 */
export async function sendSmsCodeApi(data: AuthApi.SmsSendCodeParams) {
  return requestClient.post<{ message: string }>(
    '/api/core/auth/sms/send',
    data,
    { skipErrorMessage: true },
  );
}

/**
 * 短信验证码登录
 */
export async function smsLoginApi(data: AuthApi.SmsLoginParams) {
  return requestClient.post<AuthApi.LoginResult>(
    '/api/core/auth/sms/login',
    data,
    { skipTokenRefresh: true, skipErrorMessage: true },
  );
}

/**
 * 刷新accessToken
 */
export async function refreshTokenApi(refreshToken: string) {
  return baseRequestClient.post<AuthApi.RefreshTokenResult>(
    '/api/core/refresh_token',
    {
      refresh_token: refreshToken,
    },
  );
}

/**
 * 退出登录
 */
export async function logoutApi() {
  return requestClient.get('/api/core/logout');
}

/**
 * 获取用户权限码
 */
export async function getAccessCodesApi() {
  const result = await requestClient.get<
    | string[]
    | { is_superuser?: boolean; permissions?: string[] }
  >('/api/core/permissions');
  if (Array.isArray(result)) {
    return result;
  }
  return result?.permissions ?? [];
}
