import type { PreferencesConfig } from '#/api/core/ui-config';

/** 主应用级默认首页（子应用未单独配置时不应使用） */
const PLATFORM_DEFAULT_HOME_PATHS = new Set([
  '/page-render/main_home',
  '/analytics',
]);

export interface SubAppPathContext {
  appCode: string;
  isDevMode: boolean;
  rootPath: string;
}

export interface SubAppHomeSources {
  appHomePath?: null | string;
  config?: PreferencesConfig | null;
  runtimeHomePath?: null | string;
}

/**
 * 从 URL 解析子应用上下文
 */
export function parseSubAppPathContext(path: string): SubAppPathContext | null {
  const devMatch = path.match(/^\/app-dev\/([^/]+)/);
  if (devMatch?.[1]) {
    return {
      appCode: devMatch[1],
      isDevMode: true,
      rootPath: `/app-dev/${devMatch[1]}`,
    };
  }

  const appMatch = path.match(/^\/app\/([^/]+)/);
  if (appMatch?.[1]) {
    return {
      appCode: appMatch[1],
      isDevMode: false,
      rootPath: `/app/${appMatch[1]}`,
    };
  }

  return null;
}

function normalizeSubAppPath(
  path: string,
  subAppRootPath: string,
): string | null {
  const normalized = path.trim();
  if (!normalized) {
    return null;
  }

  if (
    normalized.startsWith('/app/') ||
    normalized.startsWith('/app-dev/')
  ) {
    return normalized.startsWith(subAppRootPath) ? normalized : null;
  }

  return `${subAppRootPath}${normalized.startsWith('/') ? normalized : `/${normalized}`}`;
}

function isUnconfiguredPlatformHome(path: string): boolean {
  const normalized = path.trim();
  if (!normalized) {
    return true;
  }

  // 已带子应用前缀的路径，视为已配置（即使后缀是 analytics 等）
  if (
    normalized.startsWith('/app/') ||
    normalized.startsWith('/app-dev/')
  ) {
    return false;
  }

  return PLATFORM_DEFAULT_HOME_PATHS.has(normalized);
}

function resolveHomeCandidate(
  rawPath: null | string | undefined,
  subAppRootPath: string,
): string | null {
  const value = rawPath?.trim();
  if (!value || isUnconfiguredPlatformHome(value)) {
    return null;
  }

  return normalizeSubAppPath(value, subAppRootPath);
}

/**
 * 解析子应用首页路径；未配置时返回 null
 */
export function resolveSubAppHomePath(
  subAppRootPath: string,
  sources: SubAppHomeSources = {},
): string | null {
  const configHome = sources.config?.app?.defaultHomePath;
  const candidates = [
    sources.appHomePath,
    configHome,
    sources.runtimeHomePath,
  ];

  for (const candidate of candidates) {
    const resolved = resolveHomeCandidate(candidate, subAppRootPath);
    if (resolved) {
      return resolved;
    }
  }

  return null;
}

export function getSubAppNoHomePath(subAppRootPath: string): string {
  return `${subAppRootPath}/no-home`;
}

/** 动态路由按此 key 生成：main / {code} / {code}-dev */
export function getAccessAppKey(path: string): string {
  const context = parseSubAppPathContext(path);
  if (!context) {
    return 'main';
  }
  return context.isDevMode ? `${context.appCode}-dev` : context.appCode;
}

export function isSubAppRootPath(path: string): boolean {
  const context = parseSubAppPathContext(path);
  if (!context) {
    return false;
  }

  return path === context.rootPath || path === `${context.rootPath}/`;
}
