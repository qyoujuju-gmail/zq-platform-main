<script setup lang="ts">
import { Check, Menu } from '@vben/icons';
import { $t } from '@vben/locales';
import {
  ElButton,
  ElButtonGroup,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElTooltip,
} from 'element-plus';

import { useWhiteboardStore } from '../store/whiteboard-store';
import { BackgroundType } from '../types';

const store = useWhiteboardStore();

const emit = defineEmits<{
  save: [];
  export: [format: string];
}>();

const BACKGROUND_ORDER: BackgroundType[] = [
  BackgroundType.None,
  BackgroundType.Dots,
  BackgroundType.Grid,
  BackgroundType.Lines,
];

function handleMenuCommand(command: string) {
  switch (command) {
    case 'zoomToFit':
      store.zoomToFit();
      break;
    case 'export-png':
      emit('export', 'png');
      break;
    case 'export-svg':
      emit('export', 'svg');
      break;
    default:
      if (command.startsWith('bg-')) {
        const key = command.slice(3) as BackgroundType;
        if (BACKGROUND_ORDER.includes(key)) {
          store.setBackground(key);
        }
      }
      break;
  }
}

function handleSave() {
  emit('save');
}
</script>

<template>
  <div class="wb-header">
    <ElButtonGroup class="wb-header__actions">
      <ElDropdown trigger="click" @command="handleMenuCommand">
        <span class="wb-header__dropdown-trigger">
          <ElTooltip :content="$t('whiteboard.action.menu')" placement="bottom">
            <ElButton size="small" class="wb-header__btn wb-header__btn--menu">
              <Menu class="wb-header__menu-icon" />
            </ElButton>
          </ElTooltip>
        </span>
        <template #dropdown>
          <ElDropdownMenu>
            <ElDropdownItem command="zoomToFit">
              {{ $t('whiteboard.action.zoomToFit') }}
            </ElDropdownItem>
            <ElDropdownItem divided disabled class="wb-header__section-label">
              {{ $t('whiteboard.action.background') }}
            </ElDropdownItem>
            <ElDropdownItem
              v-for="bg in BACKGROUND_ORDER"
              :key="bg"
              :command="`bg-${bg}`"
              class="wb-header__bg-item"
            >
              <span class="wb-header__bg-item-inner">
                <span>{{ $t(`whiteboard.background.${bg}`) }}</span>
                <Check
                  v-if="store.backgroundType === bg"
                  class="wb-header__check-icon"
                />
              </span>
            </ElDropdownItem>
            <ElDropdownItem divided command="export-png">
              {{ $t('whiteboard.action.exportPng') }}
            </ElDropdownItem>
            <ElDropdownItem command="export-svg">
              {{ $t('whiteboard.action.exportSvg') }}
            </ElDropdownItem>
          </ElDropdownMenu>
        </template>
      </ElDropdown>

      <ElButton
        type="primary"
        size="small"
        class="wb-header__btn wb-header__btn--save"
        @click="handleSave"
      >
        {{ $t('whiteboard.action.save') }}
      </ElButton>
    </ElButtonGroup>
  </div>
</template>

<style scoped>
.wb-header {
  position: absolute;
  top: 12px;
  right: 12px;
  z-index: 10;
  padding: 4px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: var(--el-border-radius-base);
  box-shadow: var(--el-box-shadow-light);
}

.wb-header__actions {
  display: flex;
}

.wb-header__actions :deep(.el-button) {
  height: 32px;
  padding: 0 14px;
  font-size: 13px;
  line-height: 1;
}

.wb-header__actions :deep(.el-button + .el-button) {
  margin-left: 0;
}

.wb-header__dropdown-trigger {
  display: inline-flex;
  outline: none;
}

.wb-header__actions :deep(.wb-header__btn--menu.el-button) {
  min-width: 32px;
  padding: 0 10px;
}

.wb-header__btn--save {
  min-width: 64px;
}

.wb-header__menu-icon {
  width: 16px;
  height: 16px;
}

:deep(.wb-header__section-label) {
  padding-top: 4px;
  padding-bottom: 2px;
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-secondary);
  pointer-events: none;
  background: transparent !important;
}

:deep(.wb-header__section-label.is-disabled) {
  opacity: 1;
}

.wb-header__bg-item-inner {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: space-between;
  min-width: 140px;
}

.wb-header__check-icon {
  flex-shrink: 0;
  width: 14px;
  height: 14px;
  color: var(--el-color-primary);
}
</style>
