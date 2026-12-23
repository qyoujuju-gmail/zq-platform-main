import { router } from '#/router';

const FOLDER_SENTINEL = '__folder__';

/**
 * 在新标签页打开当前编辑器的「专注模式」：无侧栏、无多文件页签。
 * 使用 vue-router.resolve，兼容 history / hash 与 VITE_BASE。
 */
export function openEditorFocusPage(): void {
  if (typeof window === 'undefined') return;

  const route = router.currentRoute.value;
  const id = String(route.params.id ?? '');
  if (!id || id === FOLDER_SENTINEL) return;
  if (!route.name) return;

  const query: Record<string, string> = {};
  for (const [key, raw] of Object.entries(route.query)) {
    if (key === 'rootId' || key === 'rootName' || key === 'focus') continue;
    if (raw == null || raw === '') continue;
    const value = Array.isArray(raw) ? raw[0] : raw;
    if (value == null || value === '') continue;
    query[key] = String(value);
  }
  query.focus = '1';

  const { href } = router.resolve({
    name: route.name,
    params: { ...route.params },
    query,
  });
  window.open(href, '_blank');
}

export function isEditorFocusQuery(value: unknown): boolean {
  if (Array.isArray(value)) return String(value[0] || '') === '1';
  return String(value ?? '') === '1';
}
