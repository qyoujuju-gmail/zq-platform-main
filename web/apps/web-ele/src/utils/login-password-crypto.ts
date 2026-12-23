/**
 * 登录密码 RSA-OAEP 传输加密
 * 明文载荷：JSON { p: password, t: unix_ms }
 */

/** RSA-2048 + OAEP-SHA256 最大明文约 190 字节 */
export const RSA_OAEP_MAX_PLAINTEXT = 190;

export interface LoginPublicKeyInfo {
  algorithm: string;
  enabled: boolean;
  maxAgeSeconds: number;
  publicKey: string;
}

function pemToArrayBuffer(pem: string): ArrayBuffer {
  const b64 = pem
    .replace(/-----BEGIN PUBLIC KEY-----/g, '')
    .replace(/-----END PUBLIC KEY-----/g, '')
    .replace(/\s+/g, '');
  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes.buffer;
}

function arrayBufferToBase64(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  let binary = '';
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunk));
  }
  return btoa(binary);
}

async function importRsaOaepPublicKey(pem: string): Promise<CryptoKey> {
  if (!globalThis.crypto?.subtle) {
    throw new Error('WEB_CRYPTO_UNAVAILABLE');
  }
  return globalThis.crypto.subtle.importKey(
    'spki',
    pemToArrayBuffer(pem),
    { name: 'RSA-OAEP', hash: 'SHA-256' },
    false,
    ['encrypt'],
  );
}

/**
 * 使用服务端公钥加密登录密码
 */
export async function encryptLoginPassword(
  password: string,
  publicKeyPem: string,
): Promise<string> {
  const key = await importRsaOaepPublicKey(publicKeyPem);
  const payload = JSON.stringify({ p: password, t: Date.now() });
  const encoded = new TextEncoder().encode(payload);
  if (encoded.byteLength > RSA_OAEP_MAX_PLAINTEXT) {
    throw new Error('PASSWORD_TOO_LONG_FOR_ENCRYPT');
  }
  const encrypted = await globalThis.crypto.subtle.encrypt(
    { name: 'RSA-OAEP' },
    key,
    encoded,
  );
  return arrayBufferToBase64(encrypted);
}
