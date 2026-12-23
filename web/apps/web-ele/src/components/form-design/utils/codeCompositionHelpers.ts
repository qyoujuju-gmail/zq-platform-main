import type { FormItemSchema } from '../store/formDesignStore';
import type { CodeSegment, FormFieldOption } from '#/components/zq-form/code-generator/types';

const LAYOUT_TYPES = new Set([
  'alert',
  'button',
  'button-dropdown',
  'collapse',
  'divider',
  'grid',
  'spacer',
  'steps',
  'sub-table',
  'tabs',
  'zq-collapse',
  'zq-tabs',
  'title',
]);

const FIELD_SEGMENT_TYPES = new Set([
  'select',
  'radio',
  'checkbox',
  'transfer',
  'cascader',
  'tree-select',
]);

const BROWSE_SEGMENT_TYPES = new Set(['form-selector', 'table-selector']);

export function collectFormFieldsFromItems(
  items: FormItemSchema[] = [],
  excludeField?: string,
): FormFieldOption[] {
  const result: FormFieldOption[] = [];

  function walk(list: FormItemSchema[]) {
    for (const item of list) {
      if (item.field && item.field !== excludeField && !LAYOUT_TYPES.has(item.type)) {
        result.push({
          field: item.field,
          label: item.label || item.field,
          type: item.type,
        });
      }
      if (item.columns) {
        for (const col of item.columns) {
          walk(col.children || []);
        }
      }
      if (item.items) {
        for (const sub of item.items) {
          walk(sub.children || []);
        }
      }
      if (item.children) {
        walk(item.children);
      }
    }
  }

  walk(items);
  return result;
}

export function filterFieldsForSegmentType(
  fields: FormFieldOption[],
  segmentType: 'browse' | 'field',
): FormFieldOption[] {
  const allowed = segmentType === 'field' ? FIELD_SEGMENT_TYPES : BROWSE_SEGMENT_TYPES;
  return fields.filter((f) => f.type && allowed.has(f.type));
}

export function findFormItemByField(
  items: FormItemSchema[] = [],
  field: string,
): FormItemSchema | null {
  for (const item of items) {
    if (item.field === field) return item;
    if (item.columns) {
      for (const col of item.columns) {
        const found = findFormItemByField(col.children || [], field);
        if (found) return found;
      }
    }
    if (item.items) {
      for (const sub of item.items) {
        const found = findFormItemByField(sub.children || [], field);
        if (found) return found;
      }
    }
    if (item.children) {
      const found = findFormItemByField(item.children, field);
      if (found) return found;
    }
  }
  return null;
}

export function getFieldOptionsForAlias(item: FormItemSchema | null): { key: string; label: string }[] {
  if (!item) return [];

  if (item.options?.length) {
    return item.options.map((opt: any) => ({
      key: String(opt.value ?? opt.label ?? ''),
      label: String(opt.label ?? opt.value ?? ''),
    }));
  }

  if (item.dataSource?.type === 'dict' && item.dataSource.dictCode) {
    return [];
  }

  return [];
}

export function getSegmentTypeLabel(type: string, t: (key: string) => string): string {
  const map: Record<string, string> = {
    string: t('form-design.codeComposition.segmentTypes.string'),
    year: t('form-design.codeComposition.segmentTypes.year'),
    month: t('form-design.codeComposition.segmentTypes.month'),
    day: t('form-design.codeComposition.segmentTypes.day'),
    field: t('form-design.codeComposition.segmentTypes.field'),
    browse: t('form-design.codeComposition.segmentTypes.browse'),
    serial: t('form-design.codeComposition.segmentTypes.serial'),
  };
  return map[type] || type;
}

export function getSegmentPreviewValue(
  segment: CodeSegment,
  formContext: Record<string, any> = {},
  t: (key: string) => string,
): string {
  switch (segment.type) {
    case 'string':
      return segment.value || '';
    case 'year':
      return t('form-design.codeComposition.previewCurrentYear');
    case 'month':
      return t('form-design.codeComposition.previewCurrentMonth');
    case 'day':
      return t('form-design.codeComposition.previewCurrentDay');
    case 'field':
    case 'browse':
      if (segment.sourceField && formContext[segment.sourceField] !== undefined) {
        return String(formContext[segment.sourceField]);
      }
      return segment.sourceField || t('form-design.codeComposition.previewPlaceholder');
    case 'serial': {
      const len = segment.seqLength || 4;
      return '0'.repeat(len > 0 ? len : 4);
    }
    default:
      return '';
  }
}

export function validateReservedNumbersFormat(value: string): boolean {
  if (!value?.trim()) return false;
  return /^\s*\d+(\s*-\s*\d+)?(\s*,\s*\d+(\s*-\s*\d+)?)*\s*$/.test(value);
}

/** 解析选项 label（静态 options） */
function resolveOptionLabel(item: FormItemSchema, value: any): string {
  if (value === null || value === undefined || value === '') return '';
  const options = item.options || [];
  if (Array.isArray(value)) {
    return value
      .map((v) => {
        const opt = options.find((o: any) => String(o.value) === String(v));
        return opt ? String(opt.label ?? opt.value) : String(v);
      })
      .join(',');
  }
  const opt = options.find((o: any) => String(o.value) === String(value));
  return opt ? String(opt.label ?? opt.value) : String(value);
}

/** 构建后端 field_labels：字段名 -> 当前选中值的显示 label */
export function buildFieldLabelsMap(
  items: FormItemSchema[] = [],
  formData: Record<string, any> = {},
): Record<string, string> {
  const result: Record<string, string> = {};
  const fields = collectFormFieldsFromItems(items);

  for (const f of fields) {
    const item = findFormItemByField(items, f.field);
    if (!item || formData[f.field] === undefined) continue;
    if (['select', 'radio', 'checkbox', 'transfer'].includes(item.type)) {
      const label = resolveOptionLabel(item, formData[f.field]);
      if (label) result[f.field] = label;
    }
    if (item.type === 'cascader' && formData[f.field] !== undefined) {
      const val = formData[f.field];
      if (Array.isArray(val)) {
        result[f.field] = val.map(String).join('/');
      } else if (val !== null && val !== '') {
        result[f.field] = String(val);
      }
    }
  }
  return result;
}

/** 获取字段段的可选值（用于预留编号配置） */
export function getFieldSegmentValueOptions(
  items: FormItemSchema[],
  sourceField?: string,
): { label: string; value: string }[] {
  if (!sourceField) return [];
  const item = findFormItemByField(items, sourceField);
  if (!item) return [];
  if (item.options?.length) {
    return item.options.map((opt: any) => ({
      value: String(opt.value ?? opt.label ?? ''),
      label: String(opt.label ?? opt.value ?? ''),
    }));
  }
  return [];
}

export async function loadFieldOptionsForAlias(
  item: FormItemSchema | null,
): Promise<{ key: string; label: string }[]> {
  if (!item) return [];

  if (item.options?.length) {
    return item.options.map((opt: any) => ({
      key: String(opt.value ?? opt.label ?? ''),
      label: String(opt.label ?? opt.value ?? ''),
    }));
  }

  if (item.dataSource?.type === 'dict' && item.dataSource.dictCode) {
    try {
      const { getDictItemByCodeApi } = await import('#/api/core/dict');
      const dictItems = await getDictItemByCodeApi(item.dataSource.dictCode);
      return (dictItems || []).map((d: any) => ({
        key: String(d.value ?? d.label ?? ''),
        label: String(d.label ?? d.value ?? ''),
      }));
    } catch {
      return [];
    }
  }

  return [];
}
