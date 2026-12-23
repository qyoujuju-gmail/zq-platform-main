/**
 * HTTP 节点配置类型（前后端契约）
 */
export interface HttpKeyValueItem {
  key: string;
  value: string;
  enabled?: boolean;
}

export interface HttpAuthConfig {
  token?: string;
  username?: string;
  password?: string;
  key_name?: string;
  key_value?: string;
  key_position?: 'header' | 'query';
}

export type HttpAuthType = 'none' | 'bearer' | 'basic_auth' | 'api_key';

export type HttpBodyType =
  | 'none'
  | 'json'
  | 'form-data'
  | 'x-www-form-urlencoded'
  | 'raw';

export type HttpErrorHandling = 'stop' | 'continue';

export interface HttpNodeConfig {
  label?: string;
  method?: 'DELETE' | 'GET' | 'PATCH' | 'POST' | 'PUT';
  url?: string;
  params?: HttpKeyValueItem[];
  headers?: HttpKeyValueItem[];
  auth_type?: HttpAuthType;
  auth_config?: HttpAuthConfig;
  /** @deprecated 旧版字段，保留兼容 */
  auth_key?: string;
  /** @deprecated 旧版字段，保留兼容 */
  auth_value?: string;
  body_type?: HttpBodyType;
  body?: HttpKeyValueItem[] | string;
  raw_content_type?: string;
  timeout?: number;
  connect_timeout?: number;
  read_timeout?: number;
  retry_count?: number;
  retry_interval_ms?: number;
  error_handling?: HttpErrorHandling;
  raise_for_status?: boolean;
  verify_ssl?: boolean;
  follow_redirects?: boolean;
  output_variable?: string;
}

export const DEFAULT_HTTP_NODE_CONFIG: HttpNodeConfig = {
  label: '',
  method: 'GET',
  url: '',
  params: [],
  headers: [],
  auth_type: 'none',
  auth_config: {},
  body_type: 'none',
  body: '',
  raw_content_type: 'text/plain',
  timeout: 30,
  retry_count: 0,
  retry_interval_ms: 1000,
  error_handling: 'stop',
  raise_for_status: false,
  verify_ssl: true,
  follow_redirects: true,
  output_variable: 'http_response',
};

export function normalizeHttpKeyValueItems(
  items?: HttpKeyValueItem[] | Record<string, string> | null,
): HttpKeyValueItem[] {
  if (!items) return [];
  if (Array.isArray(items)) {
    return items.map((item) => ({
      key: item.key || '',
      value: item.value || '',
      enabled: item.enabled !== false,
    }));
  }
  return Object.entries(items).map(([key, value]) => ({
    key,
    value: String(value),
    enabled: true,
  }));
}

export function migrateLegacyHttpConfig(
  data: Record<string, any>,
): HttpNodeConfig {
  const config: HttpNodeConfig = {
    ...DEFAULT_HTTP_NODE_CONFIG,
    ...data,
    params: normalizeHttpKeyValueItems(data.params),
    headers: normalizeHttpKeyValueItems(data.headers),
    auth_config: { ...(data.auth_config || {}) },
  };

  if (data.auth_type === 'bearer' && data.auth_value && !config.auth_config?.token) {
    config.auth_config = { ...config.auth_config, token: data.auth_value };
  }
  if (data.auth_type === 'api_key') {
    config.auth_config = {
      ...config.auth_config,
      key_name: config.auth_config?.key_name || data.auth_key || '',
      key_value: config.auth_config?.key_value || data.auth_value || '',
      key_position: config.auth_config?.key_position || 'header',
    };
  }

  if (data.body_type === undefined || data.body_type === null || data.body_type === '') {
    config.body_type = ['GET', 'DELETE'].includes(config.method || 'GET')
      ? 'none'
      : 'json';
  }
  if (!config.output_variable?.trim()) {
    config.output_variable = 'http_response';
  }

  if (config.body_type === 'json' || config.body_type === 'raw' || !config.body_type) {
    if (typeof config.body !== 'string') {
      config.body =
        config.body && typeof config.body === 'object'
          ? JSON.stringify(config.body, null, 2)
          : '';
    }
  } else if (
    config.body_type === 'form-data' ||
    config.body_type === 'x-www-form-urlencoded'
  ) {
    if (!Array.isArray(config.body)) {
      config.body = normalizeHttpKeyValueItems(config.body as Record<string, string>);
    }
  }

  if (!config.auth_config) {
    config.auth_config = {};
  }

  return config;
}

export function buildHttpRequestPreview(config: HttpNodeConfig): Record<string, unknown> {
  const headers: Record<string, string> = {};
  for (const item of config.headers || []) {
    if (item.enabled === false || !item.key) continue;
    headers[item.key] = item.value;
  }

  const params: Record<string, string> = {};
  for (const item of config.params || []) {
    if (item.enabled === false || !item.key) continue;
    params[item.key] = item.value;
  }

  const authType = config.auth_type || 'none';
  const auth = config.auth_config || {};
  if (authType === 'bearer' && auth.token) {
    headers.Authorization = `Bearer ${auth.token}`;
  } else if (authType === 'basic_auth' && auth.username) {
    headers.Authorization = `Basic ${btoa(`${auth.username}:${auth.password || ''}`)}`;
  } else if (authType === 'api_key' && auth.key_name && auth.key_value) {
    if (auth.key_position === 'query') {
      params[auth.key_name] = auth.key_value;
    } else {
      headers[auth.key_name] = auth.key_value;
    }
  }

  const sensitiveHeaderKeys = new Set([
    'authorization',
    'x-api-key',
    'api-key',
    'cookie',
    'set-cookie',
  ]);
  if (authType === 'api_key' && auth.key_name) {
    sensitiveHeaderKeys.add(auth.key_name.toLowerCase());
  }

  const maskedHeaders: Record<string, string> = {};
  for (const [key, value] of Object.entries(headers)) {
    maskedHeaders[key] = sensitiveHeaderKeys.has(key.toLowerCase()) ? '***' : value;
  }

  const maskedParams: Record<string, string> = { ...params };
  if (authType === 'api_key' && auth.key_position === 'query' && auth.key_name) {
    maskedParams[auth.key_name] = '***';
  }

  let body: unknown = null;
  const bodyType = config.body_type || 'json';
  if (bodyType === 'json' && typeof config.body === 'string' && config.body.trim()) {
    try {
      body = JSON.parse(config.body);
    } catch {
      body = config.body;
    }
  } else if (bodyType === 'raw') {
    body = config.body;
  } else if (bodyType === 'form-data' || bodyType === 'x-www-form-urlencoded') {
    body = Object.fromEntries(
      (config.body as HttpKeyValueItem[] | undefined)
        ?.filter((i) => i.enabled !== false && i.key)
        .map((i) => [i.key, i.value]) || [],
    );
  }

  return {
    method: config.method || 'GET',
    url: config.url || '',
    headers: maskedHeaders,
    params: maskedParams,
    body_type: bodyType,
    body,
  };
}
