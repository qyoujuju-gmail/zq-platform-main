import { preferences } from '@vben/preferences';

type ThemeDocLocale = 'en-US' | 'zh-CN' | 'zh-TW';

function resolveThemeDocLocale(): ThemeDocLocale {
  const locale = preferences.app.locale;
  if (locale === 'zh-TW' || locale?.startsWith('zh-TW')) {
    return 'zh-TW';
  }
  if (locale === 'en-US' || locale?.startsWith('en')) {
    return 'en-US';
  }
  return 'zh-CN';
}

const THEME_DOCS_CSS_EXAMPLE: Record<ThemeDocLocale, string> = {
  'zh-CN': `.card {
  color: var(--el-text-color-primary);
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
}
.dark .card,
[data-color-scheme="dark"] .card {
  /* 仅暗色需要额外覆盖时再写 */
}`,
  'zh-TW': `.card {
  color: var(--el-text-color-primary);
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
}
.dark .card,
[data-color-scheme="dark"] .card {
  /* 僅暗色需要額外覆蓋時再寫 */
}`,
  'en-US': `.card {
  color: var(--el-text-color-primary);
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
}
.dark .card,
[data-color-scheme="dark"] .card {
  /* only when dark needs extra overrides */
}`,
};

const THEME_GRADIENT_EXAMPLE: Record<ThemeDocLocale, string> = {
  'zh-CN': `.hero {
  /* 简单：色停用 --el-*，随主题自动切换 */
  background: linear-gradient(
    135deg,
    var(--el-color-primary),
    var(--el-color-primary-light-5)
  );
  color: var(--el-text-color-primary);
}

.hero-branded {
  /* 复杂：自定义变量存具体 hex，明暗各一套 */
  --g-from: #409eff;
  --g-to: #79bbff;
  background: linear-gradient(135deg, var(--g-from), var(--g-to));
  color: var(--el-text-color-primary);
}

[data-color-scheme="dark"] .hero-branded,
html.dark .hero-branded {
  --g-from: #337ecc;
  --g-to: #1a3a5c;
}`,
  'zh-TW': `.hero {
  /* 簡單：色停用 --el-*，隨主題自動切換 */
  background: linear-gradient(
    135deg,
    var(--el-color-primary),
    var(--el-color-primary-light-5)
  );
  color: var(--el-text-color-primary);
}

.hero-branded {
  /* 複雜：自定義變量存具體 hex，明暗各一套 */
  --g-from: #409eff;
  --g-to: #79bbff;
  background: linear-gradient(135deg, var(--g-from), var(--g-to));
  color: var(--el-text-color-primary);
}

[data-color-scheme="dark"] .hero-branded,
html.dark .hero-branded {
  --g-from: #337ecc;
  --g-to: #1a3a5c;
}`,
  'en-US': `.hero {
  /* Simple: --el-* stops follow the theme */
  background: linear-gradient(
    135deg,
    var(--el-color-primary),
    var(--el-color-primary-light-5)
  );
  color: var(--el-text-color-primary);
}

.hero-branded {
  /* Complex: local vars with concrete hex per theme */
  --g-from: #409eff;
  --g-to: #79bbff;
  background: linear-gradient(135deg, var(--g-from), var(--g-to));
  color: var(--el-text-color-primary);
}

[data-color-scheme="dark"] .hero-branded,
html.dark .hero-branded {
  --g-from: #337ecc;
  --g-to: #1a3a5c;
}`,
};

const THEME_SCRIPT_EXAMPLE: Record<ThemeDocLocale, string> = {
  'zh-CN': `const label = $container.querySelector('.theme-label');
const sync = (scheme) => {
  if (label) {
    label.textContent = '当前主题：' + (scheme || $getColorScheme());
  }
};
sync();
const off = $onThemeChange((scheme) => sync(scheme));
$container.__themeOff = off;

// unmounted 中：
// if (typeof $container.__themeOff === 'function') $container.__themeOff();`,
  'zh-TW': `const label = $container.querySelector('.theme-label');
const sync = (scheme) => {
  if (label) {
    label.textContent = '當前主題：' + (scheme || $getColorScheme());
  }
};
sync();
const off = $onThemeChange((scheme) => sync(scheme));
$container.__themeOff = off;

// unmounted 中：
// if (typeof $container.__themeOff === 'function') $container.__themeOff();`,
  'en-US': `const label = $container.querySelector('.theme-label');
const sync = (scheme) => {
  if (label) {
    label.textContent = 'Theme: ' + (scheme || $getColorScheme());
  }
};
sync();
const off = $onThemeChange((scheme) => sync(scheme));
$container.__themeOff = off;

// in unmounted:
// if (typeof $container.__themeOff === 'function') $container.__themeOff();`,
};

export function getThemeDocsCssExample(): string {
  return THEME_DOCS_CSS_EXAMPLE[resolveThemeDocLocale()];
}

export function getThemeDocsGradientExample(): string {
  return THEME_GRADIENT_EXAMPLE[resolveThemeDocLocale()];
}

export function getThemeDocsScriptExample(): string {
  return THEME_SCRIPT_EXAMPLE[resolveThemeDocLocale()];
}
