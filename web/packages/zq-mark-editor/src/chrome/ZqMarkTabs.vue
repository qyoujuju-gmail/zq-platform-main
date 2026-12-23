<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'

import { FileText, X } from '../icons'
import { $t } from '../i18n/t'

export type MarkDocTab = {
  id: string
  /** Tab label */
  title: string
  /** Optional icon URL (e.g. file-type svg); falls back to FileText */
  icon?: string
  dirty?: boolean
  closable?: boolean
}

const props = withDefaults(
  defineProps<{
    tabs: MarkDocTab[]
    activeId?: string
  }>(),
  {
    activeId: undefined,
  },
)

const emit = defineEmits<{
  select: [id: string]
  close: [id: string]
}>()

const scrollerRef = ref<HTMLElement | null>(null)

async function scrollActiveIntoView() {
  await nextTick()
  const root = scrollerRef.value
  if (!root || !props.activeId) return
  const escaped =
    typeof CSS !== 'undefined' && typeof CSS.escape === 'function'
      ? CSS.escape(props.activeId)
      : props.activeId
  const el = root.querySelector(
    `[data-zq-mark-tab-id="${escaped}"]`,
  ) as HTMLElement | null
  el?.scrollIntoView?.({ block: 'nearest', inline: 'nearest' })
}

watch(
  () => [props.activeId, props.tabs.length] as const,
  () => {
    void scrollActiveIntoView()
  },
  { immediate: true },
)

function onTabClick(id: string) {
  if (id === props.activeId) return
  emit('select', id)
}

function onCloseClick(e: MouseEvent, id: string) {
  e.stopPropagation()
  emit('close', id)
}

function onTabAuxClick(e: MouseEvent, id: string) {
  if (e.button === 1) {
    e.preventDefault()
    emit('close', id)
  }
}
</script>

<template>
  <div class="zq-mark-tabs">
    <div ref="scrollerRef" class="zq-mark-tabs__scroller">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        type="button"
        class="zq-mark-tabs__item"
        :class="{ 'is-active': tab.id === activeId }"
        :data-zq-mark-tab-id="tab.id"
        :title="tab.title"
        @click="onTabClick(tab.id)"
        @auxclick="onTabAuxClick($event, tab.id)"
      >
        <img
          v-if="tab.icon"
          :src="tab.icon"
          class="zq-mark-tabs__icon-img"
          alt=""
        />
        <FileText v-else :size="14" class="zq-mark-tabs__icon" />
        <span class="zq-mark-tabs__title">{{ tab.title }}</span>
        <span
          v-if="tab.dirty"
          class="zq-mark-tabs__dirty"
          :title="$t('tabs.dirty')"
        />
        <span
          v-if="tab.closable !== false"
          class="zq-mark-tabs__close"
          :class="{ 'is-visible': tab.id === activeId || tab.dirty }"
          :title="$t('tabs.close')"
          @click="onCloseClick($event, tab.id)"
        >
          <X :size="12" />
        </span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.zq-mark-tabs {
  display: flex;
  align-items: center;
  height: 100%;
  min-height: 36px;
  flex-shrink: 0;
  background: transparent;
}

.zq-mark-tabs__scroller {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  flex: 1;
  height: 100%;
  padding: 0 8px;
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: thin;
}

.zq-mark-tabs__item {
  position: relative;
  display: flex;
  max-width: 200px;
  height: 32px;
  flex-shrink: 0;
  align-items: center;
  gap: 6px;
  padding: 0 10px;
  border: 1px solid transparent;
  border-radius: 8px;
  /* background: var(--bg-hover, rgba(0, 0, 0, 0.04)); */
  color: var(--text-secondary, #3a3a3c);
  cursor: pointer;
  text-align: left;
  transition:
    background 0.15s ease,
    border-color 0.15s ease,
    box-shadow 0.15s ease,
    color 0.15s ease,
    transform 0.15s ease;
}

.zq-mark-tabs__item:hover {
  background: var(--bg-active, rgba(0, 0, 0, 0.07));
  color: var(--text-primary, #1d1d1f);
}

.zq-mark-tabs__item.is-active {
  background: var(--bg-editor, #fff);
  border-color: var(--border-color, rgba(0, 0, 0, 0.08));
  color: var(--text-primary, #1d1d1f);
  box-shadow:
    0 1px 2px rgba(0, 0, 0, 0.04),
    0 2px 8px rgba(0, 0, 0, 0.06);
}

html.dark .zq-mark-tabs__item.is-active,
.dark .zq-mark-tabs__item.is-active,
[data-theme='dark'] .zq-mark-tabs__item.is-active {
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.35);
}

.zq-mark-tabs__icon {
  flex-shrink: 0;
  opacity: 0.7;
}

.zq-mark-tabs__item.is-active .zq-mark-tabs__icon {
  opacity: 1;
}

.zq-mark-tabs__icon-img {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  object-fit: contain;
}

.zq-mark-tabs__title {
  min-width: 0;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12px;
  line-height: 1.2;
}

.zq-mark-tabs__dirty {
  width: 6px;
  height: 6px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--el-color-warning, #e6a23c);
}

.zq-mark-tabs__close {
  display: inline-flex;
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  opacity: 0;
  color: inherit;
}

.zq-mark-tabs__item:hover .zq-mark-tabs__close,
.zq-mark-tabs__close.is-visible {
  opacity: 0.7;
}

.zq-mark-tabs__close:hover {
  background: var(--bg-hover, rgba(0, 0, 0, 0.08));
  opacity: 1 !important;
}
</style>
