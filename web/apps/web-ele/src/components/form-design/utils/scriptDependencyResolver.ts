/**
 * 解析字段 JS「依赖字段变化」模式下 scriptDeps 的 watch 取值。
 */
export function resolveScriptDependencyWatchValue(
  dep: string,
  modelValue: Record<string, any>,
  rootModel?: Record<string, any>,
): unknown {
  const root = rootModel ?? modelValue;

  if (dep.startsWith('$root.')) {
    return resolveDependencyPath(root, dep.slice(6));
  }

  if (dep.includes('.')) {
    return resolveDependencyPath(root, dep);
  }

  return modelValue[dep];
}

function resolveDependencyPath(
  root: Record<string, any>,
  path: string,
): unknown {
  const dotIndex = path.indexOf('.');
  if (dotIndex === -1) {
    return root[path];
  }

  const subTableField = path.slice(0, dotIndex);
  const childField = path.slice(dotIndex + 1);
  const rows = root[subTableField];

  if (!childField) {
    return rows;
  }

  if (!Array.isArray(rows)) {
    return undefined;
  }

  return rows.map((row) => row?.[childField]);
}

export function resolveScriptDependencyWatchValues(
  deps: string[],
  modelValue: Record<string, any>,
  rootModel?: Record<string, any>,
): unknown[] {
  return deps.map((dep) =>
    resolveScriptDependencyWatchValue(dep, modelValue, rootModel),
  );
}
