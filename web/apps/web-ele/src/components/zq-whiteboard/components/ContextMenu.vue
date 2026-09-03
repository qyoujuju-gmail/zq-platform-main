<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from 'vue';

import { Group as FabricGroup } from 'fabric';
import {
  AlignCenterHorizontal,
  AlignCenterVertical,
  AlignEndHorizontal,
  AlignEndVertical,
  AlignHorizontalSpaceAround,
  AlignStartHorizontal,
  AlignStartVertical,
  AlignVerticalSpaceAround,
  ChevronRight,
} from '@vben/icons';
import { $t } from '@vben/locales';

import { useWhiteboardStore } from '../store/whiteboard-store';

const store = useWhiteboardStore();

const visible = ref(false);
const menuX = ref(0);
const menuY = ref(0);
const hasSelection = ref(false);
const isLocked = ref(false);
const multiSelected = ref(false);
const showLayerSub = ref(false);
const showRotateSub = ref(false);
const isGroup = ref(false);

const menuRef = ref<HTMLElement>();
const isMac = navigator.platform.toUpperCase().includes('MAC');
const modKey = isMac ? '\u2318' : 'Ctrl';

function handleContextMenu(e: MouseEvent) {
  e.preventDefault();
  e.stopPropagation();
  menuX.value = e.clientX;
  menuY.value = e.clientY;
  hasSelection.value = store.selectedObjectCount > 0;
  multiSelected.value = store.selectedObjectCount > 1;

  const canvas = store.getCanvas();
  const active = canvas?.getActiveObject();
  isLocked.value = !!(active && (active as any).lockMovementX);
  isGroup.value = !!(active && active instanceof FabricGroup);

  showLayerSub.value = false;
  showRotateSub.value = false;
  visible.value = true;

  nextTick(() => {
    document.addEventListener('click', closeMenu, { once: true });
  });
}

function closeMenu() {
  visible.value = false;
}

async function handleAction(action: string) {
  closeMenu();
  const canvas = store.getCanvas();
  if (!canvas) return;

  switch (action) {
    case 'copy':
      store.clipboardManager?.copy();
      break;
    case 'cut':
      store.clipboardManager?.cut();
      break;
    case 'paste':
      store.clipboardManager?.paste();
      break;
    case 'duplicate':
      store.clipboardManager?.duplicate();
      break;
    case 'delete':
      store.deleteSelected();
      break;
    case 'selectAll':
      store.selectAll();
      break;
    case 'bringToFront': {
      const active = canvas.getActiveObject();
      if (active) {
        canvas.bringObjectToFront(active);
        canvas.requestRenderAll();
      }
      break;
    }
    case 'sendToBack': {
      const active = canvas.getActiveObject();
      if (active) {
        canvas.sendObjectToBack(active);
        canvas.requestRenderAll();
      }
      break;
    }
    case 'bringForward': {
      const active = canvas.getActiveObject();
      if (active) {
        canvas.bringObjectForward(active);
        canvas.requestRenderAll();
      }
      break;
    }
    case 'sendBackward': {
      const active = canvas.getActiveObject();
      if (active) {
        canvas.sendObjectBackwards(active);
        canvas.requestRenderAll();
      }
      break;
    }
    case 'lock': {
      const active = canvas.getActiveObject();
      if (active) {
        active.set({
          lockMovementX: true,
          lockMovementY: true,
          lockRotation: true,
          lockScalingX: true,
          lockScalingY: true,
          hasControls: false,
        });
        canvas.requestRenderAll();
      }
      break;
    }
    case 'unlock': {
      const active = canvas.getActiveObject();
      if (active) {
        active.set({
          lockMovementX: false,
          lockMovementY: false,
          lockRotation: false,
          lockScalingX: false,
          lockScalingY: false,
          hasControls: true,
        });
        canvas.requestRenderAll();
      }
      break;
    }
    case 'group':
      store.groupSelected();
      break;
    case 'ungroup':
      store.ungroupSelected();
      break;
    case 'copyAsImage':
      store.copyAsImage();
      break;
    case 'copyStyle':
      store.copyStyle();
      break;
    case 'pasteStyle':
      store.pasteStyle();
      break;
    case 'flipH':
      store.flipSelected('horizontal');
      break;
    case 'flipV':
      store.flipSelected('vertical');
      break;
    case 'rotateCW':
      store.rotateSelected(90);
      break;
    case 'rotateCCW':
      store.rotateSelected(-90);
      break;
    case 'rotate180':
      store.rotateSelected(180);
      break;
    case 'alignLeft':
    case 'alignCenter':
    case 'alignRight':
    case 'alignTop':
    case 'alignMiddle':
    case 'alignBottom':
    case 'distributeH':
    case 'distributeV':
      store.alignObjects(action);
      break;
  }
}

let canvasEl: HTMLElement | null = null;

function attachContextMenu() {
  const canvas = store.getCanvas();
  if (canvas) {
    canvasEl = (canvas as any).getSelectionElement?.() || (canvas as any).wrapperEl || null;
    if (canvasEl) {
      canvasEl.addEventListener('contextmenu', handleContextMenu);
    }
  }
}

watch(
  () => store.isCanvasReady,
  (ready) => {
    if (ready) attachContextMenu();
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  if (canvasEl) {
    canvasEl.removeEventListener('contextmenu', handleContextMenu);
    canvasEl = null;
  }
  document.removeEventListener('click', closeMenu);
});
</script>

<template>
  <Teleport to="body">
    <div
      v-if="visible"
      ref="menuRef"
      class="wb-context-menu"
      :style="{ left: `${menuX}px`, top: `${menuY}px` }"
    >
      <template v-if="hasSelection">
        <!-- Copy / Copy as Image / Paste / Duplicate -->
        <button class="wb-context-menu__item" @click="handleAction('copy')">
          <span>{{ $t('whiteboard.menu.copy') }}</span>
          <span class="wb-context-menu__shortcut">{{ modKey }}+C</span>
        </button>
        <button class="wb-context-menu__item" @click="handleAction('copyAsImage')">
          <span>{{ $t('whiteboard.menu.copyAsImage') }}</span>
          <span class="wb-context-menu__shortcut">{{ modKey }}+Shift+C</span>
        </button>
        <button class="wb-context-menu__item" @click="handleAction('paste')">
          <span>{{ $t('whiteboard.menu.paste') }}</span>
          <span class="wb-context-menu__shortcut">{{ modKey }}+V</span>
        </button>
        <button class="wb-context-menu__item" @click="handleAction('duplicate')">
          <span>{{ $t('whiteboard.menu.duplicate') }}</span>
          <span class="wb-context-menu__shortcut">{{ modKey }}+D</span>
        </button>
        <div class="wb-context-menu__divider" />

        <!-- Layer submenu -->
        <div class="wb-context-menu__item wb-context-menu__item--sub" @mouseenter="showLayerSub = true" @mouseleave="showLayerSub = false">
          <span>{{ $t('whiteboard.menu.layer') }}</span>
          <ChevronRight class="wb-context-menu__sub-arrow" />
          <div v-if="showLayerSub" class="wb-context-menu__submenu">
            <button class="wb-context-menu__item" @click="handleAction('bringToFront')">
              <span>{{ $t('whiteboard.menu.bringToFront') }}</span>
            </button>
            <button class="wb-context-menu__item" @click="handleAction('sendToBack')">
              <span>{{ $t('whiteboard.menu.sendToBack') }}</span>
            </button>
            <button class="wb-context-menu__item" @click="handleAction('bringForward')">
              <span>{{ $t('whiteboard.menu.bringForward') }}</span>
            </button>
            <button class="wb-context-menu__item" @click="handleAction('sendBackward')">
              <span>{{ $t('whiteboard.menu.sendBackward') }}</span>
            </button>
          </div>
        </div>
        <div class="wb-context-menu__divider" />

        <!-- Copy/Paste style -->
        <button class="wb-context-menu__item" @click="handleAction('copyStyle')">
          <span>{{ $t('whiteboard.menu.copyStyle') }}</span>
          <span class="wb-context-menu__shortcut">{{ modKey }}+{{ isMac ? '\u2325' : 'Alt' }}+C</span>
        </button>
        <button
          class="wb-context-menu__item"
          :class="{ 'wb-context-menu__item--disabled': !store.hasCopiedStyle() }"
          @click="store.hasCopiedStyle() && handleAction('pasteStyle')"
        >
          <span>{{ $t('whiteboard.menu.pasteStyle') }}</span>
          <span class="wb-context-menu__shortcut">{{ modKey }}+{{ isMac ? '\u2325' : 'Alt' }}+V</span>
        </button>
        <div class="wb-context-menu__divider" />

        <!-- Flip & Rotate -->
        <button class="wb-context-menu__item" @click="handleAction('flipH')">
          <span>{{ $t('whiteboard.menu.flipH') }}</span>
          <span class="wb-context-menu__shortcut">Shift+H</span>
        </button>
        <button class="wb-context-menu__item" @click="handleAction('flipV')">
          <span>{{ $t('whiteboard.menu.flipV') }}</span>
          <span class="wb-context-menu__shortcut">Shift+V</span>
        </button>
        <div class="wb-context-menu__item wb-context-menu__item--sub" @mouseenter="showRotateSub = true" @mouseleave="showRotateSub = false">
          <span>{{ $t('whiteboard.menu.rotate') }}</span>
          <ChevronRight class="wb-context-menu__sub-arrow" />
          <div v-if="showRotateSub" class="wb-context-menu__submenu">
            <button class="wb-context-menu__item" @click="handleAction('rotateCW')">
              <span>{{ $t('whiteboard.menu.rotateCW') }}</span>
            </button>
            <button class="wb-context-menu__item" @click="handleAction('rotateCCW')">
              <span>{{ $t('whiteboard.menu.rotateCCW') }}</span>
            </button>
            <button class="wb-context-menu__item" @click="handleAction('rotate180')">
              <span>{{ $t('whiteboard.menu.rotate180') }}</span>
            </button>
          </div>
        </div>
        <div class="wb-context-menu__divider" />

        <!-- Align (multi-select only) -->
        <template v-if="multiSelected">
          <div class="wb-context-menu__sub-label">{{ $t('whiteboard.menu.align') }}</div>
          <div class="wb-context-menu__grid">
            <button class="wb-context-menu__grid-btn" :title="$t('whiteboard.menu.alignLeft')" @click="handleAction('alignLeft')">
              <AlignStartVertical class="wb-context-menu__grid-icon" />
            </button>
            <button class="wb-context-menu__grid-btn" :title="$t('whiteboard.menu.alignCenter')" @click="handleAction('alignCenter')">
              <AlignCenterVertical class="wb-context-menu__grid-icon" />
            </button>
            <button class="wb-context-menu__grid-btn" :title="$t('whiteboard.menu.alignRight')" @click="handleAction('alignRight')">
              <AlignEndVertical class="wb-context-menu__grid-icon" />
            </button>
            <button class="wb-context-menu__grid-btn" :title="$t('whiteboard.menu.alignTop')" @click="handleAction('alignTop')">
              <AlignStartHorizontal class="wb-context-menu__grid-icon" />
            </button>
            <button class="wb-context-menu__grid-btn" :title="$t('whiteboard.menu.alignMiddle')" @click="handleAction('alignMiddle')">
              <AlignCenterHorizontal class="wb-context-menu__grid-icon" />
            </button>
            <button class="wb-context-menu__grid-btn" :title="$t('whiteboard.menu.alignBottom')" @click="handleAction('alignBottom')">
              <AlignEndHorizontal class="wb-context-menu__grid-icon" />
            </button>
          </div>
          <div class="wb-context-menu__grid" style="margin-top: 2px;">
            <button class="wb-context-menu__grid-btn" :title="$t('whiteboard.menu.distributeH')" @click="handleAction('distributeH')">
              <AlignHorizontalSpaceAround class="wb-context-menu__grid-icon" />
            </button>
            <button class="wb-context-menu__grid-btn" :title="$t('whiteboard.menu.distributeV')" @click="handleAction('distributeV')">
              <AlignVerticalSpaceAround class="wb-context-menu__grid-icon" />
            </button>
          </div>
          <div class="wb-context-menu__divider" />
          <button class="wb-context-menu__item" @click="handleAction('group')">
            <span>{{ $t('whiteboard.menu.group') }}</span>
            <span class="wb-context-menu__shortcut">{{ modKey }}+G</span>
          </button>
          <div class="wb-context-menu__divider" />
        </template>

        <template v-if="!multiSelected && isGroup">
          <button class="wb-context-menu__item" @click="handleAction('ungroup')">
            <span>{{ $t('whiteboard.menu.ungroup') }}</span>
            <span class="wb-context-menu__shortcut">{{ modKey }}+Shift+G</span>
          </button>
          <div class="wb-context-menu__divider" />
        </template>

        <!-- Lock/Unlock -->
        <button v-if="!isLocked" class="wb-context-menu__item" @click="handleAction('lock')">
          <span>{{ $t('whiteboard.menu.lock') }}</span>
          <span class="wb-context-menu__shortcut">{{ modKey }}+{{ isMac ? '\u2325' : 'Alt' }}+L</span>
        </button>
        <button v-else class="wb-context-menu__item" @click="handleAction('unlock')">
          <span>{{ $t('whiteboard.menu.unlock') }}</span>
          <span class="wb-context-menu__shortcut">{{ modKey }}+{{ isMac ? '\u2325' : 'Alt' }}+L</span>
        </button>

        <!-- Delete -->
        <button class="wb-context-menu__item wb-context-menu__item--danger" @click="handleAction('delete')">
          <span>{{ $t('whiteboard.menu.delete') }}</span>
          <span class="wb-context-menu__shortcut">{{ isMac ? '\u232B' : 'Del' }}</span>
        </button>
      </template>
      <template v-else>
        <button class="wb-context-menu__item" @click="handleAction('paste')">
          <span>{{ $t('whiteboard.menu.paste') }}</span>
          <span class="wb-context-menu__shortcut">{{ modKey }}+V</span>
        </button>
        <button class="wb-context-menu__item" @click="handleAction('selectAll')">
          <span>{{ $t('whiteboard.menu.selectAll') }}</span>
          <span class="wb-context-menu__shortcut">{{ modKey }}+A</span>
        </button>
      </template>
    </div>
  </Teleport>
</template>

<style scoped>
.wb-context-menu {
  position: fixed;
  z-index: 9999;
  min-width: 180px;
  padding: 4px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
}

.wb-context-menu__item {
  display: flex;
  gap: 20px;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 6px 12px;
  font-size: 13px;
  color: var(--el-text-color-regular);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: 4px;
  transition: background 0.15s;
}

.wb-context-menu__item:hover {
  background: var(--el-fill-color-light);
}

.wb-context-menu__item--danger {
  color: var(--el-color-danger);
}

.wb-context-menu__shortcut {
  font-size: 11px;
  color: var(--el-text-color-placeholder);
}

.wb-context-menu__divider {
  height: 1px;
  margin: 4px 8px;
  background: var(--el-border-color-lighter);
}

.wb-context-menu__sub-label {
  padding: 4px 12px 2px;
  font-size: 11px;
  color: var(--el-text-color-placeholder);
}

.wb-context-menu__grid {
  display: flex;
  gap: 2px;
  padding: 2px 8px;
}

.wb-context-menu__grid-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0;
  color: var(--el-text-color-regular);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: 4px;
  transition: background 0.15s;
}

.wb-context-menu__grid-btn:hover {
  background: var(--el-fill-color-light);
}

.wb-context-menu__grid-icon {
  width: 16px;
  height: 16px;
}

.wb-context-menu__item--sub {
  position: relative;
}

.wb-context-menu__sub-arrow {
  width: 14px;
  height: 14px;
  margin-left: auto;
  color: var(--el-text-color-placeholder);
}

.wb-context-menu__submenu {
  position: absolute;
  left: 100%;
  top: -4px;
  min-width: 160px;
  padding: 4px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: 0 4px 16px rgb(0 0 0 / 12%);
}

.wb-context-menu__item--disabled {
  opacity: 0.4;
  pointer-events: none;
}
</style>
