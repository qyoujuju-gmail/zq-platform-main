import {
  computed,
  inject,
  onBeforeUnmount,
  provide,
  unref,
  watch,
  type ComputedRef,
  type InjectionKey,
  type MaybeRef,
} from 'vue'

import type { MarkAssetAdapter } from './types'
import { noopMarkAssetAdapter } from './types'
import { getMarkAssetAdapter, registerMarkAssetAdapter } from './runtime'

export const MARK_ASSET_ADAPTER_KEY: InjectionKey<
  ComputedRef<MarkAssetAdapter>
> = Symbol('mark-asset-adapter')

/**
 * Provide a (possibly reactive) asset adapter.
 * Also registers on the module runtime stack used by non-Vue helpers.
 */
export function provideMarkAssetAdapter(adapter: MaybeRef<MarkAssetAdapter | undefined>) {
  const resolved = computed(() => unref(adapter) || noopMarkAssetAdapter)
  provide(MARK_ASSET_ADAPTER_KEY, resolved)

  let unregister: (() => void) | null = null

  const stop = watch(
    resolved,
    (value) => {
      unregister?.()
      unregister = registerMarkAssetAdapter(value)
    },
    { immediate: true },
  )

  onBeforeUnmount(() => {
    stop()
    unregister?.()
    unregister = null
  })
}

export function useMarkAssetAdapter(): MarkAssetAdapter {
  const injected = inject(MARK_ASSET_ADAPTER_KEY, null)
  if (injected) return injected.value
  return getMarkAssetAdapter() || noopMarkAssetAdapter
}
