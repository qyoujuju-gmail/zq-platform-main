import type { CustomPageConfig } from './types';

import {
  composeCustomBlockScriptDocument,
  parseCustomBlockScriptDocument,
  type CustomBlockScriptParts,
} from '#/components/form-design/utils/customBlockScriptDocument';

export function createDefaultCustomPageConfig(): CustomPageConfig {
  return {
    version: 1,
    templateHtml: `<div class="custom-page">
  <h2 class="custom-page__title">自定义页面</h2>
</div>`,
    styleCss: `.custom-page {
  padding: 16px;
  color: var(--el-text-color-primary);
}
.custom-page__title {
  margin: 0 0 12px;
  font-size: 18px;
}`,
    mountedScript: '',
    updatedScript: '',
    unmountedScript: '',
    scriptDeps: [],
    widgets: [],
  };
}

export function normalizeCustomPageConfig(raw: unknown): CustomPageConfig {
  const defaults = createDefaultCustomPageConfig();
  const source = (raw && typeof raw === 'object' ? raw : {}) as Partial<CustomPageConfig>;
  return {
    version: source.version ?? defaults.version,
    templateHtml: source.templateHtml ?? defaults.templateHtml,
    styleCss: source.styleCss ?? defaults.styleCss,
    mountedScript: source.mountedScript ?? '',
    updatedScript: source.updatedScript ?? '',
    unmountedScript: source.unmountedScript ?? '',
    scriptDeps: Array.isArray(source.scriptDeps) ? source.scriptDeps : [],
    widgets: Array.isArray(source.widgets) ? source.widgets : [],
  };
}

export function customPagePartsFromConfig(
  config: CustomPageConfig,
): CustomBlockScriptParts {
  return {
    templateHtml: config.templateHtml,
    styleCss: config.styleCss,
    mountedScript: config.mountedScript || '',
    updatedScript: config.updatedScript || '',
    unmountedScript: config.unmountedScript || '',
  };
}

export function mergeScriptPartsIntoCustomPageConfig(
  config: CustomPageConfig,
  parts: CustomBlockScriptParts,
): CustomPageConfig {
  return {
    ...config,
    templateHtml: parts.templateHtml,
    styleCss: parts.styleCss,
    mountedScript: parts.mountedScript,
    updatedScript: parts.updatedScript,
    unmountedScript: parts.unmountedScript,
  };
}

export function composeCustomPageScriptDocument(config: CustomPageConfig): string {
  return composeCustomBlockScriptDocument(customPagePartsFromConfig(config));
}

export function parseCustomPageScriptDocument(doc: string): CustomBlockScriptParts {
  return parseCustomBlockScriptDocument(doc);
}

export function validateCustomPageConfig(config: CustomPageConfig): string[] {
  const errors: string[] = [];
  if (!config.templateHtml?.trim()) {
    errors.push('templateHtml 不能为空');
  }
  const widgetIds = new Set<string>();
  for (const item of config.widgets || []) {
    const id = String(item.i || '').trim();
    if (!id) {
      errors.push('组件 ID 不能为空');
      continue;
    }
    if (widgetIds.has(id)) {
      errors.push(`组件 ID 重复: ${id}`);
    }
    widgetIds.add(id);
  }
  const matches = config.templateHtml.matchAll(
    /<\s*pg-widget\b[^>]*\bwidget-id\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s>]+))/gi,
  );
  for (const match of matches) {
    const widgetId = (match[1] || match[2] || match[3])?.trim();
    if (widgetId && !widgetIds.has(widgetId)) {
      errors.push(`模板引用了未定义的组件 widget-id="${widgetId}"`);
    }
  }
  return errors;
}

export function hasCustomPageTemplateTags(html: string): boolean {
  return /<\s*(?:fd-field|fd-icon|pg-widget)\b/i.test(html || '');
}
