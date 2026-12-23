<script setup lang="ts">
import { ChevronLeft, ChevronRight } from '@vben/icons';
import { $t } from '@vben/locales';

withDefaults(
  defineProps<{
    /** 分割线左侧/右侧的面板（决定箭头方向） */
    side?: 'left' | 'right';
    collapsed?: boolean;
    resizing?: boolean;
  }>(),
  {
    side: 'left',
    collapsed: false,
    resizing: false,
  },
);

const emit = defineEmits<{
  resizeStart: [e: MouseEvent];
  toggle: [];
}>();

function onSplitterMouseDown(e: MouseEvent) {
  // 折叠态点击空白处直接展开；展开态走拖拽
  if (e.button !== 0) return;
  emit('resizeStart', e);
}

function onToggleClick(e: MouseEvent) {
  e.preventDefault();
  e.stopPropagation();
  emit('toggle');
}
</script>

<template>
  <div
    class="editor-side-splitter"
    :class="{
      'is-active': resizing,
      'is-collapsed': collapsed,
      'is-side-right': side === 'right',
    }"
    role="separator"
    aria-orientation="vertical"
    @mousedown="onSplitterMouseDown"
  >
    <button
      type="button"
      class="editor-side-splitter__toggle"
      :title="
        collapsed
          ? $t('file-manager.editorExpandPanel')
          : $t('file-manager.editorCollapsePanel')
      "
      @mousedown.stop
      @click="onToggleClick"
    >
      <template v-if="side === 'right'">
        <ChevronRight v-if="!collapsed" class="size-3.5" />
        <ChevronLeft v-else class="size-3.5" />
      </template>
      <template v-else>
        <ChevronLeft v-if="!collapsed" class="size-3.5" />
        <ChevronRight v-else class="size-3.5" />
      </template>
    </button>
  </div>
</template>

<style scoped>
.editor-side-splitter {
  position: relative;
  z-index: 40;
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 6px;
  margin: 0 -2px;
  cursor: col-resize;
  touch-action: none;
}

.editor-side-splitter.is-collapsed {
  z-index: 50;
  width: 10px;
  margin: 0;
  cursor: pointer;
}

.editor-side-splitter::before {
  content: '';
  position: absolute;
  inset: 0;
  width: 1px;
  margin: 0 auto;
  background: transparent;
  transition: background 0.15s ease;
}

.editor-side-splitter:hover::before,
.editor-side-splitter.is-active::before {
  /* background: var(--el-color-primary); */
  opacity: 0.55;
}

.editor-side-splitter__toggle {
  position: absolute;
  top: 50%;
  left: 50%;
  z-index: 10220;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 36px;
  padding: 0;
  border: 1px solid hsl(var(--foreground) / 0.12);
  border-radius: 999px;
  /* 浅色：深色半透明；深色：浅色半透明（随 --foreground 反转） */
  background: hsl(var(--foreground) / 0.55);
  color: hsl(var(--background));
  box-shadow: var(--el-box-shadow-light, 0 1px 4px rgb(0 0 0 / 8%));
  /* 展开：贴在分割线左侧（不居中） */
  transform: translate(calc(-100% - 1px), -50%);
  opacity: 0;
  pointer-events: none;
  cursor: pointer;
  /* 默认偏慢：用于鼠标移出时淡出 */
  transition:
    opacity 0.4s ease,
    color 0.15s ease,
    border-color 0.15s ease,
    background 0.15s ease,
    transform 0.15s ease;
}

/* 折叠：贴在分割线右侧 */
.editor-side-splitter.is-collapsed .editor-side-splitter__toggle {
  transform: translate(1px, -50%);
}

/* 右侧面板时左右对调 */
.editor-side-splitter.is-side-right:not(.is-collapsed) .editor-side-splitter__toggle {
  transform: translate(1px, -50%);
}

.editor-side-splitter.is-side-right.is-collapsed .editor-side-splitter__toggle {
  transform: translate(calc(-100% - 1px), -50%);
}

.editor-side-splitter:hover .editor-side-splitter__toggle,
.editor-side-splitter.is-active .editor-side-splitter__toggle {
  opacity: 1;
  pointer-events: auto;
  /* 出现稍快 */
  transition:
    opacity 0.15s ease,
    color 0.15s ease,
    border-color 0.15s ease,
    background 0.15s ease,
    transform 0.15s ease;
}

.editor-side-splitter__toggle:hover {
  color: hsl(var(--background));
  border-color: hsl(var(--foreground) / 0.2);
  background: hsl(var(--foreground) / 0.72);
}
</style>
