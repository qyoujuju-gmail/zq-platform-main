import { parseListLikeValue } from '#/components/zq-form/shared/parseListLikeValue';

import type {
  TransferConfig,
  TransferDataItem,
  TransferKey,
  TransferPropAliases,
} from '#/components/zq-form/transfer/types';

const DEFAULT_ALIASES: Required<TransferPropAliases> = {
  key: 'value',
  label: 'label',
  disabled: 'disabled',
};

/** 将 select/checkbox 风格 options 转为 ElTransfer data */
export function buildTransferData(
  options: Array<Record<string, any>> = [],
  propAliases?: TransferPropAliases,
): TransferDataItem[] {
  const aliases = { ...DEFAULT_ALIASES, ...propAliases };
  return options
    .filter(
      (opt) =>
        opt[aliases.key] !== undefined &&
        opt[aliases.key] !== null &&
        opt[aliases.key] !== '',
    )
    .map((opt) => ({
      key: String(opt[aliases.key]),
      label: String(opt[aliases.label] ?? opt[aliases.key] ?? ''),
      disabled: !!opt[aliases.disabled],
    }));
}

/** 规范化穿梭框值为 key 数组 */
export function normalizeTransferKeys(value: unknown): TransferKey[] {
  return parseListLikeValue(value);
}

/** 根据 data 解析已选 key 对应的 label 列表 */
export function resolveTransferLabels(
  keys: unknown,
  data: TransferDataItem[] = [],
): string[] {
  const normalized = normalizeTransferKeys(keys);
  if (normalized.length === 0) return [];

  const labelMap = new Map<string, string>();
  for (const item of data) {
    labelMap.set(String(item.key), item.label);
  }

  return normalized.map((key) => labelMap.get(String(key)) ?? String(key));
}

export interface TransferSelectionValidation {
  valid: boolean;
  message?: string;
}

/** 校验最少/最多选中数量 */
export function validateTransferSelection(
  keys: unknown,
  config?: TransferConfig,
): TransferSelectionValidation {
  if (!config) return { valid: true };

  const count = normalizeTransferKeys(keys).length;
  const { minSelected, maxSelected } = config;

  if (minSelected !== undefined && count < minSelected) {
    return {
      valid: false,
      message: `min:${minSelected}`,
    };
  }

  if (maxSelected !== undefined && count > maxSelected) {
    return {
      valid: false,
      message: `max:${maxSelected}`,
    };
  }

  return { valid: true };
}

/** 补全 transfer 组件缺失的配置项（兼容旧数据） */
export function ensureTransferItem(item: Record<string, any> | null | undefined) {
  if (!item || item.type !== 'transfer') return item;
  if (!item.transferConfig) item.transferConfig = {};
  if (!item.props) item.props = {};
  if (!Array.isArray(item.props.titles) || item.props.titles.length < 2) {
    item.props.titles = ['', ''];
  }
  if (!item.props.propAliases) {
    item.props.propAliases = {
      key: 'value',
      label: 'label',
      disabled: 'disabled',
    };
  }
  if (item.props.panelHeight === undefined) {
    item.props.panelHeight = 300;
  }
  return item;
}
