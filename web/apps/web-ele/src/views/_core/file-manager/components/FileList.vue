<script setup lang="ts">
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  watch,
} from 'vue';

import {
  Activity,
  Download,
  Eye,
  FileCode,
  FileSpreadsheet,
  FolderOpen,
  History,
  Info,
  MoreVertical,
  Move,
  NotebookPen,
  Pencil,
  Plus,
  RotateCcw,
  Share2,
  Trash2,
  Upload,
  Users,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElCheckbox,
  ElEmpty,
  ElButton,
  ElDropdown,
  ElMenu,
  ElMenuItem,
  ElMessage,
  ElMessageBox,
  ElImageViewer as ImageViewer,
  ElInfiniteScroll as vInfiniteScroll,
} from 'element-plus';

import {
  deleteItem,
  getFileAccess,
  getLibraryFiles,
  purgeTrashItems,
  recordRecentOpened,
  removeRecentOpened,
  restoreTrashItems,
} from '#/api/core/file';
import { getItemFileIcon } from '#/assets/file-icons';
import { IMAGE_PREVIEW_Z_INDEX } from '#/components/zq-form/shared/imagePreviewZIndex';
import {
  MEDIA_PLAYLIST_PAGE_SIZE,
  type MediaPlaylistQuery,
} from '#/composables/mediaPlaylist';
import { downloadFileById, getFileUrl } from '#/composables/useFileUrl';
import {
  isCodeFile,
  isImageDownloadOnlyFile,
  isImageFile,
  isMarkdownFile,
  isMediaFile,
  isOfficeFile,
  isOnlyOfficeEnabled,
  openFileCodeEditorFolder,
  openFileCodeEditorPage,
  openFileEditorFolder,
  openFileEditorPage,
  openFileFromFileManager,
  openFileMarkdownEditorFolder,
  openFileMarkdownEditorPage,
  openFilePreviewPage,
  openFileWorkspacePreviewFolder,
  openFileWorkspacePreviewPage,
} from '#/utils/file-preview';

import { fileKindsParam } from '../composables/browseQuery';
import {
  canEditItem,
  canManageItem,
  isLibraryView,
  LIBRARY_API_KIND,
  useFileManager,
} from '../composables/useFileManager';
import {
  collectUploadEntriesFromDataTransfer,
  useFileUploader,
} from '../composables/useFileUploader';
import CollaboratorsDialog from './CollaboratorsDialog.vue';
import CreateFileMenu from './CreateFileMenu.vue';
import FileActivityDrawer from './FileActivityDrawer.vue';
import FileDetailDialog from './FileDetailDialog.vue';
import RenameDialog from './RenameDialog.vue';
import VersionHistoryDrawer from './VersionHistoryDrawer.vue';

const {
  displayMode,
  layoutView,
  currentFolderId,
  fileList,
  loading,
  loadingMore,
  noMore,
  selectedFileIds,
  keyword,
  fileKinds,
  sortBy,
  sortOrder,
  breadcrumbs,
  navigateToFolder,
  locateToFolder,
  fetchFiles,
  loadMore,
  clearSelection,
  openMoveDialog,
  openCreateFolderDialog,
  openCreateFileDialog,
  bumpTree,
  canUploadHere,
} = useFileManager();

const { uploadFiles } = useFileUploader();

const renameDialogVisible = ref(false);
const collabDialogVisible = ref(false);
const shareDialogVisible = ref(false);
const versionDrawerVisible = ref(false);
const activityDrawerVisible = ref(false);
const detailDialogVisible = ref(false);
const currentItem = ref<any>(null);
const previewVisible = ref(false);
const previewUrlList = ref<string[]>([]);
const previewIds = ref<string[]>([]);
const previewInitialIndex = ref(0);
const previewFromLibrary = ref(false);
const previewFilterName = ref<string | undefined>();
const previewPage = ref(0);
const previewTotal = ref(0);
const previewLoadingMore = ref(false);
const imageUrlMap = ref<Map<string, string>>(new Map());

const contextMenuVisible = ref(false);
const contextMenuItem = ref<any>(null);
const contextMenuPos = ref({ x: 0, y: 0 });
const contextMenuRef = ref<HTMLElement | null>(null);
/** 每次打开递增，强制 ElMenu 重建以清除上次选中高亮 */
const contextMenuKey = ref(0);

const isTrash = computed(() => layoutView.value === 'trash');
const isRecent = computed(() => layoutView.value === 'recent');
const isLibrary = computed(() => isLibraryView(layoutView.value));
const selectedCount = computed(() => selectedFileIds.value.size);
const isDragging = ref(false);
let dragCounter = 0;

type RecentGroupKey = 'earlier' | 'last7Days' | 'today' | 'yesterday';

function getRecentGroupKey(iso?: null | string): RecentGroupKey {
  if (!iso) return 'earlier';
  // 兼容 "YYYY-MM-DD HH:mm:ss"（Safari 对空格分隔日期解析不稳定）
  const normalized =
    typeof iso === 'string' && iso.includes(' ') && !iso.includes('T')
      ? iso.replace(' ', 'T')
      : iso;
  const d = new Date(normalized);
  if (Number.isNaN(d.getTime())) return 'earlier';
  const now = new Date();
  const startOfToday = new Date(
    now.getFullYear(),
    now.getMonth(),
    now.getDate(),
  );
  const startOfYesterday = new Date(startOfToday);
  startOfYesterday.setDate(startOfYesterday.getDate() - 1);
  const startOfWeek = new Date(startOfToday);
  startOfWeek.setDate(startOfWeek.getDate() - 7);
  if (d >= startOfToday) return 'today';
  if (d >= startOfYesterday) return 'yesterday';
  if (d >= startOfWeek) return 'last7Days';
  return 'earlier';
}

const recentGroupLabel: Record<RecentGroupKey, string> = {
  today: 'file-manager.recentGroupToday',
  yesterday: 'file-manager.recentGroupYesterday',
  last7Days: 'file-manager.recentGroupLast7Days',
  earlier: 'file-manager.recentGroupEarlier',
};

const recentGroups = computed(() => {
  const order: RecentGroupKey[] = [
    'today',
    'yesterday',
    'last7Days',
    'earlier',
  ];
  const buckets = new Map<RecentGroupKey, any[]>();
  for (const key of order) buckets.set(key, []);
  for (const item of fileList.value) {
    const iso =
      (item as any).lastAccessedAt ||
      (item as any).last_accessed_at ||
      item.updated_time;
    const key = getRecentGroupKey(iso);
    buckets.get(key)!.push(item);
  }
  return order
    .map((key) => ({
      key,
      label: $t(recentGroupLabel[key]),
      items: buckets.get(key) || [],
    }))
    .filter((g) => g.items.length > 0);
});

/** 网格/列表统一分区：最近打开按时间分组，其它视图单区 */
const listSections = computed(() => {
  if (isRecent.value) return recentGroups.value;
  return [{ key: 'all', label: '', items: fileList.value }];
});

const hasDragFiles = (e: DragEvent) =>
  Array.from(e.dataTransfer?.types || []).includes('Files');

const handleDragEnter = (e: DragEvent) => {
  e.preventDefault();
  e.stopPropagation();
  if (isTrash.value || !canUploadHere.value || !hasDragFiles(e)) return;
  dragCounter++;
  isDragging.value = true;
};

const handleDragLeave = (e: DragEvent) => {
  e.preventDefault();
  e.stopPropagation();
  if (isTrash.value) return;
  dragCounter--;
  if (dragCounter <= 0) {
    dragCounter = 0;
    isDragging.value = false;
  }
};

const handleDragOver = (e: DragEvent) => {
  e.preventDefault();
  e.stopPropagation();
  if (isTrash.value || !canUploadHere.value || !hasDragFiles(e)) return;
  if (e.dataTransfer) {
    e.dataTransfer.dropEffect = 'copy';
  }
};

const handleDrop = async (e: DragEvent) => {
  e.preventDefault();
  e.stopPropagation();
  isDragging.value = false;
  dragCounter = 0;

  if (isTrash.value || !canUploadHere.value) {
    ElMessage.warning($t('file-manager.dragUploadDisabled'));
    return;
  }

  const { entries, structureLost } =
    await collectUploadEntriesFromDataTransfer(e.dataTransfer);
  if (entries.length === 0) return;
  if (structureLost) {
    ElMessage.warning($t('file-manager.dragStructureUnsupported'));
  }
  await uploadFiles(entries);
};

function getImageUrl(id: string): string {
  return imageUrlMap.value.get(id) || '';
}

async function loadImageUrls() {
  if (isTrash.value) return;
  const images = fileList.value.filter(
    (f) =>
      isImage(f.name, f.file_ext) && f.id && !imageUrlMap.value.has(f.id),
  );
  if (images.length === 0) return;

  const results = await Promise.allSettled(
    images.map(async (img) => {
      const url = await getFileUrl(img.id!);
      return { id: img.id!, url };
    }),
  );

  for (const result of results) {
    if (result.status === 'fulfilled' && result.value.url) {
      imageUrlMap.value.set(result.value.id, result.value.url);
    }
  }
}

/** 最近打开 / 回收站均可多选；普通目录仅可选有操作权的项 */
const canSelectItem = (item: any) =>
  isTrash.value || isRecent.value || canOperate(item);

const selectableItems = computed(() =>
  fileList.value.filter((item) => canSelectItem(item)),
);

const isAllSelected = computed(() => {
  const items = selectableItems.value;
  return (
    items.length > 0 &&
    items.every((item) => selectedFileIds.value.has(item.id!))
  );
});

const isIndeterminate = computed(() => {
  const items = selectableItems.value;
  const selected = items.filter((item) =>
    selectedFileIds.value.has(item.id!),
  );
  return selected.length > 0 && selected.length < items.length;
});

const handleSelectAll = (val: any) => {
  if (val) {
    selectedFileIds.value = new Set(
      selectableItems.value.map((item) => item.id!),
    );
  } else {
    clearSelection();
  }
};

watch(fileList, () => {
  loadImageUrls();
});

const handleGridSelect = (id: string, value: boolean) => {
  const next = new Set(selectedFileIds.value);
  if (value) next.add(id);
  else next.delete(id);
  selectedFileIds.value = next;
};

const isImage = (name?: string, ext?: string) => isImageFile(name, ext);

/** 解析文件所在父目录 id（最近打开 / 搜索等场景 parent_id 可能缺失） */
function getItemParentId(item: any): string | undefined {
  const direct = item.parent_id ?? item.parentId;
  if (direct != null && direct !== '') return String(direct);
  const crumbs = item.path_breadcrumb || item.pathBreadcrumb || [];
  const fromCrumb = crumbs[crumbs.length - 1]?.id;
  if (fromCrumb != null && fromCrumb !== '') return String(fromCrumb);
  if (!isRecent.value && !isLibrary.value && currentFolderId.value) {
    return String(currentFolderId.value);
  }
  return undefined;
}

function resolveFileRootContext(item: any): {
  rootId?: string;
  rootName?: string;
} {
  const rootId = getItemParentId(item);
  let rootName: string | undefined = item.parent_name || item.parentName;
  if (rootId != null && rootId !== '') {
    const rootKey = String(rootId);
    if (!rootName) {
      const hit = breadcrumbs.value.find((b) => String(b.id) === rootKey);
      if (hit?.name) {
        rootName = hit.name;
      }
    }
    if (!rootName) {
      const last = breadcrumbs.value[breadcrumbs.value.length - 1];
      if (last && String(last.id) === rootKey && last.name) {
        rootName = last.name;
      }
    }
    if (!rootName) {
      const crumbs = item.path_breadcrumb || item.pathBreadcrumb || [];
      const parentCrumb = crumbs[crumbs.length - 1];
      if (parentCrumb && String(parentCrumb.id) === rootKey) {
        rootName = parentCrumb.name;
      }
    }
  }
  return rootId
    ? {
        rootId: String(rootId),
        ...(rootName ? { rootName } : {}),
      }
    : {};
}

const isFolder = (item: any) => {
  return (item.file_type || item.fileType || item.type) === 'folder';
};

const resetImagePreviewState = () => {
  previewFromLibrary.value = false;
  previewFilterName.value = undefined;
  previewPage.value = 0;
  previewTotal.value = 0;
  previewIds.value = [];
  previewLoadingMore.value = false;
};

const loadMoreLibraryPreviewImages = async () => {
  if (
    !previewFromLibrary.value ||
    previewLoadingMore.value ||
    previewIds.value.length >= previewTotal.value ||
    previewPage.value < 1
  ) {
    return;
  }
  previewLoadingMore.value = true;
  try {
    const nextPage = previewPage.value + 1;
    const res = await getLibraryFiles(LIBRARY_API_KIND.images, {
      page: nextPage,
      pageSize: MEDIA_PLAYLIST_PAGE_SIZE,
      name: previewFilterName.value,
      sortBy: sortBy.value || 'default',
      sortOrder: sortOrder.value || 'desc',
    });
    const images = (res?.items || []).filter((f) =>
      isImage(f.name, f.file_ext),
    );
    const seen = new Set(previewIds.value);
    const fresh = images.filter((f) => f.id && !seen.has(f.id));
    if (fresh.length === 0) {
      previewTotal.value = previewIds.value.length;
      previewPage.value = nextPage;
      return;
    }
    const urls = await Promise.all(fresh.map((img) => getFileUrl(img.id!)));
    previewIds.value = [...previewIds.value, ...fresh.map((f) => f.id!)];
    previewUrlList.value = [...previewUrlList.value, ...urls];
    previewTotal.value = res?.total ?? previewIds.value.length;
    previewPage.value = nextPage;
  } catch (error) {
    console.error(error);
  } finally {
    previewLoadingMore.value = false;
  }
};

const handlePreviewSwitch = (index: number) => {
  const id = previewIds.value[index];
  if (id) {
    void recordRecentOpened(id).catch(() => {
      // ignore
    });
  }
  if (
    previewFromLibrary.value &&
    index >= previewUrlList.value.length - 3
  ) {
    void loadMoreLibraryPreviewImages();
  }
};

const handleItemOpen = async (item: any) => {
  if (isTrash.value || !item?.id) return;
  closeContextMenu();
  const type = item.file_type || item.fileType || item.type;

  if (type === 'folder') {
    navigateToFolder(item.id, item.name);
  } else if (isImageDownloadOnlyFile(item.name, item.file_ext)) {
    // HEIC 等：浏览器灯箱无法解码，提示后提供下载
    void recordRecentOpened(item.id).catch(() => {
      // ignore
    });
    try {
      await ElMessageBox.confirm(
        $t('file-manager.imagePreviewUnsupported'),
        $t('file-manager.tip'),
        {
          type: 'info',
          confirmButtonText: $t('file-manager.download'),
          cancelButtonText: $t('file-manager.cancel'),
        },
      );
      await downloadFileById(item.id, item.name || 'download');
    } catch (error) {
      if (error !== 'cancel') {
        console.error(error);
      }
    }
  } else if (isImage(item.name, item.file_ext)) {
    void recordRecentOpened(item.id).catch(() => {
      // ignore
    });
    resetImagePreviewState();

    if (isLibrary.value && layoutView.value === 'images') {
      // 「我的图片」：按查询条件分页，翻到末尾附近续载
      previewFromLibrary.value = true;
      previewFilterName.value = keyword.value.trim() || undefined;
      try {
        const res = await getLibraryFiles(LIBRARY_API_KIND.images, {
          page: 1,
          pageSize: MEDIA_PLAYLIST_PAGE_SIZE,
          name: previewFilterName.value,
          sortBy: sortBy.value || 'default',
          sortOrder: sortOrder.value || 'desc',
        });
        const images = (res?.items || []).filter((f) =>
          isImage(f.name, f.file_ext),
        );
        if (!images.some((f) => f.id === item.id)) {
          images.unshift(item);
        }
        previewIds.value = images.map((f) => f.id!);
        previewUrlList.value = await Promise.all(
          images.map((img) => getFileUrl(img.id!)),
        );
        previewTotal.value = Math.max(res?.total ?? 0, images.length);
        previewPage.value = 1;
        previewInitialIndex.value = Math.max(
          0,
          images.findIndex((img) => img.id === item.id),
        );
      } catch {
        const images = fileList.value.filter((f) =>
          isImage(f.name, f.file_ext),
        );
        previewIds.value = images.map((f) => f.id!);
        previewUrlList.value = await Promise.all(
          images.map((img) => getFileUrl(img.id!)),
        );
        previewTotal.value = images.length;
        previewPage.value = 1;
        previewInitialIndex.value = Math.max(
          0,
          images.findIndex((img) => img.id === item.id),
        );
      }
    } else {
      const images = fileList.value.filter((f) => isImage(f.name, f.file_ext));
      previewIds.value = images.map((f) => f.id!);
      previewUrlList.value = await Promise.all(
        images.map((img) => getFileUrl(img.id!)),
      );
      previewInitialIndex.value = Math.max(
        0,
        images.findIndex((img) => img.id === item.id),
      );
    }

    previewVisible.value = true;
  } else {
    // 播放列表与当前列表的筛选/排序保持一致
    let playlistQuery: MediaPlaylistQuery | undefined;
    const sort = {
      sortBy: sortBy.value || ('default' as const),
      sortOrder: sortOrder.value || ('desc' as const),
    };
    if (
      isLibrary.value &&
      (layoutView.value === 'videos' || layoutView.value === 'audio') &&
      isMediaFile(item.name, item.file_ext)
    ) {
      playlistQuery = {
        source: 'library',
        kind: layoutView.value === 'audio' ? 'audio' : 'video',
        ...(keyword.value.trim() ? { name: keyword.value.trim() } : {}),
        ...sort,
      };
    } else if (isMediaFile(item.name, item.file_ext)) {
      const kinds = fileKindsParam(fileKinds.value || []);
      playlistQuery = {
        source: 'folder',
        parentId: getItemParentId(item) ?? null,
        ...(kinds ? { fileKinds: kinds } : {}),
        ...sort,
      };
    }
    await openFileFromFileManager(String(item.id), item.name, item.file_ext, {
      playlistQuery,
      ...resolveFileRootContext(item),
    });
  }
};

const handleLocateItem = async (item: any) => {
  const crumbs =
    item.pathBreadcrumb || item.path_breadcrumb || ([] as Array<{ id: string; name: string }>);
  const hint = item.layoutHint || item.layout_hint;
  const layoutHint = hint === 'shared' ? 'shared' : 'files';
  let parentId =
    item.parent_id ||
    item.parentId ||
    crumbs[crumbs.length - 1]?.id ||
    null;
  const rootCrumb = {
    id: null as null | string,
    name:
      layoutHint === 'shared'
        ? $t('file-manager.sharedWithMe')
        : $t('file-manager.myFiles'),
  };
  let trail = [
    rootCrumb,
    ...crumbs.map((c: any) => ({ id: c.id as string, name: c.name as string })),
  ];

  // 仅文件共享 / 公开文件：父目录可能不可见，降级到对应视图根
  if (parentId) {
    try {
      const access = await getFileAccess(parentId);
      const raw = (access as any)?.data ?? access;
      if (!raw?.canView) {
        parentId = null;
        trail = [rootCrumb];
      }
    } catch {
      parentId = null;
      trail = [rootCrumb];
    }
  }

  await locateToFolder(parentId, trail, layoutHint);
};

const handleRemoveFromRecent = async (item: any) => {
  try {
    await removeRecentOpened(item.id);
    ElMessage.success($t('file-manager.removeFromRecentSuccess'));
    fetchFiles();
  } catch (error) {
    console.error(error);
  }
};

const closePreview = () => {
  previewVisible.value = false;
  resetImagePreviewState();
  previewUrlList.value = [];
};

const handleDownload = async (item: any) => {
  if (isFolder(item)) {
    ElMessage.warning($t('file-manager.folderDownloadNotSupported'));
    return;
  }

  try {
    await downloadFileById(item.id, item.name || 'download');
  } catch (error) {
    console.error('下载文件失败:', error);
    ElMessage.error($t('file-manager.downloadFailed'));
  }
};

const handleDelete = async (item: any) => {
  try {
    await ElMessageBox.confirm(
      $t('file-manager.deleteConfirm', { name: item.name }),
      $t('file-manager.tip'),
      {
        type: 'warning',
        confirmButtonText: $t('file-manager.confirm'),
        cancelButtonText: $t('file-manager.cancel'),
      },
    );

    await deleteItem(item.id);
    ElMessage.success($t('file-manager.movedToTrash'));
    bumpTree();
    fetchFiles();
  } catch (error) {
    if (error !== 'cancel') {
      console.error(error);
    }
  }
};

const handleRestore = async (item: any) => {
  try {
    await restoreTrashItems([item.id]);
    ElMessage.success($t('file-manager.restoreSuccess'));
    bumpTree();
    fetchFiles();
  } catch (error) {
    console.error(error);
  }
};

const handlePurge = async (item: any) => {
  try {
    await ElMessageBox.confirm(
      $t('file-manager.permanentDeleteConfirm', { name: item.name }),
      $t('file-manager.tip'),
      {
        type: 'warning',
        confirmButtonText: $t('file-manager.confirm'),
        cancelButtonText: $t('file-manager.cancel'),
      },
    );
    await purgeTrashItems([item.id]);
    ElMessage.success($t('file-manager.permanentDeleteSuccess'));
    bumpTree();
    fetchFiles();
  } catch (error) {
    if (error !== 'cancel') console.error(error);
  }
};

const openRenameDialog = (item: any) => {
  currentItem.value = item;
  renameDialogVisible.value = true;
};

const openCollabDialog = (item: any) => {
  currentItem.value = item;
  collabDialogVisible.value = true;
};

const openShareDialog = (item: any) => {
  currentItem.value = item;
  shareDialogVisible.value = true;
};

const openVersionDrawer = (item: any) => {
  currentItem.value = item;
  versionDrawerVisible.value = true;
};

const openActivityDrawer = (item: any) => {
  currentItem.value = item;
  activityDrawerVisible.value = true;
};

const openDetailDialog = (item: any) => {
  currentItem.value = item;
  detailDialogVisible.value = true;
};

const handleAction = (action: string, item: any) => {
  switch (action) {
    case 'activity': {
      openActivityDrawer(item);
      break;
    }
    case 'collaborate': {
      openCollabDialog(item);
      break;
    }
    case 'details': {
      openDetailDialog(item);
      break;
    }
    case 'share': {
      openShareDialog(item);
      break;
    }
    case 'delete': {
      handleDelete(item);
      break;
    }
    case 'download': {
      handleDownload(item);
      break;
    }
    case 'locate': {
      void handleLocateItem(item);
      break;
    }
    case 'move': {
      openMoveDialog([item.id]);
      break;
    }
    case 'open': {
      handleItemOpen(item);
      break;
    }
    case 'openMarkdownEditor': {
      if (!item?.id) break;
      if (isFolder(item)) {
        openFileMarkdownEditorFolder(String(item.id), item.name);
        break;
      }
      if (!isMarkdownFile(item.name, item.file_ext)) break;
      void recordRecentOpened(item.id).catch(() => {
        // ignore
      });
      openFileMarkdownEditorPage(
        String(item.id),
        item.name,
        item.file_ext,
        'edit',
        undefined,
        resolveFileRootContext(item),
      );
      break;
    }
    case 'openCodeEditor': {
      if (!item?.id) break;
      if (isFolder(item)) {
        openFileCodeEditorFolder(String(item.id), item.name);
        break;
      }
      if (!isCodeFile(item.name, item.file_ext)) break;
      void recordRecentOpened(item.id).catch(() => {
        // ignore
      });
      openFileCodeEditorPage(
        String(item.id),
        item.name,
        item.file_ext,
        'edit',
        undefined,
        resolveFileRootContext(item),
      );
      break;
    }
    case 'openOfficeEditor': {
      void handleOpenOfficeEditor(item);
      break;
    }
    case 'openWorkspacePreview': {
      if (!item?.id || !isFolder(item)) break;
      openFileWorkspacePreviewFolder(String(item.id), item.name);
      break;
    }
    case 'openWorkspacePreviewFile': {
      if (!item?.id || isFolder(item)) break;
      void recordRecentOpened(item.id).catch(() => {
        // ignore
      });
      openFileWorkspacePreviewPage(
        String(item.id),
        item.name,
        item.file_ext,
        resolveFileRootContext(item),
      );
      break;
    }
    case 'purge': {
      handlePurge(item);
      break;
    }
    case 'removeRecent': {
      void handleRemoveFromRecent(item);
      break;
    }
    case 'rename': {
      openRenameDialog(item);
      break;
    }
    case 'restore': {
      handleRestore(item);
      break;
    }
    case 'versions': {
      openVersionDrawer(item);
      break;
    }
  }
};

async function handleOpenOfficeEditor(item: any) {
  if (!item?.id) return;
  if (isFolder(item)) {
    openFileEditorFolder(String(item.id), item.name);
    return;
  }
  if (!isOfficeFile(item.name, item.file_ext)) return;
  void recordRecentOpened(item.id).catch(() => {
    // ignore
  });
  const rootCtx = resolveFileRootContext(item);
  if (await isOnlyOfficeEnabled()) {
    openFileEditorPage(
      String(item.id),
      item.name,
      item.file_ext,
      'edit',
      rootCtx,
    );
    return;
  }
  // OnlyOffice 未启用时回退 vue-office 预览页（与 openFileSmart 一致）
  openFilePreviewPage(String(item.id), item.name, item.file_ext);
}

const canOperate = (item: any) => canManageItem(item);
const canEdit = (item: any) => canEditItem(item);

function clampMenuPosition(
  x: number,
  y: number,
  menuW: number,
  menuH: number,
) {
  return {
    x: Math.max(8, Math.min(x, window.innerWidth - menuW - 8)),
    y: Math.max(8, Math.min(y, window.innerHeight - menuH - 8)),
  };
}

async function openContextMenuAt(x: number, y: number, item: any) {
  contextMenuItem.value = item;
  contextMenuKey.value += 1;
  // 先用估算尺寸定位，渲染后再按真实尺寸贴边
  contextMenuPos.value = clampMenuPosition(x, y, 180, 200);
  contextMenuVisible.value = true;
  await nextTick();
  const el = contextMenuRef.value;
  if (!el || !contextMenuVisible.value) return;
  const rect = el.getBoundingClientRect();
  contextMenuPos.value = clampMenuPosition(
    x,
    y,
    rect.width || 180,
    rect.height || 200,
  );
}

/** 右键打开菜单 */
function handleItemContextMenu(e: MouseEvent, item: any) {
  e.preventDefault();
  e.stopPropagation();
  void openContextMenuAt(e.clientX, e.clientY, item);
}

/** 右上角图标打开菜单 */
function handleMenuIconClick(e: MouseEvent, item: any) {
  e.preventDefault();
  e.stopPropagation();
  const target = e.currentTarget as HTMLElement | null;
  const rect = target?.getBoundingClientRect();
  if (rect) {
    void openContextMenuAt(rect.left, rect.bottom + 4, item);
  } else {
    void openContextMenuAt(e.clientX, e.clientY, item);
  }
}

function closeContextMenu() {
  contextMenuVisible.value = false;
  contextMenuItem.value = null;
}

function onContextMenuSelect(index: string) {
  const item = contextMenuItem.value;
  closeContextMenu();
  if (item) handleAction(index, item);
}

function onContextMenuKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && contextMenuVisible.value) {
    closeContextMenu();
  }
}

/** 遮罩上右键：关闭后命中下层文件项并打开新菜单（避免必须点两次） */
function onMaskContextMenu(e: MouseEvent) {
  e.preventDefault();
  e.stopPropagation();
  const { clientX: x, clientY: y } = e;
  closeContextMenu();
  void nextTick(() => {
    const hit = document
      .elementsFromPoint(x, y)
      .find((node) =>
        (node as HTMLElement).closest?.('[data-file-item-id]'),
      ) as HTMLElement | undefined;
    const host = hit?.closest?.('[data-file-item-id]') as HTMLElement | null;
    const id = host?.dataset?.fileItemId;
    if (!id) return;
    const item = fileList.value.find((f) => f.id === id);
    if (item) void openContextMenuAt(x, y, item);
  });
}

onMounted(() => {
  fetchFiles();
  window.addEventListener('resize', closeContextMenu);
  document.addEventListener('keydown', onContextMenuKeydown);
});

onBeforeUnmount(() => {
  window.removeEventListener('resize', closeContextMenu);
  document.removeEventListener('keydown', onContextMenuKeydown);
});

const formatSize = (size?: number) => {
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
};

const displayOwnerName = (item: any) =>
  item?.creator_name ||
  item?.creatorName ||
  item?.owner_name ||
  item?.ownerName ||
  '-';

const displayModifierName = (item: any) =>
  item?.modifier_name ||
  item?.modifierName ||
  item?.updater_name ||
  item?.updaterName ||
  displayOwnerName(item);

const formatLibraryPath = (item: any) => {
  const crumbs =
    item.pathBreadcrumb || item.path_breadcrumb || ([] as Array<{ name: string }>);
  const hint = item.layoutHint || item.layout_hint;
  const rootLabel =
    hint === 'shared'
      ? $t('file-manager.sharedWithMe')
      : $t('file-manager.myFiles');
  if (!crumbs.length) return rootLabel;
  return [rootLabel, ...crumbs.map((c: any) => c.name)].join(' / ');
};

const emptyDescription = computed(() => {
  if (isTrash.value) return $t('file-manager.trashEmpty');
  if (isRecent.value) return $t('file-manager.recentEmpty');
  if (layoutView.value === 'videos') return $t('file-manager.myVideosEmpty');
  if (layoutView.value === 'images') return $t('file-manager.myImagesEmpty');
  if (layoutView.value === 'audio') return $t('file-manager.myAudioEmpty');
  if (layoutView.value === 'documents')
    return $t('file-manager.myDocumentsEmpty');
  if (keyword.value.trim()) return $t('file-manager.searchEmpty');
  if (layoutView.value === 'shared') return $t('file-manager.sharedEmpty');
  return $t('file-manager.noFiles');
});
</script>

<template>
  <div
    v-loading="loading"
    v-infinite-scroll="loadMore"
    :infinite-scroll-disabled="noMore || loadingMore"
    :infinite-scroll-distance="200"
    class="relative h-full w-full overflow-y-auto"
    @dragenter="handleDragEnter"
    @dragleave="handleDragLeave"
    @dragover="handleDragOver"
    @drop="handleDrop"
    @scroll.passive="closeContextMenu"
  >
    <div
      v-if="isDragging && canUploadHere"
      class="border-primary bg-primary/10 pointer-events-none absolute inset-2 z-50 flex flex-col items-center justify-center rounded-xl border-2 border-dashed"
    >
      <Upload class="text-primary mb-3 size-12" />
      <p class="text-primary text-base font-medium">
        {{ $t('file-manager.dragUploadHint') }}
      </p>
      <p class="text-muted-foreground mt-1 text-sm">
        {{ $t('file-manager.dragUploadSubHint') }}
      </p>
    </div>

    <div
      v-if="fileList.length === 0 && !loading"
      class="flex h-full flex-col items-center justify-center gap-2"
    >
      <ElEmpty :description="emptyDescription" />
      <p
        v-if="!isTrash && !isRecent && !isLibrary"
        class="text-muted-foreground -mt-4 text-xs"
      >
        {{ $t('file-manager.dragUploadEmptyHint') }}
      </p>
      <div
        v-if="canUploadHere && !keyword.trim()"
        class="mt-1 flex items-center gap-2"
      >
        <ElDropdown trigger="click">
          <ElButton type="primary" size="small">
            <Plus class="mr-1 size-3.5" />
            {{ $t('file-manager.new') }}
          </ElButton>
          <template #dropdown>
            <CreateFileMenu
              @folder="openCreateFolderDialog"
              @file="openCreateFileDialog"
            />
          </template>
        </ElDropdown>
      </div>
    </div>

    <template v-else-if="displayMode === 'grid'">
      <div
        class="bg-background sticky top-0 z-20 mx-4 flex items-center rounded-[10px] px-4 py-2"
      >
        <ElCheckbox
          :model-value="isAllSelected"
          :indeterminate="isIndeterminate"
          @change="handleSelectAll"
        >
          {{ $t('file-manager.selectAll') }}
          {{ selectedCount > 0 ? `(${selectedCount})` : '' }}
        </ElCheckbox>
      </div>
      <div v-for="section in listSections" :key="section.key">
        <div
          v-if="section.label"
          class="text-muted-foreground px-4 pb-1 pt-3 text-xs font-semibold"
        >
          {{ section.label }}
        </div>
        <div
          class="grid grid-cols-2 gap-4 px-4 py-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 xl:grid-cols-6"
        >
          <div
            v-for="item in section.items"
            :key="item.id"
            class="bg-card hover:bg-accent group relative flex cursor-pointer flex-col rounded-lg p-4 transition-colors"
            :class="{
              'ring-primary bg-accent ring-2': selectedFileIds.has(item.id!),
            }"
            :data-file-item-id="item.id"
            @click="handleItemOpen(item)"
            @contextmenu="handleItemContextMenu($event, item)"
          >
            <div
              class="absolute left-2 top-2 z-10 transition-opacity"
              :class="
                selectedFileIds.has(item.id!)
                  ? 'opacity-100'
                  : 'opacity-0 group-hover:opacity-100'
              "
              @click.stop
            >
              <ElCheckbox
                :model-value="selectedFileIds.has(item.id!)"
                :disabled="!canSelectItem(item)"
                @change="(val) => handleGridSelect(item.id!, Boolean(val))"
              />
            </div>

            <div class="absolute right-2 top-2 z-10" @click.stop>
              <button
                type="button"
                class="hover:bg-accent rounded-full p-1 opacity-0 group-hover:opacity-100"
                @click="handleMenuIconClick($event, item)"
              >
                <MoreVertical class="text-muted-foreground size-4" />
              </button>
            </div>

            <div
              class="flex flex-1 items-center justify-center overflow-hidden py-4"
            >
              <template v-if="isImage(item.name, item.file_ext) && !isTrash">
                <img
                  v-if="getImageUrl(item.id!)"
                  :src="getImageUrl(item.id!)"
                  class="h-16 w-full object-contain"
                  loading="lazy"
                />
                <div
                  v-else
                  class="bg-muted h-16 w-full animate-pulse rounded"
                ></div>
              </template>
              <img
                v-else
                :src="getItemFileIcon(item)"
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
              <span
                v-if="isLibrary"
                class="text-muted-foreground mt-0.5 block truncate text-xs"
                :title="formatLibraryPath(item)"
              >
                {{ formatLibraryPath(item) }}
              </span>
              <span
                v-if="isTrash && item.deleted_at"
                class="text-muted-foreground mt-1 block truncate text-xs"
              >
                {{ String(item.deleted_at).substring(0, 16) }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </template>

    <template v-else>
      <div
        class="bg-background text-muted-foreground sticky top-0 z-20 flex items-center gap-3 mx-4 pr-2 py-2 text-xs font-medium rounded-[10px]"
      >
        <div
          class="flex w-12 flex-shrink-0 items-center justify-center"
          @click.stop
        >
          <ElCheckbox
            :model-value="isAllSelected"
            :indeterminate="isIndeterminate"
            :title="
              selectedCount > 0
                ? `${$t('file-manager.selectAll')} (${selectedCount})`
                : $t('file-manager.selectAll')
            "
            @change="handleSelectAll"
          />
        </div>
        <div class="min-w-0 flex-1 text-left">
          {{ $t('file-manager.name') }}
        </div>
        <div class="hidden w-24 flex-shrink-0 text-right sm:block">
          {{ $t('file-manager.size') }}
        </div>
        <div class="hidden w-28 flex-shrink-0 text-left lg:block">
          {{ $t('file-manager.ownerLabel') }}
        </div>
        <div class="hidden w-28 flex-shrink-0 text-left lg:block">
          {{ $t('file-manager.lastModifier') }}
        </div>
        <div class="hidden w-40 flex-shrink-0 text-right md:block">
          {{
            isTrash
              ? $t('file-manager.deletedAt')
              : isRecent
                ? $t('file-manager.accessedAt')
                : $t('file-manager.modifiedTime')
          }}
        </div>
        <div class="w-8 flex-shrink-0"></div>
      </div>
      <div class="px-4">
        <template v-for="section in listSections" :key="section.key">
          <div
            v-if="section.label"
            class="text-muted-foreground pb-1 pt-3 text-xs font-semibold"
          >
            {{ section.label }}
          </div>
          <div
            v-for="item in section.items"
            :key="item.id"
            class="hover:bg-accent group flex min-h-12 cursor-pointer items-center gap-3 rounded-md px-0 py-3 transition-colors"
            :class="{
              'bg-accent': selectedFileIds.has(item.id!),
            }"
            :data-file-item-id="item.id"
            @click="handleItemOpen(item)"
            @contextmenu="handleItemContextMenu($event, item)"
          >
            <div
              class="relative flex w-12 flex-shrink-0 items-center justify-center"
            >
              <div
                class="absolute inset-0 z-10 flex items-center justify-center transition-opacity"
                :class="
                  selectedFileIds.has(item.id!)
                    ? 'opacity-100'
                    : 'opacity-0 group-hover:opacity-100'
                "
                @click.stop
              >
                <ElCheckbox
                  :model-value="selectedFileIds.has(item.id!)"
                  :disabled="!canSelectItem(item)"
                  @change="(val) => handleGridSelect(item.id!, Boolean(val))"
                />
              </div>
              <template v-if="isImage(item.name, item.file_ext) && !isTrash">
                <img
                  v-if="getImageUrl(item.id!)"
                  :src="getImageUrl(item.id!)"
                  class="size-10 rounded object-cover transition-opacity"
                  :class="{
                    'opacity-0': selectedFileIds.has(item.id!),
                    'group-hover:opacity-0': !selectedFileIds.has(item.id!),
                  }"
                  loading="lazy"
                />
                <div
                  v-else
                  class="bg-muted size-10 animate-pulse rounded"
                ></div>
              </template>
              <img
                v-else
                :src="getItemFileIcon(item)"
                class="size-10 object-contain transition-opacity"
                :class="{
                  'opacity-0': selectedFileIds.has(item.id!),
                  'group-hover:opacity-0': !selectedFileIds.has(item.id!),
                }"
                alt=""
              />
            </div>
            <div class="min-w-0 flex-1">
              <span class="block truncate text-sm" :title="item.name">{{
                item.name
              }}</span>
              <span
                v-if="isLibrary"
                class="text-muted-foreground mt-0.5 block truncate text-xs"
                :title="formatLibraryPath(item)"
              >
                {{ formatLibraryPath(item) }}
              </span>
            </div>
            <div
              class="text-muted-foreground hidden w-24 flex-shrink-0 text-right text-xs sm:block"
            >
              {{
                isFolder(item) ? '-' : formatSize(item.file_size || item.size)
              }}
            </div>
            <div
              class="text-muted-foreground hidden w-28 flex-shrink-0 truncate text-left text-xs lg:block"
              :title="displayOwnerName(item)"
            >
              {{ displayOwnerName(item) }}
            </div>
            <div
              class="text-muted-foreground hidden w-28 flex-shrink-0 truncate text-left text-xs lg:block"
              :title="displayModifierName(item)"
            >
              {{ displayModifierName(item) }}
            </div>
            <div
              class="text-muted-foreground hidden w-40 flex-shrink-0 text-right text-xs md:block"
            >
              {{
                isTrash
                  ? String(item.deleted_at || '').substring(0, 16)
                  : isRecent
                    ? String(
                        (item as any).lastAccessedAt ||
                          (item as any).last_accessed_at ||
                          item.updated_time ||
                          '',
                      )
                        .replace('T', ' ')
                        .substring(0, 16)
                    : item.updated_time?.substring(0, 16)
              }}
            </div>
            <div class="w-8 flex-shrink-0 text-center" @click.stop>
              <button
                type="button"
                class="hover:bg-accent rounded-full p-1 opacity-0 group-hover:opacity-100"
                @click="handleMenuIconClick($event, item)"
              >
                <MoreVertical class="text-muted-foreground size-4" />
              </button>
            </div>
          </div>
        </template>
      </div>
    </template>

    <div
      v-if="fileList.length > 0"
      class="text-muted-foreground flex items-center justify-center py-4 text-xs"
    >
      <template v-if="loadingMore">
        <span class="mr-2 animate-spin">&#9696;</span>
        {{ $t('common.loading') }}
      </template>
      <template v-else-if="noMore">
        {{ $t('common.noMore') }}
      </template>
    </div>

    <RenameDialog v-model:visible="renameDialogVisible" :item="currentItem" />

    <CollaboratorsDialog
      v-model:visible="collabDialogVisible"
      mode="collaborate"
      :file-id="currentItem?.id || ''"
      :file-name="currentItem?.name || ''"
      :is-folder="!!currentItem && isFolder(currentItem)"
    />

    <CollaboratorsDialog
      v-model:visible="shareDialogVisible"
      mode="share"
      :file-id="currentItem?.id || ''"
      :file-name="currentItem?.name || ''"
      :is-folder="!!currentItem && isFolder(currentItem)"
    />

    <VersionHistoryDrawer
      v-model:visible="versionDrawerVisible"
      :file-id="currentItem?.id || ''"
      :file-name="currentItem?.name || ''"
      :can-rollback="
        !!currentItem && canEdit(currentItem) && !isFolder(currentItem)
      "
      @rolled-back="fetchFiles"
    />

    <FileActivityDrawer
      v-model:visible="activityDrawerVisible"
      :file-id="currentItem?.id || ''"
    />

    <FileDetailDialog
      v-model:visible="detailDialogVisible"
      :file-id="currentItem?.id || ''"
    />

    <ImageViewer
      v-if="previewVisible"
      :url-list="previewUrlList"
      :initial-index="previewInitialIndex"
      :z-index="IMAGE_PREVIEW_Z_INDEX"
      @close="closePreview"
      @switch="handlePreviewSwitch"
    />

    <Teleport to="body">
      <!-- 遮罩吞掉外部点击，避免关闭菜单时误触底层项 -->
      <div
        v-if="contextMenuVisible && contextMenuItem"
        class="file-item-context-menu-mask"
        @mousedown.prevent="closeContextMenu"
        @contextmenu="onMaskContextMenu"
      />
      <div
        v-if="contextMenuVisible && contextMenuItem"
        ref="contextMenuRef"
        class="file-item-context-menu"
        :style="{
          left: `${contextMenuPos.x}px`,
          top: `${contextMenuPos.y}px`,
        }"
        @click.stop
        @contextmenu.prevent
      >
        <ElMenu
          :key="contextMenuKey"
          mode="vertical"
          :ellipsis="false"
          class="file-item-context-menu__el"
          @select="onContextMenuSelect"
        >
          <template v-if="isTrash">
            <ElMenuItem index="restore">
              <RotateCcw class="mr-2 size-4" />
              <span>{{ $t('file-manager.restore') }}</span>
            </ElMenuItem>
            <ElMenuItem index="details" class="is-divided">
              <Info class="mr-2 size-4" />
              <span>{{ $t('file-manager.details') }}</span>
            </ElMenuItem>
            <ElMenuItem index="purge" class="is-danger">
              <Trash2 class="mr-2 size-4" />
              <span>{{ $t('file-manager.permanentDelete') }}</span>
            </ElMenuItem>
          </template>
          <template v-else-if="isRecent">
            <ElMenuItem index="open">
              <FolderOpen class="mr-2 size-4" />
              <span>{{ $t('file-manager.open') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="isFolder(contextMenuItem)"
              index="openWorkspacePreview"
            >
              <Eye class="mr-2 size-4" />
              <span>{{ $t('file-manager.openWithWorkspacePreview') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="
                isFolder(contextMenuItem) ||
                isMarkdownFile(contextMenuItem.name, contextMenuItem.file_ext)
              "
              index="openMarkdownEditor"
            >
              <NotebookPen class="mr-2 size-4" />
              <span>{{ $t('file-manager.openWithMarkdownEditor') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="
                isFolder(contextMenuItem) ||
                isCodeFile(contextMenuItem.name, contextMenuItem.file_ext)
              "
              index="openCodeEditor"
            >
              <FileCode class="mr-2 size-4" />
              <span>{{ $t('file-manager.openWithCodeEditor') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="
                isFolder(contextMenuItem) ||
                isOfficeFile(contextMenuItem.name, contextMenuItem.file_ext)
              "
              index="openOfficeEditor"
            >
              <FileSpreadsheet class="mr-2 size-4" />
              <span>{{ $t('file-manager.openWithOfficeEditor') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="
                !isFolder(contextMenuItem) &&
                isMediaFile(contextMenuItem.name, contextMenuItem.file_ext)
              "
              index="openWorkspacePreviewFile"
            >
              <Eye class="mr-2 size-4" />
              <span>{{ $t('file-manager.openWithWorkspacePreview') }}</span>
            </ElMenuItem>
            <ElMenuItem index="locate">
              <FolderOpen class="mr-2 size-4" />
              <span>{{ $t('file-manager.locateInFolder') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="!isFolder(contextMenuItem)"
              index="download"
            >
              <Download class="mr-2 size-4" />
              <span>{{ $t('file-manager.download') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="!isFolder(contextMenuItem)"
              index="versions"
            >
              <History class="mr-2 size-4" />
              <span>{{ $t('file-manager.versionHistory') }}</span>
            </ElMenuItem>
            <ElMenuItem index="activity">
              <Activity class="mr-2 size-4" />
              <span>{{ $t('file-manager.activityLog') }}</span>
            </ElMenuItem>
            <ElMenuItem index="details" class="is-divided">
              <Info class="mr-2 size-4" />
              <span>{{ $t('file-manager.details') }}</span>
            </ElMenuItem>
            <ElMenuItem index="removeRecent">
              <Trash2 class="mr-2 size-4" />
              <span>{{ $t('file-manager.removeFromRecent') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="canOperate(contextMenuItem)"
              index="delete"
              class="is-danger"
            >
              <Trash2 class="mr-2 size-4" />
              <span>{{ $t('file-manager.delete') }}</span>
            </ElMenuItem>
          </template>
          <template v-else>
            <ElMenuItem index="open">
              <FolderOpen class="mr-2 size-4" />
              <span>{{ $t('file-manager.open') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="isFolder(contextMenuItem)"
              index="openWorkspacePreview"
            >
              <Eye class="mr-2 size-4" />
              <span>{{ $t('file-manager.openWithWorkspacePreview') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="
                isFolder(contextMenuItem) ||
                isMarkdownFile(contextMenuItem.name, contextMenuItem.file_ext)
              "
              index="openMarkdownEditor"
            >
              <NotebookPen class="mr-2 size-4" />
              <span>{{ $t('file-manager.openWithMarkdownEditor') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="
                isFolder(contextMenuItem) ||
                isCodeFile(contextMenuItem.name, contextMenuItem.file_ext)
              "
              index="openCodeEditor"
            >
              <FileCode class="mr-2 size-4" />
              <span>{{ $t('file-manager.openWithCodeEditor') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="
                isFolder(contextMenuItem) ||
                isOfficeFile(contextMenuItem.name, contextMenuItem.file_ext)
              "
              index="openOfficeEditor"
            >
              <FileSpreadsheet class="mr-2 size-4" />
              <span>{{ $t('file-manager.openWithOfficeEditor') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="
                !isFolder(contextMenuItem) &&
                isMediaFile(contextMenuItem.name, contextMenuItem.file_ext)
              "
              index="openWorkspacePreviewFile"
            >
              <Eye class="mr-2 size-4" />
              <span>{{ $t('file-manager.openWithWorkspacePreview') }}</span>
            </ElMenuItem>
            <ElMenuItem v-if="isLibrary" index="locate">
              <FolderOpen class="mr-2 size-4" />
              <span>{{ $t('file-manager.locateInFolder') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="!isFolder(contextMenuItem)"
              index="download"
            >
              <Download class="mr-2 size-4" />
              <span>{{ $t('file-manager.download') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="!isFolder(contextMenuItem)"
              index="versions"
            >
              <History class="mr-2 size-4" />
              <span>{{ $t('file-manager.versionHistory') }}</span>
            </ElMenuItem>
            <ElMenuItem index="activity">
              <Activity class="mr-2 size-4" />
              <span>{{ $t('file-manager.activityLog') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="canOperate(contextMenuItem)"
              index="collaborate"
            >
              <Users class="mr-2 size-4" />
              <span>{{ $t('file-manager.collaborate') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="canOperate(contextMenuItem)"
              index="share"
            >
              <Share2 class="mr-2 size-4" />
              <span>{{ $t('file-manager.shareMenu') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="canOperate(contextMenuItem)"
              index="move"
              class="is-divided"
            >
              <Move class="mr-2 size-4" />
              <span>{{ $t('file-manager.move') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="canOperate(contextMenuItem)"
              index="rename"
            >
              <Pencil class="mr-2 size-4" />
              <span>{{ $t('file-manager.rename') }}</span>
            </ElMenuItem>
            <ElMenuItem
              index="details"
              :class="canOperate(contextMenuItem) ? '' : 'is-divided'"
            >
              <Info class="mr-2 size-4" />
              <span>{{ $t('file-manager.details') }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="canOperate(contextMenuItem)"
              index="delete"
              class="is-danger"
            >
              <Trash2 class="mr-2 size-4" />
              <span>{{ $t('file-manager.delete') }}</span>
            </ElMenuItem>
          </template>
        </ElMenu>
      </div>
    </Teleport>
  </div>
</template>

<style>
/* Teleport 到 body，需非 scoped */
.file-item-context-menu-mask {
  position: fixed;
  inset: 0;
  z-index: 3999;
}

.file-item-context-menu {
  position: fixed;
  z-index: 4000;
  min-width: 180px;
  overflow: hidden;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  background: var(--el-bg-color-overlay);
  box-shadow: var(--el-box-shadow-light);
}

.file-item-context-menu .file-item-context-menu__el {
  border-right: none !important;
  background: transparent !important;
}

.file-item-context-menu .el-menu-item {
  display: flex !important;
  align-items: center;
  height: 36px !important;
  margin: 0;
  padding: 0 14px !important;
  line-height: 36px !important;
  border-radius: 0;
}

.file-item-context-menu .el-menu-item.is-divided {
  margin-top: 4px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.file-item-context-menu .el-menu-item.is-danger {
  color: var(--el-color-danger) !important;
}

.file-item-context-menu .el-menu-item.is-danger:hover {
  background: var(--el-color-danger-light-9) !important;
  color: var(--el-color-danger) !important;
}
</style>
