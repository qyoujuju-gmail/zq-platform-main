import type { FormViewGanttStatusOption } from '#/views/online-dev/form-manager/views/types';

import { resolveColumnOptionsForField, type FormFieldLike } from './list-column-field-props';

export const GANTT_STATUS_DEFAULT_COLORS = [
  '#4e83fd',
  '#36b37e',
  '#ff991f',
  '#8777d9',
  '#f54a45',
  '#00b8d9',
  '#8f959e',
  '#bbbfc4',
];

export function toStatusClassToken(value: string | number | boolean): string {
  const key = String(value);
  let hash = 0;
  for (let i = 0; i < key.length; i += 1) {
    hash = (hash * 31 + key.charCodeAt(i)) >>> 0;
  }
  return hash.toString(36);
}

export function normalizeStatusOptionValue(value: unknown): string {
  if (value === null || value === undefined) return '';
  return String(Array.isArray(value) ? value[0] : value);
}

export function buildStatusOptionsFromFieldOptions(
  options: Array<{ label?: string; value?: any; key?: any; color?: string }>,
  existing: FormViewGanttStatusOption[] = [],
): FormViewGanttStatusOption[] {
  const colorByValue = new Map(
    existing.map((item) => [String(item.value), item.color || '']),
  );
  return options.map((option, index) => {
    const value = String(option?.value ?? option?.key ?? option?.label ?? '');
    const label = String(option?.label ?? option?.value ?? option?.key ?? value);
    return {
      value,
      label,
      color:
        colorByValue.get(value) ||
        option.color ||
        GANTT_STATUS_DEFAULT_COLORS[index % GANTT_STATUS_DEFAULT_COLORS.length],
    };
  });
}

export function buildStatusOptionsFromField(
  field: FormFieldLike | undefined,
  existing: FormViewGanttStatusOption[] = [],
  translate?: (key: string) => string,
): FormViewGanttStatusOption[] {
  const staticOptions = resolveColumnOptionsForField(field || { field: '' }, translate);
  if (staticOptions?.length) {
    return buildStatusOptionsFromFieldOptions(staticOptions, existing);
  }
  return existing;
}

export function mergeStatusOptions(
  incoming: FormViewGanttStatusOption[],
  existing: FormViewGanttStatusOption[] = [],
): FormViewGanttStatusOption[] {
  const colorByValue = new Map(
    existing.map((item) => [String(item.value), item.color || '']),
  );
  const labelByValue = new Map(
    existing.map((item) => [String(item.value), item.label || '']),
  );
  return incoming.map((item, index) => ({
    value: String(item.value),
    label: labelByValue.get(String(item.value)) || item.label || String(item.value),
    color:
      colorByValue.get(String(item.value)) ||
      item.color ||
      GANTT_STATUS_DEFAULT_COLORS[index % GANTT_STATUS_DEFAULT_COLORS.length],
  }));
}

function isSafeCssColor(color: string): boolean {
  const value = color.trim();
  if (!value) return false;
  return (
    /^#([0-9a-fA-F]{3,8})$/.test(value) ||
    /^rgba?\(\s*[\d.%]+\s*,\s*[\d.%]+\s*,\s*[\d.%]+(\s*,\s*[\d.%]+)?\s*\)$/.test(value) ||
    /^hsla?\(\s*[\d.%]+\s*,\s*[\d.%]+%?\s*,\s*[\d.%]+%?(\s*,\s*[\d.%]+)?\s*\)$/.test(value)
  );
}

export function resolveGanttStatusColor(
  statusValue: unknown,
  options: FormViewGanttStatusOption[] | undefined,
): string | undefined {
  const raw = normalizeStatusOptionValue(statusValue);
  if (!raw) return undefined;
  const option = (options || []).find((item) => String(item.value) === raw);
  const color = option?.color?.trim();
  return color && isSafeCssColor(color) ? color : undefined;
}

export function buildGanttStatusColorCss(
  options: FormViewGanttStatusOption[] | undefined,
): string {
  if (!Array.isArray(options) || options.length === 0) return '';
  const lines: string[] = [];
  for (const option of options) {
    const color = option.color?.trim();
    if (!color || !isSafeCssColor(color)) continue;
    const token = toStatusClassToken(option.value);
    lines.push(
      `.zq-frappe-gantt-root .bar-wrapper.bar-status-custom-${token} .bar,
.zq-frappe-gantt-root .bar-wrapper.bar-milestone-custom-${token} .bar {
  fill: color-mix(in srgb, ${color} 28%, transparent);
  stroke: color-mix(in srgb, ${color} 52%, transparent);
}
.zq-frappe-gantt-root .bar-wrapper.bar-status-custom-${token} .bar-progress,
.zq-frappe-gantt-root .bar-wrapper.bar-milestone-custom-${token} .bar-progress {
  fill: ${color};
  stroke: ${color};
}`,
    );
  }
  return lines.join('\n');
}

export function resolveStatusBarCustomClass(
  statusValue: unknown,
  options: FormViewGanttStatusOption[] | undefined,
  milestone: boolean,
): string | undefined {
  const raw = normalizeStatusOptionValue(statusValue);
  if (!raw) return undefined;
  const option = (options || []).find((item) => String(item.value) === raw);
  if (!option?.color?.trim()) return undefined;
  const token = toStatusClassToken(raw);
  return milestone ? `bar-milestone-custom-${token}` : `bar-status-custom-${token}`;
}
