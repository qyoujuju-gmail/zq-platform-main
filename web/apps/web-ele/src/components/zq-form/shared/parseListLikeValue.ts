/**
 * 将选择器/多选字段值解析为列表，尽量保留原始元素类型。
 * 兼容：真实数组、json/jsonb 列、varchar/text 列存的 JSON 字符串。
 * 用于 select 等选项 value 可能是 number 的场景。
 */
export function parseListLikeRawValue(val: unknown): unknown[] {
  if (val === null || val === undefined || val === '') {
    return [];
  }

  if (Array.isArray(val)) {
    return val;
  }

  if (typeof val === 'string') {
    const trimmed = val.trim();
    if (!trimmed) return [];

    if (trimmed.startsWith('[')) {
      try {
        const parsed = JSON.parse(trimmed);
        if (Array.isArray(parsed)) {
          return parsed;
        }
      } catch {
        // 非合法 JSON，按单值处理
      }
    }

    return [trimmed];
  }

  return [val];
}

/**
 * 将选择器/多选字段值解析为 ID 列表（统一转为 string）。
 * 兼容：真实数组、json/jsonb 列、varchar/text 列存的 JSON 字符串。
 */
export function parseListLikeValue(val: unknown): string[] {
  return parseListLikeRawValue(val)
    .map((v) => (v == null ? '' : String(v)))
    .filter((v) => v !== '');
}

/** 将原始值规范为选择器 modelValue 形态（ID 场景，统一 string） */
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

/**
 * 将原始值规范为 select / tree-select 等 modelValue 形态。
 * 多选返回数组；单选保留原类型（避免 number 选项被转成 string 导致无法回显）。
 */
export function normalizeSelectModelValue(
  val: unknown,
  multiple: boolean,
): unknown {
  if (!multiple) {
    if (Array.isArray(val)) {
      return val.length > 0 ? val[0] : null;
    }
    if (typeof val === 'string' && val.trim().startsWith('[')) {
      const parsed = parseListLikeRawValue(val);
      return parsed.length > 0 ? parsed[0] : null;
    }
    if (val === undefined || val === '') {
      return null;
    }
    return val;
  }

  return parseListLikeRawValue(val);
}

/** 判断原始值是否为 JSON 字符串形式的多选值，需要规范化为数组 */
export function isJsonStringListValue(val: unknown): boolean {
  return (
    typeof val === 'string' &&
    val.trim().startsWith('[') &&
    parseListLikeRawValue(val).length > 0
  );
}
