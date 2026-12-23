<script setup lang="ts">
import type { FileVersionItem } from '#/api/core/file';

import { ref, watch } from 'vue';

import { Download, History, RotateCcw } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElEmpty,
  ElMessage,
  ElMessageBox,
  ElScrollbar,
  ElTag,
  ElTimeline,
  ElTimelineItem,
} from 'element-plus';

import {
  downloadFileVersion,
  getFileVersions,
  rollbackFileVersion,
} from '#/api/core/file';
import { ZqDrawer } from '#/components/zq-drawer';

const props = defineProps<{
  canRollback?: boolean;
  fileId: string;
  fileName?: string;
  visible: boolean;
}>();

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void;
  (e: 'rolled-back'): void;
}>();

const loading = ref(false);
const versions = ref<FileVersionItem[]>([]);

async function loadVersions() {
  if (!props.fileId) return;
  loading.value = true;
  try {
    const res = await getFileVersions(props.fileId, {
      page: 1,
      pageSize: 50,
    });
    versions.value = res.items || [];
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.versionLoadFailed'));
  } finally {
    loading.value = false;
  }
}

watch(
  () => props.visible,
  (val) => {
    if (val) loadVersions();
  },
);

function handleClose() {
  emit('update:visible', false);
}

function formatDate(dateStr?: null | string) {
  if (!dateStr) return '';
  // 后端可能返回 "YYYY-MM-DD HH:mm:ss"（无时区），按本地时间解析
  const normalized = dateStr.includes('T') ? dateStr : dateStr.replace(' ', 'T');
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? dateStr : d.toLocaleString();
}

function versionCreatedAt(version: FileVersionItem) {
  return (
    version.createdAt ||
    (version as any).sys_create_datetime ||
    (version as any).sysCreateDatetime ||
    ''
  );
}

function versionOperatorName(version: FileVersionItem) {
  return (
    version.operatorName ||
    (version as any).operator_name ||
    ''
  );
}

function formatSize(size?: number) {
  if (size === undefined || size === null) return '-';
  if (size === 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  let i = 0;
  let s = size;
  while (s >= 1024 && i < units.length - 1) {
    s /= 1024;
    i++;
  }
  return `${s.toFixed(2)} ${units[i]}`;
}

function sourceLabel(source: string) {
  const key = `file-manager.versionSource.${source}`;
  const text = $t(key);
  return text === key ? source : text;
}

async function handleDownload(version: FileVersionItem) {
  try {
    await downloadFileVersion(
      props.fileId,
      version.version,
      version.name || props.fileName || 'download',
    );
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.downloadFailed'));
  }
}

async function handleRollback(version: FileVersionItem) {
  try {
    await ElMessageBox.confirm(
      $t('file-manager.versionRollbackConfirm', { version: version.version }),
      $t('file-manager.tip'),
      {
        type: 'warning',
        confirmButtonText: $t('file-manager.confirm'),
        cancelButtonText: $t('file-manager.cancel'),
      },
    );
    await rollbackFileVersion(props.fileId, version.version);
    ElMessage.success($t('file-manager.versionRollbackSuccess'));
    emit('rolled-back');
    await loadVersions();
  } catch (error: any) {
    if (error === 'cancel' || error === 'close' || error?.action === 'cancel') {
      return;
    }
    console.error(error);
    ElMessage.error($t('file-manager.versionRollbackFailed'));
  }
}
</script>

<template>
  <ZqDrawer
    :model-value="visible"
    :title="$t('file-manager.versionHistory')"
    direction="rtl"
    size="440px"
    :loading="loading"
    :show-footer="false"
    @update:model-value="emit('update:visible', $event)"
    @close="handleClose"
  >
    <ElScrollbar v-if="versions.length > 0" class="h-full">
      <ElTimeline class="px-4">
        <ElTimelineItem
          v-for="version in versions"
          :key="version.id"
          :timestamp="formatDate(versionCreatedAt(version))"
          placement="top"
        >
          <div class="border-border bg-card rounded-lg border p-4 shadow-sm">
            <div class="mb-2 flex flex-wrap items-center gap-2">
              <ElTag type="primary" size="small">
                v{{ version.version }}
              </ElTag>
              <ElTag size="small" type="info">
                {{ sourceLabel(version.source) }}
              </ElTag>
              <span
                v-if="versionOperatorName(version)"
                class="text-muted-foreground text-xs"
              >
                {{ versionOperatorName(version) }}
              </span>
            </div>
            <p class="text-muted-foreground mb-1 truncate text-sm">
              {{ version.name }}
            </p>
            <p class="text-muted-foreground mb-3 text-xs">
              {{ formatSize(version.size) }}
            </p>
            <div class="flex flex-wrap gap-2">
              <ElButton size="small" @click="handleDownload(version)">
                <Download class="mr-1 size-3.5" />
                {{ $t('file-manager.download') }}
              </ElButton>
              <ElButton
                v-if="canRollback"
                size="small"
                type="primary"
                plain
                @click="handleRollback(version)"
              >
                <RotateCcw class="mr-1 size-3.5" />
                {{ $t('file-manager.versionRollback') }}
              </ElButton>
            </div>
          </div>
        </ElTimelineItem>
      </ElTimeline>
    </ElScrollbar>

    <ElEmpty
      v-else-if="!loading"
      :description="$t('file-manager.versionEmpty')"
      class="mt-20"
    >
      <template #image>
        <History class="text-muted-foreground/30 size-16" />
      </template>
    </ElEmpty>
  </ZqDrawer>
</template>
