import { $t } from '@vben/locales';

import { loadIcon } from '@vben/icons';

export interface RenderScriptIconOptions {
  size?: number | string;
  className?: string;
  color?: string;
}

/** 与 ZqIconPicker / 菜单 / 列表按钮一致的 Iconify 命名（默认 lucide 前缀） */
export function normalizeScriptIconName(icon: string): string {
  const trimmed = (icon || '').trim();
  if (!trimmed) return '';
  if (trimmed.includes(':')) return trimmed;
  return `lucide:${trimmed}`;
}

function sanitizeScriptIconColor(color: string): string {
  const trimmed = color.trim();
  if (!trimmed || /^currentColor$/i.test(trimmed)) return 'currentColor';
  if (/^#[\da-f]{3,8}$/i.test(trimmed)) return trimmed;
  if (/^rgba?\([\d\s%,.]+\)$/i.test(trimmed)) return trimmed;
  if (/^var\(--[\w-]+\)$/.test(trimmed)) return trimmed;
  return 'currentColor';
}

/** 将 Iconify 图标渲染为 inline SVG HTML（供 $renderIcon / innerHTML 使用） */
export function sanitizeScriptIconColorValue(color?: string): string {
  if (!color?.trim()) return '';
  return sanitizeScriptIconColor(color);
}

function sanitizeScriptIconClassName(className: string): string {
  return className.replace(/[^\w\s\-:[\]/.]/g, '').trim();
}

export async function renderScriptIconHtml(
  icon: string,
  options: RenderScriptIconOptions = {},
): Promise<string> {
  const normalized = normalizeScriptIconName(icon);
  if (!normalized) return '';

  const data = await loadIcon(normalized);
  if (!data?.body) {
    throw new Error(`Icon not found: ${normalized}`);
  }

  const sizeRaw = options.size ?? 16;
  const sizeNum =
    typeof sizeRaw === 'number'
      ? sizeRaw
      : Number.parseInt(String(sizeRaw), 10) || 16;
  const className = sanitizeScriptIconClassName(options.className || '');
  const color = sanitizeScriptIconColor(options.color || 'currentColor');
  const width = data.width || 24;
  const height = data.height || 24;
  const classAttr = className
    ? ` class="${className.replace(/"/g, '&quot;')}"`
    : '';

  return `<svg xmlns="http://www.w3.org/2000/svg" width="${sizeNum}" height="${sizeNum}" viewBox="0 0 ${width} ${height}"${classAttr} style="display:inline-block;vertical-align:middle;color:${color}">${data.body}</svg>`;
}

export function createScriptIconHelpers() {
  return {
    $renderIcon: renderScriptIconHtml,
  };
}

export function getScriptIconApiDocsSection(options?: {
  includeFdIcon?: boolean;
  includeRenderIcon?: boolean;
}) {
  const includeFdIcon = options?.includeFdIcon !== false;
  const includeRenderIcon = options?.includeRenderIcon !== false;
  const items = [];

  if (includeFdIcon) {
    items.push(
      {
        name: '<fd-icon>',
        desc: $t('form-design.scriptRuntime.fdIconIntro'),
      },
      {
        name: '<fd-icon icon="lucide:graduation-cap" class="size-8"></fd-icon>',
        desc: $t('form-design.scriptRuntime.fdIconTemplateExample'),
        isCode: true,
      },
      {
        name: $t('form-design.scriptRuntime.iconNamingTitle'),
        desc: $t('form-design.scriptRuntime.iconNamingDesc'),
      },
      {
        name: $t('form-design.scriptRuntime.fdIconPlacementTitle'),
        desc: $t('form-design.scriptRuntime.fdIconPlacementDesc'),
      },
    );
  }

  if (includeRenderIcon) {
    items.push(
      {
        name: '$renderIcon(icon, options?)',
        desc: $t('form-design.scriptRuntime.renderIconIntro'),
      },
      {
        name: "await $renderIcon('lucide:check', { size: 20, color: '#67c23a' })",
        desc: $t('form-design.scriptRuntime.renderIconExample'),
        isCode: true,
      },
    );
  }

  if (!items.length) {
    return null;
  }

  return {
    title: $t('form-design.scriptRuntime.sectionIcon'),
    items,
  };
}
