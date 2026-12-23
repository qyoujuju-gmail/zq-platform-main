import type { MarkAssetAdapter } from './types'
import { noopMarkAssetAdapter } from './types'

/** LIFO stack so multi-tab / multi-doc mounts do not clobber each other */
const adapterStack: MarkAssetAdapter[] = []

export function registerMarkAssetAdapter(adapter: MarkAssetAdapter): () => void {
  const entry = adapter || noopMarkAssetAdapter
  adapterStack.push(entry)
  return () => {
    const idx = adapterStack.lastIndexOf(entry)
    if (idx >= 0) adapterStack.splice(idx, 1)
  }
}

/** @deprecated Prefer registerMarkAssetAdapter; kept for external callers */
export function setMarkAssetAdapter(a: MarkAssetAdapter) {
  adapterStack.length = 0
  if (a && a !== noopMarkAssetAdapter) {
    adapterStack.push(a)
  }
}

export function getMarkAssetAdapter(): MarkAssetAdapter {
  return adapterStack[adapterStack.length - 1] || noopMarkAssetAdapter
}
