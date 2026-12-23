/** 将 accept 配置规范为 string[]（兼容历史字符串配置） */
export function normalizeAcceptList(accept) {
  if (accept == null || accept === '') {
    return []
  }
  if (Array.isArray(accept)) {
    return accept.map((item) => String(item).trim()).filter(Boolean)
  }
  if (typeof accept === 'string') {
    return accept
      .split(/[,，;；\s]+/)
      .map((item) => item.trim())
      .filter(Boolean)
  }
  return []
}
