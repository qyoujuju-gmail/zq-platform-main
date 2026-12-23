import { ref, watch } from 'vue'

import { adapterResolveUrl } from '../../adapter'
import { isRelativeAssetPath } from '../../shared/markdown-assets'

/**
 * Resolve editor asset URLs for <img>/<video>/diagram thumbnails:
 * - zq-file: / relative → MarkAssetAdapter.resolveUrl
 * - http(s) / data / blob → passthrough
 */
export function useResolvedSrc(getRawUrl: () => string) {
  const renderUrl = ref('')
  let resolveGen = 0

  async function resolve(raw: string) {
    const gen = ++resolveGen
    const src = (raw || '').trim()
    if (!src) {
      renderUrl.value = ''
      return
    }

    if (
      src.startsWith('http://') ||
      src.startsWith('https://') ||
      src.startsWith('data:') ||
      src.startsWith('blob:')
    ) {
      renderUrl.value = src
      return
    }

    if (
      src.startsWith('zq-file:') ||
      src.startsWith('zqfile:') ||
      isRelativeAssetPath(src)
    ) {
      try {
        const url = await adapterResolveUrl(src)
        if (gen !== resolveGen) return
        renderUrl.value = url || ''
      } catch {
        if (gen !== resolveGen) return
        renderUrl.value = ''
      }
      return
    }

    // local-asset / absolute path / other — leave as-is for desktop hosts
    renderUrl.value = src
  }

  watch(
    () => getRawUrl(),
    (url) => {
      void resolve(url || '')
    },
    { immediate: true },
  )

  return { renderUrl, resolve }
}
