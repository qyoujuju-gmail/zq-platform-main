import { switchPreferencesContext } from '@vben/preferences';
import { merge } from '@vben/utils';

import { getPreferencesConfigApi } from '#/api/core/ui-config';
import { overridesPreferences } from '#/preferences';

/**
 * 与 main.ts 冷启动一致的 preferences namespace：
 * - 主应用: {base}
 * - 子应用: {base}-{code}
 * - 子应用开发模式: {base}-{code}-dev
 */
export function buildPreferencesNamespace(
  appCode: null | string,
  isDevMode: boolean,
): string {
  const env = import.meta.env.PROD ? 'prod' : 'dev';
  const appVersion = import.meta.env.VITE_APP_VERSION;
  const baseNamespace = `${import.meta.env.VITE_APP_NAMESPACE}-${appVersion}-${env}`;
  if (!appCode) {
    return baseNamespace;
  }
  return isDevMode
    ? `${baseNamespace}-${appCode}-dev`
    : `${baseNamespace}-${appCode}`;
}

/**
 * 按当前应用上下文拉取后端 UI 配置并切换运行时偏好（保持 SPA，不整页刷新）。
 */
export async function syncPreferencesForAppContext(options: {
  appCode: null | string;
  applicationId?: string;
  isDevMode?: boolean;
}): Promise<void> {
  const { appCode, applicationId, isDevMode = false } = options;
  const namespace = buildPreferencesNamespace(appCode, isDevMode);

  let backendPreferences: Record<string, any> = {};
  try {
    backendPreferences =
      (await getPreferencesConfigApi(applicationId)) ?? {};
  } catch (error) {
    console.warn(
      '[配置加载] SPA 切换应用时加载 UI 配置失败，使用前端默认配置',
      error,
    );
  }

  const finalPreferences = merge(
    {},
    backendPreferences,
    overridesPreferences,
  );

  await switchPreferencesContext({
    namespace,
    overrides: finalPreferences,
  });
}
