import type { FormViewKanbanCardFieldProps } from '#/views/online-dev/form-manager/views/types';

import { generateDisplayField } from '#/views/online-dev/form-manager/utils/list-field-display';
import { resolveTagElProps } from '#/views/online-dev/form-manager/utils/list-column-field-props';

export interface FieldMetaOption {
  label: string;
  value: any;
  tagType?: string;
  color?: string;
}

export interface FormFieldDisplayView {
  text: string;
  asTag: boolean;
  tagType?: 'danger' | 'info' | 'primary' | 'success' | 'warning';
  tagEffect: 'dark' | 'light' | 'plain';
  tagRound: boolean;
  color?: string;
  showAvatar: boolean;
  avatarUserId?: string;
}

function formatCardValue(value: any, formatter?: string): string {
  if (value == null || value === '') return '';
  switch (formatter) {
    case 'date': {
      const date = new Date(value);
      return Number.isNaN(date.getTime())
        ? String(value)
        : date.toLocaleDateString('zh-CN');
    }
    case 'datetime': {
      const date = new Date(value);
      return Number.isNaN(date.getTime())
        ? String(value)
        : date.toLocaleString('zh-CN');
    }
    case 'money': {
      const num = Number(value);
      return Number.isNaN(num)
        ? String(value)
        : `¥${num.toLocaleString('zh-CN', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2,
          })}`;
    }
    case 'number': {
      const n = Number(value);
      return Number.isNaN(n) ? String(value) : n.toLocaleString('zh-CN');
    }
    case 'percent': {
      const pct = Number(value);
      return Number.isNaN(pct) ? String(value) : `${(pct * 100).toFixed(2)}%`;
    }
    default:
      return String(value);
  }
}

export function resolveFieldDisplayName(
  row: Record<string, any>,
  field: string,
  fieldProps?: FormViewKanbanCardFieldProps,
): string {
  const displayField = fieldProps?.displayField || generateDisplayField(field);
  if (
    row[displayField] !== undefined &&
    row[displayField] !== null &&
    row[displayField] !== ''
  ) {
    return String(row[displayField]);
  }

  const labelField = `${field}_label`;
  if (row[labelField] !== undefined && row[labelField] !== null && row[labelField] !== '') {
    return String(row[labelField]);
  }

  const nameField = generateDisplayField(field);
  if (
    nameField !== displayField &&
    row[nameField] !== undefined &&
    row[nameField] !== null &&
    row[nameField] !== ''
  ) {
    return String(row[nameField]);
  }

  return '';
}

function getEffectiveTagOptions(
  fieldProps?: FormViewKanbanCardFieldProps,
  metaOptions?: FieldMetaOption[],
): FieldMetaOption[] {
  if (fieldProps?.options?.length) {
    return fieldProps.options;
  }
  return Array.isArray(metaOptions) ? metaOptions : [];
}

function getOptionColor(
  value: any,
  fieldProps?: FormViewKanbanCardFieldProps,
  metaOptions?: FieldMetaOption[],
): string | undefined {
  const options = getEffectiveTagOptions(fieldProps, metaOptions);
  if (!options.length) return undefined;
  const option = options.find(
    (item) => String(item?.value ?? item?.key) === String(value),
  );
  return option?.color;
}

function getOptionTagType(
  value: any,
  fieldProps?: FormViewKanbanCardFieldProps,
  metaOptions?: FieldMetaOption[],
): 'danger' | 'info' | 'primary' | 'success' | 'warning' | undefined {
  const options = getEffectiveTagOptions(fieldProps, metaOptions);
  if (!options.length) return undefined;
  const option = options.find(
    (item) => String(item?.value ?? item?.key) === String(value),
  );
  const tagType = option?.tagType;
  if (
    tagType === 'success' ||
    tagType === 'warning' ||
    tagType === 'info' ||
    tagType === 'danger' ||
    tagType === 'primary'
  ) {
    return tagType;
  }
  return undefined;
}

function getFieldOptionLabel(
  value: any,
  fieldProps?: FormViewKanbanCardFieldProps,
  metaOptions?: FieldMetaOption[],
): string {
  const options = getEffectiveTagOptions(fieldProps, metaOptions);
  if (!options.length) return String(value ?? '');
  const option = options.find(
    (item) => String(item?.value ?? item?.key) === String(value),
  );
  return String(option?.label ?? value ?? '');
}

function formatSingleValue(
  field: string,
  value: any,
  fieldProps?: FormViewKanbanCardFieldProps,
  metaOptions?: FieldMetaOption[],
  translate?: (key: string) => string,
): string {
  if (value === null || value === undefined || value === '') return '';
  const hasOptions = getEffectiveTagOptions(fieldProps, metaOptions).length > 0;

  let text = '';
  if (hasOptions) {
    text = getFieldOptionLabel(value, fieldProps, metaOptions);
  } else if (typeof value === 'boolean') {
    text = translate
      ? value
        ? translate('common.yes')
        : translate('common.no')
      : value
        ? 'Yes'
        : 'No';
  } else if (fieldProps?.formatter && fieldProps.formatter !== 'none') {
    text = formatCardValue(value, fieldProps.formatter);
  } else {
    text = String(value);
  }
  return text;
}

export function formatFormFieldText(
  row: Record<string, any>,
  field: string,
  fieldProps?: FormViewKanbanCardFieldProps,
  metaOptions?: FieldMetaOption[],
  translate?: (key: string) => string,
): string {
  if (!field) return '';

  const displayName = resolveFieldDisplayName(row, field, fieldProps);
  if (displayName) {
    return `${fieldProps?.prefix || ''}${displayName}${fieldProps?.suffix || ''}`;
  }

  const value = row[field];
  if (value === null || value === undefined || value === '') return '';

  let text = '';
  if (Array.isArray(value)) {
    text = value
      .map((item) => formatSingleValue(field, item, fieldProps, metaOptions, translate))
      .filter(Boolean)
      .join('、');
  } else {
    text = formatSingleValue(field, value, fieldProps, metaOptions, translate);
  }

  if (!text) return '';
  return `${fieldProps?.prefix || ''}${text}${fieldProps?.suffix || ''}`;
}

export function buildFormFieldDisplayView(
  row: Record<string, any>,
  field: string,
  options?: {
    fieldProps?: FormViewKanbanCardFieldProps;
    metaOptions?: FieldMetaOption[];
    isUserSelector?: boolean;
    translate?: (key: string) => string;
  },
): FormFieldDisplayView {
  const fieldProps = options?.fieldProps;
  const { effect: tagEffect, round: tagRound } = resolveTagElProps(fieldProps);
  const raw = row[field];
  const firstValue = Array.isArray(raw) ? raw[0] : raw;
  const asTag = fieldProps?.showAsTag === true;
  const text = formatFormFieldText(
    row,
    field,
    fieldProps,
    options?.metaOptions,
    options?.translate,
  );
  const showAvatar =
    !!options?.isUserSelector &&
    fieldProps?.showAsAvatar !== false &&
    raw !== null &&
    raw !== undefined &&
    raw !== '';

  return {
    text,
    asTag,
    tagEffect,
    tagRound,
    tagType: asTag ? getOptionTagType(firstValue, fieldProps, options?.metaOptions) : undefined,
    color: asTag ? getOptionColor(firstValue, fieldProps, options?.metaOptions) : undefined,
    showAvatar,
    avatarUserId: showAvatar ? String(Array.isArray(raw) ? raw[0] : raw) : undefined,
  };
}
