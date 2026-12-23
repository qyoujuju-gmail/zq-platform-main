<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    visible: boolean
    title?: string
    width?: string
    height?: string
    closeOnOverlay?: boolean
    flush?: boolean
    fullscreen?: boolean
  }>(),
  {
    closeOnOverlay: true,
    flush: false,
    fullscreen: false,
  },
)

const emit = defineEmits<{
  close: []
}>()

function onOverlayClick(e: MouseEvent) {
  if (!props.closeOnOverlay) return
  if ((e.target as HTMLElement).classList.contains('zq-dialog-overlay')) {
    emit('close')
  }
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape') emit('close')
}
</script>

<template>
  <Teleport to="body">
    <Transition name="zq-dialog">
      <div
        v-if="visible"
        class="zq-dialog-overlay"
        @mousedown="onOverlayClick"
        @keydown="onKeydown"
      >
        <div
          class="zq-dialog"
          :class="{
            'zq-dialog--flush': flush,
            'zq-dialog--fullscreen': fullscreen,
          }"
          :style="
            fullscreen
              ? undefined
              : {
                  width: width || '420px',
                  height: height || undefined,
                }
          "
        >
          <div v-if="title || $slots.header || $slots['header-extra']" class="zq-dialog__header">
            <slot name="header">
              <span class="zq-dialog__title">{{ title }}</span>
            </slot>
            <div v-if="$slots['header-extra']" class="zq-dialog__header-extra">
              <slot name="header-extra" />
            </div>
          </div>
          <div class="zq-dialog__body">
            <slot />
          </div>
          <div v-if="$slots.footer" class="zq-dialog__footer">
            <slot name="footer" />
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.zq-dialog-overlay {
  position: fixed;
  inset: 0;
  z-index: 10000;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(2px);
}

.zq-dialog {
  background: var(--bg-editor);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  max-width: calc(100vw - 32px);
  max-height: calc(100vh - 32px);
}

.zq-dialog__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 20px 24px 0;
  flex-shrink: 0;
}

.zq-dialog__title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.zq-dialog__body {
  padding: 16px 24px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.zq-dialog__footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 0 24px 20px;
}

.zq-dialog-enter-active {
  transition: opacity 0.15s ease;
}

.zq-dialog-enter-active .zq-dialog {
  transition: transform 0.15s ease, opacity 0.15s ease;
}

.zq-dialog-leave-active {
  transition: opacity 0.1s ease;
}

.zq-dialog-enter-from {
  opacity: 0;
}

.zq-dialog-enter-from .zq-dialog {
  transform: scale(0.96);
  opacity: 0;
}

.zq-dialog-leave-to {
  opacity: 0;
}

.zq-dialog--flush .zq-dialog__header {
  padding: 10px 16px;
  border-bottom: 1px solid var(--border-color);
}

.zq-dialog--flush .zq-dialog__body {
  padding: 0;
  flex: 1;
  min-height: 0;
  gap: 0;
  position: relative;
}

.zq-dialog--flush .zq-dialog__footer {
  padding: 10px 16px;
  border-top: 1px solid var(--border-color);
}

.zq-dialog__header-extra {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: auto;
}

.zq-dialog--fullscreen {
  width: 100%;
  height: 100%;
  max-width: none;
  max-height: none;
  border-radius: 0;
  border: none;
}
</style>
