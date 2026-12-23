import { ref } from 'vue'

export type ThemeMode = 'system' | 'light' | 'dark'
export type ResolvedTheme = 'light' | 'dark'

const themeMode = ref<ThemeMode>('system')
/** 供编辑器内组件（如 Mermaid 预览）订阅 */
export const resolvedTheme = ref<ResolvedTheme>('light')

function detectHostTheme(): ResolvedTheme {
  if (typeof document === 'undefined') return 'light'
  const root = document.documentElement
  if (
    root.classList.contains('dark') ||
    root.dataset.theme === 'dark' ||
    root.getAttribute('data-theme') === 'dark'
  ) {
    return 'dark'
  }
  if (typeof window !== 'undefined' && window.matchMedia) {
    return window.matchMedia('(prefers-color-scheme: dark)').matches
      ? 'dark'
      : 'light'
  }
  return 'light'
}

function syncFromHost() {
  resolvedTheme.value = detectHostTheme()
}

export function useTheme() {
  function setThemeMode(mode: ThemeMode) {
    themeMode.value = mode
    if (mode === 'system') {
      syncFromHost()
    } else {
      resolvedTheme.value = mode
    }
  }

  return {
    themeMode,
    resolvedTheme,
    setThemeMode,
  }
}

if (typeof window !== 'undefined') {
  syncFromHost()
  const observer = new MutationObserver(() => syncFromHost())
  observer.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['class', 'data-theme'],
  })
  window
    .matchMedia?.('(prefers-color-scheme: dark)')
    ?.addEventListener('change', () => {
      if (themeMode.value === 'system') syncFromHost()
    })
}
