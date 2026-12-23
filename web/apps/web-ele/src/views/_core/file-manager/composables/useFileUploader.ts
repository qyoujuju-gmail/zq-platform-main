import {
  computed,
  inject,
  provide,
  ref,
  type ComputedRef,
  type InjectionKey,
  type Ref,
} from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import { checkFileName, createFolder } from '#/api/core/file';

import { uploadWithStrategy } from './useChunkUpload';
import {
  askNameConflict,
  type NameConflictAction,
} from './useNameConflict';

export type UploadTaskStatus =
  | 'error'
  | 'pending'
  | 'skipped'
  | 'success'
  | 'uploading';

export interface UploadTask {
  errorMessage?: string;
  fileId?: string;
  id: string;
  /** 展示名：有相对路径时显示完整相对路径 */
  name: string;
  parentId?: string;
  progress: number;
  size: number;
  status: UploadTaskStatus;
}

/** 带相对路径的上传条目（用于保留目录结构） */
export interface UploadFileEntry {
  file: File;
  /** 归一化相对路径，如 docs/a/b.txt；无层级时为文件名 */
  relativePath: string;
}

export type UploadListTab = 'completed' | 'progress';

export interface FileUploaderContext {
  activeTab: Ref<UploadListTab>;
  completedTasks: ComputedRef<UploadTask[]>;
  panelVisible: Ref<boolean>;
  progressTasks: ComputedRef<UploadTask[]>;
  removeTask: (taskId: string) => void;
  tasks: Ref<UploadTask[]>;
  uploading: Ref<boolean>;
  uploadFiles: (
    files: File[] | FileList | UploadFileEntry[],
  ) => Promise<void>;
}

const FILE_UPLOADER_KEY: InjectionKey<FileUploaderContext> =
  Symbol('file-uploader');

type FileSystemEntryLike = {
  isFile: boolean;
  isDirectory: boolean;
  name: string;
  file?: (
    success: (file: File) => void,
    error?: (err: DOMException) => void,
  ) => void;
  createReader?: () => FileSystemDirectoryReaderLike;
};

type FileSystemDirectoryReaderLike = {
  readEntries: (
    success: (entries: FileSystemEntryLike[]) => void,
    error?: (err: DOMException) => void,
  ) => void;
};

let taskSeq = 0;
function nextTaskId() {
  taskSeq += 1;
  return `upload-${Date.now()}-${taskSeq}`;
}

/** 规范化相对路径，剔除 . / .. / 空段 */
export function normalizeRelativePath(path: string): string {
  return path
    .replace(/\\/g, '/')
    .split('/')
    .map((seg) => seg.trim())
    .filter((seg) => seg && seg !== '.' && seg !== '..')
    .join('/');
}

/** 跳过系统垃圾文件 / 元数据目录 */
function shouldSkipRelativePath(relativePath: string): boolean {
  const parts = relativePath.split('/');
  if (
    parts.some(
      (p) =>
        p === '__MACOSX' ||
        p.startsWith('._') ||
        p.toLowerCase() === '.git',
    )
  ) {
    return true;
  }
  const base = (parts[parts.length - 1] || '').toLowerCase();
  return (
    base === '.ds_store' ||
    base === 'thumbs.db' ||
    base === 'desktop.ini' ||
    (base.startsWith('~$') && base.includes('.'))
  );
}

function isUploadFileEntryArray(
  input: File[] | FileList | UploadFileEntry[],
): input is UploadFileEntry[] {
  const first = Array.isArray(input) ? input[0] : undefined;
  return Boolean(
    first &&
      typeof first === 'object' &&
      'file' in first &&
      'relativePath' in first,
  );
}

/** 将 FileList / File[] 转为带相对路径的条目（webkitdirectory 会带 webkitRelativePath） */
export function toUploadEntries(
  files: File[] | FileList,
): UploadFileEntry[] {
  return Array.from(files)
    .filter((f) => f && f.name)
    .map((file) => {
      const webkit = (
        file as File & { webkitRelativePath?: string }
      ).webkitRelativePath?.trim();
      const relativePath = normalizeRelativePath(webkit || file.name);
      return { file, relativePath };
    })
    .filter((e) => e.relativePath && !shouldSkipRelativePath(e.relativePath));
}

async function readAllDirectoryEntries(
  reader: FileSystemDirectoryReaderLike,
): Promise<FileSystemEntryLike[]> {
  const entries: FileSystemEntryLike[] = [];
  let batch = await new Promise<FileSystemEntryLike[]>((resolve, reject) => {
    reader.readEntries(resolve, reject);
  });
  while (batch.length > 0) {
    entries.push(...batch);
    batch = await new Promise<FileSystemEntryLike[]>((resolve, reject) => {
      reader.readEntries(resolve, reject);
    });
  }
  return entries;
}

async function collectEntriesFromFsEntry(
  entry: FileSystemEntryLike,
  pathPrefix = '',
): Promise<UploadFileEntry[]> {
  if (entry.isFile && entry.file) {
    const file = await new Promise<File>((resolve, reject) => {
      entry.file!(resolve, reject);
    });
    const relativePath = normalizeRelativePath(
      pathPrefix ? `${pathPrefix}/${file.name}` : file.name,
    );
    if (!relativePath || shouldSkipRelativePath(relativePath)) return [];
    return [{ file, relativePath }];
  }

  if (entry.isDirectory && entry.createReader) {
    const dirPath = normalizeRelativePath(
      pathPrefix ? `${pathPrefix}/${entry.name}` : entry.name,
    );
    if (!dirPath || shouldSkipRelativePath(dirPath)) return [];
    const reader = entry.createReader();
    const children = await readAllDirectoryEntries(reader);
    const nested = await Promise.all(
      children.map((child) => collectEntriesFromFsEntry(child, dirPath)),
    );
    return nested.flat();
  }

  return [];
}

export type CollectUploadEntriesResult = {
  entries: UploadFileEntry[];
  /** 检测到目录拖入但浏览器无法解析 Entry，已摊平到当前目录 */
  structureLost?: boolean;
};

/**
 * 从拖拽 DataTransfer 收集文件，并保留相对目录结构
 */
export async function collectUploadEntriesFromDataTransfer(
  dataTransfer: DataTransfer | null,
): Promise<CollectUploadEntriesResult> {
  if (!dataTransfer) return { entries: [] };

  const items = dataTransfer.items;
  if (items && items.length > 0) {
    const entries: FileSystemEntryLike[] = [];
    let entryApiAvailable = false;
    for (let i = 0; i < items.length; i++) {
      const item = items[i];
      if (!item || item.kind !== 'file') continue;
      const getter = (
        item as DataTransferItem & {
          webkitGetAsEntry?: () => FileSystemEntryLike | null;
        }
      ).webkitGetAsEntry;
      if (typeof getter === 'function') {
        entryApiAvailable = true;
        const entry = getter.call(item);
        if (entry) entries.push(entry);
      }
    }

    if (entries.length > 0) {
      const nested = await Promise.all(
        entries.map((e) => collectEntriesFromFsEntry(e)),
      );
      return { entries: nested.flat() };
    }

    // 无 Entry API 时拖入文件夹会丢失目录结构
    const flat = toUploadEntries(Array.from(dataTransfer.files || []));
    return {
      entries: flat,
      structureLost: !entryApiAvailable && flat.length > 0,
    };
  }

  return { entries: toUploadEntries(Array.from(dataTransfer.files || [])) };
}

/**
 * @deprecated 使用 collectUploadEntriesFromDataTransfer；保留兼容扁平 File[]
 */
export async function collectFilesFromDataTransfer(
  dataTransfer: DataTransfer | null,
): Promise<File[]> {
  const { entries } = await collectUploadEntriesFromDataTransfer(dataTransfer);
  return entries.map((e) => e.file);
}

function unwrapUploadResult(result: any) {
  const data = result?.data ?? result;
  return {
    id: data?.id ? String(data.id) : undefined,
    name: data?.name ? String(data.name) : undefined,
    fileExists: Boolean(result?.fileExists ?? data?.fileExists),
  };
}

function unwrapFolderResult(result: any): string | undefined {
  const data = result?.data ?? result;
  return data?.id ? String(data.id) : undefined;
}

/**
 * 按相对路径逐级 get-or-create 文件夹，返回最末级 parentId
 */
async function ensureFolderPath(
  dirSegments: string[],
  rootParentId: string | undefined,
  cache: Map<string, string>,
  failedPaths?: Set<string>,
): Promise<string | undefined> {
  let parentId = rootParentId;
  let pathKey = '';
  const rootKey = rootParentId || '__root__';

  for (const segment of dirSegments) {
    pathKey = pathKey ? `${pathKey}/${segment}` : segment;
    const cacheKey = `${rootKey}::${pathKey}`;
    if (failedPaths?.has(cacheKey)) {
      throw new Error(`Failed to ensure folder: ${pathKey}`);
    }
    const cached = cache.get(cacheKey);
    if (cached) {
      parentId = cached;
      continue;
    }

    try {
      const created = await createFolder(
        {
          name: segment,
          parent_id: parentId,
          exist_ok: true,
        },
        { skipErrorMessage: true },
      );
      const folderId = unwrapFolderResult(created);
      if (!folderId) {
        failedPaths?.add(cacheKey);
        throw new Error(`Failed to ensure folder: ${pathKey}`);
      }
      cache.set(cacheKey, folderId);
      parentId = folderId;
    } catch (error) {
      failedPaths?.add(cacheKey);
      throw error;
    }
  }

  return parentId;
}

type UploadBatch = {
  entries: UploadFileEntry[];
  taskIds: string[];
  rootParentId?: string;
};

export function createFileUploader(options: {
  getParentId: () => null | string | undefined;
  onSuccess: () => void | Promise<void>;
  canUpload?: () => boolean;
}): FileUploaderContext {
  const uploading = ref(false);
  const panelVisible = ref(false);
  const activeTab = ref<UploadListTab>('progress');
  const tasks = ref<UploadTask[]>([]);
  /** 待处理批次队列；上传中继续选文件会追加到此 */
  const pendingBatches: UploadBatch[] = [];
  let draining = false;

  const progressTasks = computed(() =>
    tasks.value.filter(
      (t) => t.status === 'pending' || t.status === 'uploading',
    ),
  );

  const completedTasks = computed(() =>
    tasks.value.filter(
      (t) =>
        t.status === 'success' ||
        t.status === 'error' ||
        t.status === 'skipped',
    ),
  );

  const removeTask = (taskId: string) => {
    tasks.value = tasks.value.filter((t) => t.id !== taskId);
  };

  const getTask = (taskId: string) => tasks.value.find((t) => t.id === taskId);

  const processBatch = async (batch: UploadBatch) => {
    const { entries, taskIds, rootParentId } = batch;
    const folderCache = new Map<string, string>();
    const failedFolderPaths = new Set<string>();

    let successCount = 0;
    let failCount = 0;
    let skipCount = 0;
    let instantCount = 0;
    let applyAction: null | NameConflictAction = null;
    let aborted = false;
    let structurePreserved = false;

    try {
      for (let i = 0; i < entries.length; i++) {
        const entry = entries[i]!;
        const taskId = taskIds[i]!;
        // 必须通过 tasks.value 取代理对象，直接改原始对象不会触发视图更新
        const task = getTask(taskId);
        if (!task) continue;

        if (aborted) {
          task.status = 'skipped';
          skipCount++;
          continue;
        }

        task.status = 'uploading';
        task.progress = 0;

        try {
          const parts = entry.relativePath.split('/').filter(Boolean);
          // 目录段取相对路径前缀；文件名以 File.name 为准（与上传 API 一致）
          const dirSegments = parts.length > 1 ? parts.slice(0, -1) : [];
          const fileName = entry.file.name;

          let parentId = rootParentId;
          if (dirSegments.length > 0) {
            parentId = await ensureFolderPath(
              dirSegments,
              rootParentId,
              folderCache,
              failedFolderPaths,
            );
            structurePreserved = true;
          }
          task.parentId = parentId;

          let nameConflictPolicy: 'rename' | 'replace' | 'reject' = 'reject';
          let replaceFileId: string | undefined;

          const checkRaw = await checkFileName({
            name: fileName,
            parentId,
          });
          const check = (checkRaw as any)?.data ?? checkRaw;
          const conflict = Boolean(check?.conflict);
          const existingId =
            check?.existingFileId || check?.existing_file_id || undefined;

          if (conflict) {
            let decided: NameConflictAction;
            if (applyAction) {
              decided = applyAction;
            } else {
              const decision = await askNameConflict(
                entry.relativePath.includes('/')
                  ? entry.relativePath
                  : fileName,
              );
              decided = decision.action;
              if (decision.applyToAll && decision.action !== 'abort') {
                applyAction = decision.action;
              }
            }

            if (decided === 'abort') {
              task.status = 'skipped';
              skipCount++;
              aborted = true;
              continue;
            }
            if (decided === 'skip') {
              task.status = 'skipped';
              skipCount++;
              continue;
            }
            if (decided === 'replace') {
              if (!existingId) {
                task.status = 'error';
                task.errorMessage = $t('file-manager.uploadError');
                failCount++;
                continue;
              }
              replaceFileId = String(existingId);
              nameConflictPolicy = 'replace';
            } else {
              nameConflictPolicy = 'rename';
            }
          }

          // 上传使用原始 File；服务端以 file.name 为文件名（与路径末段一致）
          const result = await uploadWithStrategy(entry.file, {
            parentId,
            replaceFileId,
            nameConflictPolicy: conflict ? nameConflictPolicy : 'reject',
            onProgress: (e) => {
              const current = getTask(taskId);
              if (current) current.progress = e.percentage;
            },
          });
          const unwrapped = unwrapUploadResult(result);
          if (unwrapped.fileExists) {
            instantCount++;
          }
          task.status = 'success';
          task.progress = 100;
          task.fileId = unwrapped.id;
          if (unwrapped.name) {
            task.name = dirSegments.length
              ? [...dirSegments, unwrapped.name].join('/')
              : unwrapped.name;
          }
          successCount++;
        } catch (error) {
          console.error(`Failed to upload ${entry.relativePath}`, error);
          task.status = 'error';
          task.errorMessage = $t('file-manager.uploadError');
          failCount++;
        }
      }

      if (successCount > 0) {
        if (instantCount > 0 && instantCount === successCount) {
          ElMessage.success($t('file-manager.instantUpload'));
        } else if (structurePreserved) {
          ElMessage.success(
            $t('file-manager.uploadFolderSuccess', { count: successCount }),
          );
        } else {
          ElMessage.success(
            $t('file-manager.uploadSuccess', { count: successCount }),
          );
        }
        await options.onSuccess();
      } else if (folderCache.size > 0) {
        // 文件均失败/跳过时，仍刷新以展示已创建的目录结构
        await options.onSuccess();
      }
      if (skipCount > 0) {
        ElMessage.info($t('file-manager.uploadSkipped', { count: skipCount }));
      }
      if (failCount > 0) {
        ElMessage.error($t('file-manager.uploadFailed', { count: failCount }));
      }
    } catch (error) {
      console.error(error);
      ElMessage.error($t('file-manager.uploadError'));
      // 异常中断时，避免任务永久停在 pending/uploading
      for (const taskId of taskIds) {
        const task = getTask(taskId);
        if (
          task &&
          (task.status === 'pending' || task.status === 'uploading')
        ) {
          task.status = 'error';
          task.errorMessage = $t('file-manager.uploadError');
        }
      }
    }
  };

  const drainQueue = async () => {
    if (draining) return;
    draining = true;
    uploading.value = true;
    try {
      while (pendingBatches.length > 0) {
        const batch = pendingBatches.shift()!;
        await processBatch(batch);
      }
      if (progressTasks.value.length === 0) {
        activeTab.value = 'completed';
      }
    } finally {
      draining = false;
      uploading.value = false;
      // 处理期间可能又有新批次入队
      if (pendingBatches.length > 0) {
        void drainQueue();
      }
    }
  };

  const uploadFiles = async (
    files: File[] | FileList | UploadFileEntry[],
  ) => {
    const entries = (
      isUploadFileEntryArray(files)
        ? files.map((e) => ({
            ...e,
            relativePath: normalizeRelativePath(e.relativePath || ''),
          }))
        : toUploadEntries(files)
    ).filter(
      (e) =>
        e?.file &&
        e.relativePath &&
        !shouldSkipRelativePath(e.relativePath),
    );

    if (entries.length === 0) {
      ElMessage.warning($t('file-manager.uploadAllSkipped'));
      return;
    }

    if (options.canUpload && !options.canUpload()) {
      ElMessage.warning($t('file-manager.dragUploadDisabled'));
      return;
    }

    // 入队时锁定目标目录，避免后续切换目录影响已选文件
    const rootParentId = options.getParentId() || undefined;
    const batchTasks: UploadTask[] = entries.map((entry) => ({
      id: nextTaskId(),
      name: entry.relativePath.includes('/')
        ? entry.relativePath
        : entry.file.name,
      size: entry.file.size,
      progress: 0,
      status: 'pending' as const,
      parentId: rootParentId,
    }));

    const wasUploading = uploading.value || draining;
    tasks.value = [...batchTasks, ...tasks.value];
    pendingBatches.push({
      entries,
      taskIds: batchTasks.map((t) => t.id),
      rootParentId,
    });
    panelVisible.value = true;
    activeTab.value = 'progress';

    if (wasUploading) {
      ElMessage.info(
        $t('file-manager.uploadQueued', { count: entries.length }),
      );
    }

    await drainQueue();
  };

  return {
    uploading,
    panelVisible,
    activeTab,
    tasks,
    progressTasks,
    completedTasks,
    removeTask,
    uploadFiles,
  };
}

export function provideFileUploader(ctx: FileUploaderContext) {
  provide(FILE_UPLOADER_KEY, ctx);
  return ctx;
}

export function useFileUploader(): FileUploaderContext {
  const ctx = inject(FILE_UPLOADER_KEY);
  if (!ctx) {
    throw new Error(
      'useFileUploader() must be used within a FileUploader provider',
    );
  }
  return ctx;
}
