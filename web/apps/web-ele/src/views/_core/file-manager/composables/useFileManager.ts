import type { SystemFileManagerApi } from '#/api/core/file';

import {
  computed,
  inject,
  provide,
  ref,
  shallowRef,
  type ComputedRef,
  type InjectionKey,
  type Ref,
} from 'vue';

import { useLocalStorage } from '@vueuse/core';
import { $t } from '@vben/locales';

import {
  getFileAccess,
  getFileDetail,
  getFileList,
  getLibraryFiles,
  getRecentOpened,
  getSharedFileList,
  getTrashList,
} from '#/api/core/file';

import {
  fileKindsParam,
  type BrowseFileKind,
  type BrowseSortBy,
  type BrowseSortOrder,
} from './browseQuery';
import {
  isFlatBrowseView,
  isLibraryView,
  LIBRARY_API_KIND,
  type LibraryViewMode,
} from './libraryViews';

export type LayoutViewMode =
  | 'audio'
  | 'documents'
  | 'files'
  | 'images'
  | 'recent'
  | 'shared'
  | 'trash'
  | 'videos';
export type { LibraryViewMode };
export type { BrowseFileKind, BrowseSortBy, BrowseSortOrder };
export type ListDisplayMode = 'grid' | 'list';
export type FolderPermission = 'edit' | 'manage' | 'owner' | 'view' | null;

/** 与项目内 useLocalStorage 用法一致，跨会话记住列表/卡片视图 */
const DISPLAY_MODE_STORAGE_KEY = 'zq-file-manager-display-mode';

function normalizeDisplayMode(value: unknown): ListDisplayMode {
  return value === 'list' ? 'list' : 'grid';
}

export { isFlatBrowseView, isLibraryView, LIBRARY_API_KIND };

export interface FileManagerBreadcrumb {
  id: null | string;
  name: string;
}

export interface FileManagerContext {
  currentFolderId: Ref<null | string>;
  currentFolderPermission: Ref<FolderPermission>;
  displayMode: Ref<ListDisplayMode>;
  layoutView: Ref<LayoutViewMode>;
  selectedFileIds: Ref<Set<string>>;
  fileList: Ref<SystemFileManagerApi.FileItem[]>;
  loading: Ref<boolean>;
  loadingMore: Ref<boolean>;
  noMore: ComputedRef<boolean>;
  breadcrumbs: Ref<FileManagerBreadcrumb[]>;
  createFolderDialogVisible: Ref<boolean>;
  createFileDialogVisible: Ref<boolean>;
  pendingCreateFileTypeId: Ref<string>;
  moveDialogVisible: Ref<boolean>;
  moveTargetIds: Ref<string[]>;
  keyword: Ref<string>;
  total: Ref<number>;
  /** 类型筛选；空数组表示全部 */
  fileKinds: Ref<BrowseFileKind[]>;
  sortBy: Ref<BrowseSortBy>;
  sortOrder: Ref<BrowseSortOrder>;
  setKeyword: (value: string) => void;
  setFileKinds: (kinds: BrowseFileKind[]) => void;
  setSort: (by: BrowseSortBy, order?: BrowseSortOrder) => void;
  setLayoutView: (view: LayoutViewMode) => void;
  toggleDisplayMode: () => void;
  navigateToFolder: (
    folderId: null | string,
    folderName?: string,
    breadcrumbTrail?: FileManagerBreadcrumb[],
  ) => void;
  toggleSelection: (id: string, multi: boolean) => void;
  clearSelection: () => void;
  fetchFiles: () => Promise<void>;
  loadMore: () => Promise<void>;
  openCreateFolderDialog: () => void;
  openCreateFileDialog: (typeId: string) => void;
  openMoveDialog: (ids: string[]) => void;
  /** 定位到指定目录：按权限自动切换「我的文件 / 与我共享」 */
  locateToFolder: (
    folderId: null | string,
    breadcrumbTrail?: FileManagerBreadcrumb[],
    layoutViewHint?: LayoutViewMode,
  ) => Promise<void>;
  treeVersion: Ref<number>;
  bumpTree: () => void;
  canUploadHere: ComputedRef<boolean>;
  refreshFolderPermission: () => Promise<void>;
}

const FILE_MANAGER_KEY: InjectionKey<FileManagerContext> =
  Symbol('file-manager');

function rootBreadcrumb(view: LayoutViewMode): FileManagerBreadcrumb {
  if (view === 'shared') {
    return { id: null, name: $t('file-manager.sharedWithMe') };
  }
  if (view === 'recent') {
    return { id: null, name: $t('file-manager.recentOpened') };
  }
  if (view === 'trash') {
    return { id: null, name: $t('file-manager.trash') };
  }
  if (view === 'videos') {
    return { id: null, name: $t('file-manager.myVideos') };
  }
  if (view === 'images') {
    return { id: null, name: $t('file-manager.myImages') };
  }
  if (view === 'audio') {
    return { id: null, name: $t('file-manager.myAudio') };
  }
  if (view === 'documents') {
    return { id: null, name: $t('file-manager.myDocuments') };
  }
  return { id: null, name: $t('file-manager.myFiles') };
}

export function itemPermission(
  item: SystemFileManagerApi.FileItem | null | undefined,
): FolderPermission {
  if (!item) return null;
  const raw = (item.myPermission || item.my_permission || null) as
    | FolderPermission
    | string
    | null;
  if (raw === 'owner' || raw === 'manage' || raw === 'edit' || raw === 'view') {
    return raw;
  }
  return null;
}

export function canManageItem(
  item: SystemFileManagerApi.FileItem | null | undefined,
): boolean {
  if (!item || item.is_system) return false;
  const p = itemPermission(item);
  return p === 'owner' || p === 'manage';
}

export function canEditItem(
  item: SystemFileManagerApi.FileItem | null | undefined,
): boolean {
  if (!item || item.is_system) return false;
  const p = itemPermission(item);
  return p === 'owner' || p === 'manage' || p === 'edit';
}

export function canViewItem(
  item: SystemFileManagerApi.FileItem | null | undefined,
): boolean {
  if (!item) return false;
  const p = itemPermission(item);
  return p === 'owner' || p === 'manage' || p === 'edit' || p === 'view';
}

export function createFileManager(): FileManagerContext {
  const currentFolderId: Ref<null | string> = ref(null);
  const currentFolderPermission: Ref<FolderPermission> = ref('owner');
  const displayMode = useLocalStorage<ListDisplayMode>(
    DISPLAY_MODE_STORAGE_KEY,
    'grid',
  );
  displayMode.value = normalizeDisplayMode(displayMode.value);
  const layoutView: Ref<LayoutViewMode> = ref('files');
  // 使用显式 Ref 注解，避免 ReturnType<typeof ref<T>> 被推断为 T | undefined
  const selectedFileIds: Ref<Set<string>> = shallowRef(new Set<string>());
  const fileList: Ref<SystemFileManagerApi.FileItem[]> = ref([]);
  const loading: Ref<boolean> = ref(false);
  const loadingMore: Ref<boolean> = ref(false);
  const breadcrumbs: Ref<FileManagerBreadcrumb[]> = ref([
    rootBreadcrumb('files'),
  ]);
  const createFolderDialogVisible: Ref<boolean> = ref(false);
  const createFileDialogVisible: Ref<boolean> = ref(false);
  const pendingCreateFileTypeId: Ref<string> = ref('custom');
  const moveDialogVisible: Ref<boolean> = ref(false);
  const moveTargetIds: Ref<string[]> = ref([]);
  const keyword: Ref<string> = ref('');
  const fileKinds: Ref<BrowseFileKind[]> = ref([]);
  const sortBy: Ref<BrowseSortBy> = ref('default');
  const sortOrder: Ref<BrowseSortOrder> = ref('desc');
  const currentPage = ref(1);
  const pageSize = ref(50);
  const total: Ref<number> = ref(0);
  const treeVersion: Ref<number> = ref(0);
  const fetchSeq = ref(0);
  const noMore = computed(() => fileList.value.length >= total.value);

  const browseListParams = () => ({
    name: keyword.value.trim() || undefined,
    fileKinds: fileKindsParam(fileKinds.value),
    sortBy: sortBy.value,
    sortOrder: sortOrder.value,
  });

  const canUploadHere = computed(() => {
    if (isFlatBrowseView(layoutView.value)) {
      return false;
    }
    if (layoutView.value === 'files' && currentFolderId.value === null) {
      return true;
    }
    const p = currentFolderPermission.value;
    return p === 'owner' || p === 'manage' || p === 'edit';
  });

  const bumpTree = () => {
    treeVersion.value += 1;
  };

  const clearSelection = () => {
    selectedFileIds.value = new Set();
  };

  const refreshFolderPermission = async () => {
    if (
      layoutView.value === 'trash' ||
      layoutView.value === 'recent' ||
      isLibraryView(layoutView.value)
    ) {
      currentFolderPermission.value = isLibraryView(layoutView.value)
        ? 'owner'
        : null;
      return;
    }
    if (!currentFolderId.value) {
      currentFolderPermission.value =
        layoutView.value === 'files' ? 'owner' : null;
      return;
    }
    try {
      const access = await getFileAccess(currentFolderId.value);
      const raw = (access as any)?.data ?? access;
      currentFolderPermission.value =
        (raw?.permission as FolderPermission) ||
        (raw?.canManageCollaborators
          ? 'manage'
          : raw?.canEdit
            ? 'edit'
            : raw?.canView
              ? 'view'
              : null);
    } catch {
      currentFolderPermission.value = null;
    }
  };

  const fetchFiles = async () => {
    const seq = ++fetchSeq.value;
    currentPage.value = 1;
    // 打断进行中的 loadMore，避免 loadingMore 永久卡住导致无法再分页
    loadingMore.value = false;
    loading.value = true;
    try {
      await refreshFolderPermission();
      if (seq !== fetchSeq.value) return;

      if (layoutView.value === 'trash') {
        const res = await getTrashList({
          page: 1,
          pageSize: pageSize.value,
        });
        if (seq !== fetchSeq.value) return;
        fileList.value = res.items;
        total.value = res.total;
      } else if (layoutView.value === 'recent') {
        const res = await getRecentOpened({
          page: 1,
          pageSize: pageSize.value,
          ...browseListParams(),
        });
        if (seq !== fetchSeq.value) return;
        fileList.value = res.items;
        total.value = res.total;
      } else if (isLibraryView(layoutView.value)) {
        const browse = browseListParams();
        const res = await getLibraryFiles(
          LIBRARY_API_KIND[layoutView.value],
          {
            page: 1,
            pageSize: pageSize.value,
            name: browse.name,
            sortBy: browse.sortBy,
            sortOrder: browse.sortOrder,
          },
        );
        if (seq !== fetchSeq.value) return;
        fileList.value = res.items;
        total.value = res.total;
      } else if (
        layoutView.value === 'shared' &&
        currentFolderId.value === null
      ) {
        const res = await getSharedFileList({
          page: 1,
          pageSize: pageSize.value,
          ...browseListParams(),
        });
        if (seq !== fetchSeq.value) return;
        fileList.value = res.items;
        total.value = res.total;
      } else {
        const res = await getFileList({
          parent_id: currentFolderId.value,
          page: 1,
          pageSize: pageSize.value,
          ...browseListParams(),
        });
        if (seq !== fetchSeq.value) return;
        fileList.value = res.items;
        total.value = res.total;
      }
    } catch (error) {
      if (seq !== fetchSeq.value) return;
      console.error(error);
      // 权限变更/请求失败时清空，避免展示过期列表
      fileList.value = [];
      total.value = 0;
    } finally {
      if (seq === fetchSeq.value) {
        loading.value = false;
      }
    }
  };

  const loadMore = async () => {
    if (noMore.value || loadingMore.value || loading.value) return;
    const seq = fetchSeq.value;
    loadingMore.value = true;
    currentPage.value++;
    try {
      if (layoutView.value === 'trash') {
        const res = await getTrashList({
          page: currentPage.value,
          pageSize: pageSize.value,
        });
        if (seq !== fetchSeq.value) return;
        fileList.value = [...fileList.value, ...res.items];
        total.value = res.total;
      } else if (layoutView.value === 'recent') {
        const res = await getRecentOpened({
          page: currentPage.value,
          pageSize: pageSize.value,
          ...browseListParams(),
        });
        if (seq !== fetchSeq.value) return;
        fileList.value = [...fileList.value, ...res.items];
        total.value = res.total;
      } else if (isLibraryView(layoutView.value)) {
        const browse = browseListParams();
        const res = await getLibraryFiles(
          LIBRARY_API_KIND[layoutView.value],
          {
            page: currentPage.value,
            pageSize: pageSize.value,
            name: browse.name,
            sortBy: browse.sortBy,
            sortOrder: browse.sortOrder,
          },
        );
        if (seq !== fetchSeq.value) return;
        fileList.value = [...fileList.value, ...res.items];
        total.value = res.total;
      } else if (
        layoutView.value === 'shared' &&
        currentFolderId.value === null
      ) {
        const res = await getSharedFileList({
          page: currentPage.value,
          pageSize: pageSize.value,
          ...browseListParams(),
        });
        if (seq !== fetchSeq.value) return;
        fileList.value = [...fileList.value, ...res.items];
        total.value = res.total;
      } else {
        const res = await getFileList({
          parent_id: currentFolderId.value,
          page: currentPage.value,
          pageSize: pageSize.value,
          ...browseListParams(),
        });
        if (seq !== fetchSeq.value) return;
        fileList.value = [...fileList.value, ...res.items];
        total.value = res.total;
      }
    } catch (error) {
      if (seq === fetchSeq.value) {
        console.error(error);
        currentPage.value--;
      }
    } finally {
      // 即使被 fetchFiles 打断（seq 过期）也必须复位，否则无限滚动永久失效
      loadingMore.value = false;
    }
  };

  const navigateToFolder = (
    folderId: null | string,
    folderName?: string,
    breadcrumbTrail?: FileManagerBreadcrumb[],
  ) => {
    if (
      layoutView.value === 'trash' ||
      layoutView.value === 'recent' ||
      isLibraryView(layoutView.value)
    ) {
      layoutView.value = 'files';
    }
    currentFolderId.value = folderId;
    clearSelection();

    if (breadcrumbTrail) {
      breadcrumbs.value = breadcrumbTrail;
    } else if (folderId === null) {
      breadcrumbs.value = [rootBreadcrumb(layoutView.value)];
    } else if (folderName) {
      const index = breadcrumbs.value.findIndex((b) => b.id === folderId);
      if (index === -1) {
        breadcrumbs.value = [
          ...breadcrumbs.value,
          { id: folderId, name: folderName },
        ];
      } else {
        breadcrumbs.value = breadcrumbs.value.slice(0, index + 1);
      }
    }
  };

  const setKeyword = (value: string) => {
    keyword.value = value;
  };

  const setFileKinds = (kinds: BrowseFileKind[]) => {
    fileKinds.value = [...kinds];
  };

  const setSort = (by: BrowseSortBy, order?: BrowseSortOrder) => {
    sortBy.value = by;
    if (order) sortOrder.value = order;
  };

  const setLayoutView = (view: LayoutViewMode) => {
    layoutView.value = view;
    clearSelection();
    currentFolderId.value = null;
    keyword.value = '';
    fileKinds.value = [];
    sortBy.value = 'default';
    sortOrder.value = 'desc';
    breadcrumbs.value = [rootBreadcrumb(view)];
    if (view === 'trash' || view === 'recent') {
      currentFolderPermission.value = null;
    } else if (isLibraryView(view)) {
      currentFolderPermission.value = 'owner';
    } else {
      currentFolderPermission.value = view === 'files' ? 'owner' : null;
    }
  };

  const toggleDisplayMode = () => {
    displayMode.value =
      normalizeDisplayMode(displayMode.value) === 'grid' ? 'list' : 'grid';
  };

  const toggleSelection = (id: string, multi: boolean) => {
    const next = new Set(selectedFileIds.value);
    if (multi) {
      if (next.has(id)) next.delete(id);
      else next.add(id);
    } else {
      next.clear();
      next.add(id);
    }
    selectedFileIds.value = next;
  };

  const openCreateFolderDialog = () => {
    createFolderDialogVisible.value = true;
  };

  const openCreateFileDialog = (typeId: string) => {
    pendingCreateFileTypeId.value = typeId || 'custom';
    createFileDialogVisible.value = true;
  };

  const openMoveDialog = (ids: string[]) => {
    moveTargetIds.value = ids;
    moveDialogVisible.value = true;
  };

  const locateToFolder = async (
    folderId: null | string,
    breadcrumbTrail?: FileManagerBreadcrumb[],
    layoutViewHint?: LayoutViewMode,
  ) => {
    const resolveView = (
      permission: FolderPermission,
    ): LayoutViewMode => {
      if (layoutViewHint === 'files' || layoutViewHint === 'shared') {
        return layoutViewHint;
      }
      if (breadcrumbTrail?.[0]?.name === $t('file-manager.sharedWithMe')) {
        return 'shared';
      }
      if (breadcrumbTrail?.[0]?.name === $t('file-manager.myFiles')) {
        return 'files';
      }
      return permission === 'owner' ? 'files' : 'shared';
    };

    const prevFolderId = currentFolderId.value;
    const prevView = layoutView.value;

    if (!folderId) {
      if (breadcrumbTrail?.length) {
        const view = resolveView(null);
        clearSelection();
        keyword.value = '';
        fileList.value = [];
        total.value = 0;
        layoutView.value = view;
        currentFolderPermission.value = view === 'files' ? 'owner' : null;
        breadcrumbs.value = breadcrumbTrail;
        currentFolderId.value = null;
        // 已在根目录时 currentFolderId 不变，watch 不会拉列表
        if (prevFolderId === null && prevView === view) {
          await fetchFiles();
        }
        return;
      }
      setLayoutView(layoutViewHint === 'shared' ? 'shared' : 'files');
      return;
    }

    let folderName = folderId;
    let permission: FolderPermission = null;
    try {
      const detail = await getFileDetail(folderId, {
        skipErrorMessage: true,
      });
      const raw = (detail as any)?.data ?? detail;
      if (raw?.name) folderName = raw.name;
      permission = itemPermission(raw);
    } catch {
      // 无权限或已删除时仍尝试进入目录 id
    }

    const view = resolveView(permission);

    // 先准备好详情，再同步切换视图与目录，避免 setLayoutView 重置后
    // await 间隙触发一次根列表请求；同时清空旧列表，避免短暂显示上一目录
    clearSelection();
    keyword.value = '';
    fileList.value = [];
    total.value = 0;
    loading.value = true;
    layoutView.value = view;
    currentFolderPermission.value = permission;
    if (breadcrumbTrail && breadcrumbTrail.length > 0) {
      // 确保末级指向目标文件夹
      const last = breadcrumbTrail[breadcrumbTrail.length - 1];
      if (last?.id === folderId) {
        breadcrumbs.value = breadcrumbTrail;
      } else {
        breadcrumbs.value = [
          ...breadcrumbTrail,
          { id: folderId, name: folderName },
        ];
      }
    } else {
      breadcrumbs.value = [
        rootBreadcrumb(view),
        { id: folderId, name: folderName },
      ];
    }
    currentFolderId.value = folderId;

    // 定位到当前目录时 id/视图都不变，watch 不会触发，需手动刷新
    if (prevFolderId === folderId && prevView === view) {
      await fetchFiles();
    }
  };

  return {
    currentFolderId,
    currentFolderPermission,
    displayMode,
    layoutView,
    selectedFileIds,
    fileList,
    loading,
    loadingMore,
    noMore,
    breadcrumbs,
    createFolderDialogVisible,
    createFileDialogVisible,
    pendingCreateFileTypeId,
    moveDialogVisible,
    moveTargetIds,
    keyword,
    total,
    fileKinds,
    sortBy,
    sortOrder,
    setKeyword,
    setFileKinds,
    setSort,
    setLayoutView,
    toggleDisplayMode,
    navigateToFolder,
    toggleSelection,
    clearSelection,
    fetchFiles,
    loadMore,
    openCreateFolderDialog,
    openCreateFileDialog,
    openMoveDialog,
    locateToFolder,
    treeVersion,
    bumpTree,
    canUploadHere,
    refreshFolderPermission,
  };
}

export function provideFileManager(ctx?: FileManagerContext) {
  const context = ctx || createFileManager();
  provide(FILE_MANAGER_KEY, context);
  return context;
}

export function useFileManager(): FileManagerContext {
  const ctx = inject(FILE_MANAGER_KEY);
  if (!ctx) {
    throw new Error(
      'useFileManager() must be used within a FileManager provider',
    );
  }
  return ctx;
}

/** @deprecated 兼容旧命名：列表网格模式请使用 displayMode */
export type { ListDisplayMode as ViewMode };
