import dayjs from 'dayjs';
import isoWeek from 'dayjs/plugin/isoWeek';

dayjs.extend(isoWeek);

export type DefaultValueMode = 'index' | 'value';

const DATE_TYPE_VALUE_FORMATS: Record<string, string> = {
  date: 'YYYY-MM-DD',
  datetime: 'YYYY-MM-DD HH:mm:ss',
  month: 'YYYY-MM',
  year: 'YYYY',
  week: 'YYYY-[W]ww',
};

function formatWeekValue(format: string): string {
  const now = dayjs();
  if (format.includes('[W]') || format.includes('ww') || format.includes('WW')) {
    const week = String(now.isoWeek()).padStart(2, '0');
    return format
      .replace(/\[W\]ww/gi, `W${week}`)
      .replace(/\[W\]WW/g, `W${week}`)
      .replace(/\bww\b/gi, week)
      .replace(/\bWW\b/g, week);
  }
  return now.format(format.replace(/\[W\][wW]+/g, `[W]${now.isoWeek()}`));
}

/** 日期/时间组件是否启用了「默认当前时间」（范围类型不支持） */
export function supportsDefaultNow(item?: {
  props?: { defaultNow?: boolean; type?: string };
  type?: string;
}): boolean {
  if (!item?.props?.defaultNow) return false;
  if (item.type === 'time') return true;
  if (item.type !== 'date') return false;
  const dateType = item.props?.type || 'date';
  return !dateType.includes('range');
}

/** 按组件配置生成当前日期/时间的默认值字符串 */
export function resolveDefaultNowValue(item: {
  props?: { defaultNow?: boolean; type?: string; valueFormat?: string };
  type?: string;
}): string | undefined {
  if (!supportsDefaultNow(item)) return undefined;

  if (item.type === 'time') {
    return dayjs().format(item.props?.valueFormat || 'HH:mm:ss');
  }

  const dateType = item.props?.type || 'date';
  const valueFormat =
    item.props?.valueFormat || DATE_TYPE_VALUE_FORMATS[dateType] || 'YYYY-MM-DD';

  if (dateType === 'week') {
    return formatWeekValue(valueFormat);
  }

  return dayjs().format(valueFormat);
}

export const INDEX_DEFAULT_VALUE_TYPES = new Set([
  'checkbox',
  'radio',
  'select',
  'transfer',
]);

export function supportsIndexDefaultValue(type?: string): boolean {
  return !!type && INDEX_DEFAULT_VALUE_TYPES.has(type);
}

export function getDefaultValueMode(item?: {
  defaultValueMode?: DefaultValueMode;
}): DefaultValueMode {
  return item?.defaultValueMode === 'index' ? 'index' : 'value';
}

/** 未显式标记 index 时，根据序号与选项 value 是否一致做兼容推断 */
export function shouldInferIndexMode(
  item: {
    defaultValue?: any;
    defaultValueMode?: DefaultValueMode;
    props?: { multiple?: boolean };
    type?: string;
  },
  options: { value: any }[],
): boolean {
  if (getDefaultValueMode(item) === 'index') return true;
  if (!supportsIndexDefaultValue(item.type) || !options.length) return false;
  if (isMultipleOptionComponent(item)) return false;
  if (
    item.defaultValue === undefined ||
    item.defaultValue === null ||
    item.defaultValue === ''
  ) {
    return false;
  }

  const index = Number(item.defaultValue);
  if (!Number.isInteger(index) || index < 1 || index > options.length) {
    return false;
  }

  const hasValueMatch = options.some(
    (opt) =>
      opt.value === item.defaultValue ||
      String(opt.value) === String(item.defaultValue),
  );
  return !hasValueMatch;
}

function usesIndexDefaultResolution(
  item: {
    defaultValue?: any;
    defaultValueMode?: DefaultValueMode;
    props?: { multiple?: boolean };
    type?: string;
  },
  options: { value: any }[],
): boolean {
  return (
    getDefaultValueMode(item) === 'index' || shouldInferIndexMode(item, options)
  );
}

export function isMultipleOptionComponent(item: {
  props?: { multiple?: boolean };
  type?: string;
}): boolean {
  if (item.type === 'checkbox' || item.type === 'transfer') return true;
  return item.type === 'select' && !!item.props?.multiple;
}

function pickOptionValueByIndex(
  options: { value: any }[],
  index: unknown,
): any | undefined {
  const i = Number(index);
  if (!Number.isFinite(i) || i < 1) return undefined;
  const opt = options[i - 1];
  if (!opt) return undefined;
  return opt.value;
}

/** 将按顺序配置的 defaultValue（1-based）解析为实际选项 value */
export function resolveIndexDefaultValue(
  item: {
    defaultValue?: any;
    props?: { multiple?: boolean };
    type?: string;
  },
  options: { value: any }[],
): any | undefined {
  if (
    item.defaultValue === undefined ||
    item.defaultValue === null ||
    item.defaultValue === ''
  ) {
    return undefined;
  }
  if (!options.length) return undefined;

  if (isMultipleOptionComponent(item)) {
    const indices = Array.isArray(item.defaultValue)
      ? item.defaultValue
      : [item.defaultValue];
    const values = indices
      .map((idx) => pickOptionValueByIndex(options, idx))
      .filter((v) => v !== undefined);
    return values;
  }

  return pickOptionValueByIndex(options, item.defaultValue);
}

/** 解析组件 defaultValue（含按顺序模式） */
export function resolveItemDefaultValue(
  item: {
    defaultValue?: any;
    defaultValueMode?: DefaultValueMode;
    options?: { value: any }[];
    props?: { multiple?: boolean };
    type?: string;
  },
  runtimeOptions?: { value: any }[],
): any | undefined {
  if (
    item.defaultValue === undefined ||
    item.defaultValue === null ||
    item.defaultValue === ''
  ) {
    return undefined;
  }

  const options = runtimeOptions ?? item.options ?? [];
  if (usesIndexDefaultResolution(item, options)) {
    return resolveIndexDefaultValue(item, options);
  }

  if (
    (item.type === 'checkbox' || item.type === 'transfer') &&
    !Array.isArray(item.defaultValue)
  ) {
    return [item.defaultValue];
  }

  return item.defaultValue;
}

/** 写入 formData（新增时字段尚未赋值） */
export function applyItemDefaultValue(
  formData: Record<string, any>,
  item: {
    defaultValue?: any;
    defaultValueMode?: DefaultValueMode;
    field?: string;
    options?: { value: any }[];
    props?: { defaultNow?: boolean; multiple?: boolean; type?: string; valueFormat?: string };
    type?: string;
  },
  runtimeOptions?: { value: any }[],
): boolean {
  if (!item.field) return false;

  const resolved = resolveItemDefaultValue(item, runtimeOptions);
  if (resolved !== undefined) {
    formData[item.field] = resolved;
    return true;
  }

  const nowValue = resolveDefaultNowValue(item);
  if (nowValue !== undefined) {
    formData[item.field] = nowValue;
    return true;
  }

  return false;
}

export function isFieldEmptyForDefault(value: unknown): boolean {
  if (value === undefined || value === null || value === '') return true;
  return Array.isArray(value) && value.length === 0;
}

/** 当前表单值是否仍为「未解析的序号」（误把 1、2 当作选项 value 写入） */
export function isUnresolvedIndexDefaultValue(
  item: {
    defaultValue?: any;
    props?: { multiple?: boolean };
    type?: string;
  },
  currentValue: unknown,
): boolean {
  if (
    item.defaultValue === undefined ||
    item.defaultValue === null ||
    item.defaultValue === ''
  ) {
    return false;
  }

  if (isMultipleOptionComponent(item)) {
    const indices = Array.isArray(item.defaultValue)
      ? item.defaultValue
      : [item.defaultValue];
    const current = Array.isArray(currentValue)
      ? currentValue
      : currentValue === undefined || currentValue === null
        ? []
        : [currentValue];
    if (current.length !== indices.length) return false;
    return current.every((v, i) => Number(v) === Number(indices[i]));
  }

  return Number(currentValue) === Number(item.defaultValue);
}

/** 是否应根据序号配置写入/修正表单值 */
export function shouldResolveIndexDefault(
  item: {
    defaultValue?: any;
    defaultValueMode?: DefaultValueMode;
    props?: { multiple?: boolean };
    type?: string;
  },
  currentValue: unknown,
  options: { value: any }[],
): boolean {
  if (!usesIndexDefaultResolution(item, options)) return false;
  if (!supportsIndexDefaultValue(item.type)) return false;

  if (isFieldEmptyForDefault(currentValue)) return true;
  return isUnresolvedIndexDefaultValue(item, currentValue);
}
