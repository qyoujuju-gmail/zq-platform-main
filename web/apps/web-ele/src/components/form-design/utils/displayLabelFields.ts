/**
 * 显示字段多选拼接：兼容旧版单字段配置。
 *
 * 表单数据源：formLabelFields / formLabelField + formLabelSeparator
 * 表单选择器：labelFields / labelField + labelSeparator
 */

export const DEFAULT_LABEL_SEPARATOR = '-';

export type LabelFieldSource = {
  formLabelField?: string;
  formLabelFields?: string[];
  formLabelSeparator?: string;
  labelField?: string;
  labelFields?: string[];
  labelSeparator?: string;
};

/** 规范化字段列表：优先非空数组，其次单字段遗留配置 */
export function normalizeLabelFields(
  fields?: null | string | string[],
  legacyField?: null | string,
): string[] {
  if (Array.isArray(fields)) {
    const normalized = fields.map((f) => String(f || '').trim()).filter(Boolean);
    // 空数组时回退遗留单字段，避免 formLabelFields: [] 挡住 formLabelField
    if (normalized.length > 0) {
      return normalized;
    }
  } else if (typeof fields === 'string' && fields.trim()) {
    return [fields.trim()];
  }
  if (legacyField && String(legacyField).trim()) {
    return [String(legacyField).trim()];
  }
  return [];
}

/** 表单数据源：解析显示字段列表 */
export function getFormDataLabelFields(config?: LabelFieldSource | null): string[] {
  if (!config) return [];
  return normalizeLabelFields(config.formLabelFields, config.formLabelField);
}

/** 表单选择器：解析显示字段列表 */
export function getSelectorLabelFields(config?: LabelFieldSource | null): string[] {
  if (!config) return [];
  return normalizeLabelFields(config.labelFields, config.labelField);
}

export function getFormDataLabelSeparator(config?: LabelFieldSource | null): string {
  if (config?.formLabelSeparator === undefined || config?.formLabelSeparator === null) {
    return DEFAULT_LABEL_SEPARATOR;
  }
  return String(config.formLabelSeparator);
}

export function getSelectorLabelSeparator(config?: LabelFieldSource | null): string {
  if (config?.labelSeparator === undefined || config?.labelSeparator === null) {
    return DEFAULT_LABEL_SEPARATOR;
  }
  return String(config.labelSeparator);
}

/** 是否已配置至少一个显示字段（表单数据源） */
export function hasFormDataLabelFields(config?: LabelFieldSource | null): boolean {
  return getFormDataLabelFields(config).length > 0;
}

/**
 * 从记录拼接显示文本。
 * 空值跳过；全部为空时返回 fallback。
 */
export function formatRecordLabel(
  record: null | Record<string, any> | undefined,
  fields: string[],
  separator: string = DEFAULT_LABEL_SEPARATOR,
  fallback = '',
): string {
  if (!record || !fields.length) return fallback;
  const parts = fields
    .map((field) => record[field])
    .filter((v) => v !== undefined && v !== null && String(v).trim() !== '')
    .map((v) => String(v));
  if (parts.length === 0) return fallback;
  return parts.join(separator);
}

/** 表单数据源：从原始行生成 label */
export function formatFormDataRecordLabel(
  record: null | Record<string, any> | undefined,
  config?: LabelFieldSource | null,
  fallback = '',
): string {
  return formatRecordLabel(
    record,
    getFormDataLabelFields(config),
    getFormDataLabelSeparator(config),
    fallback,
  );
}

/** 表单选择器：从原始行生成 label */
export function formatSelectorRecordLabel(
  record: null | Record<string, any> | undefined,
  config?: LabelFieldSource | null,
  fallback = '',
): string {
  return formatRecordLabel(
    record,
    getSelectorLabelFields(config),
    getSelectorLabelSeparator(config),
    fallback,
  );
}

/** 写入表单数据源显示字段（同步遗留单字段） */
export function setFormDataLabelFields(
  config: LabelFieldSource,
  fields: string[],
): void {
  const normalized = normalizeLabelFields(fields);
  config.formLabelFields = normalized;
  config.formLabelField = normalized[0] || '';
}

/** 写入表单选择器显示字段（同步遗留单字段） */
export function setSelectorLabelFields(
  config: LabelFieldSource,
  fields: string[],
): void {
  const normalized = normalizeLabelFields(fields);
  config.labelFields = normalized;
  config.labelField = normalized[0] || '';
}

/**
 * 运行态解析显示字段列表（form-selector / table-selector / 表单数据选项）
 * table-selector 在非 formData 时回退到 labelField 映射（默认 label）。
 */
export function resolveRuntimeLabelFields(
  kind: 'form-selector' | 'table-selector' | 'formData',
  config?: LabelFieldSource | null,
): string[] {
  if (kind === 'form-selector') {
    const fields = getSelectorLabelFields(config);
    return fields.length > 0 ? fields : ['name'];
  }
  const formFields = getFormDataLabelFields(config);
  if (formFields.length > 0) return formFields;
  if (kind === 'formData') {
    return [];
  }
  // table-selector：dict / api / dataSource / static
  const mapped = normalizeLabelFields(config?.labelFields, config?.labelField);
  return mapped.length > 0 ? mapped : ['label'];
}

export function resolveRuntimeLabelSeparator(
  kind: 'form-selector' | 'table-selector' | 'formData',
  config?: LabelFieldSource | null,
): string {
  if (kind === 'form-selector') {
    return getSelectorLabelSeparator(config);
  }
  if (kind === 'table-selector') {
    // formData 多用 formLabelSeparator；dict/api 等用 labelSeparator
    if (getFormDataLabelFields(config).length > 0) {
      return getFormDataLabelSeparator(config);
    }
    return getSelectorLabelSeparator(config);
  }
  return getFormDataLabelSeparator(config);
}

export function formatRuntimeRecordLabel(
  kind: 'form-selector' | 'table-selector' | 'formData',
  record: null | Record<string, any> | undefined,
  config?: LabelFieldSource | null,
  fallback = '',
): string {
  return formatRecordLabel(
    record,
    resolveRuntimeLabelFields(kind, config),
    resolveRuntimeLabelSeparator(kind, config),
    fallback,
  );
}

/** 远程搜索字段：显示字段 + 可选描述字段 */
export function buildFormDataSearchFields(
  config?: LabelFieldSource & { formDescField?: string } | null,
): string[] {
  const fields = [...getFormDataLabelFields(config)];
  if (config?.formDescField && !fields.includes(config.formDescField)) {
    fields.push(config.formDescField);
  }
  return fields;
}
