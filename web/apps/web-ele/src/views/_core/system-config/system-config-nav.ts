export const SSO_GROUPS = [
  'oauth_gitee',
  'oauth_github',
  'oauth_qq',
  'oauth_google',
  'oauth_wechat',
  'oauth_microsoft',
  'oauth_dingtalk',
  'oauth_feishu',
  'oauth_wecom',
] as const;

export const NOTIFY_GROUPS = [
  'notify_email',
  'notify_sms',
  'notify_dingtalk',
  'notify_feishu',
  'notify_wecom',
  'notify_wechat_mp',
] as const;

export const SYNC_GROUPS = [
  'sync_dingtalk',
  'sync_wecom',
  'sync_feishu',
] as const;

export const SECURITY_GROUPS = [
  'security_login',
  'security_log',
  'security_password',
] as const;

export const MCP_GROUPS = [
  'mcp_settings',
  'mcp_logs',
  'mcp_connect',
  'mcp_servers',
] as const;

export const MODEL_GROUPS = ['model_providers', 'ai_assistant'] as const;

export const ALL_CONFIG_GROUPS = [
  ...SSO_GROUPS,
  ...NOTIFY_GROUPS,
  ...SYNC_GROUPS,
  ...SECURITY_GROUPS,
  ...MCP_GROUPS,
  ...MODEL_GROUPS,
] as const;

export type ConfigGroupId = (typeof ALL_CONFIG_GROUPS)[number];

export type ConfigCategory =
  | 'mcp'
  | 'model'
  | 'notify'
  | 'oauth'
  | 'security'
  | 'sync';

export const DEFAULT_CONFIG_GROUP: ConfigGroupId = 'oauth_gitee';

const CONFIG_GROUP_SET = new Set<string>(ALL_CONFIG_GROUPS);

export function isValidConfigGroup(group: string): group is ConfigGroupId {
  return CONFIG_GROUP_SET.has(group);
}

export function resolveCategoryFromGroup(group: string): ConfigCategory {
  if (group === 'model_providers' || group === 'ai_assistant') {
    return 'model';
  }
  if (group.startsWith('oauth_')) {
    return 'oauth';
  }
  if (group.startsWith('notify_')) {
    return 'notify';
  }
  if (group.startsWith('sync_')) {
    return 'sync';
  }
  if (group.startsWith('security_')) {
    return 'security';
  }
  if (group.startsWith('mcp_')) {
    return 'mcp';
  }
  return 'oauth';
}

export function buildSystemConfigPath(group: string) {
  return `/system-config/${group}`;
}

export function getCurrentGroupFromUrl(): null | string {
  const match = window.location.pathname.match(/\/system-config\/([^/]+)\/?$/);
  if (match?.[1]) {
    return decodeURIComponent(match[1]);
  }
  return new URLSearchParams(window.location.search).get('group');
}

/** 更新地址栏路径，不触发 Vue Router 导航（与待办页一致） */
export function updateSystemConfigUrl(group: string) {
  const url = new URL(window.location.href);
  url.pathname = buildSystemConfigPath(group);
  url.searchParams.delete('group');
  url.searchParams.delete('pageKey');
  if (window.location.href !== url.href) {
    window.history.replaceState(history.state, '', url.href);
  }
}

export function resolveConfigGroupFromRoute(
  group: string | undefined | null,
): ConfigGroupId {
  if (group && isValidConfigGroup(group)) {
    return group;
  }
  return DEFAULT_CONFIG_GROUP;
}
