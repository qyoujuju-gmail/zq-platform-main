<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { computed, ref, watch } from 'vue';

import {
  Building2,
  Copy,
  Globe,
  Info,
  Link2,
  Lock,
  Share2,
  Trash2,
  UserPlus,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAvatar,
  ElButton,
  ElEmpty,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElSelect,
  ElTooltip,
} from 'element-plus';

import {
  addFileCollaborator,
  createFileShareLink,
  getFileAccess,
  getFileDetail,
  listFileCollaborators,
  listFileShareLinks,
  removeFileCollaborator,
  revokeFileShareLink,
  setFilePublic,
  updateFileCollaborator,
  type FileCollabPermission,
  type FileCollabSubjectType,
  type FileCollaborator,
  type SystemFileManagerApi,
} from '#/api/core/file';
import { getUserDetailApi } from '#/api/core/user';

// 同步引入，避免异步组件在弹层内切换时短暂空白/布局塌陷
import DeptSelector from '#/components/zq-form/dept-selector/dept-selector.vue';
import UserSelector from '#/components/zq-form/user-selector/user-selector.vue';
import { generateAvatarGradient, generateAvatarText } from '#/utils/avatar';

const props = withDefaults(
  defineProps<{
    fileId: string;
    fileName?: string;
    isFolder?: boolean;
    /** collaborate=协作者；share=分享链接与公开访问 */
    mode?: 'collaborate' | 'share';
    visible: boolean;
  }>(),
  {
    mode: 'collaborate',
  },
);

const emit = defineEmits<{
  'update:visible': [boolean];
}>();

const dialogVisible = ref(props.visible);
const isShareMode = computed(() => props.mode === 'share');
const isCollaborateMode = computed(() => props.mode === 'collaborate');

const dialogTitle = computed(() =>
  isShareMode.value
    ? $t('file-manager.shareMenu')
    : $t('file-manager.collaborate'),
);

const dialogSubtitle = computed(() => {
  if (isShareMode.value) {
    return props.isFolder
      ? $t('file-manager.shareFolderLinkSubtitle')
      : $t('file-manager.shareFileOnlySubtitle');
  }
  return props.isFolder
    ? $t('file-manager.shareFolderSubtitle')
    : $t('file-manager.shareFileSubtitle');
});
const loading = ref(false);
const saving = ref(false);
const publicSaving = ref(false);
const collaborators = ref<FileCollaborator[]>([]);
const subjectTab = ref<FileCollabSubjectType>('user');
const selectedUserIds = ref<string[]>([]);
const selectedDeptIds = ref<string[]>([]);
const addPermission = ref<FileCollabPermission>('edit');
const isPublic = ref(false);
const ownerId = ref<string | null>(null);
const ownerName = ref('');
const ownerUsername = ref('');
const canManage = ref(true);

const shareLinks = ref<SystemFileManagerApi.FileShareLink[]>([]);
const shareCreating = ref(false);
const sharePassword = ref('');
const shareExpiresIn = ref<'1d' | '7d' | '30d' | 'never'>('7d');
const shareMaxAccess = ref<null | number>(null);
/** 刚创建的链接明文提取码（按 linkId） */
const createdPasswords = ref<Record<string, string>>({});

const permissionOptions: FileCollabPermission[] = ['view', 'edit', 'manage'];

const displayName = computed(() => props.fileName || '');

watch(
  () => props.visible,
  (val) => {
    dialogVisible.value = val;
    if (val && props.fileId) {
      selectedUserIds.value = [];
      selectedDeptIds.value = [];
      addPermission.value = 'edit';
      subjectTab.value = 'user';
      sharePassword.value = '';
      shareExpiresIn.value = '7d';
      shareMaxAccess.value = null;
      createdPasswords.value = {};
      shareLinks.value = [];
      void loadAll();
    }
  },
);

watch(dialogVisible, (val) => {
  emit('update:visible', val);
});

function unwrapList(raw: any): FileCollaborator[] {
  const data = raw?.data ?? raw;
  const list = Array.isArray(data) ? data : [];
  return list.map((item: any) => {
    const subjectType: FileCollabSubjectType =
      item.subjectType || item.subject_type || 'user';
    const subjectId =
      item.subjectId || item.subject_id || item.userId || item.user_id || '';
    const perm = item.permission;
    const permission: FileCollabPermission =
      perm === 'manage' || perm === 'view' || perm === 'edit' ? perm : 'view';
    return {
      id: item.id,
      fileId: item.fileId || item.file_id,
      subjectType,
      subjectId,
      userId: subjectType === 'user' ? subjectId : undefined,
      permission,
      username: item.username,
      name: item.name,
    };
  });
}

async function loadOwnerAndPublic() {
  ownerId.value = null;
  ownerName.value = '';
  ownerUsername.value = '';
  isPublic.value = false;
  try {
    const detail: any = await getFileDetail(props.fileId, {
      skipErrorMessage: true,
    });
    const raw = detail?.data ?? detail;
    isPublic.value = Boolean(raw?.is_public ?? raw?.isPublic);
    const creatorId = raw?.sys_creator_id || raw?.sysCreatorId || null;
    ownerId.value = creatorId;
    if (creatorId) {
      try {
        const user: any = await getUserDetailApi(creatorId);
        const u = user?.data ?? user;
        ownerName.value = u?.name || u?.username || creatorId;
        ownerUsername.value = u?.username || '';
      } catch {
        ownerName.value = creatorId;
      }
    }
  } catch {
    // 详情失败不影响协作者列表
  }
}

function isForbidden(error: unknown) {
  return (error as any)?.response?.status === 403;
}

async function loadAccess() {
  try {
    const res: any = await getFileAccess(props.fileId);
    const raw = res?.data ?? res;
    canManage.value = Boolean(raw?.canManageCollaborators);
  } catch {
    canManage.value = false;
  }
}

async function loadCollaborators() {
  const raw = await listFileCollaborators(props.fileId, {
    skipErrorMessage: true,
  });
  collaborators.value = unwrapList(raw);
}

async function loadShareLinks() {
  try {
    shareLinks.value = await listFileShareLinks(props.fileId);
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.shareLinkLoadFailed'));
  }
}

async function loadAll() {
  loading.value = true;
  canManage.value = true;
  collaborators.value = [];
  try {
    await loadAccess();
    await loadOwnerAndPublic();
    if (!canManage.value) {
      ElMessage.warning($t('file-manager.collaboratorNoPermission'));
      return;
    }
    if (isCollaborateMode.value) {
      await loadCollaborators();
    }
    if (isShareMode.value) {
      await loadShareLinks();
    }
  } catch (error) {
    console.error(error);
    if (isForbidden(error)) {
      canManage.value = false;
      collaborators.value = [];
      ElMessage.warning($t('file-manager.collaboratorNoPermission'));
    } else {
      ElMessage.error(
        isShareMode.value
          ? $t('file-manager.shareLinkLoadFailed')
          : $t('file-manager.collaboratorLoadFailed'),
      );
    }
  } finally {
    loading.value = false;
  }
}

function shareLinkUrl(link: SystemFileManagerApi.FileShareLink) {
  const path = link.sharePath || `/file-share/${link.token}`;
  return `${window.location.origin}${path.startsWith('/') ? path : `/${path}`}`;
}

function shareStatusLabel(status: SystemFileManagerApi.ShareLinkStatus) {
  if (status === 'expired') return $t('file-manager.shareLinkStatusExpired');
  if (status === 'revoked') return $t('file-manager.shareLinkStatusRevoked');
  if (status === 'exhausted') return $t('file-manager.shareLinkStatusExhausted');
  return $t('file-manager.shareLinkStatusActive');
}

function formatShareTime(value?: null | string) {
  if (!value) return '';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleString();
}

async function copyText(text: string) {
  try {
    await navigator.clipboard.writeText(text);
    ElMessage.success($t('file-manager.shareLinkCopied'));
  } catch {
    ElMessage.error($t('file-manager.shareLinkCopyFailed'));
  }
}

async function handleCopyShareLink(link: SystemFileManagerApi.FileShareLink) {
  const url = shareLinkUrl(link);
  const pwd = createdPasswords.value[link.id];
  if (pwd) {
    await copyText(
      `${url}\n${$t('file-manager.shareLinkPasswordLabel', { password: pwd })}`,
    );
    return;
  }
  await copyText(url);
}

async function handleCreateShareLink() {
  shareCreating.value = true;
  try {
    const max =
      shareMaxAccess.value != null && shareMaxAccess.value > 0
        ? shareMaxAccess.value
        : undefined;
    const created = await createFileShareLink(props.fileId, {
      password: sharePassword.value.trim() || undefined,
      expiresIn: shareExpiresIn.value,
      maxAccessCount: max,
    });
    if (created.password) {
      createdPasswords.value = {
        ...createdPasswords.value,
        [created.id]: created.password,
      };
    }
    sharePassword.value = '';
    shareMaxAccess.value = null;
    ElMessage.success($t('file-manager.shareLinkCreateSuccess'));
    await loadShareLinks();
  } catch (error: any) {
    const detail = error?.response?.data?.detail ?? error?.detail;
    ElMessage.error(
      (typeof detail === 'object' ? detail?.message : detail) ||
        $t('file-manager.shareLinkCreateFailed'),
    );
  } finally {
    shareCreating.value = false;
  }
}

async function handleRevokeShareLink(link: SystemFileManagerApi.FileShareLink) {
  try {
    await ElMessageBox.confirm(
      $t('file-manager.shareLinkRevokeConfirm'),
      $t('file-manager.tip'),
      {
        type: 'warning',
        confirmButtonText: $t('file-manager.shareLinkRevoke'),
        cancelButtonText: $t('file-manager.cancel'),
      },
    );
  } catch {
    return;
  }
  try {
    await revokeFileShareLink(props.fileId, link.id);
    ElMessage.success($t('file-manager.shareLinkRevokeSuccess'));
    const next = { ...createdPasswords.value };
    delete next[link.id];
    createdPasswords.value = next;
    await loadShareLinks();
  } catch (error: any) {
    const detail = error?.response?.data?.detail ?? error?.detail;
    ElMessage.error(
      (typeof detail === 'object' ? detail?.message : detail) ||
        $t('file-manager.shareLinkRevokeFailed'),
    );
  }
}

async function handleAdd() {
  const subjects: Array<{
    subjectType: FileCollabSubjectType;
    subjectId: string;
  }> = [];
  if (subjectTab.value === 'user') {
    for (const id of selectedUserIds.value.filter(Boolean)) {
      subjects.push({ subjectType: 'user', subjectId: id });
    }
  } else {
    for (const id of selectedDeptIds.value.filter(Boolean)) {
      subjects.push({ subjectType: 'dept', subjectId: id });
    }
  }
  if (subjects.length === 0) {
    ElMessage.warning(
      subjectTab.value === 'user'
        ? $t('file-manager.collaboratorSelectUser')
        : $t('file-manager.collaboratorSelectDept'),
    );
    return;
  }
  saving.value = true;
  try {
    for (const s of subjects) {
      await addFileCollaborator(props.fileId, {
        subjectType: s.subjectType,
        subjectId: s.subjectId,
        permission: addPermission.value,
      });
    }
    ElMessage.success($t('file-manager.collaboratorAddSuccess'));
    selectedUserIds.value = [];
    selectedDeptIds.value = [];
    await loadCollaborators();
  } catch (error: any) {
    ElMessage.error(
      error?.response?.data?.detail || $t('file-manager.collaboratorAddFailed'),
    );
  } finally {
    saving.value = false;
  }
}

async function handlePermissionChange(
  item: FileCollaborator,
  permission: FileCollabPermission,
) {
  const prev = item.permission;
  item.permission = permission;
  try {
    await updateFileCollaborator(props.fileId, item.id, { permission });
    ElMessage.success($t('file-manager.collaboratorUpdateSuccess'));
  } catch (error: any) {
    item.permission = prev;
    ElMessage.error(
      error?.response?.data?.detail ||
        $t('file-manager.collaboratorUpdateFailed'),
    );
  }
}

async function handleRemove(item: FileCollaborator) {
  try {
    await removeFileCollaborator(props.fileId, item.id);
    ElMessage.success($t('file-manager.collaboratorRemoveSuccess'));
    collaborators.value = collaborators.value.filter((c) => c.id !== item.id);
  } catch (error: any) {
    ElMessage.error(
      error?.response?.data?.detail ||
        $t('file-manager.collaboratorRemoveFailed'),
    );
  }
}

const accessMode = computed(() => (isPublic.value ? 'public' : 'restricted'));

async function handleAccessModeChange(value: string) {
  const next = value === 'public';
  if (next === isPublic.value) return;
  const prev = isPublic.value;
  isPublic.value = next;
  publicSaving.value = true;
  try {
    await setFilePublic(props.fileId, next);
    ElMessage.success($t('file-manager.generalAccessUpdated'));
  } catch (error: any) {
    isPublic.value = prev;
    ElMessage.error(
      error?.response?.data?.detail ||
        $t('file-manager.generalAccessUpdateFailed'),
    );
  } finally {
    publicSaving.value = false;
  }
}

function permissionLabel(permission: FileCollabPermission) {
  if (permission === 'manage') return $t('file-manager.permissionManage');
  if (permission === 'edit') return $t('file-manager.permissionEdit');
  return $t('file-manager.permissionView');
}

function permissionDesc(permission: FileCollabPermission) {
  if (permission === 'manage') return $t('file-manager.permissionManageDesc');
  if (permission === 'edit') return $t('file-manager.permissionEditDesc');
  return $t('file-manager.permissionViewDesc');
}

function displaySubjectName(item: FileCollaborator) {
  return item.name || item.username || item.subjectId;
}

function displaySubjectSub(item: FileCollaborator) {
  if (item.subjectType === 'dept') {
    return $t('file-manager.subjectTypeDept');
  }
  if (item.username && item.name && item.username !== item.name) {
    return item.username;
  }
  return $t('file-manager.subjectTypeUser');
}
</script>

<template>
  <ZqDialog
    v-model="dialogVisible"
    :title="dialogTitle"
    width="580px"
    :show-footer="false"
  >
    <div v-loading="loading" class="flex w-full min-w-0 flex-col gap-5">
      <!-- 资源名称 -->
      <div class="min-w-0">
        <p
          class="truncate text-base font-medium text-[var(--el-text-color-primary)]"
          :title="displayName"
        >
          {{ displayName }}
        </p>
        <p class="text-muted-foreground mt-0.5 text-xs">
          {{ dialogSubtitle }}
        </p>
      </div>

      <!-- 文件夹继承提示（协作 / 外链分享） -->
      <div
        v-if="isFolder && (isCollaborateMode || isShareMode)"
        class="flex gap-2 rounded-lg bg-[var(--el-color-primary-light-9)] px-3 py-2.5 text-xs text-[var(--el-color-primary)]"
      >
        <Info class="mt-0.5 size-3.5 shrink-0" />
        <span>
          {{
            isShareMode
              ? $t('file-manager.shareFolderLinkInheritTip')
              : $t('file-manager.folderInheritTip')
          }}
        </span>
      </div>

      <!-- 邀请区 -->
      <section v-if="isCollaborateMode && canManage" class="flex flex-col gap-3">
        <div
          class="flex items-center gap-2 text-sm font-medium text-[var(--el-text-color-primary)]"
        >
          <UserPlus class="size-4 text-[var(--el-color-primary)]" />
          {{ $t('file-manager.invitePeople') }}
        </div>

        <div
          class="rounded-xl border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-blank)] p-3"
        >
          <div
            class="mb-3 inline-flex rounded-lg bg-[var(--el-fill-color)] p-0.5"
          >
            <button
              type="button"
              class="rounded-md px-3 py-1 text-xs transition-colors"
              :class="
                subjectTab === 'user'
                  ? 'bg-[var(--el-bg-color)] text-[var(--el-color-primary)] shadow-sm'
                  : 'text-muted-foreground hover:text-[var(--el-text-color-primary)]'
              "
              @click="subjectTab = 'user'"
            >
              {{ $t('file-manager.subjectTypeUser') }}
            </button>
            <button
              type="button"
              class="rounded-md px-3 py-1 text-xs transition-colors"
              :class="
                subjectTab === 'dept'
                  ? 'bg-[var(--el-bg-color)] text-[var(--el-color-primary)] shadow-sm'
                  : 'text-muted-foreground hover:text-[var(--el-text-color-primary)]'
              "
              @click="subjectTab = 'dept'"
            >
              {{ $t('file-manager.subjectTypeDept') }}
            </button>
          </div>

          <!-- 选择器 + 权限 + 添加：同一行 -->
          <div class="collab-invite-row">
            <div class="collab-invite-row__selector">
              <UserSelector
                v-show="subjectTab === 'user'"
                v-model="selectedUserIds"
                multiple
                class="w-full"
                :placeholder="$t('file-manager.collaboratorSelectUser')"
              />
              <DeptSelector
                v-show="subjectTab === 'dept'"
                v-model="selectedDeptIds"
                multiple
                class="w-full"
                :placeholder="$t('file-manager.collaboratorSelectDept')"
              />
            </div>
            <ElSelect
              v-model="addPermission"
              class="collab-invite-row__permission"
            >
              <ElOption
                v-for="opt in permissionOptions"
                :key="opt"
                :value="opt"
                :label="permissionLabel(opt)"
              />
            </ElSelect>
            <ElButton
              type="primary"
              class="collab-invite-row__submit"
              :loading="saving"
              @click="handleAdd"
            >
              {{ $t('file-manager.collaboratorAdd') }}
            </ElButton>
          </div>
          <p class="text-muted-foreground mt-1.5 text-xs leading-relaxed">
            {{ permissionDesc(addPermission) }}
          </p>
        </div>
      </section>

      <!-- 访问列表 -->
      <section v-if="isCollaborateMode" class="flex flex-col gap-2">
        <div
          class="flex items-center justify-between text-sm font-medium text-[var(--el-text-color-primary)]"
        >
          <span>{{ $t('file-manager.peopleWithAccess') }}</span>
          <span class="text-muted-foreground text-xs font-normal">
            {{
              $t('file-manager.peopleWithAccessCount', {
                count: collaborators.length + (ownerId ? 1 : 0),
              })
            }}
          </span>
        </div>

        <div
          class="max-h-[280px] overflow-y-auto rounded-xl border border-[var(--el-border-color-lighter)]"
        >
          <!-- 所有者 -->
          <div
            v-if="ownerId"
            class="flex items-center gap-3 border-b border-[var(--el-border-color-extra-light)] px-3 py-2.5"
          >
            <ElAvatar
              :size="36"
              :style="{ background: generateAvatarGradient(ownerName) }"
              class="shrink-0 text-sm font-medium text-white"
            >
              {{ generateAvatarText(ownerName) }}
            </ElAvatar>
            <div class="min-w-0 flex-1">
              <div
                class="truncate text-sm font-medium text-[var(--el-text-color-primary)]"
              >
                {{ ownerName }}
              </div>
              <div class="text-muted-foreground truncate text-xs">
                {{ ownerUsername || $t('file-manager.ownerLabel') }}
              </div>
            </div>
            <span
              class="shrink-0 rounded-full bg-[var(--el-fill-color)] px-2.5 py-1 text-xs text-[var(--el-text-color-secondary)]"
            >
              {{ $t('file-manager.ownerLabel') }}
            </span>
          </div>

          <!-- 协作者 -->
          <div
            v-for="item in collaborators"
            :key="item.id"
            class="group flex items-center gap-3 border-b border-[var(--el-border-color-extra-light)] px-3 py-2.5 last:border-b-0 hover:bg-[var(--el-fill-color-light)]"
          >
            <ElAvatar
              v-if="item.subjectType === 'user'"
              :size="36"
              :style="{
                background: generateAvatarGradient(displaySubjectName(item)),
              }"
              class="shrink-0 text-sm font-medium text-white"
            >
              {{ generateAvatarText(displaySubjectName(item)) }}
            </ElAvatar>
            <div
              v-else
              class="flex size-9 shrink-0 items-center justify-center rounded-full bg-[var(--el-color-primary-light-9)] text-[var(--el-color-primary)]"
            >
              <Building2 class="size-4" />
            </div>

            <div class="min-w-0 flex-1">
              <div
                class="truncate text-sm font-medium text-[var(--el-text-color-primary)]"
              >
                {{ displaySubjectName(item) }}
              </div>
              <div class="text-muted-foreground truncate text-xs">
                {{ displaySubjectSub(item) }}
              </div>
            </div>

            <div class="collab-list-permission shrink-0">
              <ElSelect
                :model-value="item.permission"
                class="w-full"
                size="small"
                :disabled="!canManage"
                @change="
                  (val: string) =>
                    handlePermissionChange(item, val as FileCollabPermission)
                "
              >
                <ElOption
                  v-for="opt in permissionOptions"
                  :key="opt"
                  :value="opt"
                  :label="permissionLabel(opt)"
                />
              </ElSelect>
            </div>

            <ElTooltip
              v-if="canManage"
              :content="$t('file-manager.collaboratorRemove')"
              placement="top"
            >
              <ElButton
                text
                type="danger"
                size="small"
                class="opacity-70 group-hover:opacity-100"
                @click="handleRemove(item)"
              >
                <Trash2 class="size-4" />
              </ElButton>
            </ElTooltip>
          </div>

          <ElEmpty
            v-if="!loading && !ownerId && collaborators.length === 0"
            :description="$t('file-manager.noCollaborators')"
            :image-size="56"
            class="py-6"
          />
        </div>
      </section>

      <!-- 分享链接（文件/文件夹 + 分享模式） -->
      <section
        v-if="isShareMode && canManage"
        class="flex w-full min-w-0 flex-col gap-3"
      >
        <div class="flex items-start gap-2">
          <Share2 class="mt-0.5 size-4 shrink-0 text-[var(--el-color-primary)]" />
          <div class="min-w-0 flex-1">
            <div class="text-sm font-medium text-[var(--el-text-color-primary)]">
              {{ $t('file-manager.shareLinkSection') }}
            </div>
            <p class="text-muted-foreground mt-0.5 text-xs leading-relaxed">
              {{
                isFolder
                  ? $t('file-manager.shareLinkFolderSectionDesc')
                  : $t('file-manager.shareLinkSectionDesc')
              }}
            </p>
          </div>
        </div>

        <div
          class="rounded-xl border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-blank)] p-3"
        >
          <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <div class="min-w-0">
              <div class="text-muted-foreground mb-1 text-xs">
                {{ $t('file-manager.shareLinkPassword') }}
              </div>
              <ElInput
                v-model="sharePassword"
                clearable
                :placeholder="$t('file-manager.shareLinkPasswordPlaceholder')"
              />
            </div>
            <div class="min-w-0">
              <div class="text-muted-foreground mb-1 text-xs">
                {{ $t('file-manager.shareLinkExpires') }}
              </div>
              <ElSelect v-model="shareExpiresIn" class="w-full">
                <ElOption
                  value="1d"
                  :label="$t('file-manager.shareLinkExpires1d')"
                />
                <ElOption
                  value="7d"
                  :label="$t('file-manager.shareLinkExpires7d')"
                />
                <ElOption
                  value="30d"
                  :label="$t('file-manager.shareLinkExpires30d')"
                />
                <ElOption
                  value="never"
                  :label="$t('file-manager.shareLinkExpiresNever')"
                />
              </ElSelect>
            </div>
            <div class="min-w-0 sm:col-span-2">
              <div class="text-muted-foreground mb-1 text-xs">
                {{ $t('file-manager.shareLinkMaxAccess') }}
              </div>
              <ElInputNumber
                v-model="shareMaxAccess"
                :min="1"
                :controls="false"
                class="!w-full"
                :placeholder="$t('file-manager.shareLinkMaxAccessPlaceholder')"
              />
            </div>
          </div>
          <div class="mt-3 flex justify-end">
            <ElButton
              type="primary"
              :loading="shareCreating"
              @click="handleCreateShareLink"
            >
              <Link2 class="mr-1 size-3.5" />
              {{ $t('file-manager.shareLinkCreate') }}
            </ElButton>
          </div>
        </div>

        <div
          class="max-h-[220px] overflow-y-auto rounded-xl border border-[var(--el-border-color-lighter)]"
        >
          <div
            v-for="link in shareLinks"
            :key="link.id"
            class="flex items-start gap-2 border-b border-[var(--el-border-color-extra-light)] px-3 py-2.5 last:border-b-0"
          >
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-2">
                <span
                  class="truncate text-xs text-[var(--el-text-color-primary)]"
                  :title="shareLinkUrl(link)"
                >
                  {{ shareLinkUrl(link) }}
                </span>
                <span
                  class="shrink-0 rounded-full px-2 py-0.5 text-[10px]"
                  :class="
                    link.status === 'active'
                      ? 'bg-[var(--el-color-success-light-9)] text-[var(--el-color-success)]'
                      : 'bg-[var(--el-fill-color)] text-[var(--el-text-color-secondary)]'
                  "
                >
                  {{ shareStatusLabel(link.status) }}
                </span>
              </div>
              <div class="text-muted-foreground mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-xs">
                <span>
                  {{
                    link.hasPassword
                      ? $t('file-manager.shareLinkHasPassword')
                      : $t('file-manager.shareLinkNoPassword')
                  }}
                </span>
                <span>
                  {{
                    link.expiresAt
                      ? $t('file-manager.shareLinkExpiresAt', {
                          time: formatShareTime(link.expiresAt),
                        })
                      : $t('file-manager.shareLinkExpiresNeverLabel')
                  }}
                </span>
                <span>
                  {{
                    link.maxAccessCount != null
                      ? $t('file-manager.shareLinkAccessCountLimit', {
                          count: link.accessCount,
                          max: link.maxAccessCount,
                        })
                      : $t('file-manager.shareLinkAccessCount', {
                          count: link.accessCount,
                        })
                  }}
                </span>
              </div>
              <div
                v-if="createdPasswords[link.id]"
                class="mt-1 text-xs text-[var(--el-color-warning)]"
              >
                {{
                  $t('file-manager.shareLinkPasswordLabel', {
                    password: createdPasswords[link.id],
                  })
                }}
              </div>
            </div>
            <div class="flex shrink-0 items-center gap-0.5">
              <ElTooltip
                :content="
                  createdPasswords[link.id]
                    ? $t('file-manager.shareLinkCopyWithPassword')
                    : $t('file-manager.shareLinkCopy')
                "
                placement="top"
              >
                <ElButton text size="small" @click="handleCopyShareLink(link)">
                  <Copy class="size-4" />
                </ElButton>
              </ElTooltip>
              <ElTooltip
                v-if="link.status === 'active'"
                :content="$t('file-manager.shareLinkRevoke')"
                placement="top"
              >
                <ElButton
                  text
                  type="danger"
                  size="small"
                  @click="handleRevokeShareLink(link)"
                >
                  <Trash2 class="size-4" />
                </ElButton>
              </ElTooltip>
            </div>
          </div>
          <ElEmpty
            v-if="!loading && shareLinks.length === 0"
            :description="$t('file-manager.shareLinkEmpty')"
            :image-size="48"
            class="py-5"
          />
        </div>
      </section>

      <!-- 常规访问（分享模式 + 仅文件；文件夹禁止公开） -->
      <section
        v-if="isShareMode && !isFolder && canManage"
        class="flex w-full min-w-0 flex-col gap-2"
      >
        <div
          class="text-sm font-medium text-[var(--el-text-color-primary)]"
        >
          {{ $t('file-manager.generalAccess') }}
        </div>
        <div
          class="collab-access-row w-full min-w-0 rounded-xl border border-[var(--el-border-color-lighter)] px-3 py-3"
        >
          <div
            class="collab-access-row__icon flex size-9 shrink-0 items-center justify-center rounded-full"
            :class="
              isPublic
                ? 'bg-[var(--el-color-success-light-9)] text-[var(--el-color-success)]'
                : 'bg-[var(--el-fill-color)] text-[var(--el-text-color-secondary)]'
            "
          >
            <Globe v-if="isPublic" class="size-4" />
            <Lock v-else class="size-4" />
          </div>
          <div class="collab-access-row__text min-w-0 overflow-hidden">
            <div
              class="truncate text-sm font-medium text-[var(--el-text-color-primary)]"
            >
              {{
                isPublic
                  ? $t('file-manager.accessPublic')
                  : $t('file-manager.accessRestricted')
              }}
            </div>
            <p
              class="text-muted-foreground mt-0.5 truncate text-xs leading-relaxed"
              :title="
                isPublic
                  ? $t('file-manager.accessPublicDesc')
                  : $t('file-manager.accessRestrictedDesc')
              "
            >
              {{
                isPublic
                  ? $t('file-manager.accessPublicDesc')
                  : $t('file-manager.accessRestrictedDesc')
              }}
            </p>
          </div>
          <div class="collab-access-select-wrap shrink-0">
            <ElSelect
              :model-value="accessMode"
              class="w-full"
              size="small"
              :disabled="publicSaving"
              @change="handleAccessModeChange"
            >
              <ElOption
                value="restricted"
                :label="$t('file-manager.accessRestricted')"
              />
              <ElOption
                value="public"
                :label="$t('file-manager.accessPublic')"
              />
            </ElSelect>
          </div>
        </div>
      </section>
    </div>
  </ZqDialog>
</template>

<style scoped>
/* 邀请行：选择器占剩余空间，权限/按钮固定宽度 */
.collab-invite-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 7.5rem 4.25rem;
  gap: 0.5rem;
  align-items: center;
}

.collab-invite-row__selector {
  min-width: 0;
}

.collab-invite-row__permission,
.collab-invite-row__submit {
  width: 100%;
}

.collab-invite-row__submit {
  padding-inline: 0.75rem;
}

.collab-list-permission {
  width: 7.5rem;
}

.collab-access-row {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: 0.75rem;
  align-items: center;
}

.collab-access-select-wrap {
  width: 8.5rem;
}

/* 保证选择器在弹层内始终占满可用宽度 */
:deep(.user-selector),
:deep(.dept-selector) {
  display: block;
  width: 100%;
}

:deep(.collab-invite-row__permission.el-select) {
  width: 100%;
}

:deep(.collab-access-select-wrap .el-select),
:deep(.collab-list-permission .el-select) {
  width: 100%;
}
</style>
