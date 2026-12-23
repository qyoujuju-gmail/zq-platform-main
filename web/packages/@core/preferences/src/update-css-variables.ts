import type { Preferences } from './types';

import { generatorColorVariables } from '@vben-core/shared/color';
import { updateCSSVariables as executeUpdateCSSVariables } from '@vben-core/shared/utils';

import {
  BUILT_IN_DARK_BACKGROUND_PRESETS,
  BUILT_IN_LIGHT_BACKGROUND_PRESETS,
  BUILT_IN_THEME_PRESETS,
} from './constants';

/**
 * 更新主题的 CSS 变量以及其他 CSS 变量
 * @param preferences - 当前偏好设置对象，它的主题值将被用来设置文档的主题。
 */
function updateCSSVariables(preferences: Preferences) {
  // 当修改到颜色变量时，更新 css 变量
  const root = document.documentElement;
  if (!root) {
    return;
  }

  const theme = preferences?.theme ?? {};

  const { builtinType, mode, radius } = theme;

  // html 设置 dark 类
  if (Reflect.has(theme, 'mode')) {
    const dark = isDarkTheme(mode);
    root.classList.toggle('dark', dark);
  }

  // html 设置 data-theme=[builtinType]
  if (Reflect.has(theme, 'builtinType')) {
    const rootTheme = root.dataset.theme;
    if (rootTheme !== builtinType) {
      root.dataset.theme = builtinType;
    }
  }

  // 获取当前的内置主题
  const currentBuiltType = [...BUILT_IN_THEME_PRESETS].find(
    (item) => item.type === builtinType,
  );

  let builtinTypeColorPrimary: string | undefined = '';

  if (currentBuiltType) {
    const isDark = isDarkTheme(preferences.theme.mode);
    // 设置不同主题的主要颜色
    const color = isDark
      ? currentBuiltType.darkPrimaryColor || currentBuiltType.primaryColor
      : currentBuiltType.primaryColor;
    builtinTypeColorPrimary = color || currentBuiltType.color;
  }

  // 如果内置主题颜色和自定义颜色都不存在，则不更新主题颜色
  if (
    builtinTypeColorPrimary ||
    Reflect.has(theme, 'colorPrimary') ||
    Reflect.has(theme, 'colorDestructive') ||
    Reflect.has(theme, 'colorSuccess') ||
    Reflect.has(theme, 'colorWarning')
  ) {
    // preferences.theme.colorPrimary = builtinTypeColorPrimary || colorPrimary;
    updateMainColorVariables(preferences);
  }

  // 更新圆角
  if (Reflect.has(theme, 'radius')) {
    document.documentElement.style.setProperty('--radius', `${radius}rem`);
  }

  // 毛玻璃布局（侧栏 / 标签栏）
  root.classList.toggle('glass-layout', !!preferences.theme.glassLayout);
  // 卡片毛玻璃（独立开关）
  root.classList.toggle('glass-card', !!preferences.theme.glassCard);
  // 遮罩层毛玻璃（弹层 / 浮层，独立开关）
  root.classList.toggle('glass-overlay', !!preferences.theme.glassOverlay);
  updateGlassOpacityVariables(preferences);

  // 侧栏 / 标签栏阴影
  root.classList.toggle('layout-shadow', !!preferences.theme.layoutShadow);
  updateLayoutShadowVariables(preferences);

  updateLightBackgroundVariables(preferences);
}

/**
 * 写入毛玻璃不透明度 CSS 变量（0-100 → 0-1）
 */
function updateGlassOpacityVariables(preferences: Preferences) {
  const root = document.documentElement;
  if (!root || !preferences.theme) {
    return;
  }

  const opacity = clampOpacity(preferences.theme.glassOpacity, 55);
  const sidebarOpacity = clampOpacity(
    preferences.theme.glassSidebarOpacity,
    38,
  );
  const elBgOpacity = clampOpacity(preferences.theme.glassElBgOpacity, 72);
  const elBgPageOpacity = clampOpacity(
    preferences.theme.glassElBgPageOpacity,
    72,
  );
  const elFillBlankOpacity = clampOpacity(
    preferences.theme.glassElFillBlankOpacity,
    72,
  );
  const cardOpacity = clampOpacity(preferences.theme.glassCardOpacity, 72);
  const bgOpacity = clampOpacity(preferences.theme.glassBgOpacity, 72);
  const overlayOpacity = clampOpacity(
    preferences.theme.glassOverlayOpacity,
    72,
  );
  const popperOpacity = clampOpacity(preferences.theme.glassPopperOpacity, 80);
  const messageOpacity = clampOpacity(
    preferences.theme.glassMessageOpacity,
    80,
  );
  const notificationOpacity = clampOpacity(
    preferences.theme.glassNotificationOpacity,
    80,
  );
  const loadingOpacity = clampOpacity(
    preferences.theme.glassLoadingOpacity,
    72,
  );
  const layoutBlur = clampRange(preferences.theme.glassBlur, 20, 0, 48);
  const cardBlur = clampRange(preferences.theme.glassCardBlur, 20, 0, 48);
  const overlayBlur = clampRange(preferences.theme.glassOverlayBlur, 20, 0, 48);

  root.style.setProperty('--glass-opacity', String(opacity / 100));
  root.style.setProperty('--glass-sidebar-opacity', String(sidebarOpacity / 100));
  root.style.setProperty('--glass-el-bg-opacity', String(elBgOpacity / 100));
  root.style.setProperty(
    '--glass-el-bg-page-opacity',
    String(elBgPageOpacity / 100),
  );
  root.style.setProperty(
    '--glass-el-fill-blank-opacity',
    String(elFillBlankOpacity / 100),
  );
  root.style.setProperty('--glass-card-opacity', String(cardOpacity / 100));
  root.style.setProperty('--glass-bg-opacity', String(bgOpacity / 100));
  root.style.setProperty('--glass-overlay-opacity', String(overlayOpacity / 100));
  root.style.setProperty('--glass-popper-opacity', String(popperOpacity / 100));
  root.style.setProperty('--glass-message-opacity', String(messageOpacity / 100));
  root.style.setProperty(
    '--glass-notification-opacity',
    String(notificationOpacity / 100),
  );
  root.style.setProperty('--glass-loading-opacity', String(loadingOpacity / 100));
  root.style.setProperty('--glass-layout-blur', `${layoutBlur}px`);
  root.style.setProperty('--glass-card-blur', `${cardBlur}px`);
  root.style.setProperty('--glass-overlay-blur', `${overlayBlur}px`);
}

/**
 * 写入侧栏 / 标签栏阴影 CSS 变量
 */
function updateLayoutShadowVariables(preferences: Preferences) {
  const root = document.documentElement;
  if (!root || !preferences.theme) {
    return;
  }

  const intensity = clampOpacity(preferences.theme.layoutShadowIntensity, 24);
  const blur = clampRange(preferences.theme.layoutShadowBlur, 16, 0, 48);

  root.style.setProperty(
    '--layout-shadow-intensity',
    String(intensity / 100),
  );
  root.style.setProperty('--layout-shadow-blur', `${blur}px`);
}

function clampOpacity(value: null | number | undefined, fallback: number) {
  return clampRange(value, fallback, 0, 100);
}

function clampRange(
  value: null | number | undefined,
  fallback: number,
  min: number,
  max: number,
) {
  const n =
    typeof value === 'number' && Number.isFinite(value) ? value : fallback;
  return Math.min(max, Math.max(min, Math.round(n)));
}

/** 毛玻璃开启且背景为 default 时的环境底图（提供可被 blur 的纹理） */
const GLASS_AMBIENT_LIGHT_BACKGROUND =
  'radial-gradient(ellipse 100% 80% at 0% 0%, hsl(var(--primary) / 0.16), transparent 55%), radial-gradient(ellipse 90% 70% at 100% 10%, hsl(var(--primary) / 0.1), transparent 50%), linear-gradient(160deg, hsl(var(--background-deep)) 0%, hsl(var(--background)) 50%, hsl(var(--primary) / 0.06) 100%)';

const GLASS_AMBIENT_DARK_BACKGROUND =
  'radial-gradient(ellipse 100% 80% at 0% 0%, hsl(var(--primary) / 0.22), transparent 55%), radial-gradient(ellipse 90% 70% at 100% 10%, hsl(var(--primary) / 0.14), transparent 50%), linear-gradient(160deg, hsl(var(--background-deep)) 0%, hsl(var(--background)) 55%, hsl(var(--primary) / 0.1) 100%)';

/**
 * 按当前主题模式写入 `--background-image`
 * - light / dark 各自使用独立配置，互不拷贝
 * - default + 毛玻璃：写入对应 ambient 底图，否则 blur 实色看不出效果
 * - 非 default：写入用户/预设渐变（毛玻璃侧栏可采样）
 */
function updateLightBackgroundVariables(preferences: Preferences) {
  const root = document.documentElement;
  if (!root || !preferences.theme) {
    return;
  }

  const glassNeedsBackdrop =
    !!preferences.theme.glassLayout || !!preferences.theme.glassCard;
  const isDark = isDarkTheme(preferences.theme.mode);

  const backgroundType = isDark
    ? preferences.theme.darkBackgroundType
    : preferences.theme.lightBackgroundType;
  const backgroundAngle = isDark
    ? preferences.theme.darkBackgroundAngle
    : preferences.theme.lightBackgroundAngle;
  const backgroundFrom = isDark
    ? preferences.theme.darkBackgroundFrom
    : preferences.theme.lightBackgroundFrom;
  const backgroundTo = isDark
    ? preferences.theme.darkBackgroundTo
    : preferences.theme.lightBackgroundTo;
  const presets = isDark
    ? BUILT_IN_DARK_BACKGROUND_PRESETS
    : BUILT_IN_LIGHT_BACKGROUND_PRESETS;
  const ambient = isDark
    ? GLASS_AMBIENT_DARK_BACKGROUND
    : GLASS_AMBIENT_LIGHT_BACKGROUND;

  if (!backgroundType || backgroundType === 'default') {
    root.style.setProperty(
      '--background-image',
      glassNeedsBackdrop ? ambient : 'none',
    );
    return;
  }

  let angle = backgroundAngle ?? 135;
  let from = backgroundFrom;
  let to = backgroundTo;

  if (backgroundType !== 'custom') {
    const preset = presets.find((item) => item.type === backgroundType);
    if (!preset || !preset.from || !preset.to) {
      root.style.setProperty(
        '--background-image',
        glassNeedsBackdrop ? ambient : 'none',
      );
      return;
    }
    angle = preset.angle;
    from = preset.from;
    to = preset.to;
  }

  if (!from || !to) {
    root.style.setProperty(
      '--background-image',
      glassNeedsBackdrop ? ambient : 'none',
    );
    return;
  }

  root.style.setProperty(
    '--background-image',
    `linear-gradient(${angle}deg, ${from}, ${to})`,
  );
}

/**
 * 更新主要的 CSS 变量
 * @param  preference - 当前偏好设置对象，它的颜色值将被转换成 HSL 格式并设置为 CSS 变量。
 */
function updateMainColorVariables(preference: Preferences) {
  if (!preference.theme) {
    return;
  }
  const { colorDestructive, colorPrimary, colorSuccess, colorWarning } =
    preference.theme;

  const colorVariables = generatorColorVariables([
    { color: colorPrimary, name: 'primary' },
    { alias: 'warning', color: colorWarning, name: 'yellow' },
    { alias: 'success', color: colorSuccess, name: 'green' },
    { alias: 'destructive', color: colorDestructive, name: 'red' },
  ]);

  // 要设置的 CSS 变量映射
  const colorMappings = {
    '--green-500': '--success',
    '--primary-500': '--primary',
    '--red-500': '--destructive',
    '--yellow-500': '--warning',
  };

  // 统一处理颜色变量的更新
  Object.entries(colorMappings).forEach(([sourceVar, targetVar]) => {
    const colorValue = colorVariables[sourceVar];
    if (colorValue) {
      document.documentElement.style.setProperty(targetVar, colorValue);
    }
  });

  executeUpdateCSSVariables(colorVariables);
}

function isDarkTheme(theme: string) {
  let dark = theme === 'dark';
  if (theme === 'auto') {
    dark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  return dark;
}

export { isDarkTheme, updateCSSVariables };
