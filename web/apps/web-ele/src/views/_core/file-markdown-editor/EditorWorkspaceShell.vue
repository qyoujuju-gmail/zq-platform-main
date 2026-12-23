<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useSlots } from 'vue';

import { Maximize2, Menu } from '@vben/icons';
import { $t } from '@vben/locales';

import { ZqMarkTabs, type MarkDocTab } from '@zq/mark-editor';
import '@zq/mark-editor/style';

import EditorSideSplitter from './EditorSideSplitter.vue';
import MdFileTree, {
  type EditorTreeVariant,
  type MdTreeDeletedPayload,
  type MdTreeSelectPayload,
} from './MdFileTree.vue';
import { openEditorFocusPage } from './openEditorFocusPage';
import { useEditorFileTreeWidth } from './useEditorFileTreeWidth';

const slots = useSlots();

const props = withDefaults(
  defineProps<{
    /** 编辑器类型：决定树过滤与宽度存储 key */
    variant: EditorTreeVariant;
    /** 专注模式：隐藏侧栏与页签 */
    focusMode?: boolean;
    /** 是否显示侧栏（表单附件等场景可关） */
    showSidebar?: boolean;
    /**
     * 是否显示顶栏（页签 / 全屏 / 菜单）。
     * Markdown 可关掉，改用 ZqMarkDocument 自带 chrome，并通过 #tabbar-actions 放全屏按钮。
     */
    showHeader?: boolean;
    /** 是否显示全屏按钮（专注页自身不再显示） */
    showFocusButton?: boolean;
    treeMountReady?: boolean;
    treeRootId?: string;
    treeRootName?: string;
    activeFileId?: string;
    activeParentId?: null | string;
    tabs?: MarkDocTab[];
    activeTabId?: string;
    /** 菜单按钮 title */
    menuTitle?: string;
  }>(),
  {
    focusMode: false,
    showSidebar: true,
    showHeader: true,
    showFocusButton: true,
    treeMountReady: true,
    treeRootId: undefined,
    treeRootName: undefined,
    activeFileId: undefined,
    activeParentId: undefined,
    tabs: () => [],
    activeTabId: undefined,
    menuTitle: '',
  },
);

const emit = defineEmits<{
  select: [payload: MdTreeSelectPayload];
  deleted: [payload: MdTreeDeletedPayload];
  tabSelect: [id: string];
  tabClose: [id: string];
}>();

const chromeMenuOpen = ref(false);

const {
  treeWidth,
  treeCollapsed,
  treeResizing,
  startTreeResize,
  toggleTreeCollapsed,
} = useEditorFileTreeWidth(
  props.variant === 'office'
    ? {
        collapsedKey: 'zq-office-editor-file-tree-collapsed',
        defaultCollapsed: true,
      }
    : props.variant === 'all'
      ? {
          widthKey: 'zq-workspace-preview-file-tree-width',
          collapsedKey: 'zq-workspace-preview-file-tree-collapsed',
          defaultCollapsed: false,
        }
      : undefined,
);

const docClass = computed(() => {
  if (props.variant === 'code') return 'zq-code-doc';
  if (props.variant === 'office') return 'zq-office-doc';
  if (props.variant === 'all') return 'zq-workspace-preview';
  return 'zq-mark-workspace';
});

const sidebarVisible = computed(
  () => props.showSidebar && !props.focusMode,
);

const tabsVisible = computed(
  () => !props.focusMode && (props.tabs?.length ?? 0) > 0,
);

const focusButtonVisible = computed(
  () => props.showFocusButton && !props.focusMode,
);

const showMenuButton = computed(() => props.showHeader);

/** 专注模式不要顶栏；其余无页签 / 全屏 / 菜单时也不渲染空顶栏 */
const headerVisible = computed(() => {
  if (props.focusMode || !props.showHeader) return false;
  return (
    tabsVisible.value ||
    focusButtonVisible.value ||
    (showMenuButton.value && !!slots.menu)
  );
});

function closeChromeMenu() {
  chromeMenuOpen.value = false;
}

function toggleChromeMenu() {
  chromeMenuOpen.value = !chromeMenuOpen.value;
}

function handleFocusClick() {
  closeChromeMenu();
  openEditorFocusPage();
}

function onDocClick(e: MouseEvent) {
  const target = e.target as HTMLElement;
  if (target.closest?.('.zq-editor-workspace__chrome-menu')) return;
  closeChromeMenu();
}

onMounted(() => {
  window.addEventListener('click', onDocClick);
});

onBeforeUnmount(() => {
  window.removeEventListener('click', onDocClick);
});

defineExpose({
  closeChromeMenu,
  chromeMenuOpen,
});
</script>

<template>
  <div
    class="zq-editor-workspace flex h-screen w-screen flex-col bg-[var(--el-bg-color)]"
  >
    <div class="relative flex min-h-0 flex-1 overflow-hidden">
      <aside
        v-if="sidebarVisible"
        class="flex shrink-0 flex-col overflow-hidden bg-transparent"
        :class="{ 'pointer-events-none min-w-0 opacity-0': treeCollapsed }"
        :style="{ width: treeCollapsed ? '0px' : `${treeWidth}px` }"
        :aria-hidden="treeCollapsed"
      >
        <MdFileTree
          v-if="treeMountReady"
          :variant="variant"
          :active-file-id="activeFileId"
          :active-parent-id="activeParentId"
          :tree-root-id="treeRootId || undefined"
          :tree-root-name="treeRootName || undefined"
          @select="emit('select', $event)"
          @deleted="emit('deleted', $event)"
        />
        <div
          v-else
          class="flex flex-1 flex-col items-center justify-center gap-2 text-xs text-[var(--el-text-color-secondary)]"
        >
          {{ $t('common.loading') }}...
        </div>
      </aside>

      <EditorSideSplitter
        v-if="sidebarVisible"
        side="left"
        :collapsed="treeCollapsed"
        :resizing="treeResizing"
        @resize-start="startTreeResize"
        @toggle="toggleTreeCollapsed"
      />

      <div
        class="relative flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden"
      >
        <div :class="[docClass, 'flex h-full min-h-0 w-full flex-col']">
          <div v-if="headerVisible" class="zq-editor-workspace__tabbar">
            <ZqMarkTabs
              v-if="tabsVisible"
              class="zq-editor-workspace__tabs"
              :tabs="tabs"
              :active-id="activeTabId"
              @select="emit('tabSelect', $event)"
              @close="emit('tabClose', $event)"
            />
            <div v-else class="zq-editor-workspace__tabbar-spacer" />

            <div class="zq-editor-workspace__chrome-actions">
              <button
                v-if="focusButtonVisible"
                type="button"
                class="zq-editor-workspace__btn"
                :title="$t('file-manager.editorOpenFullscreen')"
                @click.stop="handleFocusClick"
              >
                <Maximize2 class="size-4" />
              </button>

              <div
                v-if="showMenuButton && slots.menu"
                class="zq-editor-workspace__chrome-menu"
              >
                <button
                  type="button"
                  class="zq-editor-workspace__btn"
                  :title="menuTitle || $t('file-manager.editorChromeMenu')"
                  @click.stop="toggleChromeMenu"
                >
                  <Menu class="size-4" />
                </button>

                <div
                  v-if="chromeMenuOpen"
                  class="zq-editor-workspace__chrome-dropdown"
                  @click.stop
                >
                  <slot name="menu" :close="closeChromeMenu" />
                </div>
              </div>

              <slot name="header-end" />
            </div>
          </div>

          <div class="zq-editor-workspace__body min-h-0 flex-1 flex flex-col">
            <slot />
          </div>
        </div>
      </div>
    </div>

    <slot name="footer" />
  </div>
</template>

<style scoped>
.zq-editor-workspace__tabbar {
  /* 高于 Mark 右侧大纲/rail（z-index 5~50），避免菜单按钮被正文盖住 */
  position: relative;
  z-index: 60;
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 4px;
  height: 42px;
  min-height: 42px;
  padding: 0 8px 0 4px;
  background: var(--el-bg-color, #fff);
}

.zq-editor-workspace__tabs {
  flex: 1;
  min-width: 0;
  height: 100%;
}

.zq-editor-workspace__tabs :deep(.zq-mark-tabs) {
  height: 100%;
  border-bottom: none;
}

.zq-editor-workspace__tabbar-spacer {
  flex: 1;
  min-width: 0;
}

.zq-editor-workspace__chrome-actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 2px;
  padding: 0 2px;
}

.zq-editor-workspace__chrome-menu {
  position: relative;
  display: flex;
  flex-shrink: 0;
  align-items: center;
}

.zq-editor-workspace__chrome-dropdown {
  position: absolute;
  right: 0;
  top: calc(100% + 4px);
  z-index: 30;
  min-width: 200px;
  padding: 4px;
  border-radius: 8px;
  border: 1px solid
    var(--border-color, var(--el-border-color-lighter, rgba(0, 0, 0, 0.08)));
  background: var(--bg-editor, var(--el-bg-color, #fff));
  box-shadow: var(--el-box-shadow-light, 0 2px 12px rgba(0, 0, 0, 0.08));
}

.zq-editor-workspace__body {
  overflow: hidden;
}

.zq-editor-workspace__body > :deep(.zq-mark-doc) {
  height: 100%;
  min-height: 0;
}
</style>

<style>
/* 顶栏按钮 / 菜单项：供 Shell 与 MD #tabbar-actions 复用 */
.zq-editor-workspace__btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  padding: 0;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--text-secondary, var(--el-text-color-secondary, #909399));
  cursor: pointer;
}

.zq-editor-workspace__btn:hover:not(:disabled) {
  background: var(--bg-hover, var(--el-fill-color-light, rgba(0, 0, 0, 0.04)));
  color: var(--text-primary, var(--el-text-color-primary, #1d1d1f));
}

.zq-editor-workspace__btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.zq-editor-workspace__chrome-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 8px 10px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--text-primary, var(--el-text-color-primary, #1d1d1f));
  font-size: 13px;
  text-align: left;
  cursor: pointer;
}

.zq-editor-workspace__chrome-item:hover:not(:disabled) {
  background: var(--bg-hover, var(--el-fill-color-light, rgba(0, 0, 0, 0.04)));
}

.zq-editor-workspace__chrome-item:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
</style>
