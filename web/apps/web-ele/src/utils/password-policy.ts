/**
 * 密码复杂度策略（与后端 PasswordPolicyService 对齐）
 */

export interface PasswordPolicy {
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

/** 与后端 SPECIAL_CHAR_PATTERN 保持一致 */
const SPECIAL_CHAR_RE = /[!@#$%^&*()_+\-=[\]{}|;:,.<>?/~`\\"'¥]/;

const BASIC_MIN = 6;
const BASIC_MAX = 64;

/** bcrypt 有效字节上限 */
export const BCRYPT_MAX_BYTES = 72;

/** 与 login-password-crypto / 后端对齐 */
export const RSA_OAEP_MAX_PLAINTEXT = 190;

/** 按 Unicode 码点计长度，与 Python len() 对齐 */
export function passwordCharLength(password: string): number {
  return Array.from(password).length;
}

export function passwordUtf8Bytes(password: string): number {
  return new TextEncoder().encode(password).byteLength;
}

/** 估算登录 RSA 明文载荷字节（与 JSON.stringify({p,t}) 对齐） */
export function estimateLoginEncryptPayloadBytes(password: string): number {
  return new TextEncoder().encode(
    JSON.stringify({ p: password, t: 9_999_999_999_999 }),
  ).byteLength;
}

export function validatePasswordByPolicy(
  password: string,
  policy: PasswordPolicy | null | undefined,
  options?: { username?: string },
): string[] {
  const errors: string[] = [];
  if (!password || !password.trim()) {
    return ['empty'];
  }

  const complexityOn = !!policy?.enablePasswordComplexity;
  const minLength = complexityOn
    ? (policy?.minLength ?? 8)
    : (policy?.minLength ?? BASIC_MIN);
  const maxLength = complexityOn
    ? (policy?.maxLength ?? 64)
    : (policy?.maxLength ?? BASIC_MAX);

  const length = passwordCharLength(password);
  if (length < minLength) {
    errors.push('minLength');
  }
  if (length > maxLength) {
    errors.push('maxLength');
  }

  if (complexityOn) {
    if (policy?.requireLowercase !== false && !/[a-z]/.test(password)) {
      errors.push('lowercase');
    }
    if (policy?.requireUppercase !== false && !/[A-Z]/.test(password)) {
      errors.push('uppercase');
    }
    if (policy?.requireDigit !== false && !/\d/.test(password)) {
      errors.push('digit');
    }
    if (policy?.requireSpecialChar && !SPECIAL_CHAR_RE.test(password)) {
      errors.push('special');
    }
    const username = options?.username?.trim();
    if (
      policy?.forbidUsername !== false &&
      username &&
      username.length >= 3 &&
      password.toLowerCase().includes(username.toLowerCase())
    ) {
      errors.push('username');
    }
  }

  if (passwordUtf8Bytes(password) > BCRYPT_MAX_BYTES) {
    errors.push('bcryptBytes');
  }

  // 传输加密默认关闭；仅策略明确开启时才按 RSA 明文上限校验
  if (policy?.enableLoginPasswordEncrypt === true) {
    if (estimateLoginEncryptPayloadBytes(password) > RSA_OAEP_MAX_PLAINTEXT) {
      errors.push('encryptBytes');
    }
  }

  return errors;
}

export function buildPasswordPolicyHint(
  policy: PasswordPolicy | null | undefined,
  t: (key: string, ...args: any[]) => string,
): string {
  if (!policy?.enablePasswordComplexity) {
    return t('account-settings.passwordLengthHintBasic', [
      policy?.minLength ?? BASIC_MIN,
      policy?.maxLength ?? BASIC_MAX,
    ]);
  }
  const parts: string[] = [
    t('account-settings.passwordHintLength', [
      policy.minLength ?? 8,
      policy.maxLength ?? 64,
    ]),
  ];
  if (policy.requireLowercase !== false) {
    parts.push(t('account-settings.passwordHintLowercase'));
  }
  if (policy.requireUppercase !== false) {
    parts.push(t('account-settings.passwordHintUppercase'));
  }
  if (policy.requireDigit !== false) {
    parts.push(t('account-settings.passwordHintDigit'));
  }
  if (policy.requireSpecialChar) {
    parts.push(t('account-settings.passwordHintSpecial'));
  }
  if (policy.forbidUsername !== false) {
    parts.push(t('account-settings.passwordHintNoUsername'));
  }
  return parts.join('; ');
}

export function mapPasswordPolicyError(
  code: string,
  policy: PasswordPolicy | null | undefined,
  t: (key: string, ...args: any[]) => string,
): string {
  const minLength = policy?.enablePasswordComplexity
    ? (policy?.minLength ?? 8)
    : (policy?.minLength ?? BASIC_MIN);
  const maxLength = policy?.enablePasswordComplexity
    ? (policy?.maxLength ?? 64)
    : (policy?.maxLength ?? BASIC_MAX);

  switch (code) {
    case 'empty':
      return t('ui.formRules.required', [t('user.newPassword')]);
    case 'minLength':
      return t('account-settings.passwordErrorMinLength', [minLength]);
    case 'maxLength':
      return t('account-settings.passwordErrorMaxLength', [maxLength]);
    case 'lowercase':
      return t('account-settings.passwordErrorLowercase');
    case 'uppercase':
      return t('account-settings.passwordErrorUppercase');
    case 'digit':
      return t('account-settings.passwordErrorDigit');
    case 'special':
      return t('account-settings.passwordErrorSpecial');
    case 'username':
      return t('account-settings.passwordErrorUsername');
    case 'bcryptBytes':
      return t('account-settings.passwordErrorBcryptBytes');
    case 'encryptBytes':
      return t('account-settings.passwordErrorEncryptBytes');
    default:
      return code;
  }
}

export function firstPasswordPolicyErrorMessage(
  password: string,
  policy: PasswordPolicy | null | undefined,
  t: (key: string, ...args: any[]) => string,
  options?: { username?: string },
): string | null {
  if (!password || !password.trim()) {
    return mapPasswordPolicyError('empty', policy, t);
  }
  const codes = validatePasswordByPolicy(password, policy, options);
  if (codes.length === 0) {
    return null;
  }
  return mapPasswordPolicyError(codes[0]!, policy, t);
}

function pickRandom(chars: string): string {
  const arr = new Uint32Array(1);
  crypto.getRandomValues(arr);
  return chars[arr[0]! % chars.length]!;
}

function shuffle(chars: string[]): string {
  const arr = [...chars];
  for (let i = arr.length - 1; i > 0; i--) {
    const rand = new Uint32Array(1);
    crypto.getRandomValues(rand);
    const j = rand[0]! % (i + 1);
    [arr[i], arr[j]] = [arr[j]!, arr[i]!];
  }
  return arr.join('');
}

/**
 * 按当前密码策略生成随机密码（用于管理员重置等）
 */
export function generatePasswordByPolicy(
  policy: PasswordPolicy | null | undefined,
  options?: { username?: string },
): string {
  const complexityOn = !!policy?.enablePasswordComplexity;
  const minLength = complexityOn
    ? (policy?.minLength ?? 8)
    : (policy?.minLength ?? BASIC_MIN);
  const maxLength = complexityOn
    ? (policy?.maxLength ?? 64)
    : (policy?.maxLength ?? BASIC_MAX);
  const targetLen = Math.min(Math.max(minLength, 12), maxLength);

  const lower = 'abcdefghijkmnopqrstuvwxyz';
  const upper = 'ABCDEFGHJKLMNPQRSTUVWXYZ';
  const digits = '23456789';
  const special = '!@#$%^*';

  for (let attempt = 0; attempt < 40; attempt++) {
    const required: string[] = [];
    let pool = '';

    if (!complexityOn) {
      pool = lower + upper + digits;
    } else {
      if (policy?.requireLowercase !== false) {
        required.push(pickRandom(lower));
        pool += lower;
      }
      if (policy?.requireUppercase !== false) {
        required.push(pickRandom(upper));
        pool += upper;
      }
      if (policy?.requireDigit !== false) {
        required.push(pickRandom(digits));
        pool += digits;
      }
      if (policy?.requireSpecialChar) {
        required.push(pickRandom(special));
        pool += special;
      }
      if (!pool) {
        pool = lower + upper + digits;
      }
    }

    const fillLen = Math.max(0, targetLen - required.length);
    const fill = Array.from({ length: fillLen }, () => pickRandom(pool));
    const password = shuffle([...required, ...fill]);

    if (
      validatePasswordByPolicy(password, policy, {
        username: options?.username,
      }).length === 0
    ) {
      return password;
    }
  }

  return shuffle([
    pickRandom(lower),
    pickRandom(upper),
    pickRandom(digits),
    pickRandom(special),
    ...Array.from({ length: 8 }, () => pickRandom(lower + upper + digits)),
  ]);
}
