<script setup lang="ts">
import type { FileActivityItem } from '#/api/core/file';

import { ref, watch } from 'vue';

import { Activity } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElEmpty,
  ElMessage,
  ElScrollbar,
  ElTag,
  ElTimeline,
  ElTimelineItem,
} from 'element-plus';

import { getFileActivities } from '#/api/core/file';
import { ZqDrawer } from '#/components/zq-drawer';

const props = defineProps<{
  fileId: string;
  visible: boolean;
}>();

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void;
}>();

const loading = ref(false);
const activities = ref<FileActivityItem[]>([]);

async function loadActivities() {
  if (!props.fileId) return;
  loading.value = true;
  try {
    const res = await getFileActivities(props.fileId, {
      page: 1,
      pageSize: 50,
    });
    activities.value = res.items || [];
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.activityLoadFailed'));
  } finally {
    loading.value = false;
  }
}

watch(
  () => props.visible,
  (val) => {
    if (val) loadActivities();
  },
);

function handleClose() {
  emit('update:visible', false);
}

function formatDate(dateStr?: null | string) {
  if (!dateStr) return '';
  const normalized = dateStr.includes('T') ? dateStr : dateStr.replace(' ', 'T');
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? dateStr : d.toLocaleString();
}

function activityCreatedAt(item: FileActivityItem) {
  return (
    item.createdAt ||
    (item as any).sys_create_datetime ||
    (item as any).sysCreateDatetime ||
    ''
  );
}

function activityOperatorName(item: FileActivityItem) {
  return item.operatorName || (item as any).operator_name || '';
}

function actionLabel(action: string) {
  const key = `file-manager.activityAction.${action}`;
  const text = $t(key);
  return text === key ? action : text;
}

function formatExtra(item: FileActivityItem) {
  const data = item.extraData || (item as any).extra_data || {};
  const parts: string[] = [];
  if (data.old_name && data.new_name) {
    parts.push(`${data.old_name} → ${data.new_name}`);
  }
  if (data.version != null) {
    parts.push(`v${data.version}`);
  }
  if (data.is_public != null) {
    parts.push(
      data.is_public
        ? $t('file-manager.activityPublicOn')
        : $t('file-manager.activityPublicOff'),
    );
  }
  if (data.permission) {
    parts.push(String(data.permission));
  }
  return parts.join(' · ');
}
</script>

<template>
  <ZqDrawer
    :model-value="visible"
    :title="$t('file-manager.activityLog')"
    direction="rtl"
    size="440px"
    :loading="loading"
    :show-footer="false"
    @update:model-value="emit('update:visible', $event)"
    @close="handleClose"
  >
    <ElScrollbar v-if="activities.length > 0" class="h-full">
      <ElTimeline class="px-4">
        <ElTimelineItem
          v-for="item in activities"
          :key="item.id"
          :timestamp="formatDate(activityCreatedAt(item))"
          placement="top"
        >
          <div class="border-border bg-card rounded-lg border p-3 shadow-sm">
            <div class="mb-1 flex flex-wrap items-center gap-2">
              <ElTag size="small" type="primary">
                {{ actionLabel(item.action) }}
              </ElTag>
              <span
                v-if="activityOperatorName(item)"
                class="text-muted-foreground text-xs"
              >
                {{ activityOperatorName(item) }}
              </span>
            </div>
            <p
              v-if="formatExtra(item)"
              class="text-muted-foreground text-xs"
            >
              {{ formatExtra(item) }}
            </p>
            <p
              v-if="item.comment"
              class="text-muted-foreground mt-1 text-xs"
            >
              {{ item.comment }}
            </p>
          </div>
        </ElTimelineItem>
      </ElTimeline>
    </ElScrollbar>

    <ElEmpty
      v-else-if="!loading"
      :description="$t('file-manager.activityEmpty')"
      class="mt-20"
    >
      <template #image>
        <Activity class="text-muted-foreground/30 size-16" />
      </template>
    </ElEmpty>
  </ZqDrawer>
</template>
