<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { Info } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElEmpty, ElMessage, ElTag } from 'element-plus';

import { getFileDetail } from '#/api/core/file';
import { getUserDetailApi } from '#/api/core/user';
import { getItemFileIcon } from '#/assets/file-icons';
import { ZqDialog } from '#/components/zq-dialog';

const props = defineProps<{
  fileId: string;
  visible: boolean;
}>();

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void;
}>();

const dialogVisible = ref(props.visible);
const loading = ref(false);
const detail = ref<Record<string, any> | null>(null);
const ownerName = ref('');

const isFolder = computed(() => {
  const type =
    detail.value?.file_type || detail.value?.fileType || detail.value?.type;
  return type === 'folder';
});

const displayName = computed(() => detail.value?.name || '');

const fileIcon = computed(() =>
  getItemFileIcon({
    type: isFolder.value ? 'folder' : 'file',
    file_ext: detail.value?.file_ext || detail.value?.fileExt,
    name: detail.value?.name,
  }),
);

const rows = computed(() => {
  if (!detail.value) return [];

  const raw = detail.value;
  const size = raw.file_size ?? raw.fileSize ?? raw.size;
  const created =
    raw.sys_create_datetime ||
    raw.sysCreateDatetime ||
    raw.createdAt ||
    raw.created_at;
  const updated =
    raw.sys_update_datetime ||
    raw.sysUpdateDatetime ||
    raw.updated_time ||
    raw.updatedTime ||
    raw.updatedAt;
  const parentName = raw.parent_name || raw.parentName;
  const mime = raw.mime_type || raw.mimeType;
  const ext = raw.file_ext || raw.fileExt;
  const md5 = raw.md5;
  const downloadCount = raw.download_count ?? raw.downloadCount;
  const permission = raw.myPermission || raw.my_permission;
  const isPublic = Boolean(raw.is_public ?? raw.isPublic);

  const location = parentName || $t('file-manager.myFiles');

  const list: Array<{ key: string; label: string; value: string }> = [
    {
      key: 'type',
      label: $t('file-manager.fileTypeLabel'),
      value: isFolder.value
        ? $t('file-manager.typeFolder')
        : ext
          ? String(ext).toUpperCase()
          : $t('file-manager.typeFile'),
    },
    {
      key: 'size',
      label: $t('file-manager.size'),
      value: isFolder.value ? '-' : formatSize(size),
    },
    {
      key: 'location',
      label: $t('file-manager.location'),
      value: location,
    },
    {
      key: 'owner',
      label: $t('file-manager.ownerLabel'),
      value: ownerName.value || '-',
    },
    {
      key: 'created',
      label: $t('file-manager.createdTime'),
      value: formatDate(created) || '-',
    },
    {
      key: 'updated',
      label: $t('file-manager.modifiedTime'),
      value: formatDate(updated) || '-',
    },
    {
      key: 'permission',
      label: $t('file-manager.myPermissionLabel'),
      value: permissionLabel(permission),
    },
  ];

  if (!isFolder.value && mime) {
    list.push({
      key: 'mime',
      label: $t('file-manager.mimeType'),
      value: String(mime),
    });
  }

  if (!isFolder.value && downloadCount != null) {
    list.push({
      key: 'downloads',
      label: $t('file-manager.downloadCount'),
      value: String(downloadCount),
    });
  }

  if (!isFolder.value && md5) {
    list.push({
      key: 'md5',
      label: $t('file-manager.md5'),
      value: String(md5),
    });
  }

  list.push({
    key: 'public',
    label: $t('file-manager.publicAccess'),
    value: isPublic ? $t('file-manager.yes') : $t('file-manager.no'),
  });

  return list;
});

async function loadDetail() {
  if (!props.fileId) return;
  loading.value = true;
  detail.value = null;
  ownerName.value = '';
  try {
    const res: any = await getFileDetail(props.fileId, {
      skipErrorMessage: true,
    });
    const raw = res?.data ?? res;
    detail.value = raw || null;

    const creatorId = raw?.sys_creator_id || raw?.sysCreatorId || null;
    const apiCreatorName = raw?.creator_name || raw?.creatorName || '';
    if (apiCreatorName) {
      ownerName.value = String(apiCreatorName);
    } else if (creatorId) {
      try {
        const user: any = await getUserDetailApi(creatorId);
        const u = user?.data ?? user;
        ownerName.value = u?.name || u?.username || String(creatorId);
      } catch {
        ownerName.value = String(creatorId);
      }
    }
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.detailsLoadFailed'));
  } finally {
    loading.value = false;
  }
}

watch(
  () => props.visible,
  (val) => {
    dialogVisible.value = val;
    if (val) void loadDetail();
  },
);

watch(dialogVisible, (val) => {
  emit('update:visible', val);
});

function formatDate(dateStr?: null | string) {
  if (!dateStr) return '';
  const normalized = dateStr.includes('T')
    ? dateStr
    : dateStr.replace(' ', 'T');
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? dateStr : d.toLocaleString();
}

function formatSize(size?: null | number) {
  if (size === undefined || size === null) return '-';
  if (size === 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let i = 0;
  let s = size;
  while (s >= 1024 && i < units.length - 1) {
    s /= 1024;
    i++;
  }
  return `${s.toFixed(2)} ${units[i]}`;
}

function permissionLabel(permission?: null | string) {
  switch (permission) {
    case 'owner': {
      return $t('file-manager.ownerLabel');
    }
    case 'manage': {
      return $t('file-manager.permissionManage');
    }
    case 'edit': {
      return $t('file-manager.permissionEdit');
    }
    case 'view': {
      return $t('file-manager.permissionView');
    }
    default: {
      return permission || '-';
    }
  }
}
</script>

<template>
  <ZqDialog
    v-model="dialogVisible"
    :title="$t('file-manager.details')"
    width="480px"
    :loading="loading"
    :show-footer="false"
    :show-fullscreen-button="false"
  >
    <div v-if="detail" class="w-full">
      <div class="mb-5 flex items-start gap-3">
        <img :src="fileIcon" class="size-12 shrink-0 object-contain" alt="" />
        <div class="min-w-0 flex-1">
          <div
            class="text-foreground break-all text-base font-semibold leading-snug"
            :title="displayName"
          >
            {{ displayName }}
          </div>
          <div class="mt-1.5">
            <ElTag size="small" type="info">
              {{
                isFolder
                  ? $t('file-manager.typeFolder')
                  : $t('file-manager.typeFile')
              }}
            </ElTag>
          </div>
        </div>
      </div>

      <div class="border-border divide-border divide-y rounded-xl border">
        <div
          v-for="row in rows"
          :key="row.key"
          class="flex items-start gap-3 px-3.5 py-3 text-sm"
        >
          <div class="text-muted-foreground w-24 shrink-0">
            {{ row.label }}
          </div>
          <div
            class="text-foreground min-w-0 flex-1 break-all"
            :title="row.value"
          >
            {{ row.value }}
          </div>
        </div>
      </div>
    </div>

    <ElEmpty
      v-else-if="!loading"
      :description="$t('file-manager.detailsLoadFailed')"
      class="py-8"
    >
      <template #image>
        <Info class="text-muted-foreground/30 size-16" />
      </template>
    </ElEmpty>
  </ZqDialog>
</template>
