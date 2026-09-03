/**
 * 将选择器/多选字段值解析为 ID 列表。
 * 兼容：真实数组、json/jsonb 列、varchar/text 列存的 JSON 字符串。
 */
export function parseListLikeValue(val: unknown): string[] {
  if (val === null || val === undefined || val === '') {
    return [];
  }

  if (Array.isArray(val)) {
    return val.map(String).filter((v) => v !== '');
  }

  if (typeof val === 'string') {
    const trimmed = val.trim();
    if (!trimmed) return [];

    if (trimmed.startsWith('[')) {
      try {
        const parsed = JSON.parse(trimmed);
        if (Array.isArray(parsed)) {
          return parsed.map(String).filter((v) => v !== '');
        }
      } catch {
        // 非合法 JSON，按单值处理
      }
    }

    return [trimmed];
  }

  return [String(val)];
}

/** 将原始值规范为选择器 modelValue 形态 */
export function normalizeSelectorModelValue(
  val: unknown,
  multiple: boolean,
): string | string[] | null {
  const ids = parseListLikeValue(val);

  if (ids.length === 0) {
    return multiple ? [] : null;
  }

  return multiple ? ids : (ids[0] ?? null);
}

/** 判断原始值是否为 JSON 字符串形式的多选值，需要规范化为数组 */
export function isJsonStringListValue(val: unknown): boolean {
  return (
    typeof val === 'string' &&
    val.trim().startsWith('[') &&
    parseListLikeValue(val).length > 0
  );
}
