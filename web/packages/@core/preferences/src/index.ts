import type { Preferences } from './types';

import { preferencesManager } from './preferences';

// 偏好设置（带有层级关系）
const preferences: Preferences =
  preferencesManager.getPreferences.apply(preferencesManager);

// 更新偏好设置
const updatePreferences =
  preferencesManager.updatePreferences.bind(preferencesManager);

// 重置偏好设置
const resetPreferences =
  preferencesManager.resetPreferences.bind(preferencesManager);

const clearPreferencesCache =
  preferencesManager.clearCache.bind(preferencesManager);

// 初始化偏好设置
const initPreferences =
  preferencesManager.initPreferences.bind(preferencesManager);

// SPA 内切换应用上下文时重绑偏好（namespace + 全量状态）
const switchPreferencesContext =
  preferencesManager.switchPreferencesContext.bind(preferencesManager);

export {
  clearPreferencesCache,
  initPreferences,
  preferences,
  preferencesManager,
  resetPreferences,
  switchPreferencesContext,
  updatePreferences,
};

export * from './constants';
export type * from './types';
export * from './use-preferences';
