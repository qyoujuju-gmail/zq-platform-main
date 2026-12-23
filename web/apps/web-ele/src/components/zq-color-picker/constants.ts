export type ZqElColorPresetKey =
  | 'danger'
  | 'info'
  | 'primary'
  | 'success'
  | 'warning';

export interface ZqElColorPreset {
  key: ZqElColorPresetKey;
  color: string;
  labelKey: string;
}

/** Element Plus 五种语义色（与 Tag type 默认色一致） */
export const ZQ_EL_COLOR_PRESETS: ZqElColorPreset[] = [
  {
    key: 'primary',
    color: '#409EFF',
    labelKey: 'zq-color-picker.presetDefault',
  },
  {
    key: 'success',
    color: '#67C23A',
    labelKey: 'zq-color-picker.presetSuccess',
  },
  {
    key: 'warning',
    color: '#E6A23C',
    labelKey: 'zq-color-picker.presetWarning',
  },
  {
    key: 'info',
    color: '#909399',
    labelKey: 'zq-color-picker.presetInfo',
  },
  {
    key: 'danger',
    color: '#F56C6C',
    labelKey: 'zq-color-picker.presetDanger',
  },
];

export function normalizeColorValue(color?: string): string {
  return String(color || '')
    .trim()
    .toLowerCase();
}

export function isSameColorValue(a?: string, b?: string): boolean {
  return normalizeColorValue(a) === normalizeColorValue(b);
}

export function findMatchingElColorPreset(
  color?: string,
): ZqElColorPreset | undefined {
  const normalized = normalizeColorValue(color);
  if (!normalized) return undefined;
  return ZQ_EL_COLOR_PRESETS.find((item) => isSameColorValue(item.color, normalized));
}
