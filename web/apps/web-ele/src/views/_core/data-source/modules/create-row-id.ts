let rowIdSeq = 0;

/** 生成列表行稳定 key（兼容无 crypto.randomUUID 的环境） */
export function createRowId(prefix = 'row'): string {
  if (
    typeof crypto !== 'undefined' &&
    typeof crypto.randomUUID === 'function'
  ) {
    return crypto.randomUUID();
  }
  rowIdSeq += 1;
  return `${prefix}-${Date.now()}-${rowIdSeq}-${Math.random().toString(36).slice(2, 9)}`;
}
