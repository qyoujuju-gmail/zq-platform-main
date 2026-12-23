/** fd-field 声明式标签支持的组件 type（与 MaterialPanel 组件库一致） */

export const FD_FIELD_BASIC_TYPES = [
  'input',
  'textarea',
  'rich-text',
  'select',
  'cascader',
  'tree-select',
  'radio',
  'checkbox',
  'transfer',
  'date',
  'input-number',
  'time',
  'switch',
  'slider',
  'alert',
  'rate',
  'color',
] as const;

export const FD_FIELD_ADVANCED_TYPES = [
  'dept-selector',
  'user-selector',
  'role-selector',
  'post-selector',
  'cron-selector',
  'image-selector',
  'image-compress-upload',
  'file-selector',
  'sub-table',
  'current-user',
  'code-generator',
  'formula-input',
  'linked-field',
  'region-selector',
  'ai-image-ocr',
  'table-selector',
  'form-selector',
  'signature-pad',
  'qrcode-generator',
  'barcode-generator',
  'scan-input',
  'code-editor',
  'json-visual-editor',
  'zq-mark',
] as const;

export const FD_FIELD_LAYOUT_TYPES = [
  'grid',
  'divider',
  'collapse',
  'zq-collapse',
  'tabs',
  'zq-tabs',
  'title',
  'spacer',
  'steps',
  'button-dropdown',
  'button',
  'custom-block',
] as const;

export const FD_FIELD_SUPPORTED_TYPES = [
  ...FD_FIELD_BASIC_TYPES,
  ...FD_FIELD_ADVANCED_TYPES,
  ...FD_FIELD_LAYOUT_TYPES,
] as const;

export type FdFieldType = (typeof FD_FIELD_SUPPORTED_TYPES)[number];

/** 容器 type：通过子包裹标签或嵌套 fd-field 组织子节点 */
export const FD_FIELD_CONTAINER_TYPES = new Set<string>([
  'grid',
  'collapse',
  'zq-collapse',
  'tabs',
  'zq-tabs',
  'steps',
  'sub-table',
  'button-dropdown',
  'custom-block',
]);

/** 辅助包裹标签（非 fd-field） */
export const FD_FIELD_AUX_TAGS = new Set([
  'fd-col',
  'fd-tab-pane',
  'fd-collapse-item',
  'fd-step-pane',
  'fd-menu-item',
]);

/** 检测模板是否含 fd-field / fd-icon 等声明式标签 */
export const SCRIPT_TEMPLATE_TAG_PATTERN =
  /<\s*(?:fd-field|fd-icon|fd-col|fd-tab-pane|fd-collapse-item|fd-step-pane|fd-menu-item)\b/i;

/** @deprecated 使用 hasScriptTemplateTags */
export const FD_FIELD_TAG_PATTERN = SCRIPT_TEMPLATE_TAG_PATTERN;

export function hasScriptTemplateTags(html: string): boolean {
  return SCRIPT_TEMPLATE_TAG_PATTERN.test(html || '');
}

export function hasFdFieldTags(html: string): boolean {
  return hasScriptTemplateTags(html);
}

export function isFdFieldSupportedType(type: string): type is FdFieldType {
  return (FD_FIELD_SUPPORTED_TYPES as readonly string[]).includes(type);
}

export function isFdFieldContainerType(type: string): boolean {
  return FD_FIELD_CONTAINER_TYPES.has(type);
}

/** AI/手写常见别名 → 组件库正式 type */
export const FD_FIELD_TYPE_ALIASES: Record<string, FdFieldType> = {
  'date-picker': 'date',
  datetime: 'date',
  'datetime-picker': 'date',
  daterange: 'date',
  'date-range': 'date',
  datetimerange: 'date',
  'datetime-range': 'date',
  monthrange: 'date',
  yearrange: 'date',
  'time-picker': 'time',
  number: 'input-number',
  text: 'input',
  dropdown: 'select',
  'rich-text-editor': 'rich-text',
  'mark-editor': 'zq-mark',
  'zq-mark-editor': 'zq-mark',
  markdown: 'zq-mark',
  subtable: 'sub-table',
  'sub_table': 'sub-table',
  code: 'code-editor',
  codemirror: 'code-editor',
  'json-editor': 'json-visual-editor',
  jsoneditor: 'json-visual-editor',
};

/** fd-field type 别名对应的 date 组件 props.type（Element Plus DatePicker） */
export const FD_FIELD_DATE_VARIANT_TYPES: Record<string, string> = {
  daterange: 'daterange',
  'date-range': 'daterange',
  datetimerange: 'datetimerange',
  'datetime-range': 'datetimerange',
  datetime: 'datetime',
  monthrange: 'monthrange',
  yearrange: 'yearrange',
};

export function resolveFdFieldDateVariant(rawType: string): string | undefined {
  const key = (rawType || '').trim().toLowerCase();
  return FD_FIELD_DATE_VARIANT_TYPES[key];
}

export function normalizeFdFieldType(rawType: string): string {
  const type = (rawType || 'input').trim();
  const lower = type.toLowerCase();
  if (resolveFdFieldDateVariant(lower)) return 'date';
  if (isFdFieldSupportedType(type)) return type;
  const alias = FD_FIELD_TYPE_ALIASES[lower] ?? FD_FIELD_TYPE_ALIASES[type];
  return alias ?? type;
}

/** 无 field 绑定的 type */
export const FD_FIELD_TYPES_WITHOUT_FIELD = new Set([
  'alert',
  'divider',
  'title',
  'spacer',
  'button',
  'button-dropdown',
  'grid',
  'collapse',
  'zq-collapse',
  'tabs',
  'zq-tabs',
  'steps',
  'custom-block',
]);
