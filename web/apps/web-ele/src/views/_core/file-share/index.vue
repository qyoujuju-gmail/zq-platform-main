<script lang="ts" setup>
/**
 * 文件/文件夹分享访客页（免登录）
 * 视觉对齐「我的文件」，仅保留浏览 / 预览 / 下载
 */
import { computed, ref, watch } from 'vue';
import { useRoute } from 'vue-router';

import {
  ArrowLeft,
  ChevronRight,
  Download,
  Eye,
  Home,
  LayoutGrid,
  List,
  Lock,
  Share2,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElBreadcrumb,
  ElBreadcrumbItem,
  ElButton,
  ElEmpty,
  ElInput,
  ElMessage,
  ElTooltip,
} from 'element-plus';

import {
  getFileShareMeta,
  getFileStreamUrlWithToken,
  listFileShareChildren,
  unlockFileShare,
  type SystemFileManagerApi,
} from '#/api/core/file';
import { getItemFileIcon } from '#/assets/file-icons';
import {
  AudioPlayerCard,
  VideoJsPlayer,
} from '#/components/media-preview';
import {
  isAudioFile,
  isCodeFile,
  isImageFile,
  isMarkdownFile,
  isOfficeFile,
  isVideoFile,
} from '#/utils/file-preview';

import ShareFilePreview from './ShareFilePreview.vue';

defineOptions({ name: 'FileSharePage' });

const CACHE_PREFIX = 'zq_file_share_unlock:';
const CACHE_SKEW_MS = 2 * 60 * 1000;
const DISPLAY_MODE_KEY = 'zq_file_share_display_mode';

const route = useRoute();

const token = computed(() => {
  const value = route.params.token;
  if (Array.isArray(value)) return value[0] ?? '';
  return typeof value === 'string' ? value : '';
});

const loading = ref(true);
const unlocking = ref(false);
const listing = ref(false);
const errorCode = ref<null | string>(null);
const meta = ref<null | SystemFileManagerApi.ShareLinkMeta>(null);
const password = ref('');
const unlocked = ref<null | SystemFileManagerApi.ShareLinkUnlockResult>(null);

const currentParentId = ref<string | undefined>(undefined);
const breadcrumb = ref<SystemFileManagerApi.ShareLinkBreadcrumb[]>([]);
const folderItems = ref<SystemFileManagerApi.ShareLinkChildItem[]>([]);
const folderTruncated = ref(false);
const folderTotal = ref(0);
const previewFile = ref<null | SystemFileManagerApi.ShareLinkChildItem>(null);
/** 单文件分享：先展示信息，再点预览进入 */
const singlePreviewOpen = ref(false);

const displayMode = ref<'grid' | 'list'>(
  (() => {
    try {
      const saved = localStorage.getItem(DISPLAY_MODE_KEY);
      return saved === 'grid' ? 'grid' : 'list';
    } catch {
      return 'list';
    }
  })(),
);

const isFolderShare = computed(() => {
  const type = unlocked.value?.rootType || meta.value?.rootType;
  return type === 'folder';
});

const displayName = computed(
  () => unlocked.value?.name || meta.value?.name || '',
);

const previewExt = computed(() => previewFile.value?.fileExt || '');
const previewName = computed(() => previewFile.value?.name || '');

const canPreviewImage = computed(() =>
  isImageFile(previewName.value, previewExt.value),
);
const canPreviewVideo = computed(() =>
  isVideoFile(previewName.value, previewExt.value),
);
const canPreviewAudio = computed(() =>
  isAudioFile(previewName.value, previewExt.value),
);

const singleFileExt = computed(
  () => unlocked.value?.fileExt || meta.value?.fileExt || '',
);
const singleFileName = computed(
  () => unlocked.value?.name || meta.value?.name || '',
);

const canPreviewSingleImage = computed(() =>
  isImageFile(singleFileName.value, singleFileExt.value),
);
const canPreviewSingleVideo = computed(() =>
  isVideoFile(singleFileName.value, singleFileExt.value),
);
const canPreviewSingleAudio = computed(() =>
  isAudioFile(singleFileName.value, singleFileExt.value),
);

function canPreviewRichDoc(name?: string, ext?: string) {
  const normalized = (ext || '').replace(/^\./, '').toLowerCase();
  if (isMarkdownFile(name, ext) || isCodeFile(name, ext)) return true;
  if (normalized === 'pdf') return true;
  if (isOfficeFile(name, ext)) return true;
  return ['doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx'].includes(normalized);
}

const canPreviewFolderDoc = computed(() =>
  canPreviewRichDoc(previewName.value, previewExt.value),
);
const canPreviewSingleDoc = computed(() =>
  canPreviewRichDoc(singleFileName.value, singleFileExt.value),
);

const canPreviewSingleAny = computed(
  () =>
    canPreviewSingleImage.value ||
    canPreviewSingleVideo.value ||
    canPreviewSingleAudio.value ||
    canPreviewSingleDoc.value,
);

/** 文档类预览时放大容器，贴近网盘编辑器 */
const isImmersivePreview = computed(() => {
  if (isFolderShare.value) {
    return Boolean(previewFile.value && canPreviewFolderDoc.value);
  }
  return Boolean(singlePreviewOpen.value && canPreviewSingleDoc.value);
});

const singleFileDownloadUrl = computed(() => {
  if (!unlocked.value?.accessToken || !unlocked.value.fileId) return '';
  const url = getFileStreamUrlWithToken(
    unlocked.value.fileId,
    unlocked.value.accessToken,
  );
  const sep = url.includes('?') ? '&' : '?';
  return `${url}${sep}download=true`;
});

const shareExpiresLabel = computed(() => {
  // 展示分享链接有效期（非临时 accessToken 过期时间）
  const raw = meta.value?.expiresAt;
  if (!raw) return '';
  return formatTime(raw);
});

const streamUrl = computed(() => {
  if (!unlocked.value?.accessToken) return '';
  if (isFolderShare.value) {
    if (!previewFile.value?.id) return '';
    return getFileStreamUrlWithToken(
      previewFile.value.id,
      unlocked.value.accessToken,
    );
  }
  if (!unlocked.value.fileId) return '';
  return getFileStreamUrlWithToken(
    unlocked.value.fileId,
    unlocked.value.accessToken,
  );
});

const downloadUrl = computed(() => {
  if (!streamUrl.value) return '';
  const sep = streamUrl.value.includes('?') ? '&' : '?';
  return `${streamUrl.value}${sep}download=true`;
});

const toolbarTitle = computed(() => {
  if (previewFile.value) return previewFile.value.name;
  if (!isFolderShare.value && singlePreviewOpen.value) {
    return singleFileName.value;
  }
  if (!isFolderShare.value) return singleFileName.value;
  return displayName.value;
});

const showToolbarDownload = computed(() => {
  if (!unlocked.value) return false;
  if (isFolderShare.value) return Boolean(downloadUrl.value && previewFile.value);
  // 单文件：信息页与预览页都可下载
  return Boolean(singleFileDownloadUrl.value);
});

function cacheKey(shareToken: string) {
  return `${CACHE_PREFIX}${shareToken}`;
}

function readCachedUnlock(
  shareToken: string,
): null | SystemFileManagerApi.ShareLinkUnlockResult {
  if (!shareToken || typeof sessionStorage === 'undefined') return null;
  try {
    const raw = sessionStorage.getItem(cacheKey(shareToken));
    if (!raw) return null;
    const parsed = JSON.parse(raw) as SystemFileManagerApi.ShareLinkUnlockResult & {
      cachedExpiresAt?: number;
    };
    const expiresAt = Number(parsed.cachedExpiresAt || 0);
    if (!parsed.accessToken || !parsed.fileId || !expiresAt) return null;
    if (Date.now() >= expiresAt - CACHE_SKEW_MS) {
      sessionStorage.removeItem(cacheKey(shareToken));
      return null;
    }
    return {
      ...parsed,
      rootType: parsed.rootType === 'folder' ? 'folder' : 'file',
    };
  } catch {
    return null;
  }
}

function writeCachedUnlock(
  shareToken: string,
  result: SystemFileManagerApi.ShareLinkUnlockResult,
) {
  if (!shareToken || typeof sessionStorage === 'undefined') return;
  try {
    let cachedExpiresAt = Date.now() + 2 * 60 * 60 * 1000;
    if (result.expiresAt) {
      const t = new Date(result.expiresAt).getTime();
      if (!Number.isNaN(t)) cachedExpiresAt = t;
    }
    sessionStorage.setItem(
      cacheKey(shareToken),
      JSON.stringify({ ...result, cachedExpiresAt }),
    );
  } catch {
    // ignore
  }
}

function clearCachedUnlock(shareToken: string) {
  if (!shareToken || typeof sessionStorage === 'undefined') return;
  try {
    sessionStorage.removeItem(cacheKey(shareToken));
  } catch {
    // ignore
  }
}

function mapErrorCode(code?: string, status?: number) {
  if (code === 'REVOKED') return 'REVOKED';
  if (code === 'EXHAUSTED') return 'EXHAUSTED';
  if (code === 'EXPIRED') return 'EXPIRED';
  if (code === 'PASSWORD_WRONG') return 'PASSWORD_WRONG';
  if (code === 'PASSWORD_REQUIRED') return 'PASSWORD_REQUIRED';
  if (code === 'FILE_GONE' || code === 'GONE' || code === 'FOLDER_GONE') {
    return 'FILE_GONE';
  }
  if (code === 'TOKEN_INVALID' || code === 'TOKEN_MISMATCH') return 'REVOKED';
  if (code === 'NOT_FOUND' || status === 404) return 'NOT_FOUND';
  if (status === 410) return code || 'GONE';
  return code || 'UNKNOWN';
}

function errorMessage(code: null | string) {
  if (code === 'EXPIRED') return $t('file-manager.sharePageExpired');
  if (code === 'REVOKED') return $t('file-manager.sharePageRevoked');
  if (code === 'EXHAUSTED') return $t('file-manager.sharePageExhausted');
  if (code === 'PASSWORD_WRONG') return $t('file-manager.sharePageWrongPassword');
  if (code === 'PASSWORD_REQUIRED') {
    return $t('file-manager.sharePagePasswordRequired');
  }
  if (code === 'PREVIEW_FAILED') {
    return $t('file-manager.sharePagePreviewFailed');
  }
  if (code === 'NOT_FOUND' || code === 'GONE' || code === 'FILE_GONE') {
    return $t('file-manager.sharePageInvalid');
  }
  return $t('file-manager.sharePageUnlockFailed');
}

function extractError(error: any) {
  const body = error?.response?.data ?? error;
  const detail = body?.detail;
  const code =
    detail && typeof detail === 'object'
      ? detail.code
      : typeof body?.code === 'string'
        ? body.code
        : undefined;
  const status = error?.response?.status ?? body?.status_code ?? body?.status;
  return mapErrorCode(
    typeof code === 'string' ? code : undefined,
    typeof status === 'number' ? status : undefined,
  );
}

const showPasswordForm = computed(() => {
  if (!meta.value?.needPassword || unlocked.value) return false;
  if (!errorCode.value) return true;
  return (
    errorCode.value === 'PASSWORD_WRONG' ||
    errorCode.value === 'PASSWORD_REQUIRED'
  );
});

async function probeFolderChildren(
  result: SystemFileManagerApi.ShareLinkUnlockResult,
  parentId?: string,
): Promise<null | SystemFileManagerApi.ShareLinkChildrenResult> {
  if (!result.accessToken || !token.value) return null;
  try {
    return await listFileShareChildren(
      token.value,
      result.accessToken,
      parentId,
    );
  } catch {
    return null;
  }
}

async function isCachedTokenUsable(
  result: SystemFileManagerApi.ShareLinkUnlockResult,
): Promise<boolean> {
  if (!result.accessToken || !result.fileId || !token.value) return false;
  if (result.rootType === 'folder') {
    const probed = await probeFolderChildren(result);
    if (!probed) return false;
    (result as any).__probedChildren = probed;
    return true;
  }
  const url = getFileStreamUrlWithToken(result.fileId, result.accessToken);
  try {
    const resp = await fetch(url, {
      method: 'GET',
      headers: { Range: 'bytes=0-0' },
    });
    // 206 半程；200 整文件/空文件；416 旧空文件行为——均说明鉴权已通过
    if (resp.status === 401 || resp.status === 403 || resp.status === 404) {
      return false;
    }
    return resp.ok || resp.status === 206 || resp.status === 416;
  } catch {
    return false;
  }
}

function applyChildrenResult(
  result: SystemFileManagerApi.ShareLinkChildrenResult,
) {
  currentParentId.value = result.parentId;
  breadcrumb.value = result.breadcrumb;
  folderItems.value = result.items;
  folderTruncated.value = Boolean(result.truncated);
  folderTotal.value = Number(result.total || result.items.length);
  previewFile.value = null;
  errorCode.value = null;
}

function handleMediaError() {
  void (async () => {
    if (unlocked.value && (await isCachedTokenUsable(unlocked.value))) {
      errorCode.value = 'PREVIEW_FAILED';
      return;
    }
    if (token.value) clearCachedUnlock(token.value);
    unlocked.value = null;
    previewFile.value = null;
    folderItems.value = [];
    errorCode.value = 'REVOKED';
  })();
}

async function loadFolderChildren(parentId?: string) {
  if (!token.value || !unlocked.value?.accessToken) return;
  const hadListing = breadcrumb.value.length > 0;
  listing.value = true;
  try {
    const result = await listFileShareChildren(
      token.value,
      unlocked.value.accessToken,
      parentId,
    );
    applyChildrenResult(result);
  } catch (error: any) {
    const code = extractError(error);
    if (
      code === 'REVOKED' ||
      code === 'EXPIRED' ||
      code === 'NOT_FOUND' ||
      code === 'FILE_GONE'
    ) {
      errorCode.value = code;
      unlocked.value = null;
      previewFile.value = null;
      folderItems.value = [];
      breadcrumb.value = [];
      clearCachedUnlock(token.value);
    } else if (!hadListing) {
      unlocked.value = null;
      previewFile.value = null;
      folderItems.value = [];
      breadcrumb.value = [];
      clearCachedUnlock(token.value);
      errorCode.value = code;
      ElMessage.error(errorMessage(code));
    } else {
      ElMessage.error(errorMessage(code));
    }
  } finally {
    listing.value = false;
  }
}

async function afterUnlock(
  result: SystemFileManagerApi.ShareLinkUnlockResult,
  options?: { children?: SystemFileManagerApi.ShareLinkChildrenResult },
) {
  unlocked.value = result;
  writeCachedUnlock(token.value, result);
  previewFile.value = null;
  singlePreviewOpen.value = false;
  if (result.rootType !== 'folder') return;
  currentParentId.value = result.fileId;
  const probed =
    options?.children || (result as any).__probedChildren || null;
  delete (result as any).__probedChildren;
  if (probed) {
    applyChildrenResult(probed);
    return;
  }
  await loadFolderChildren();
}

async function loadMeta() {
  if (!token.value) {
    errorCode.value = 'NOT_FOUND';
    loading.value = false;
    return;
  }
  loading.value = true;
  errorCode.value = null;
  unlocked.value = null;
  previewFile.value = null;
  singlePreviewOpen.value = false;
  folderItems.value = [];
  breadcrumb.value = [];
  folderTruncated.value = false;
  folderTotal.value = 0;

  const cached = readCachedUnlock(token.value);
  if (cached) {
    const usable = await isCachedTokenUsable(cached);
    if (usable) {
      meta.value = {
        token: token.value,
        fileId: cached.fileId,
        rootType: cached.rootType,
        name: cached.name,
        fileExt: cached.fileExt,
        mimeType: cached.mimeType,
        fileSize: cached.fileSize,
        needPassword: false,
        expiresAt: cached.expiresAt,
        status: 'active',
      };
      await afterUnlock(cached, {
        children: (cached as any).__probedChildren,
      });
      delete (cached as any).__probedChildren;
      loading.value = false;
      return;
    }
    clearCachedUnlock(token.value);
  }

  try {
    meta.value = await getFileShareMeta(token.value);
    if (!meta.value.needPassword) {
      await doUnlock({ silent: true });
    }
  } catch (error: any) {
    errorCode.value = extractError(error);
  } finally {
    loading.value = false;
  }
}

async function doUnlock(options?: { silent?: boolean }) {
  if (!token.value) return;
  unlocking.value = true;
  if (!options?.silent) {
    errorCode.value = null;
  }
  try {
    const result = await unlockFileShare(
      token.value,
      password.value.trim() || undefined,
    );
    await afterUnlock(result);
    errorCode.value = null;
  } catch (error: any) {
    const code = extractError(error);
    errorCode.value = code;
    clearCachedUnlock(token.value);
    if (code === 'PASSWORD_WRONG' || code === 'PASSWORD_REQUIRED') {
      ElMessage.error(errorMessage(code));
    }
  } finally {
    unlocking.value = false;
  }
}

function formatSize(size?: number) {
  const n = Number(size || 0);
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  if (n < 1024 * 1024 * 1024) return `${(n / 1024 / 1024).toFixed(1)} MB`;
  return `${(n / 1024 / 1024 / 1024).toFixed(2)} GB`;
}

function formatTime(value?: null | string) {
  if (!value) return '-';
  return String(value).replace('T', ' ').substring(0, 16);
}

function itemIcon(item: SystemFileManagerApi.ShareLinkChildItem) {
  return getItemFileIcon({
    type: item.type,
    name: item.name,
    file_ext: item.fileExt,
  });
}

function fileStreamUrl(item: SystemFileManagerApi.ShareLinkChildItem) {
  if (!unlocked.value?.accessToken || item.type !== 'file') return '';
  return getFileStreamUrlWithToken(item.id, unlocked.value.accessToken);
}

function fileDownloadUrl(item: SystemFileManagerApi.ShareLinkChildItem) {
  const url = fileStreamUrl(item);
  if (!url) return '';
  const sep = url.includes('?') ? '&' : '?';
  return `${url}${sep}download=true`;
}

function setDisplayMode(mode: 'grid' | 'list') {
  displayMode.value = mode;
  try {
    localStorage.setItem(DISPLAY_MODE_KEY, mode);
  } catch {
    // ignore
  }
}

async function openFolder(item: SystemFileManagerApi.ShareLinkChildItem) {
  if (item.type !== 'folder' || listing.value) return;
  await loadFolderChildren(item.id);
}

function openFile(item: SystemFileManagerApi.ShareLinkChildItem) {
  if (item.type !== 'file') return;
  previewFile.value = item;
  errorCode.value = null;
}

function handleItemOpen(item: SystemFileManagerApi.ShareLinkChildItem) {
  if (item.type === 'folder') {
    void openFolder(item);
    return;
  }
  openFile(item);
}

function closePreview() {
  previewFile.value = null;
  singlePreviewOpen.value = false;
  if (errorCode.value === 'PREVIEW_FAILED') {
    errorCode.value = null;
  }
}

function openSinglePreview() {
  if (!canPreviewSingleAny.value) return;
  errorCode.value = null;
  singlePreviewOpen.value = true;
}

async function goBreadcrumb(crumb: SystemFileManagerApi.ShareLinkBreadcrumb) {
  if (listing.value) return;
  if (previewFile.value) closePreview();
  if (crumb.id === currentParentId.value) return;
  await loadFolderChildren(crumb.id);
}

watch(
  token,
  () => {
    void loadMeta();
  },
  { immediate: true },
);
</script>

<template>
  <div
    class="bg-background-deep flex min-h-screen w-full justify-center"
    :class="isImmersivePreview ? 'p-0' : 'p-3 md:p-4'"
  >
    <div
      class="bg-background mx-auto flex w-full flex-col overflow-hidden"
      :class="
        isImmersivePreview
          ? 'h-screen max-w-none rounded-none'
          : 'h-[calc(100vh-1.5rem)] max-w-6xl rounded-[10px] md:h-[calc(100vh-2rem)]'
      "
    >
      <!-- 顶栏：对齐 FileToolbar -->
      <div class="">
        <div class="flex items-center justify-between gap-3 px-4 py-3">
          <div class="mr-2 flex min-w-0 flex-1 items-center overflow-hidden">
            <template v-if="unlocked && isFolderShare && !previewFile">
              <ElBreadcrumb
                v-if="breadcrumb.length"
                :separator-icon="ChevronRight"
                class="min-w-0"
              >
                <ElBreadcrumbItem
                  v-for="(crumb, index) in breadcrumb"
                  :key="crumb.id"
                >
                  <span
                    class="hover:text-primary flex max-w-[10rem] cursor-pointer items-center gap-1 truncate sm:max-w-[14rem]"
                    :class="{
                      'text-foreground font-bold':
                        index === breadcrumb.length - 1,
                    }"
                    :title="crumb.name"
                    @click="goBreadcrumb(crumb)"
                  >
                    <Home v-if="index === 0" class="size-4 shrink-0" />
                    {{ crumb.name }}
                  </span>
                </ElBreadcrumbItem>
              </ElBreadcrumb>
              <span
                v-else
                class="text-foreground flex min-w-0 items-center gap-2 truncate font-medium"
                :title="displayName"
              >
                <Home class="size-4 shrink-0" />
                {{ displayName }}
              </span>
            </template>
            <template v-else>
              <div class="text-foreground flex min-w-0 items-center gap-2">
                <ElButton
                  v-if="previewFile || singlePreviewOpen"
                  text
                  size="small"
                  class="!px-1"
                  @click="closePreview"
                >
                  <ArrowLeft class="size-4" />
                </ElButton>
                <Share2
                  v-else
                  class="text-primary size-4 shrink-0"
                />
                <span
                  class="truncate font-medium"
                  :title="toolbarTitle || $t('file-manager.sharePageTitle')"
                >
                  {{
                    toolbarTitle ||
                    (isFolderShare
                      ? $t('file-manager.sharePageFolderTitle')
                      : $t('file-manager.sharePageTitle'))
                  }}
                </span>
              </div>
            </template>
          </div>

          <div class="flex shrink-0 items-center gap-2">
            <template v-if="unlocked && isFolderShare && !previewFile">
              <ElTooltip :content="$t('file-manager.listView')" placement="bottom">
                <ElButton
                  circle
                  :type="displayMode === 'list' ? 'primary' : 'default'"
                  @click="setDisplayMode('list')"
                >
                  <template #icon>
                    <List class="size-4" />
                  </template>
                </ElButton>
              </ElTooltip>
              <ElTooltip :content="$t('file-manager.gridView')" placement="bottom">
                <ElButton
                  circle
                  :type="displayMode === 'grid' ? 'primary' : 'default'"
                  @click="setDisplayMode('grid')"
                >
                  <template #icon>
                    <LayoutGrid class="size-4" />
                  </template>
                </ElButton>
              </ElTooltip>
            </template>

            <a
              v-if="showToolbarDownload"
              :href="isFolderShare ? downloadUrl : singleFileDownloadUrl"
              target="_blank"
              rel="noopener noreferrer"
            >
              <ElButton>
                <Download class="mr-1 size-3.5" />
                {{ $t('file-manager.sharePageDownload') }}
              </ElButton>
            </a>
          </div>
        </div>
      </div>

      <!-- 内容区 -->
      <div class="relative min-h-0 flex-1 overflow-hidden">
        <div
          v-if="loading"
          class="text-muted-foreground flex h-full items-center justify-center text-sm"
        >
          {{ $t('file-manager.sharePageLoading') }}
        </div>

        <div
          v-else-if="errorCode && !unlocked && !showPasswordForm"
          class="flex h-full flex-col items-center justify-center gap-2 px-4"
        >
          <ElEmpty :description="errorMessage(errorCode)" />
        </div>

        <!-- 提取码 -->
        <div
          v-else-if="showPasswordForm && meta"
          class="flex h-full items-center justify-center px-4"
        >
          <div class="w-full max-w-md">
            <div class="mb-5 text-center">
              <div
                class="bg-primary/10 text-primary mx-auto mb-3 flex size-12 items-center justify-center rounded-full"
              >
                <Lock class="size-5" />
              </div>
              <p
                class="text-foreground truncate text-base font-medium"
                :title="meta.name"
              >
                {{ meta.name }}
              </p>
              <p class="text-muted-foreground mt-1 text-xs">
                {{
                  meta.rootType === 'folder'
                    ? $t('file-manager.sharePageFolderLabel')
                    : formatSize(meta.fileSize)
                }}
              </p>
            </div>
            <div class="border-border rounded-lg border p-4">
              <div class="text-foreground mb-3 text-sm font-medium">
                {{ $t('file-manager.sharePagePasswordTitle') }}
              </div>
              <ElInput
                v-model="password"
                type="password"
                show-password
                class="mb-3"
                :placeholder="$t('file-manager.sharePagePasswordPlaceholder')"
                @keyup.enter="doUnlock()"
              />
              <ElButton
                type="primary"
                class="w-full"
                :loading="unlocking"
                @click="doUnlock()"
              >
                {{ $t('file-manager.sharePageUnlock') }}
              </ElButton>
            </div>
          </div>
        </div>

        <!-- 文件夹：文件预览 -->
        <div
          v-else-if="unlocked && isFolderShare && previewFile"
          class="flex h-full flex-col overflow-hidden"
        >
          <div
            class="bg-card flex min-h-0 flex-1 overflow-hidden"
            :class="
              canPreviewFolderDoc
                ? 'items-stretch p-2 md:p-3'
                : 'items-center justify-center'
            "
          >
            <div
              v-if="errorCode === 'PREVIEW_FAILED'"
              class="px-4 py-12 text-center text-sm text-[var(--el-color-warning)]"
            >
              {{ errorMessage('PREVIEW_FAILED') }}
            </div>
            <img
              v-else-if="canPreviewImage && streamUrl"
              :src="streamUrl"
              :alt="previewName"
              class="mx-auto max-h-[min(70vh,720px)] w-full max-w-4xl object-contain p-4"
              @error="handleMediaError"
            />
            <div
              v-else-if="canPreviewVideo && streamUrl"
              class="share-media-stage mx-auto w-full max-w-4xl overflow-auto px-4 py-4"
            >
              <VideoJsPlayer
                :key="`share-video-${previewFile.id}`"
                class="share-media-player"
                :src="streamUrl"
                kind="video"
                :file-ext="previewExt || undefined"
                @error="handleMediaError"
              />
            </div>
            <div
              v-else-if="canPreviewAudio && streamUrl"
              class="mx-auto w-full max-w-xl px-4 py-6"
            >
              <AudioPlayerCard
                :player-key="`share-audio-${previewFile.id}`"
                :src="streamUrl"
                :file-name="previewName"
                :file-ext="previewExt || undefined"
                @error="handleMediaError"
              />
            </div>
            <div
              v-else-if="
                canPreviewFolderDoc && streamUrl && unlocked?.accessToken
              "
              class="h-full min-h-0 w-full flex-1"
            >
              <ShareFilePreview
                :key="`share-doc-${previewFile.id}`"
                :stream-url="streamUrl"
                :file-id="previewFile.id"
                :file-name="previewName"
                :file-ext="previewExt || undefined"
                :share-token="token"
                :access-token="unlocked.accessToken"
                @error="handleMediaError"
              />
            </div>
            <div
              v-else
              class="text-muted-foreground mx-auto w-full max-w-md overflow-auto px-4 py-12 text-center text-sm"
            >
              <img
                :src="itemIcon(previewFile)"
                alt=""
                class="mx-auto mb-4 size-16 object-contain"
              />
              <p>{{ $t('file-manager.sharePagePreviewUnsupported') }}</p>
            </div>
          </div>
        </div>

        <!-- 文件夹：列表/网格 -->
        <div
          v-else-if="unlocked && isFolderShare"
          v-loading="listing"
          class="h-full overflow-y-auto"
        >
          <div
            v-if="folderItems.length === 0 && !listing"
            class="flex h-full items-center justify-center"
          >
            <ElEmpty :description="$t('file-manager.sharePageEmptyFolder')" />
          </div>

          <template v-else-if="displayMode === 'grid'">
            <div
              class="grid grid-cols-2 gap-4 px-4 py-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6"
            >
              <div
                v-for="item in folderItems"
                :key="item.id"
                class="border-border bg-card hover:bg-accent group relative flex cursor-pointer flex-col rounded-lg border p-4 transition-colors"
                @click="handleItemOpen(item)"
              >
                <div class="absolute right-2 top-2 z-10" @click.stop>
                  <a
                    v-if="item.type === 'file'"
                    :href="fileDownloadUrl(item)"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="hover:bg-accent bg-background/80 inline-flex rounded-full p-1 shadow-sm"
                    :title="$t('file-manager.sharePageDownload')"
                  >
                    <Download class="text-muted-foreground size-4" />
                  </a>
                </div>
                <div
                  class="flex flex-1 items-center justify-center overflow-hidden py-4"
                >
                  <img
                    v-if="
                      item.type === 'file' &&
                      isImageFile(item.name, item.fileExt) &&
                      fileStreamUrl(item)
                    "
                    :src="fileStreamUrl(item)"
                    class="h-16 w-full object-contain"
                    loading="lazy"
                  />
                  <img
                    v-else
                    :src="itemIcon(item)"
                    class="size-16 object-contain"
                    alt=""
                  />
                </div>
                <div class="px-2 text-center">
                  <span
                    class="block truncate text-sm font-medium"
                    :title="item.name"
                  >
                    {{ item.name }}
                  </span>
                  <span class="text-muted-foreground mt-1 block truncate text-xs">
                    {{
                      item.type === 'folder'
                        ? $t('file-manager.sharePageFolderLabel')
                        : formatSize(item.fileSize)
                    }}
                  </span>
                </div>
              </div>
            </div>
          </template>

          <template v-else>
            <div
              class="text-muted-foreground flex items-center gap-3 border-b border-[var(--el-border-color)] px-4 py-2.5 text-xs font-medium"
            >
              <div class="w-12"></div>
              <div class="min-w-0 flex-1">{{ $t('file-manager.name') }}</div>
              <div class="hidden w-24 text-right sm:block">
                {{ $t('file-manager.size') }}
              </div>
              <div class="hidden w-40 text-right md:block">
                {{ $t('file-manager.modifiedTime') }}
              </div>
              <div class="w-8"></div>
            </div>
            <div class="px-4">
              <div
                v-for="item in folderItems"
                :key="item.id"
                class="hover:bg-accent group flex min-h-12 cursor-pointer items-center gap-3 rounded-md px-0 py-3 transition-colors"
                @click="handleItemOpen(item)"
              >
                <div class="flex w-12 flex-shrink-0 items-center justify-center">
                  <img
                    v-if="
                      item.type === 'file' &&
                      isImageFile(item.name, item.fileExt) &&
                      fileStreamUrl(item)
                    "
                    :src="fileStreamUrl(item)"
                    class="size-10 rounded object-cover"
                    loading="lazy"
                  />
                  <img
                    v-else
                    :src="itemIcon(item)"
                    class="size-10 object-contain"
                    alt=""
                  />
                </div>
                <div class="min-w-0 flex-1">
                  <span class="block truncate text-sm" :title="item.name">
                    {{ item.name }}
                  </span>
                </div>
                <div
                  class="text-muted-foreground hidden w-24 flex-shrink-0 text-right text-xs sm:block"
                >
                  {{
                    item.type === 'folder' ? '-' : formatSize(item.fileSize)
                  }}
                </div>
                <div
                  class="text-muted-foreground hidden w-40 flex-shrink-0 text-right text-xs md:block"
                >
                  {{ formatTime(item.updatedAt) }}
                </div>
                <div class="w-8 flex-shrink-0 text-center" @click.stop>
                  <a
                    v-if="item.type === 'file'"
                    :href="fileDownloadUrl(item)"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="hover:bg-accent inline-flex rounded-full p-1"
                    :title="$t('file-manager.sharePageDownload')"
                  >
                    <Download class="text-muted-foreground size-4" />
                  </a>
                </div>
              </div>
            </div>
          </template>

          <p
            v-if="folderTruncated"
            class="text-muted-foreground py-4 text-center text-xs"
          >
            {{
              $t('file-manager.sharePageFolderTruncated', {
                shown: folderItems.length,
                total: folderTotal,
              })
            }}
          </p>
        </div>

        <!-- 单文件：信息落地页 -->
        <div
          v-else-if="unlocked && !singlePreviewOpen"
          class="flex h-full items-center justify-center overflow-auto px-4 py-8"
        >
          <div class="border-border bg-card w-full max-w-lg rounded-xl border p-6 sm:p-8">
            <div class="flex flex-col items-center text-center">
              <img
                :src="
                  getItemFileIcon({
                    type: 'file',
                    name: singleFileName,
                    file_ext: singleFileExt,
                  })
                "
                alt=""
                class="mb-4 size-20 object-contain"
              />
              <h2
                class="text-foreground mb-1 w-full truncate text-lg font-semibold"
                :title="singleFileName"
              >
                {{ singleFileName }}
              </h2>
              <p class="text-muted-foreground text-sm">
                {{ $t('file-manager.sharePageTitle') }}
              </p>
            </div>

            <dl class="border-border mt-6 space-y-3 border-t pt-5 text-sm">
              <div class="flex items-start justify-between gap-4">
                <dt class="text-muted-foreground shrink-0">
                  {{ $t('file-manager.sharePageFileSize') }}
                </dt>
                <dd class="text-foreground text-right">
                  {{ formatSize(unlocked.fileSize) }}
                </dd>
              </div>
              <div
                v-if="singleFileExt"
                class="flex items-start justify-between gap-4"
              >
                <dt class="text-muted-foreground shrink-0">
                  {{ $t('file-manager.sharePageFileType') }}
                </dt>
                <dd class="text-foreground text-right uppercase">
                  {{ singleFileExt }}
                </dd>
              </div>
              <div
                v-if="unlocked.mimeType"
                class="flex items-start justify-between gap-4"
              >
                <dt class="text-muted-foreground shrink-0">
                  {{ $t('file-manager.sharePageMimeType') }}
                </dt>
                <dd
                  class="text-foreground break-all text-right"
                  :title="unlocked.mimeType"
                >
                  {{ unlocked.mimeType }}
                </dd>
              </div>
              <div
                v-if="shareExpiresLabel"
                class="flex items-start justify-between gap-4"
              >
                <dt class="text-muted-foreground shrink-0">
                  {{ $t('file-manager.sharePageExpiresAt') }}
                </dt>
                <dd class="text-foreground text-right">
                  {{ shareExpiresLabel }}
                </dd>
              </div>
            </dl>

            <div class="mt-6 flex flex-col gap-3 sm:flex-row sm:justify-center">
              <a
                v-if="singleFileDownloadUrl"
                :href="singleFileDownloadUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="sm:flex-1"
              >
                <ElButton class="w-full">
                  <Download class="mr-1 size-4" />
                  {{ $t('file-manager.sharePageDownload') }}
                </ElButton>
              </a>
              <ElButton
                v-if="canPreviewSingleAny"
                type="primary"
                class="sm:flex-1"
                @click="openSinglePreview"
              >
                <Eye class="mr-1 size-4" />
                {{ $t('file-manager.sharePagePreview') }}
              </ElButton>
            </div>

            <p
              v-if="!canPreviewSingleAny"
              class="text-muted-foreground mt-4 text-center text-xs"
            >
              {{ $t('file-manager.sharePagePreviewUnsupported') }}
            </p>
          </div>
        </div>

        <!-- 单文件：预览 -->
        <div
          v-else-if="unlocked && singlePreviewOpen"
          class="flex h-full flex-col overflow-hidden"
        >
          <div
            class="bg-card flex min-h-0 flex-1 overflow-hidden"
            :class="
              canPreviewSingleDoc
                ? 'items-stretch p-2 md:p-3'
                : 'items-center justify-center'
            "
          >
            <div
              v-if="errorCode === 'PREVIEW_FAILED'"
              class="px-4 py-12 text-center text-sm text-[var(--el-color-warning)]"
            >
              {{ errorMessage('PREVIEW_FAILED') }}
            </div>
            <img
              v-else-if="canPreviewSingleImage && streamUrl"
              :src="streamUrl"
              :alt="singleFileName"
              class="mx-auto max-h-[min(70vh,720px)] w-full max-w-4xl object-contain p-4"
              @error="handleMediaError"
            />
            <div
              v-else-if="canPreviewSingleVideo && streamUrl"
              class="share-media-stage mx-auto w-full max-w-4xl overflow-auto px-4 py-4"
            >
              <VideoJsPlayer
                :key="`share-video-${unlocked.fileId}`"
                class="share-media-player"
                :src="streamUrl"
                kind="video"
                :file-ext="singleFileExt || undefined"
                @error="handleMediaError"
              />
            </div>
            <div
              v-else-if="canPreviewSingleAudio && streamUrl"
              class="mx-auto w-full max-w-xl px-4 py-6"
            >
              <AudioPlayerCard
                :player-key="`share-audio-${unlocked.fileId}`"
                :src="streamUrl"
                :file-name="singleFileName"
                :file-ext="singleFileExt || undefined"
                @error="handleMediaError"
              />
            </div>
            <div
              v-else-if="
                canPreviewSingleDoc && streamUrl && unlocked.accessToken
              "
              class="h-full min-h-0 w-full flex-1"
            >
              <ShareFilePreview
                :key="`share-doc-${unlocked.fileId}`"
                :stream-url="streamUrl"
                :file-id="unlocked.fileId"
                :file-name="singleFileName"
                :file-ext="singleFileExt || undefined"
                :share-token="token"
                :access-token="unlocked.accessToken"
                @error="handleMediaError"
              />
            </div>
            <div
              v-else
              class="text-muted-foreground mx-auto w-full max-w-md overflow-auto px-4 py-12 text-center text-sm"
            >
              <p>{{ $t('file-manager.sharePagePreviewUnsupported') }}</p>
            </div>
          </div>
        </div>

      </div>
    </div>
  </div>
</template>

<style scoped>
.share-media-stage {
  width: 100%;
}

.share-media-player {
  width: 100%;
  overflow: hidden;
  border-radius: 0.5rem;
}

</style>
