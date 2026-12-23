/** 补齐 zq-collapse 容器 props 默认值 */
export function ensureZqCollapseProps(
  props?: Record<string, any> | null,
): Record<string, any> {
  const next = { ...(props || {}) };
  if (next.title === undefined || next.title === null) {
    next.title = '';
  }
  if (next.defaultExpanded === undefined) {
    next.defaultExpanded = true;
  }
  if (!next.variant) {
    next.variant = 'border';
  }
  if (!next.arrowPosition) {
    next.arrowPosition = 'left';
  }
  return next;
}

/** 是否应默认展开（undefined 视为展开） */
export function isZqCollapseDefaultExpanded(
  props?: Record<string, any> | null,
): boolean {
  return props?.defaultExpanded !== false;
}
