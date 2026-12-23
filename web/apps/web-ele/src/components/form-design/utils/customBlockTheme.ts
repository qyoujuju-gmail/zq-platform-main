export type CustomBlockColorScheme = 'dark' | 'light';

/** 与平台主题一致：以 html.dark 为准（preferences 同步写入） */
export function getAppColorScheme(): CustomBlockColorScheme {
  if (typeof document === 'undefined') return 'light';
  return document.documentElement.classList.contains('dark') ? 'dark' : 'light';
}

export function isAppDarkTheme(): boolean {
  return getAppColorScheme() === 'dark';
}

/**
 * 订阅平台明暗主题变化（html class 上的 dark）。
 * 返回取消订阅函数。
 */
export function subscribeAppThemeChange(
  callback: (scheme: CustomBlockColorScheme) => void,
): () => void {
  if (typeof document === 'undefined' || typeof MutationObserver === 'undefined') {
    return () => {};
  }

  const root = document.documentElement;
  let last = getAppColorScheme();

  const notify = () => {
    const next = getAppColorScheme();
    if (next === last) return;
    last = next;
    callback(next);
  };

  const observer = new MutationObserver(notify);
  observer.observe(root, {
    attributes: true,
    attributeFilter: ['class'],
  });

  // auto 模式：系统配色变化时 preferences 会更新 class；再兜底监听 media
  const media =
    typeof window !== 'undefined'
      ? window.matchMedia?.('(prefers-color-scheme: dark)')
      : undefined;
  const onMediaChange = () => notify();
  media?.addEventListener?.('change', onMediaChange);

  return () => {
    observer.disconnect();
    media?.removeEventListener?.('change', onMediaChange);
  };
}

export function createCustomBlockThemeHelpers() {
  return {
    $isDark: () => isAppDarkTheme(),
    $getColorScheme: () => getAppColorScheme(),
    $onThemeChange: (callback: (scheme: CustomBlockColorScheme) => void) =>
      subscribeAppThemeChange(callback),
  };
}

/** 将当前主题同步到自定义区块宿主 DOM */
export function applyCustomBlockHostTheme(
  el: HTMLElement | null | undefined,
  scheme: CustomBlockColorScheme = getAppColorScheme(),
) {
  if (!el) return;
  el.dataset.colorScheme = scheme;
  el.style.colorScheme = scheme;
  el.classList.toggle('custom-block-host--dark', scheme === 'dark');
  el.classList.toggle('custom-block-host--light', scheme === 'light');
}
