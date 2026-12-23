<script setup lang="ts">
import { computed } from 'vue';

import { FolderOpen, Trash2, X } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElEmpty, ElProgress, ElScrollbar } from 'element-plus';

import { useFileManager } from '../composables/useFileManager';
import {
  useFileUploader,
  type UploadTask,
} from '../composables/useFileUploader';

const { locateToFolder } = useFileManager();
const {
  panelVisible,
  activeTab,
  progressTasks,
  completedTasks,
  removeTask,
} = useFileUploader();

const displayTasks = computed(() =>
  activeTab.value === 'progress' ? progressTasks.value : completedTasks.value,
);

function closePanel() {
  panelVisible.value = false;
}

function formatSize(size?: number) {
  if (size === undefined || size === null) return '-';
  if (size === 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let i = 0;
  let s = size;
  while (s >= 1024 && i < units.length - 1) {
    s /= 1024;
    i++;
  }
  return `${s.toFixed(i === 0 ? 0 : 1)}${units[i]}`;
}

function getExtBadge(name: string) {
  const base = name.includes('/') ? (name.split('/').pop() || name) : name;
  const ext = (base.split('.').pop() || '').toLowerCase();
  if (['xls', 'xlsx', 'csv'].includes(ext)) {
    return {
      letter: 'E',
      bg: 'var(--el-color-success-light-8)',
      color: 'var(--el-color-success)',
    };
  }
  if (['doc', 'docx'].includes(ext)) {
    return {
      letter: 'W',
      bg: 'var(--el-color-primary-light-8)',
      color: 'var(--el-color-primary)',
    };
  }
  if (['ppt', 'pptx'].includes(ext)) {
    return {
      letter: 'P',
      bg: 'var(--el-color-warning-light-8)',
      color: 'var(--el-color-warning)',
    };
  }
  if (['pdf'].includes(ext)) {
    return {
      letter: 'PDF',
      bg: 'var(--el-color-danger-light-8)',
      color: 'var(--el-color-danger)',
    };
  }
  if (['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg'].includes(ext)) {
    return {
      letter: 'IMG',
      bg: 'var(--el-color-primary-light-9)',
      color: 'var(--el-color-primary)',
    };
  }
  if (['zip', 'rar', '7z'].includes(ext)) {
    return {
      letter: 'Z',
      bg: 'var(--el-color-warning-light-9)',
      color: 'var(--el-color-warning)',
    };
  }
  if (['json', 'xml', 'yml', 'yaml'].includes(ext)) {
    return {
      letter: '{ }',
      bg: 'var(--el-fill-color)',
      color: 'var(--el-text-color-regular)',
    };
  }
  return {
    letter: (ext.slice(0, 3) || '?').toUpperCase(),
    bg: 'var(--el-fill-color)',
    color: 'var(--el-text-color-secondary)',
  };
}

function statusText(task: UploadTask) {
  switch (task.status) {
    case 'success': {
      return $t('file-manager.uploadComplete');
    }
    case 'error': {
      return task.errorMessage || $t('file-manager.uploadFailedStatus');
    }
    case 'skipped': {
      return $t('file-manager.uploadSkippedStatus');
    }
    case 'uploading': {
      return $t('file-manager.uploadUploading');
    }
    default: {
      return $t('file-manager.uploadWaiting');
    }
  }
}

function statusClass(task: UploadTask) {
  if (task.status === 'success') return 'is-success';
  if (task.status === 'error') return 'is-error';
  if (task.status === 'skipped') return 'is-muted';
  return 'is-progress';
}

async function locateTask(task: UploadTask) {
  panelVisible.value = false;
  // 按目标目录权限自动切换「我的文件 / 与我共享」，并避免中间态闪根列表
  await locateToFolder(task.parentId ?? null);
}

function canRemove(task: UploadTask) {
  return task.status !== 'uploading' && task.status !== 'pending';
}

function canLocate(task: UploadTask) {
  return task.status === 'success';
}
</script>

<template>
  <div class="upload-list-panel">
    <div class="upload-list-panel__header">
      <div class="upload-list-panel__tabs">
        <button
          type="button"
          class="upload-list-panel__tab"
          :class="{ 'is-active': activeTab === 'progress' }"
          @click="activeTab = 'progress'"
        >
          {{ $t('file-manager.uploadInProgressTab') }}
          <sup>{{ progressTasks.length }}</sup>
        </button>
        <button
          type="button"
          class="upload-list-panel__tab"
          :class="{ 'is-active': activeTab === 'completed' }"
          @click="activeTab = 'completed'"
        >
          {{ $t('file-manager.uploadCompletedTab') }}
          <sup>{{ completedTasks.length }}</sup>
        </button>
      </div>
      <button
        type="button"
        class="upload-list-panel__close"
        :title="$t('common.close')"
        @click="closePanel"
      >
        <X class="size-4" />
      </button>
    </div>

    <ElScrollbar class="upload-list-panel__body" height="100%">
      <ElEmpty
        v-if="displayTasks.length === 0"
        :description="$t('file-manager.uploadListEmpty')"
        :image-size="72"
      />
      <ul v-else class="upload-list-panel__list">
        <li
          v-for="task in displayTasks"
          :key="task.id"
          class="upload-list-panel__item"
        >
          <div
            class="upload-list-panel__icon"
            :style="{
              background: getExtBadge(task.name).bg,
              color: getExtBadge(task.name).color,
            }"
          >
            {{ getExtBadge(task.name).letter }}
          </div>

          <div class="upload-list-panel__info">
            <div class="upload-list-panel__name" :title="task.name">
              {{ task.name }}
            </div>
            <div class="upload-list-panel__meta">
              <span>{{ formatSize(task.size) }}</span>
              <span
                class="upload-list-panel__status"
                :class="statusClass(task)"
              >
                {{ statusText(task) }}
              </span>
            </div>
            <ElProgress
              v-if="task.status === 'uploading' || task.status === 'pending'"
              :percentage="task.progress"
              :stroke-width="4"
              :show-text="false"
              class="upload-list-panel__progress"
            />
          </div>

          <div class="upload-list-panel__actions">
            <button
              v-if="canLocate(task)"
              type="button"
              class="upload-list-panel__action"
              :title="$t('file-manager.locateFile')"
              @click="locateTask(task)"
            >
              <FolderOpen class="size-4" />
            </button>
            <button
              v-if="canRemove(task)"
              type="button"
              class="upload-list-panel__action is-danger"
              :title="$t('file-manager.delete')"
              @click="removeTask(task.id)"
            >
              <Trash2 class="size-4" />
            </button>
          </div>
        </li>
      </ul>
    </ElScrollbar>

    <div class="upload-list-panel__footer">
      — {{ $t('file-manager.uploadListSessionOnly') }} —
    </div>
  </div>
</template>

<style scoped>
.upload-list-panel {
  display: flex;
  flex-direction: column;
  max-height: min(520px, 70vh);
  overflow: hidden;
}

.upload-list-panel__header {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 4px 4px 8px;
}

.upload-list-panel__tabs {
  display: flex;
  align-items: baseline;
  gap: 18px;
  min-width: 0;
}

.upload-list-panel__tab {
  padding: 0;
  border: none;
  background: transparent;
  font-size: 15px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
  cursor: pointer;
  transition: color 0.15s ease;
}

.upload-list-panel__tab sup {
  margin-left: 2px;
  font-size: 11px;
  font-weight: 600;
}

.upload-list-panel__tab:hover,
.upload-list-panel__tab.is-active {
  color: var(--el-text-color-primary);
}

.upload-list-panel__tab.is-active {
  font-weight: 700;
}

.upload-list-panel__close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--el-text-color-secondary);
  cursor: pointer;
}

.upload-list-panel__close:hover {
  background: var(--el-fill-color-light);
  color: var(--el-text-color-primary);
}

.upload-list-panel__body {
  flex: 1 1 auto;
  min-width: 0;
  min-height: 0;
  /* 矮视口下避免固定 360px 裁切底栏；头+底约 110px */
  height: min(360px, calc(70vh - 110px));
  max-height: min(360px, calc(70vh - 110px));
  padding: 4px 0 8px;
}

.upload-list-panel__list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.upload-list-panel__item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px 8px;
  border-radius: 10px;
  transition: background-color 0.15s ease;
}

.upload-list-panel__item:hover {
  background: var(--el-fill-color-lighter);
}

.upload-list-panel__icon {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: -0.02em;
}

.upload-list-panel__info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.upload-list-panel__name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.upload-list-panel__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.upload-list-panel__status.is-success {
  color: var(--el-color-success);
}

.upload-list-panel__status.is-error {
  color: var(--el-color-danger);
}

.upload-list-panel__status.is-muted {
  color: var(--el-text-color-secondary);
}

.upload-list-panel__status.is-progress {
  color: var(--el-color-primary);
}

.upload-list-panel__progress {
  margin-top: 4px;
  width: 100%;
}

.upload-list-panel__actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 2px;
  margin-top: 8px;
}

.upload-list-panel__action {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--el-text-color-secondary);
  cursor: pointer;
}

.upload-list-panel__action:hover {
  background: var(--el-fill-color);
  color: var(--el-text-color-primary);
}

.upload-list-panel__action.is-danger:hover {
  background: var(--el-color-danger-light-9);
  color: var(--el-color-danger);
}

.upload-list-panel__footer {
  flex-shrink: 0;
  padding: 10px 8px 4px;
  text-align: center;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}
</style>
