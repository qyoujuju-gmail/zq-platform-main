<script setup lang="ts">
import type { SystemFileManagerApi } from '#/api/core/file';

import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue';

import {
  ChevronDown,
  ChevronRight,
  FolderOpen,
  FolderPlus,
  FilePlus,
  Loader2,
  MoreHorizontal,
  RefreshCw,
  Trash2,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElForm,
  ElFormItem,
  ElInput,
  ElMenu,
  ElMenuItem,
  ElMessage,
  ElMessageBox,
} from 'element-plus';

import {
  createFolder,
  deleteItem,
  getFileAccess,
  getFileDetail,
  getFileList,
  uploadFile,
} from '#/api/core/file';
import { folderIcon, getFileTypeIcon } from '#/assets/file-icons';
import { ZqDialog } from '#/components/zq-dialog';
import {
  getCodeEditableBasenames,
  getCodeFileAcceptAttr,
  getCodeTreeFileExts,
  getFileExtFromName,
  getMarkdownFileAcceptAttr,
  getMarkdownTreeFileExts,
  getOfficeFileAcceptAttr,
  getOfficeTreeFileExts,
  isCodeFile,
  isMarkdownFile,
  isOfficeFile,
} from '#/utils/file-preview';
import {
  createBlankOfficeFile,
  normalizeBlankOfficeFileName,
} from '#/utils/office-blank-templates';
import {
  CREATE_FILE_TYPES,
  customNameNeedsExt,
  fileExtOf,
  getCreateFileType,
  hasInvalidFileNameChars,
  isBlockedCreateExt,
  normalizeCreateFileName,
  type CreateFileTypeOption,
} from '#/views/_core/file-manager/composables/createFileTypes';
import {
  canEditItem,
  canViewItem,
} from '#/views/_core/file-manager/composables/useFileManager';

export type MdTreeSelectPayload = {
  id: string;
  name: string;
  ext: string;
  canEdit: boolean;
  /** 文件所在目录（树内点击时可立即带回，避免等 detail 才定位） */
  parentId?: null | string;
};

export type MdTreeDeletedPayload = {
  id: string;
  name: string;
  kind: 'file' | 'folder';
};

export type EditorTreeVariant = 'all' | 'code' | 'markdown' | 'office';

const props = withDefaults(
  defineProps<{
    /** 当前打开的文件 id */
    activeFileId?: string;
    /**
     * 当前文件所在目录。
     * - undefined：父目录尚未解析（勿在根目录自动翻页定位）
     * - null：位于树根（「我的文件」或 treeRootId）
     * - string：所在文件夹 id
     */
    activeParentId?: null | string;
    /** 树根文件夹 id；未设置则「我的文件」根 */
    treeRootId?: string;
    /** 树根文件夹显示名 */
    treeRootName?: string;
    /** markdown：仅 .md；code：代码/文本；office：OnlyOffice；all：全部文件 */
    variant?: EditorTreeVariant;
  }>(),
  {
    variant: 'markdown',
  },
);

const emit = defineEmits<{
  select: [payload: MdTreeSelectPayload];
  deleted: [payload: MdTreeDeletedPayload];
}>();

const PAGE_SIZE = 100;
const ROOT_META_KEY = '__root__';

type TreeNodeData = {
  id: string;
  name: string;
  kind: 'file' | 'folder' | 'more';
  fileExt?: string;
  canEdit?: boolean;
  parentId?: null | string;
  parentName?: string;
};

type VisibleRow = {
  node: TreeNodeData;
  depth: number;
};

type CreateKind = 'file' | 'folder';

type PageMeta = {
  page: number;
  total: number;
  parentName: string;
  loading: boolean;
};

const scrollElRef = ref<HTMLElement | null>(null);
const openFileInputRef = ref<HTMLInputElement | null>(null);

/** 已展开的文件夹 id */
const expandedIds = shallowRef(new Set<string>());
/** parentKey -> 子节点（含 more 哨兵） */
const childrenMap = shallowRef(new Map<string, TreeNodeData[]>());
/** 正在加载首屏的目录 key */
const loadingKeys = shallowRef(new Set<string>());

const selectedFolderId = ref<null | string>(null);
const selectedFolderName = ref('');

const createDialogVisible = ref(false);
const createKind = ref<CreateKind>('file');
const createName = ref('');
const createLoading = ref(false);
const createTargetParentId = ref<null | string>(null);
const createTargetParentName = ref('');
/** 工作区「新建文件」二级菜单选中的类型；其它 variant 为空 */
const pendingCreateFileTypeId = ref('');
const openLoading = ref(false);
const treeRefreshLoading = ref(false);

const OFFICE_BLANK_EXTS = new Set([
  'doc',
  'docx',
  'odp',
  'ods',
  'odt',
  'ppt',
  'pptx',
  'xls',
  'xlsx',
]);

function needsOfficeBlank(name: string, type?: CreateFileTypeOption): boolean {
  if (type?.office) return true;
  return OFFICE_BLANK_EXTS.has(fileExtOf(name));
}

const pendingCreateFileType = computed(() =>
  pendingCreateFileTypeId.value
    ? getCreateFileType(pendingCreateFileTypeId.value)
    : undefined,
);

const contextMenuVisible = ref(false);
const contextMenuNode = ref<null | TreeNodeData>(null);
const contextMenuPos = ref({ x: 0, y: 0 });
const contextMenuRef = ref<HTMLElement | null>(null);
const contextMenuKey = ref(0);
const createFileSubmenuOpen = ref(false);
const loadMoreLoadingKey = ref<null | string>(null);

const pageMetaMap = new Map<string, PageMeta>();
let treeEpoch = 0;
let syncToken = 0;

const isCodeVariant = computed(() => props.variant === 'code');
const isOfficeVariant = computed(() => props.variant === 'office');
const isAllVariant = computed(() => props.variant === 'all');

/** 各 variant 文案 / 默认扩展名 */
const variantUi = computed(() => {
  if (isAllVariant.value) {
    return {
      createFile: 'file-manager.workspacePreviewCreateFile',
      createName: 'file-manager.workspacePreviewCreateName',
      createNamePlaceholder: 'file-manager.workspacePreviewCreateNamePlaceholder',
      createNameRequired: 'file-manager.workspacePreviewCreateNameRequired',
      createTarget: 'file-manager.workspacePreviewCreateTarget',
      createInCurrentFolder: 'file-manager.workspacePreviewCreateInCurrentFolder',
      createNoPermission: 'file-manager.workspacePreviewCreateNoPermission',
      createFailed: 'file-manager.workspacePreviewCreateFailed',
      createFolderFailed: 'file-manager.workspacePreviewCreateFolderFailed',
      openFile: 'file-manager.workspacePreviewOpenFile',
      openFileInvalid: 'file-manager.workspacePreviewOpenFileInvalid',
      openFileFailed: 'file-manager.workspacePreviewOpenFileFailed',
      treeTitle: 'file-manager.workspacePreviewFileTree',
      treeLoadMore: 'file-manager.workspacePreviewTreeLoadMore',
      treeLoadMoreFailed: 'file-manager.workspacePreviewTreeLoadMoreFailed',
      defaultExt: '',
      accept: '*',
      mime: 'application/octet-stream',
    };
  }
  if (isCodeVariant.value) {
    return {
      createFile: 'file-manager.codeEditorCreateFile',
      createName: 'file-manager.codeEditorCreateName',
      createNamePlaceholder: 'file-manager.codeEditorCreateNamePlaceholder',
      createNameRequired: 'file-manager.codeEditorCreateNameRequired',
      createTarget: 'file-manager.codeEditorCreateTarget',
      createInCurrentFolder: 'file-manager.codeEditorCreateInCurrentFolder',
      createNoPermission: 'file-manager.codeEditorCreateNoPermission',
      createFailed: 'file-manager.codeEditorCreateFailed',
      createFolderFailed: 'file-manager.codeEditorCreateFolderFailed',
      openFile: 'file-manager.codeEditorOpenFile',
      openFileInvalid: 'file-manager.codeEditorOpenFileInvalid',
      openFileFailed: 'file-manager.codeEditorOpenFileFailed',
      treeTitle: 'file-manager.codeEditorFileTree',
      treeLoadMore: 'file-manager.codeEditorTreeLoadMore',
      treeLoadMoreFailed: 'file-manager.codeEditorTreeLoadMoreFailed',
      defaultExt: 'txt',
      accept: getCodeFileAcceptAttr(),
      mime: 'text/plain',
    };
  }
  if (isOfficeVariant.value) {
    return {
      createFile: 'file-manager.officeEditorCreateFile',
      createName: 'file-manager.officeEditorCreateName',
      createNamePlaceholder: 'file-manager.officeEditorCreateNamePlaceholder',
      createNameRequired: 'file-manager.officeEditorCreateNameRequired',
      createTarget: 'file-manager.officeEditorCreateTarget',
      createInCurrentFolder: 'file-manager.officeEditorCreateInCurrentFolder',
      createNoPermission: 'file-manager.officeEditorCreateNoPermission',
      createFailed: 'file-manager.officeEditorCreateFailed',
      createFolderFailed: 'file-manager.officeEditorCreateFolderFailed',
      openFile: 'file-manager.officeEditorOpenFile',
      openFileInvalid: 'file-manager.officeEditorOpenFileInvalid',
      openFileFailed: 'file-manager.officeEditorOpenFileFailed',
      treeTitle: 'file-manager.officeEditorFileTree',
      treeLoadMore: 'file-manager.officeEditorTreeLoadMore',
      treeLoadMoreFailed: 'file-manager.officeEditorTreeLoadMoreFailed',
      defaultExt: 'docx',
      accept: getOfficeFileAcceptAttr(),
      mime: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    };
  }
  return {
    createFile: 'file-manager.markdownEditorCreateMd',
    createName: 'file-manager.markdownEditorCreateName',
    createNamePlaceholder: 'file-manager.markdownEditorCreateNamePlaceholder',
    createNameRequired: 'file-manager.markdownEditorCreateNameRequired',
    createTarget: 'file-manager.markdownEditorCreateTarget',
    createInCurrentFolder: 'file-manager.markdownEditorCreateInCurrentFolder',
    createNoPermission: 'file-manager.markdownEditorCreateNoPermission',
    createFailed: 'file-manager.markdownEditorCreateFailed',
    createFolderFailed: 'file-manager.markdownEditorCreateFolderFailed',
    openFile: 'file-manager.markdownEditorOpenMd',
    openFileInvalid: 'file-manager.markdownEditorOpenMdInvalid',
    openFileFailed: 'file-manager.markdownEditorOpenMdFailed',
    treeTitle: 'file-manager.markdownEditorFileTree',
    treeLoadMore: 'file-manager.markdownEditorTreeLoadMore',
    treeLoadMoreFailed: 'file-manager.markdownEditorTreeLoadMoreFailed',
    defaultExt: 'md',
    accept: getMarkdownFileAcceptAttr(),
    mime: 'text/markdown',
  };
});

const createDialogTitle = computed(() => {
  if (createKind.value === 'folder') return $t('file-manager.newFolder');
  const type = pendingCreateFileType.value;
  if (type && type.id !== 'custom') {
    return $t('file-manager.createFileTitle', { type: $t(type.labelKey) });
  }
  if (type?.id === 'custom') return $t('file-manager.newFile');
  return $t(variantUi.value.createFile);
});

const createNameLabel = computed(() =>
  createKind.value === 'folder'
    ? $t('file-manager.folderName')
    : $t(variantUi.value.createName),
);

const createNamePlaceholder = computed(() => {
  if (createKind.value === 'folder') {
    return $t('file-manager.pleaseEnterFolderName');
  }
  const type = pendingCreateFileType.value;
  if (type?.id === 'custom') {
    return $t('file-manager.createFileCustomPlaceholder');
  }
  if (type?.ext) {
    return $t('file-manager.createFileNamePlaceholder', { ext: type.ext });
  }
  return $t(variantUi.value.createNamePlaceholder);
});

const createFilePreviewName = computed(() => {
  if (createKind.value !== 'file' || !pendingCreateFileType.value) return '';
  const name = normalizeCreateFileName(
    createName.value,
    pendingCreateFileType.value,
  );
  if (!name) return '';
  if (needsOfficeBlank(name, pendingCreateFileType.value)) {
    return normalizeBlankOfficeFileName(name) || name;
  }
  return name;
});

const openFileAccept = computed(() => variantUi.value.accept);

/** 服务端树筛选参数（文件夹始终返回；all 不传扩展名过滤） */
const listFilterParams = computed(() => {
  if (isAllVariant.value) return {};
  if (isCodeVariant.value) {
    return {
      fileExts: getCodeTreeFileExts().join(','),
      fileBasenames: getCodeEditableBasenames().join(','),
    };
  }
  if (isOfficeVariant.value) {
    return {
      fileExts: getOfficeTreeFileExts().join(','),
    };
  }
  return {
    fileExts: getMarkdownTreeFileExts().join(','),
  };
});

/** 客户端过滤后空页时自动续载的上限，防止死循环 */
const MAX_AUTO_SKIP_EMPTY_PAGES = 8;

const openParentId = computed(() => {
  // 选中的子文件夹优先；否则用当前文件父目录（树根文件夹需归一为 null）
  if (selectedFolderId.value) return selectedFolderId.value;
  if (props.activeParentId === undefined) return null;
  return (toTreeParentId(props.activeParentId) ?? null) as null | string;
});

const rootLabel = computed(() => {
  if (props.treeRootId) {
    return (
      props.treeRootName ||
      selectedFolderName.value ||
      $t(variantUi.value.treeTitle)
    );
  }
  return $t('file-manager.myFiles');
});

const treeHeaderTitle = computed(() => {
  if (selectedFolderName.value) return selectedFolderName.value;
  if (props.treeRootId) {
    return props.treeRootName || $t('file-manager.myFiles');
  }
  return $t('file-manager.myFiles');
});

/**
 * 树内虚拟 parentId（null = 树根一层）映射到网盘 API parent_id。
 */
function apiParentId(parentId: null | string): null | string {
  if (parentId == null) return props.treeRootId ?? null;
  return parentId;
}

/** 将 activeParentId 归一为树坐标（树根文件夹 → null） */
function toTreeParentId(
  parentId: null | string | undefined,
): null | string | undefined {
  if (parentId === undefined) return undefined;
  if (parentId === null) return null;
  if (props.treeRootId && parentId === props.treeRootId) return null;
  return parentId;
}

/** VS Code 风格：按展开状态拍平可见行 */
const visibleRows = computed<VisibleRow[]>(() => {
  const rows: VisibleRow[] = [];
  const walk = (parentId: null | string, depth: number) => {
    const kids = childrenMap.value.get(metaKey(parentId)) || [];
    for (const node of kids) {
      rows.push({ node, depth });
      if (node.kind === 'folder' && expandedIds.value.has(node.id)) {
        walk(node.id, depth + 1);
      }
    }
  };
  walk(null, 0);
  return rows;
});

function metaKey(parentId: null | string) {
  return parentId ?? ROOT_META_KEY;
}

function moreNodeId(parentId: null | string) {
  return `__more__:${metaKey(parentId)}`;
}

function bumpExpanded() {
  expandedIds.value = new Set(expandedIds.value);
}

function bumpLoading() {
  loadingKeys.value = new Set(loadingKeys.value);
}

function resetTreeState() {
  treeEpoch += 1;
  pageMetaMap.clear();
  loadMoreLoadingKey.value = null;
  childrenMap.value = new Map();
  expandedIds.value = new Set();
  loadingKeys.value = new Set();
}

function isFolderItem(item: SystemFileManagerApi.FileItem): boolean {
  return item.file_type === 'folder';
}

function mapFolderNode(
  item: SystemFileManagerApi.FileItem,
  parentId: null | string,
  parentName: string,
): TreeNodeData {
  return {
    id: String(item.id),
    name: item.name,
    kind: 'folder',
    canEdit: canEditItem(item),
    parentId,
    parentName,
  };
}

function isAcceptedFile(name?: string, fileExt?: string): boolean {
  if (isAllVariant.value) return Boolean(name || fileExt);
  if (isCodeVariant.value) return isCodeFile(name, fileExt);
  if (isOfficeVariant.value) return isOfficeFile(name, fileExt);
  return isMarkdownFile(name, fileExt);
}

function mapFileNode(
  item: SystemFileManagerApi.FileItem,
  parentId: null | string,
  parentName: string,
): TreeNodeData {
  const ext =
    getFileExtFromName(item.name, item.file_ext) || variantUi.value.defaultExt;
  return {
    id: String(item.id),
    name: item.name,
    kind: 'file',
    fileExt: ext,
    canEdit: canEditItem(item),
    parentId,
    parentName,
  };
}

function sortByName(a: TreeNodeData, b: TreeNodeData) {
  return a.name.localeCompare(b.name, undefined, { sensitivity: 'base' });
}

function mapListItems(
  items: SystemFileManagerApi.FileItem[],
  parentId: null | string,
  parentName: string,
): TreeNodeData[] {
  const folders: TreeNodeData[] = [];
  const files: TreeNodeData[] = [];
  for (const item of items) {
    if (!item.id || !canViewItem(item)) continue;
    if (isFolderItem(item)) {
      folders.push(mapFolderNode(item, parentId, parentName));
    } else if (isAcceptedFile(item.name, item.file_ext)) {
      files.push(mapFileNode(item, parentId, parentName));
    }
  }
  return [...folders.sort(sortByName), ...files.sort(sortByName)];
}

function createMoreNode(
  parentId: null | string,
  parentName: string,
  loaded: number,
  total: number,
): TreeNodeData {
  return {
    id: moreNodeId(parentId),
    name: $t(variantUi.value.treeLoadMore, { loaded, total }),
    kind: 'more',
    parentId,
    parentName,
  };
}

function hasMorePages(page: number, total: number, rawCount: number) {
  return rawCount >= PAGE_SIZE && page * PAGE_SIZE < total;
}

function buildChildrenList(
  nodes: TreeNodeData[],
  parentId: null | string,
  parentName: string,
  page: number,
  total: number,
  rawCount: number,
): TreeNodeData[] {
  const loaded = Math.min(page * PAGE_SIZE, total);
  pageMetaMap.set(metaKey(parentId), {
    page,
    total,
    parentName,
    loading: false,
  });
  if (hasMorePages(page, total, rawCount)) {
    return [...nodes, createMoreNode(parentId, parentName, loaded, total)];
  }
  return nodes;
}

async function fetchChildrenPage(
  parentId: null | string,
  parentName: string,
  page: number,
) {
  const res = await getFileList({
    parent_id: apiParentId(parentId),
    page,
    pageSize: PAGE_SIZE,
    ...listFilterParams.value,
  });
  const items = res.items || [];
  const total = Number(res.total ?? 0);
  return {
    nodes: mapListItems(items, parentId, parentName),
    total,
    rawCount: items.length,
  };
}

/**
 * 拉取一页；若客户端过滤后为空但仍有下一页，自动续载（兼容旧后端未传 fileExts）。
 */
async function fetchChildrenPageFilled(
  parentId: null | string,
  parentName: string,
  startPage: number,
): Promise<{
  nodes: TreeNodeData[];
  total: number;
  rawCount: number;
  page: number;
}> {
  let page = startPage;
  let nodes: TreeNodeData[] = [];
  let total = 0;
  let rawCount = 0;
  let skipped = 0;
  while (skipped <= MAX_AUTO_SKIP_EMPTY_PAGES) {
    const result = await fetchChildrenPage(parentId, parentName, page);
    nodes = result.nodes;
    total = result.total;
    rawCount = result.rawCount;
    if (nodes.length > 0 || !hasMorePages(page, total, rawCount)) {
      break;
    }
    page += 1;
    skipped += 1;
  }
  return { nodes, total, rawCount, page };
}

function findNodeInCache(id: string): TreeNodeData | null {
  for (const list of childrenMap.value.values()) {
    const hit = list.find((n) => n.id === id);
    if (hit) return hit;
  }
  return null;
}

function getParentName(parentId: null | string): string {
  if (!parentId) return rootLabel.value;
  return (
    findNodeInCache(parentId)?.name ||
    selectedFolderName.value ||
    rootLabel.value
  );
}

/** 加载某目录第一页（若尚未加载） */
async function ensureFolderLoaded(
  parentId: null | string,
  parentName?: string,
): Promise<boolean> {
  const key = metaKey(parentId);
  if (childrenMap.value.has(key)) return true;

  const epoch = treeEpoch;
  const name = parentName || getParentName(parentId);
  loadingKeys.value.add(key);
  bumpLoading();
  try {
    const { nodes, total, rawCount, page } = await fetchChildrenPageFilled(
      parentId,
      name,
      1,
    );
    if (epoch !== treeEpoch) return false;
    const map = new Map(childrenMap.value);
    map.set(
      key,
      buildChildrenList(nodes, parentId, name, page, total, rawCount),
    );
    childrenMap.value = map;
    return true;
  } catch (error) {
    console.error(error);
    return false;
  } finally {
    if (epoch === treeEpoch) {
      loadingKeys.value.delete(key);
      bumpLoading();
    }
  }
}

/** 加载下一页并写回 childrenMap */
async function loadNextPage(
  parentId: null | string,
  options?: { silent?: boolean },
): Promise<boolean> {
  const key = metaKey(parentId);
  const meta = pageMetaMap.get(key);
  if (!meta || meta.loading) return false;
  if (meta.page * PAGE_SIZE >= meta.total) return false;

  const epoch = treeEpoch;
  meta.loading = true;
  loadMoreLoadingKey.value = key;
  try {
    const nextPage = meta.page + 1;
    const { nodes, total, rawCount, page } = await fetchChildrenPageFilled(
      parentId,
      meta.parentName,
      nextPage,
    );
    if (epoch !== treeEpoch) return false;

    const prev = childrenMap.value.get(key) || [];
    const withoutMore = prev.filter((n) => n.kind !== 'more');
    const seen = new Set(withoutMore.map((n) => n.id));
    const appended = nodes.filter((n) => !seen.has(n.id));
    const merged = [...withoutMore, ...appended];

    // 可能因空页自动跳过，以实际停在的 page 为准
    meta.page = page;
    meta.total = total;

    const list = hasMorePages(meta.page, meta.total, rawCount)
      ? [
          ...merged,
          createMoreNode(
            parentId,
            meta.parentName,
            Math.min(meta.page * PAGE_SIZE, meta.total),
            meta.total,
          ),
        ]
      : merged;

    const map = new Map(childrenMap.value);
    map.set(key, list);
    childrenMap.value = map;
    return hasMorePages(meta.page, meta.total, rawCount);
  } catch (error) {
    console.error(error);
    if (epoch === treeEpoch && !options?.silent) {
      ElMessage.error(
        $t(variantUi.value.treeLoadMoreFailed),
      );
    }
    return false;
  } finally {
    if (epoch === treeEpoch) {
      meta.loading = false;
      if (loadMoreLoadingKey.value === key) {
        loadMoreLoadingKey.value = null;
      }
    }
  }
}

async function ensureChildPresent(
  parentId: null | string,
  childId: string,
): Promise<boolean> {
  if (!(await ensureFolderLoaded(parentId))) return false;
  if (findNodeInCache(childId)) return true;

  for (let i = 0; i < 50; i++) {
    const meta = pageMetaMap.get(metaKey(parentId));
    if (!meta || meta.page * PAGE_SIZE >= meta.total) return false;
    const list = childrenMap.value.get(metaKey(parentId)) || [];
    if (!list.some((n) => n.kind === 'more')) return false;
    await loadNextPage(parentId, { silent: true });
    if (findNodeInCache(childId)) return true;
  }
  return false;
}

async function expandFolder(folderId: string): Promise<boolean> {
  const node = findNodeInCache(folderId);
  if (!node || node.kind !== 'folder') return false;
  if (!(await ensureFolderLoaded(folderId, node.name))) return false;
  if (!expandedIds.value.has(folderId)) {
    expandedIds.value.add(folderId);
    bumpExpanded();
  }
  return true;
}

async function toggleFolder(folderId: string) {
  if (expandedIds.value.has(folderId)) {
    expandedIds.value.delete(folderId);
    bumpExpanded();
    return;
  }
  await expandFolder(folderId);
}

/** 沿路径展开到文件父目录 */
async function expandPathFolders(path: string[]): Promise<boolean> {
  if (!(await ensureFolderLoaded(null))) return false;

  let parent: null | string = null;
  for (const folderId of path) {
    if (!(await ensureChildPresent(parent, folderId))) return false;
    if (!(await expandFolder(folderId))) return false;
    parent = folderId;
  }
  return true;
}

async function ensureActiveFileVisible(
  parentId: null | string,
  fileId: string | undefined,
) {
  if (!fileId) return;
  if (!(await ensureFolderLoaded(parentId))) return;

  if (findNodeInCache(fileId)) {
    await scrollActiveFileIntoView(fileId);
    return;
  }

  for (let i = 0; i < 50; i++) {
    const meta = pageMetaMap.get(metaKey(parentId));
    if (!meta || meta.page * PAGE_SIZE >= meta.total) break;
    const list = childrenMap.value.get(metaKey(parentId)) || [];
    if (!list.some((n) => n.kind === 'more')) break;
    await loadNextPage(parentId, { silent: true });
    if (findNodeInCache(fileId)) {
      await scrollActiveFileIntoView(fileId);
      return;
    }
  }
  await scrollActiveFileIntoView(fileId);
}

async function scrollActiveFileIntoView(fileId: string) {
  await nextTick();
  const root = scrollElRef.value;
  if (!root) return;
  const escaped =
    typeof CSS !== 'undefined' && typeof CSS.escape === 'function'
      ? CSS.escape(fileId)
      : fileId;
  const el = root.querySelector(
    `[data-md-tree-node-id="${escaped}"]`,
  ) as HTMLElement | null;
  el?.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' });
}

async function buildExpandPath(folderId?: null | string): Promise<string[]> {
  if (!folderId) return [];
  const stopAt = props.treeRootId || null;
  if (stopAt && folderId === stopAt) return [];

  const chain: string[] = [];
  let current: null | string = folderId;
  const seen = new Set<string>();
  while (current && !seen.has(current)) {
    if (stopAt && current === stopAt) break;
    seen.add(current);
    chain.unshift(current);
    try {
      // 必须用 detail：file_info 历史上不含 parent_id
      const info: any = await getFileDetail(current, {
        skipErrorMessage: true,
      });
      const data = info?.data ?? info ?? {};
      const pid = data.parent_id ?? data.parentId;
      current = pid ? String(pid) : null;
    } catch {
      break;
    }
  }
  // 限定树根时：若向上未碰到树根，说明文件在子树外，不展开路径
  if (stopAt && current !== stopAt) {
    return [];
  }
  return chain;
}

async function syncActivePath() {
  const token = ++syncToken;
  const fileId = props.activeFileId;

  if (props.activeParentId === undefined) {
    await ensureFolderLoaded(null);
    if (token !== syncToken) return;
    if (fileId && findNodeInCache(fileId)) {
      await scrollActiveFileIntoView(fileId);
    }
    return;
  }

  const rawParentId =
    props.activeParentId === null ? null : String(props.activeParentId);
  const parentId = (toTreeParentId(rawParentId) ?? null) as null | string;
  const path = await buildExpandPath(rawParentId);
  if (token !== syncToken) return;

  if (parentId) {
    selectedFolderId.value = parentId;
  } else {
    selectedFolderId.value = null;
    selectedFolderName.value = props.treeRootName || '';
  }

  // 自管树：直接按路径加载并展开（刷新后同样生效，不依赖 ElTree）
  const ok = await expandPathFolders(path);
  if (token !== syncToken) return;

  if (parentId && ok) {
    const node = findNodeInCache(parentId);
    if (node?.name) {
      selectedFolderName.value = node.name;
    } else {
      try {
        const info: any = await getFileDetail(parentId, {
          skipErrorMessage: true,
        });
        if (token !== syncToken) return;
        const data = info?.data ?? info ?? {};
        if (data.name) selectedFolderName.value = String(data.name);
      } catch {
        /* ignore */
      }
    }
  }

  if (token !== syncToken) return;
  await ensureActiveFileVisible(parentId, fileId);
}

function handleRowClick(node: TreeNodeData) {
  if (node.kind === 'more') {
    void loadNextPage(node.parentId ?? null);
    return;
  }
  if (node.kind === 'folder') {
    selectedFolderId.value = node.id;
    selectedFolderName.value = node.name;
    void toggleFolder(node.id);
    return;
  }
  emit('select', {
    id: node.id,
    name: node.name,
    ext: node.fileExt || variantUi.value.defaultExt,
    canEdit: Boolean(node.canEdit),
    parentId: node.parentId ?? null,
  });
}

function resolveCreateTarget(data: TreeNodeData): {
  parentId: null | string;
  parentName: string;
} {
  if (data.kind === 'folder') {
    return { parentId: data.id, parentName: data.name };
  }
  return {
    parentId: (toTreeParentId(data.parentId ?? null) ?? null) as null | string,
    parentName: data.parentName || rootLabel.value,
  };
}

function normalizeCreatedFileName(raw: string): string {
  const type = pendingCreateFileType.value;
  if (type) {
    let name = normalizeCreateFileName(raw, type);
    if (!name) return '';
    if (needsOfficeBlank(name, type)) {
      name = normalizeBlankOfficeFileName(name) || name;
    }
    return name;
  }
  const name = raw.trim();
  if (!name) return '';
  const lower = name.toLowerCase();
  if (isAllVariant.value) {
    // 全文件预览：保留用户输入；无扩展名时默认 .txt
    if (!name.includes('.') || name.endsWith('.')) {
      return `${name.replace(/\.$/, '') || 'untitled'}.txt`;
    }
    return name;
  }
  if (isCodeVariant.value) {
    // Dockerfile / Makefile 等无扩展名但已是合法代码文件名
    if (isCodeFile(name)) return name;
    // 无扩展名时默认 .txt
    if (!name.includes('.') || name.endsWith('.')) {
      return `${name.replace(/\.$/, '') || 'untitled'}.txt`;
    }
    return name;
  }
  if (isOfficeVariant.value) {
    // 仅生成 docx/xlsx/pptx 空白模板；旧格式/pdf/csv 等映射到可创建类型
    return normalizeBlankOfficeFileName(name);
  }
  if (lower.endsWith('.md') || lower.endsWith('.markdown')) return name;
  return `${name}.md`;
}

function emptyCreateContent(type: CreateFileTypeOption, name: string): string {
  const ext = type.ext || fileExtOf(name);
  if (type.id === 'json' || ext === 'json') return '{}\n';
  return '';
}

function guessCreateMime(type: CreateFileTypeOption, name: string): string {
  if (type.id !== 'custom' || type.mime !== 'application/octet-stream') {
    return type.mime || 'application/octet-stream';
  }
  const ext = fileExtOf(name);
  if (ext === 'json') return 'application/json';
  if (ext === 'md' || ext === 'markdown') return 'text/markdown';
  if (ext === 'html' || ext === 'htm') return 'text/html';
  if (ext === 'css') return 'text/css';
  if (ext === 'js' || ext === 'mjs' || ext === 'cjs') return 'text/javascript';
  if (ext) return 'text/plain';
  return 'application/octet-stream';
}

function buildCreatedUploadFile(
  name: string,
  type?: CreateFileTypeOption,
): File {
  if (type) {
    if (needsOfficeBlank(name, type)) {
      return createBlankOfficeFile(name);
    }
    return new File([emptyCreateContent(type, name)], name, {
      type: guessCreateMime(type, name),
    });
  }
  if (isOfficeVariant.value || needsOfficeBlank(name)) {
    return createBlankOfficeFile(name);
  }
  return new File([''], name, { type: variantUi.value.mime });
}

async function ensureCanCreateIn(parentId: null | string): Promise<boolean> {
  const id = apiParentId(parentId);
  if (!id) return true;
  try {
    const res: any = await getFileAccess(id);
    const data = res?.data ?? res ?? {};
    return Boolean(data.canEdit ?? data.can_edit);
  } catch {
    return false;
  }
}

function openCreateDialog(
  kind: CreateKind,
  parentId: null | string,
  parentName: string,
  fileTypeId = '',
) {
  createKind.value = kind;
  pendingCreateFileTypeId.value = kind === 'file' ? fileTypeId : '';
  // 树根文件夹 id 不能当作树内 parent（刷新会写错 childrenMap key）
  createTargetParentId.value =
    (toTreeParentId(parentId) ?? null) as null | string;
  createTargetParentName.value = parentName;
  createName.value = '';
  createDialogVisible.value = true;
}

function closeCreateDialog() {
  createDialogVisible.value = false;
  createName.value = '';
  pendingCreateFileTypeId.value = '';
}

function selectCreateTargetFromNode(data: TreeNodeData) {
  const target = resolveCreateTarget(data);
  if (data.kind === 'folder') {
    selectedFolderId.value = data.id;
    selectedFolderName.value = data.name;
  }
  return target;
}

function handleNodeMenuCommand(command: string | number, data: TreeNodeData) {
  if (data.kind === 'more') {
    if (command === 'refresh') {
      void handleRefreshNode(data);
    }
    return;
  }
  if (command === 'refresh') {
    void handleRefreshNode(data);
    return;
  }
  if (command === 'open') {
    selectCreateTargetFromNode(data);
    triggerOpenLocalFile();
    return;
  }
  if (command === 'delete') {
    void handleDeleteNode(data);
    return;
  }
  const cmd = String(command);
  if (cmd === 'folder') {
    const target = selectCreateTargetFromNode(data);
    openCreateDialog('folder', target.parentId, target.parentName);
    return;
  }
  if (cmd === 'file' || cmd.startsWith('file:')) {
    const target = selectCreateTargetFromNode(data);
    const typeId = cmd.startsWith('file:') ? cmd.slice(5) : '';
    openCreateDialog('file', target.parentId, target.parentName, typeId);
  }
}

async function ensureCanEditNode(data: TreeNodeData): Promise<boolean> {
  if (data.canEdit === true) return true;
  if (data.canEdit === false) return false;
  try {
    const res: any = await getFileAccess(data.id);
    const access = res?.data ?? res ?? {};
    return Boolean(access.canEdit ?? access.can_edit);
  } catch {
    return false;
  }
}

function removeNodeFromTree(data: TreeNodeData) {
  const parentKey = metaKey(
    (toTreeParentId(data.parentId) ?? null) as null | string,
  );
  const map = new Map(childrenMap.value);
  const prev = map.get(parentKey);
  if (prev) {
    map.set(
      parentKey,
      prev.filter((n) => n.id !== data.id),
    );
  }
  if (data.kind === 'folder') {
    map.delete(metaKey(data.id));
    pageMetaMap.delete(metaKey(data.id));
    expandedIds.value.delete(data.id);
    bumpExpanded();
  }
  childrenMap.value = map;
}

async function handleDeleteNode(data: TreeNodeData) {
  if (data.kind !== 'file' && data.kind !== 'folder') return;
  const allowed = await ensureCanEditNode(data);
  if (!allowed) {
    ElMessage.warning(
      $t(
        variantUi.value.createNoPermission,
      ),
    );
    return;
  }
  try {
    await ElMessageBox.confirm(
      $t('file-manager.deleteConfirm', { name: data.name }),
      $t('file-manager.tip'),
      {
        type: 'warning',
        confirmButtonText: $t('file-manager.confirm'),
        cancelButtonText: $t('file-manager.cancel'),
      },
    );
  } catch {
    return;
  }
  try {
    await deleteItem(data.id);
    ElMessage.success($t('file-manager.movedToTrash'));
    removeNodeFromTree(data);
    if (selectedFolderId.value === data.id) {
      selectedFolderId.value = null;
      selectedFolderName.value = '';
    }
    emit('deleted', {
      id: data.id,
      name: data.name,
      kind: data.kind,
    });
    await refreshTreeAround(
      (toTreeParentId(data.parentId) ?? null) as null | string,
    );
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.deleteFailed'));
  }
}

function preventContextMenu(e: Event) {
  e.preventDefault();
  e.stopPropagation();
}

function clampContextMenuPosition(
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

function closeContextMenu() {
  contextMenuVisible.value = false;
  contextMenuNode.value = null;
  createFileSubmenuOpen.value = false;
}

async function openContextMenuAt(
  x: number,
  y: number,
  node: null | TreeNodeData,
) {
  createFileSubmenuOpen.value = false;
  contextMenuNode.value = node;
  contextMenuKey.value += 1;
  contextMenuPos.value = clampContextMenuPosition(x, y, 180, 220);
  contextMenuVisible.value = true;
  await nextTick();
  const el = contextMenuRef.value;
  if (!el || !contextMenuVisible.value) return;
  const rect = el.getBoundingClientRect();
  contextMenuPos.value = clampContextMenuPosition(
    x,
    y,
    rect.width || 180,
    rect.height || 220,
  );
}

function handleRowContextMenu(e: MouseEvent, node: TreeNodeData) {
  e.preventDefault();
  e.stopPropagation();
  void openContextMenuAt(e.clientX, e.clientY, node);
}

function handleScrollContextMenu(e: MouseEvent) {
  if ((e.target as HTMLElement).closest('[data-md-tree-node-id]')) return;
  e.preventDefault();
  e.stopPropagation();
  void openContextMenuAt(e.clientX, e.clientY, null);
}

function onContextMenuSelect(index: string) {
  const node = contextMenuNode.value;
  closeContextMenu();
  if (index === 'refresh') {
    void handleRefreshNode(node);
    return;
  }
  if (node && node.kind !== 'more') {
    handleNodeMenuCommand(index, node);
  }
}

function onContextMenuKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && contextMenuVisible.value) {
    closeContextMenu();
  }
}

function resolveRefreshFolderId(node: null | TreeNodeData): null | string {
  if (!node) return openParentId.value;
  if (node.kind === 'more') {
    return (toTreeParentId(node.parentId ?? null) ?? null) as null | string;
  }
  if (node.kind === 'folder') return node.id;
  return (toTreeParentId(node.parentId ?? null) ?? null) as null | string;
}

/** 仅刷新指定目录的第一页列表，不重置整棵树 */
async function refreshFolderListing(parentId: null | string) {
  const folderId =
    (toTreeParentId(parentId ?? null) ?? null) as null | string;
  const key = metaKey(folderId);
  const parentName = getParentName(folderId);
  const epoch = treeEpoch;

  pageMetaMap.delete(key);
  const cleared = new Map(childrenMap.value);
  cleared.delete(key);
  childrenMap.value = cleared;

  loadingKeys.value.add(key);
  bumpLoading();
  try {
    const { nodes, total, rawCount, page } = await fetchChildrenPageFilled(
      folderId,
      parentName,
      1,
    );
    if (epoch !== treeEpoch) return;

    const map = new Map(childrenMap.value);
    map.set(
      key,
      buildChildrenList(
        nodes,
        folderId,
        parentName,
        page,
        total,
        rawCount,
      ),
    );
    childrenMap.value = map;

    const activeId = props.activeFileId;
    if (activeId && findNodeInCache(activeId)) {
      await scrollActiveFileIntoView(activeId);
    }
  } finally {
    if (epoch === treeEpoch) {
      loadingKeys.value.delete(key);
      bumpLoading();
    }
  }
}

async function handleRefreshNode(node: null | TreeNodeData) {
  if (treeRefreshLoading.value) return;
  treeRefreshLoading.value = true;
  try {
    await refreshFolderListing(resolveRefreshFolderId(node));
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.editorTreeRefreshFailed'));
  } finally {
    treeRefreshLoading.value = false;
  }
}

const showContextMenuActions = computed(
  () =>
    contextMenuNode.value != null &&
    contextMenuNode.value.kind !== 'more',
);

function resolveHeaderCreateTarget(): {
  parentId: null | string;
  parentName: string;
} {
  const parentId = openParentId.value;
  if (selectedFolderId.value && selectedFolderName.value) {
    return { parentId, parentName: selectedFolderName.value };
  }
  if (parentId && parentId === props.activeParentId) {
    return {
      parentId,
      parentName: $t(
        variantUi.value.createInCurrentFolder,
      ),
    };
  }
  return { parentId, parentName: rootLabel.value };
}

function openCreateFileFromHeader(typeId = '') {
  const { parentId, parentName } = resolveHeaderCreateTarget();
  openCreateDialog('file', parentId, parentName, typeId);
}

function openCreateFolderFromHeader() {
  const { parentId, parentName } = resolveHeaderCreateTarget();
  openCreateDialog('folder', parentId, parentName);
}

async function refreshTreeAround(parentId: null | string) {
  // 树坐标：树根文件夹 → null，避免把 treeRootId 当成可展开子节点
  const treeParent =
    (toTreeParentId(parentId ?? null) ?? null) as null | string;
  const keepExpanded = [...expandedIds.value].filter(
    (id) => !props.treeRootId || id !== props.treeRootId,
  );
  if (treeParent) keepExpanded.push(treeParent);
  resetTreeState();
  for (const id of keepExpanded) {
    expandedIds.value.add(id);
  }
  bumpExpanded();
  await ensureFolderLoaded(null);
  // 重新加载已展开目录
  for (const id of keepExpanded) {
    await ensureFolderLoaded(id);
  }
  if (props.activeFileId || props.activeParentId !== undefined) {
    await syncActivePath();
  }
}

async function handleCreateSubmit() {
  if (createKind.value === 'folder') {
    await handleCreateFolder();
  } else {
    await handleCreateFile();
  }
}

async function handleCreateFolder() {
  const name = createName.value.trim();
  if (!name) {
    ElMessage.warning($t('file-manager.pleaseEnterFolderName'));
    return;
  }
  const parentId = createTargetParentId.value;
  const allowed = await ensureCanCreateIn(parentId);
  if (!allowed) {
    ElMessage.warning(
      $t(
        variantUi.value.createNoPermission,
      ),
    );
    return;
  }
  createLoading.value = true;
  try {
    await createFolder({
      name,
      parent_id: apiParentId(parentId) || undefined,
    });
    ElMessage.success($t('file-manager.createSuccess'));
    closeCreateDialog();
    await refreshTreeAround(parentId);
  } catch (error) {
    console.error(error);
    ElMessage.error(
      $t(
        variantUi.value.createFolderFailed,
      ),
    );
  } finally {
    createLoading.value = false;
  }
}

async function handleCreateFile() {
  const type = pendingCreateFileType.value;
  const name = normalizeCreatedFileName(createName.value);
  if (!name) {
    ElMessage.warning(
      $t(
        variantUi.value.createNameRequired,
      ),
    );
    return;
  }
  if (type) {
    if (hasInvalidFileNameChars(name) || name === '.' || name === '..') {
      ElMessage.warning($t('file-manager.createFileInvalidName'));
      return;
    }
    if (type.id === 'custom' && customNameNeedsExt(name)) {
      ElMessage.warning($t('file-manager.createFileExtRequired'));
      return;
    }
    if (isBlockedCreateExt(name)) {
      ElMessage.warning($t('file-manager.createFileBlockedExt'));
      return;
    }
  } else {
    if (isCodeVariant.value && !isCodeFile(name)) {
      ElMessage.warning($t(variantUi.value.openFileInvalid));
      return;
    }
    if (isOfficeVariant.value && !isOfficeFile(name)) {
      ElMessage.warning($t(variantUi.value.openFileInvalid));
      return;
    }
  }
  const parentId = createTargetParentId.value;
  const allowed = await ensureCanCreateIn(parentId);
  if (!allowed) {
    ElMessage.warning(
      $t(
        variantUi.value.createNoPermission,
      ),
    );
    return;
  }
  createLoading.value = true;
  try {
    const file = buildCreatedUploadFile(name, type);
    const result: any = await uploadFile(file, {
      parentId: apiParentId(parentId) || undefined,
      nameConflictPolicy: 'rename',
    });
    const data = result?.data ?? result ?? {};
    const id = String(data.id || data.file_id || '');
    const createdName = String(data.name || name);
    if (!id) throw new Error('create failed');
    ElMessage.success($t('file-manager.createSuccess'));
    closeCreateDialog();
    await refreshTreeAround(parentId);
    emit('select', {
      id,
      name: createdName,
      // 勿把 defaultExt 当作 fileType：会把 xlsx/pptx 误判成 docx
      ext:
        getFileExtFromName(
          createdName,
          data.file_ext || data.fileExt || undefined,
        ) ||
        type?.ext ||
        variantUi.value.defaultExt,
      canEdit: true,
      parentId,
    });
  } catch (error) {
    console.error(error);
    ElMessage.error(
      $t(
        variantUi.value.createFailed,
      ),
    );
  } finally {
    createLoading.value = false;
  }
}

function triggerOpenLocalFile() {
  openFileInputRef.value?.click();
}

async function handleOpenLocalFileChange(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = '';
  if (!file) return;
  if (!isAcceptedFile(file.name)) {
    ElMessage.warning(
      $t(
        variantUi.value.openFileInvalid,
      ),
    );
    return;
  }
  const parentId = openParentId.value;
  const allowed = await ensureCanCreateIn(parentId);
  if (!allowed) {
    ElMessage.warning(
      $t(
        variantUi.value.createNoPermission,
      ),
    );
    return;
  }
  openLoading.value = true;
  try {
    const result: any = await uploadFile(file, {
      parentId: apiParentId(parentId) || undefined,
      nameConflictPolicy: 'rename',
    });
    const data = result?.data ?? result ?? {};
    const id = String(data.id || data.file_id || '');
    const openedName = String(data.name || file.name);
    if (!id) throw new Error('open failed');
    ElMessage.success($t('file-manager.createSuccess'));
    await refreshTreeAround(parentId);
    emit('select', {
      id,
      name: openedName,
      // 勿把 defaultExt 当作 fileType：会把 xlsx/pptx 误判成 docx
      ext:
        getFileExtFromName(
          openedName,
          data.file_ext || data.fileExt || undefined,
        ) || variantUi.value.defaultExt,
      canEdit: true,
      parentId,
    });
  } catch (error) {
    console.error(error);
    ElMessage.error(
      $t(
        variantUi.value.openFileFailed,
      ),
    );
  } finally {
    openLoading.value = false;
  }
}

function isMoreLoading(node: TreeNodeData) {
  return (
    node.kind === 'more' &&
    loadMoreLoadingKey.value === metaKey(node.parentId ?? null)
  );
}

function isFolderLoading(folderId: string) {
  return (
    loadingKeys.value.has(metaKey(folderId)) &&
    !childrenMap.value.has(metaKey(folderId))
  );
}

watch(
  () => [props.activeFileId, props.activeParentId] as const,
  () => {
    void syncActivePath();
  },
  { immediate: true },
);

watch(
  () => props.treeRootId,
  (next, prev) => {
    if (next === prev) return;
    resetTreeState();
    selectedFolderId.value = null;
    selectedFolderName.value = props.treeRootName || '';
    void syncActivePath();
  },
);

// 根目录在无定位需求时也要能浏览
watch(
  () => props.activeParentId,
  (pid) => {
    if (pid === undefined) {
      void ensureFolderLoaded(null);
    }
  },
  { immediate: true },
);

defineExpose({
  refresh() {
    void handleRefreshNode(null);
  },
});

onMounted(() => {
  document.addEventListener('keydown', onContextMenuKeydown);
});

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onContextMenuKeydown);
});
</script>

<template>
  <div class="md-file-tree flex h-full min-h-0 flex-col">
    <div
      class="group/header flex h-[42px] shrink-0 items-center justify-between gap-2 px-3"
    >
      <span
        class="min-w-0 truncate text-sm text-[var(--el-text-color-regular)]"
        :title="treeHeaderTitle"
      >
        {{ treeHeaderTitle }}
      </span>
      <div
        class="flex shrink-0 items-center gap-0.5 transition-opacity focus-within:opacity-100 group-hover/header:opacity-100"
        :class="openLoading ? 'opacity-100' : 'opacity-0'"
      >
        <button
          type="button"
          class="md-tree-header-btn"
          :title="$t('file-manager.newFolder')"
          @click="openCreateFolderFromHeader"
        >
          <FolderPlus class="size-4" />
        </button>
        <ElDropdown
          v-if="isAllVariant"
          trigger="click"
          @command="(cmd) => openCreateFileFromHeader(String(cmd))"
        >
          <button
            type="button"
            class="md-tree-header-btn"
            :title="$t('file-manager.newFile')"
          >
            <FilePlus class="size-4" />
          </button>
          <template #dropdown>
            <ElDropdownMenu>
              <ElDropdownItem
                v-for="type in CREATE_FILE_TYPES"
                :key="type.id"
                :command="type.id"
                :divided="type.id === 'json' || type.id === 'custom'"
              >
                {{ $t(type.labelKey) }}
              </ElDropdownItem>
            </ElDropdownMenu>
          </template>
        </ElDropdown>
        <button
          v-else
          type="button"
          class="md-tree-header-btn"
          :title="$t(variantUi.createFile)"
          @click="openCreateFileFromHeader()"
        >
          <FilePlus class="size-4" />
        </button>
        <button
          type="button"
          class="md-tree-header-btn"
          :disabled="openLoading"
          :title="
            $t(variantUi.openFile)
          "
          @click="triggerOpenLocalFile"
        >
          <Loader2 v-if="openLoading" class="size-4 animate-spin" />
          <FolderOpen v-else class="size-4" />
        </button>
      </div>
      <input
        ref="openFileInputRef"
        type="file"
        class="hidden"
        :accept="openFileAccept"
        @change="handleOpenLocalFileChange"
      />
    </div>

    <div
      ref="scrollElRef"
      class="flex min-h-0 flex-1 flex-col overflow-y-auto px-1 py-1"
      @contextmenu="handleScrollContextMenu"
    >
      <div
        v-if="loadingKeys.has(ROOT_META_KEY) && !childrenMap.has(ROOT_META_KEY)"
        class="flex flex-1 flex-col items-center justify-center gap-2 text-xs text-[var(--el-text-color-secondary)]"
      >
        <Loader2 class="size-5 animate-spin" />
        <span>{{ $t('common.loading') }}...</span>
      </div>

      <div
        v-for="row in visibleRows"
        :key="row.node.id"
        class="group flex h-9 cursor-pointer items-center gap-1.5 rounded-sm pr-1 hover:bg-[var(--el-fill-color-light)]"
        :class="{
          'bg-[var(--el-color-primary-light-9)] text-[var(--el-color-primary)]':
            row.node.kind === 'file' && row.node.id === activeFileId,
          'font-medium text-[var(--el-color-primary)]':
            row.node.kind === 'folder' && row.node.id === selectedFolderId,
          'text-[var(--el-color-primary)]': row.node.kind === 'more',
        }"
        :style="{ paddingLeft: `${8 + row.depth * 14}px` }"
        :data-md-tree-node-id="row.node.id"
        @click="handleRowClick(row.node)"
        @contextmenu="handleRowContextMenu($event, row.node)"
      >
        <!-- 展开箭头 / 占位 -->
        <button
          v-if="row.node.kind === 'folder'"
          type="button"
          class="flex size-4 shrink-0 items-center justify-center text-[var(--el-text-color-secondary)]"
          @click.stop="toggleFolder(row.node.id)"
        >
          <Loader2
            v-if="isFolderLoading(row.node.id)"
            class="size-3 animate-spin"
          />
          <ChevronDown
            v-else-if="expandedIds.has(row.node.id)"
            class="size-3.5"
          />
          <ChevronRight v-else class="size-3.5" />
        </button>
        <span v-else class="inline-block size-4 shrink-0" />

        <template v-if="row.node.kind === 'more'">
          <Loader2
            v-if="isMoreLoading(row.node)"
            class="size-3.5 shrink-0 animate-spin"
          />
          <span class="min-w-0 flex-1 truncate text-sm">{{
            row.node.name
          }}</span>
        </template>

        <template v-else>
          <img
            v-if="row.node.kind === 'folder'"
            :src="folderIcon"
            class="size-6 shrink-0 object-contain"
            alt=""
          />
          <img
            v-else
            :src="getFileTypeIcon(row.node.fileExt || variantUi.defaultExt)"
            class="size-6 shrink-0 object-contain"
            alt=""
          />
          <span
            class="min-w-0 flex-1 truncate text-sm"
            :title="row.node.name"
            >{{ row.node.name }}</span
          >
          <span
            class="shrink-0 opacity-0 transition-opacity group-hover:opacity-100"
            @click.stop
            @contextmenu="preventContextMenu"
          >
            <ElDropdown
              trigger="click"
              @command="(cmd) => handleNodeMenuCommand(cmd, row.node)"
            >
              <ElButton
                text
                circle
                size="small"
                class="!m-0 !h-6 !w-6 !min-w-0 !p-0"
                @contextmenu="preventContextMenu"
              >
                <MoreHorizontal class="size-3.5" />
              </ElButton>
              <template #dropdown>
                <ElDropdownMenu @contextmenu.prevent>
                  <ElDropdownItem command="refresh">
                    <span class="inline-flex items-center gap-2">
                      <RefreshCw class="size-3.5" />
                      {{ $t('common.refresh') }}
                    </span>
                  </ElDropdownItem>
                  <ElDropdownItem command="folder" divided>
                    <span class="inline-flex items-center gap-2">
                      <FolderPlus class="size-3.5" />
                      {{ $t('file-manager.newFolder') }}
                    </span>
                  </ElDropdownItem>
                  <template v-if="isAllVariant">
                    <ElDropdownItem
                      v-for="type in CREATE_FILE_TYPES"
                      :key="type.id"
                      :command="`file:${type.id}`"
                      :divided="type.divided"
                    >
                      {{ $t(type.labelKey) }}
                    </ElDropdownItem>
                  </template>
                  <ElDropdownItem v-else command="file">
                    <span class="inline-flex items-center gap-2">
                      <FilePlus class="size-3.5" />
                      {{ $t(variantUi.createFile) }}
                    </span>
                  </ElDropdownItem>
                  <ElDropdownItem command="open">
                    <span class="inline-flex items-center gap-2">
                      <FolderOpen class="size-3.5" />
                      {{
                        $t(variantUi.openFile)
                      }}
                    </span>
                  </ElDropdownItem>
                  <ElDropdownItem
                    v-if="row.node.canEdit !== false"
                    command="delete"
                  >
                    <span
                      class="inline-flex items-center gap-2 text-[var(--el-color-danger)]"
                    >
                      <Trash2 class="size-3.5" />
                      {{ $t('file-manager.delete') }}
                    </span>
                  </ElDropdownItem>
                </ElDropdownMenu>
              </template>
            </ElDropdown>
          </span>
        </template>
      </div>
    </div>

    <ZqDialog
      v-model="createDialogVisible"
      :title="createDialogTitle"
      width="400px"
      :confirm-loading="createLoading"
      :confirm-text="$t('file-manager.confirm')"
      :cancel-text="$t('file-manager.cancel')"
      :show-fullscreen-button="false"
      @confirm="handleCreateSubmit"
      @cancel="closeCreateDialog"
    >
      <ElForm @submit.prevent="handleCreateSubmit">
        <ElFormItem :label="createNameLabel">
          <ElInput
            v-model="createName"
            :placeholder="createNamePlaceholder"
            autofocus
            @keyup.enter="handleCreateSubmit"
          />
        </ElFormItem>
        <p class="text-xs text-[var(--el-text-color-secondary)]">
          {{
            $t(variantUi.createTarget, {
              name: createTargetParentName,
            })
          }}
        </p>
        <p
          v-if="pendingCreateFileType?.id === 'custom'"
          class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
        >
          {{ $t('file-manager.createFileCustomHint') }}
        </p>
        <p
          v-else-if="createFilePreviewName"
          class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
        >
          {{
            $t('file-manager.createFilePreviewName', {
              name: createFilePreviewName,
            })
          }}
        </p>
      </ElForm>
    </ZqDialog>

    <Teleport to="body">
      <div
        v-if="contextMenuVisible"
        class="md-tree-context-menu-mask"
        @mousedown.prevent="closeContextMenu"
        @contextmenu.prevent="closeContextMenu"
      />
      <div
        v-if="contextMenuVisible"
        ref="contextMenuRef"
        class="md-tree-context-menu"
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
          class="md-tree-context-menu__el"
          @select="onContextMenuSelect"
        >
          <ElMenuItem index="refresh">
            <RefreshCw class="size-4 shrink-0" />
            <span>{{ $t('common.refresh') }}</span>
          </ElMenuItem>
          <template v-if="showContextMenuActions">
            <ElMenuItem index="folder">
              <FolderPlus class="size-4 shrink-0" />
              <span>{{ $t('file-manager.newFolder') }}</span>
            </ElMenuItem>
            <div
              v-if="isAllVariant"
              class="md-tree-create-file-entry"
              @mouseenter="createFileSubmenuOpen = true"
              @mouseleave="createFileSubmenuOpen = false"
            >
              <div
                class="md-tree-create-file-entry__title"
                :class="{ 'is-open': createFileSubmenuOpen }"
              >
                <FilePlus class="size-4 shrink-0" />
                <span class="min-w-0 flex-1 truncate">{{
                  $t('file-manager.newFile')
                }}</span>
                <ChevronRight class="md-tree-create-file-entry__arrow size-3.5 shrink-0" />
              </div>
              <div
                v-show="createFileSubmenuOpen"
                class="md-tree-create-file-flyout"
                @mousedown.stop
              >
                <button
                  v-for="type in CREATE_FILE_TYPES"
                  :key="type.id"
                  type="button"
                  class="md-tree-create-file-flyout__item"
                  :class="{
                    'is-divided': type.id === 'json' || type.id === 'custom',
                  }"
                  @click="onContextMenuSelect(`file:${type.id}`)"
                >
                  {{ $t(type.labelKey) }}
                </button>
              </div>
            </div>
            <ElMenuItem v-else index="file">
              <FilePlus class="size-4 shrink-0" />
              <span>{{ $t(variantUi.createFile) }}</span>
            </ElMenuItem>
            <ElMenuItem index="open">
              <FolderOpen class="size-4 shrink-0" />
              <span>{{ $t(variantUi.openFile) }}</span>
            </ElMenuItem>
            <ElMenuItem
              v-if="contextMenuNode?.canEdit !== false"
              index="delete"
              class="is-danger"
            >
              <Trash2 class="size-4 shrink-0" />
              <span>{{ $t('file-manager.delete') }}</span>
            </ElMenuItem>
          </template>
        </ElMenu>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.md-tree-header-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 30px;
  min-width: 30px;
  padding: 0 8px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--el-text-color-regular);
  cursor: pointer;
}

.md-tree-header-btn:hover:not(:disabled) {
  background: var(--el-fill-color);
  color: var(--el-text-color-primary);
}

.md-tree-header-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.md-tree-context-menu-mask {
  position: fixed;
  inset: 0;
  z-index: 3000;
}

.md-tree-context-menu {
  position: fixed;
  z-index: 3001;
  min-width: 168px;
  padding: 4px 0;
  border-radius: 8px;
  background: var(--el-bg-color-overlay);
  box-shadow: var(--el-box-shadow-light);
  overflow: visible;
}

.md-tree-context-menu .md-tree-context-menu__el {
  border: none;
  background: transparent;
  --el-menu-base-level-padding: 12px;
  --el-menu-level-padding: 0px;
  --el-menu-icon-width: 1rem;
}

.md-tree-context-menu .el-menu-item {
  display: flex !important;
  align-items: center;
  height: 36px !important;
  margin: 0 4px;
  padding: 0 12px !important;
  line-height: 36px !important;
  border-radius: 6px;
  gap: 0;
}

.md-tree-context-menu .el-menu-item > svg {
  width: 1rem !important;
  height: 1rem !important;
  margin-right: 0.5rem !important;
  flex-shrink: 0;
}

.md-tree-context-menu .el-menu-item.is-divided {
  margin-top: 4px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.md-tree-context-menu .el-menu-item.is-danger {
  color: var(--el-color-danger);
}

.md-tree-context-menu .el-menu-item.is-danger:hover {
  background: var(--el-color-danger-light-9);
  color: var(--el-color-danger);
}

.md-tree-create-file-entry {
  position: relative;
  margin: 0 4px;
}

.md-tree-create-file-entry__title {
  display: flex;
  align-items: center;
  height: 36px;
  padding: 0 12px;
  border-radius: 6px;
  color: var(--el-menu-text-color, var(--el-text-color-primary));
  font-size: 14px;
  line-height: 36px;
  cursor: default;
  user-select: none;
}

.md-tree-create-file-entry__title > svg:first-child {
  width: 1rem;
  height: 1rem;
  margin-right: 0.5rem;
  flex-shrink: 0;
}

.md-tree-create-file-entry__arrow {
  width: 0.875rem;
  height: 0.875rem;
  margin-left: 0.25rem;
  flex-shrink: 0;
  opacity: 0.6;
}

.md-tree-create-file-entry__title:hover,
.md-tree-create-file-entry__title.is-open {
  background: var(--el-fill-color-light);
  color: var(--el-color-primary);
}

.md-tree-create-file-flyout {
  position: absolute;
  top: -4px;
  left: calc(100% - 4px);
  z-index: 1;
  min-width: 152px;
  padding: 4px 0 4px 4px;
  border-radius: 8px;
  background: transparent;
}

.md-tree-create-file-flyout__item {
  display: flex;
  align-items: center;
  width: calc(100% - 8px);
  height: 36px;
  margin: 0 4px;
  padding: 0 12px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--el-text-color-primary);
  font-size: 14px;
  text-align: left;
  cursor: pointer;
}

.md-tree-create-file-flyout::before {
  content: '';
  position: absolute;
  inset: 0 0 0 4px;
  z-index: -1;
  border-radius: 8px;
  background: var(--el-bg-color-overlay);
  box-shadow: var(--el-box-shadow-light);
  border: 1px solid var(--el-border-color-lighter);
}

.md-tree-create-file-flyout__item:hover {
  background: var(--el-fill-color-light);
  color: var(--el-color-primary);
}

.md-tree-create-file-flyout__item.is-divided {
  margin-top: 4px;
  border-top: 1px solid var(--el-border-color-lighter);
}
</style>
