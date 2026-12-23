import SparkMD5 from 'spark-md5';

import {
  cancelChunkUpload,
  initChunkUpload,
  mergeChunks,
  uploadChunk,
  uploadFile,
} from '#/api/core/file';

export const CHUNK_THRESHOLD = 5 * 1024 * 1024; // 5MB
export const DEFAULT_CHUNK_SIZE = 5 * 1024 * 1024;
const CONCURRENCY = 3;

export interface UploadProgressEvent {
  loaded: number;
  total: number;
  percentage: number;
}

export interface UploadStrategyOptions {
  parentId?: string;
  isPublic?: boolean;
  source?: string;
  replaceFileId?: string;
  nameConflictPolicy?: 'rename' | 'replace' | 'reject';
  onProgress?: (event: UploadProgressEvent) => void;
  signal?: AbortSignal;
}

async function calculateFileMd5(file: File): Promise<string> {
  const chunkSize = 2 * 1024 * 1024;
  const chunks = Math.ceil(file.size / chunkSize);
  const spark = new SparkMD5.ArrayBuffer();
  let current = 0;

  while (current < chunks) {
    const start = current * chunkSize;
    const end = Math.min(start + chunkSize, file.size);
    const buffer = await file.slice(start, end).arrayBuffer();
    spark.append(buffer);
    current += 1;
  }

  return spark.end();
}

async function uploadByChunks(
  file: File,
  options?: UploadStrategyOptions,
): Promise<any> {
  const {
    parentId,
    isPublic = false,
    onProgress,
    signal,
    replaceFileId,
    nameConflictPolicy,
  } = options || {};

  const fileHash = await calculateFileMd5(file);
  if (signal?.aborted) throw new DOMException('Aborted', 'AbortError');

  const init = await initChunkUpload({
    filename: file.name,
    totalSize: file.size,
    chunkSize: DEFAULT_CHUNK_SIZE,
    parentId,
    isPublic,
    fileHash,
    replaceFileId,
    nameConflictPolicy,
  });

  const fileExists = init.fileExists ?? (init as any).file_exists;
  const fileId = init.fileId ?? (init as any).file_id;

  if (fileExists) {
    onProgress?.({ loaded: file.size, total: file.size, percentage: 100 });
    return { id: fileId, name: file.name, fileExists: true };
  }

  const uploadId = init.uploadId ?? (init as any).upload_id;
  const chunkSize = init.chunkSize || (init as any).chunk_size || DEFAULT_CHUNK_SIZE;
  const totalChunks = init.totalChunks ?? (init as any).total_chunks;
  const uploadedSet = new Set(
    init.uploadedChunks || (init as any).uploaded_chunks || [],
  );
  let completedCount = uploadedSet.size;

  const reportProgress = () => {
    const loaded = Math.min(file.size, completedCount * chunkSize);
    onProgress?.({
      loaded,
      total: file.size,
      percentage: Math.round((completedCount / totalChunks) * 100),
    });
  };
  reportProgress();

  const pendingIndexes: number[] = [];
  for (let i = 0; i < totalChunks; i++) {
    if (!uploadedSet.has(i)) pendingIndexes.push(i);
  }

  try {
    let cursor = 0;
    const workers = Array.from(
      { length: Math.min(CONCURRENCY, pendingIndexes.length) },
      async () => {
        while (cursor < pendingIndexes.length) {
          if (signal?.aborted) {
            throw new DOMException('Aborted', 'AbortError');
          }
          const index = pendingIndexes[cursor++]!;
          const start = index * chunkSize;
          const end = Math.min(start + chunkSize, file.size);
          const blob = file.slice(start, end);
          await uploadChunk({
            uploadId,
            chunkIndex: index,
            chunk: blob,
          });
          completedCount += 1;
          reportProgress();
        }
      },
    );

    await Promise.all(workers);

    if (signal?.aborted) {
      throw new DOMException('Aborted', 'AbortError');
    }

    const result = await mergeChunks(uploadId);
    onProgress?.({ loaded: file.size, total: file.size, percentage: 100 });
    return result;
  } catch (error) {
    if (signal?.aborted) {
      try {
        await cancelChunkUpload(uploadId);
      } catch {
        // ignore cancel errors
      }
    }
    throw error;
  }
}

/**
 * 小于 5MB 走普通上传，否则走分片上传（含 MD5 秒传）
 */
export async function uploadWithStrategy(
  file: File,
  options?: UploadStrategyOptions,
) {
  if (file.size < CHUNK_THRESHOLD) {
    return uploadFile(file, {
      parentId: options?.parentId,
      isPublic: options?.isPublic,
      source: options?.source,
      replaceFileId: options?.replaceFileId,
      nameConflictPolicy: options?.nameConflictPolicy,
      onProgress: options?.onProgress,
    });
  }
  return uploadByChunks(file, options);
}

export function useChunkUpload() {
  return {
    uploadWithStrategy,
    calculateFileMd5,
    CHUNK_THRESHOLD,
  };
}
