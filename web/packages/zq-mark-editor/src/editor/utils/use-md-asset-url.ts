import { inject, ref, watch, type Ref } from 'vue'
import { isRelativeAssetPath } from '../../shared/markdown-assets'
import {
  adapterResolveUrl,
  adapterImportLocalPath,
  getMarkAssetAdapter,
} from '../../adapter'

function isLocalAbsolutePath(s: string): boolean {
  if (!s) return false
  if (
    s.startsWith('local-asset:') ||
    s.startsWith('http:') ||
    s.startsWith('https:') ||
    s.startsWith('data:') ||
    s.startsWith('blob:') ||
    s.startsWith('zq-file:') ||
    s.startsWith('zqfile:')
  ) {
    return false
  }
  if (s.startsWith('file://')) return true
  if (s.startsWith('/') && !s.startsWith('//')) return true
  if (/^[A-Za-z]:[\\/]/.test(s)) return true
  return false
}

export interface UseMdAssetUrlOptions {
  /** 节点 attrs 中的原始 URL */
  getRawUrl: () => string
  /** 解析为 local-asset 后写回节点（如 importLocalPath） */
  onImport?: (url: string, localAssetUrl: string, fileId?: string) => void
}

/**
 * 将 image/video/audio/attachment 的 src/url 解析为可渲染 URL：
 * - 相对路径 → resolveUrl（仅渲染，不写回节点）
 * - 本地绝对路径 → importLocalPath（可选写回节点）
 */
export function useMdAssetUrl(options: UseMdAssetUrlOptions) {
  const mdDocPath = inject<Ref<string | null>>('mdDocPath', ref(null))
  const renderUrl = ref('')
  const resolving = ref(false)
  let importingPath = ''
  let resolveGen = 0

  async function resolveUrl(raw: string) {
    const gen = ++resolveGen

    if (!raw) {
      renderUrl.value = ''
      resolving.value = false
      return
    }

    if (
      raw.startsWith('zq-file:') ||
      raw.startsWith('zqfile:') ||
      isRelativeAssetPath(raw)
    ) {
      const adapter = getMarkAssetAdapter()
      if (adapter.resolveUrl) {
        resolving.value = true
        try {
          const url = await adapterResolveUrl(raw)
          if (gen !== resolveGen) return
          if (url) {
            renderUrl.value = url
            return
          }
        } catch {
          if (gen !== resolveGen) return
        } finally {
          if (gen === resolveGen) resolving.value = false
        }
        // Host can resolve relative / zq-file assets; wait until ready
        if (mdDocPath?.value || raw.startsWith('zq-file:') || raw.startsWith('zqfile:')) {
          renderUrl.value = ''
          return
        }
      }
      renderUrl.value = raw.startsWith('zq-file:') || raw.startsWith('zqfile:') ? '' : raw
      resolving.value = false
      return
    }

    resolving.value = false
    renderUrl.value = raw

    if (isLocalAbsolutePath(raw) && options.onImport) {
      const adapter = getMarkAssetAdapter()
      if (!adapter.importLocalPath) return
      if (importingPath === raw) return
      importingPath = raw
      try {
        const result = await adapterImportLocalPath(raw)
        if (result && importingPath === raw) {
          options.onImport(raw, result.url, result.id)
          renderUrl.value = result.url
        }
      } catch {
        /* ignore */
      } finally {
        if (importingPath === raw) importingPath = ''
      }
    }
  }

  watch(
    () => [options.getRawUrl(), mdDocPath?.value] as const,
    ([url]) => {
      void resolveUrl(url || '')
    },
    { immediate: true },
  )

  return { renderUrl, resolving, resolveUrl }
}
