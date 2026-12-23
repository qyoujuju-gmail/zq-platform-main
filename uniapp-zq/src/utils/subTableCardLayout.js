/** 子表卡片每行数量（移动端固定单列） */
export function getSubTableCardsPerRow() {
  return 1
}

/** 子表卡片是否可折叠 */
export function isSubTableCardCollapsible(props = {}) {
  return !!props.cardCollapsible
}

/** 子表卡片默认是否折叠 */
export function isSubTableCardDefaultCollapsed(props = {}) {
  return !!props.cardDefaultCollapsed
}
