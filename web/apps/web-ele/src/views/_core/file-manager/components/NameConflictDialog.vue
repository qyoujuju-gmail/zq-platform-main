<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { computed } from 'vue';

import { Ban, Copy, File, RefreshCw } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElCheckbox, ElRadio, ElRadioGroup } from 'element-plus';


import { useNameConflictDialogState } from '../composables/useNameConflict';

const { visible, filename, action, applyToAll, confirm, cancel } =
  useNameConflictDialogState();

const options = computed(() => [
  {
    value: 'rename' as const,
    icon: Copy,
    title: $t('file-manager.nameConflictKeepBoth'),
    hint: $t('file-manager.nameConflictKeepBothHint'),
    accent: 'primary',
  },
  {
    value: 'replace' as const,
    icon: RefreshCw,
    title: $t('file-manager.nameConflictReplace'),
    hint: $t('file-manager.nameConflictReplaceHint'),
    accent: 'warning',
  },
  {
    value: 'skip' as const,
    icon: Ban,
    title: $t('file-manager.nameConflictSkip'),
    hint: $t('file-manager.nameConflictSkipHint'),
    accent: 'muted',
  },
]);
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('file-manager.nameConflictTitle')"
    width="480px"
    :confirm-text="$t('file-manager.confirm')"
    :cancel-text="$t('file-manager.cancel')"
    :show-fullscreen-button="false"
    @confirm="confirm"
    @cancel="cancel"
  >
    <div class="name-conflict">
      <p class="name-conflict__desc">
        {{ $t('file-manager.nameConflictDesc') }}
      </p>

      <div class="name-conflict__file" :title="filename">
        <span class="name-conflict__file-icon">
          <File class="size-4" />
        </span>
        <span class="name-conflict__file-label">{{ filename }}</span>
      </div>

      <ElRadioGroup v-model="action" class="name-conflict__options">
        <ElRadio
          v-for="opt in options"
          :key="opt.value"
          :value="opt.value"
          class="name-conflict__option"
          :class="[
            `name-conflict__option--${opt.accent}`,
            { 'is-active': action === opt.value },
          ]"
        >
          <span class="name-conflict__option-icon">
            <component :is="opt.icon" class="size-4" />
          </span>
          <span class="name-conflict__option-body">
            <span class="name-conflict__option-title">{{ opt.title }}</span>
            <span class="name-conflict__option-hint">{{ opt.hint }}</span>
          </span>
        </ElRadio>
      </ElRadioGroup>

      <ElCheckbox v-model="applyToAll" class="name-conflict__apply">
        {{ $t('file-manager.nameConflictApplyAll') }}
      </ElCheckbox>
    </div>
  </ZqDialog>
</template>

<style scoped>
.name-conflict {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 2px 0 4px;
}

.name-conflict__desc {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--el-text-color-secondary);
}

.name-conflict__file {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  padding: 10px 14px;
  border-radius: 10px;
  border: 1px solid var(--el-border-color);
  background: linear-gradient(
    135deg,
    var(--el-fill-color-light) 0%,
    var(--el-fill-color) 100%
  );
}

.name-conflict__file-icon {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: var(--el-bg-color);
  color: var(--el-color-primary);
}

.name-conflict__file-label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.name-conflict__options {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
}

.name-conflict__option {
  display: flex !important;
  align-items: flex-start;
  width: 100%;
  height: auto !important;
  margin: 0 !important;
  padding: 12px 14px !important;
  border-radius: 12px;
  border: 1px solid var(--el-border-color);
  background: var(--el-bg-color);
  white-space: normal;
  transition:
    border-color 0.15s ease,
    background-color 0.15s ease,
    box-shadow 0.15s ease;
}

.name-conflict__option:hover {
  border-color: var(--el-color-primary-light-5);
  background: var(--el-fill-color-light);
}

.name-conflict__option.is-active {
  border-color: var(--el-color-primary-light-3);
  background: var(--el-color-primary-light-9);
  box-shadow: 0 0 0 1px var(--el-color-primary-light-7);
}

.name-conflict__option :deep(.el-radio__input) {
  margin-top: 10px;
}

.name-conflict__option :deep(.el-radio__label) {
  display: flex;
  flex: 1;
  align-items: flex-start;
  gap: 12px;
  min-width: 0;
  padding-left: 10px;
  line-height: inherit;
}

.name-conflict__option-icon {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: var(--el-fill-color);
  color: var(--el-text-color-secondary);
  transition:
    background-color 0.15s ease,
    color 0.15s ease;
}

.name-conflict__option--primary.is-active .name-conflict__option-icon {
  background: var(--el-color-primary-light-8);
  color: var(--el-color-primary);
}

.name-conflict__option--warning.is-active .name-conflict__option-icon {
  background: var(--el-color-warning-light-8);
  color: var(--el-color-warning);
}

.name-conflict__option--muted.is-active .name-conflict__option-icon {
  background: var(--el-fill-color-dark);
  color: var(--el-text-color-regular);
}

.name-conflict__option-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  padding-top: 1px;
}

.name-conflict__option-title {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.35;
  color: var(--el-text-color-primary);
}

.name-conflict__option-hint {
  font-size: 12px;
  line-height: 1.45;
  font-weight: 400;
  color: var(--el-text-color-secondary);
}

.name-conflict__apply {
  height: auto;
  align-self: flex-start;
  margin: 0;
  color: var(--el-text-color-secondary);
}

.name-conflict__apply :deep(.el-checkbox__label) {
  font-size: 13px;
  color: inherit;
}
</style>
