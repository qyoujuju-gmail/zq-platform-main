/**
 * 将选择器/多选字段值解析为 ID 列表。
 * 兼容：真实数组、JSON 字符串、逗号分隔字符串、单值。
 */
export function parseListLikeValue(val) {
  if (val === null || val === undefined || val === '') {
    return []
  }

  if (Array.isArray(val)) {
    return val.map(String).filter((v) => v !== '')
  }

  if (typeof val === 'string') {
    const trimmed = val.trim()
    if (!trimmed) return []

    if (trimmed.startsWith('[')) {
      try {
        const parsed = JSON.parse(trimmed)
        if (Array.isArray(parsed)) {
          return parsed.map(String).filter((v) => v !== '')
        }
      } catch {
        // 非合法 JSON，继续按分隔符处理
      }
    }

    if (trimmed.includes(',')) {
      return trimmed.split(',').map((v) => v.trim()).filter(Boolean)
    }

    return [trimmed]
  }

  return [String(val)]
}
