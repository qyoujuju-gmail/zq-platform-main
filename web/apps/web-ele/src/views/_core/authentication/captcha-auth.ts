export function parseLoginErrorDetail(error: any): {
  captchaRequired?: boolean;
  message?: string;
} {
  const detail = error?.response?.data?.detail;
  if (typeof detail === 'object' && detail) {
    return detail;
  }
  if (typeof detail === 'string') {
    return { message: detail };
  }
  return {};
}

/** 判断响应是否表示需要图形验证码 */
export function isCaptchaRequiredError(error: any): boolean {
  const { captchaRequired, message } = parseLoginErrorDetail(error);
  if (captchaRequired) {
    return true;
  }
  const status = error?.response?.status;
  const detail = error?.response?.data?.detail;
  const text = message || (typeof detail === 'string' ? detail : '');
  return status === 400 && text.includes('验证码');
}
