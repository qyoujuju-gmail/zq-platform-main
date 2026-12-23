/**
 * 媒体播放列表 / 灯箱数据源（主流：传查询条件 + 分页续载，而非一次拉全量）
 */
import {
  getFileDetail,
  getFileList,
  getLibraryFiles,
  type SystemFileManagerApi,
} from '#/api/core/file';
import { isAudioExt, isVideoExt } from '#/utils/media-types';

export const MEDIA_PLAYLIST_PAGE_SIZE = 50;

export type MediaPlaylistQuery =
  | {
      source: 'library';
      /** 与后端 /library/{kind} 一致 */
      kind: 'audio' | 'image' | 'video';
      /** 分类内名称筛选 */
      name?: string;
      sortBy?: SystemFileManagerApi.BrowseSortBy;
      sortOrder?: SystemFileManagerApi.BrowseSortOrder;
    }
  | {
      source: 'folder';
      /** 缺省则由 fileId 解析父目录 */
      parentId?: null | string;
      sortBy?: SystemFileManagerApi.BrowseSortBy;
      sortOrder?: SystemFileManagerApi.BrowseSortOrder;
      /** 与列表筛选一致的 fileKinds（逗号分隔） */
      fileKinds?: string;
    };

export type MediaPlaylistItem = {
  id: string;
  name?: string;
  file_ext?: string;
  fileExt?: string;
  file_size?: number;
  size?: number;
  parent_id?: null | string;
  path?: string;
};

function parseSortFromRoute(query: Record<string, unknown>): {
  sortBy?: SystemFileManagerApi.BrowseSortBy;
  sortOrder?: SystemFileManagerApi.BrowseSortOrder;
} {
  const sortBy = String(query.sortBy || '').trim();
  const sortOrder = String(query.sortOrder || '').trim();
  const by = (
    ['default', 'name', 'type', 'updated', 'created', 'size'] as const
  ).includes(sortBy as any)
    ? (sortBy as SystemFileManagerApi.BrowseSortBy)
    : undefined;
  const order =
    sortOrder === 'asc' || sortOrder === 'desc' ? sortOrder : undefined;
  return {
    ...(by ? { sortBy: by } : {}),
    ...(order ? { sortOrder: order } : {}),
  };
}

export function playlistQueryToRouteParams(query: MediaPlaylistQuery | null | undefined) {
  if (!query) return {} as Record<string, string>;
  const sort: Record<string, string> = {};
  if (query.sortBy && query.sortBy !== 'default') {
    sort.sortBy = query.sortBy;
    sort.sortOrder = query.sortOrder || 'desc';
  } else if (query.sortOrder && query.sortOrder !== 'desc') {
    sort.sortBy = 'default';
    sort.sortOrder = query.sortOrder;
  }
  if (query.source === 'library') {
    return {
      from: 'library',
      kind: query.kind,
      ...(query.name ? { q: query.name } : {}),
      ...sort,
    };
  }
  return {
    from: 'folder',
    ...(query.parentId ? { parentId: query.parentId } : {}),
    ...(query.fileKinds ? { fileKinds: query.fileKinds } : {}),
    ...sort,
  };
}

export function playlistQueryFromRoute(query: Record<string, unknown>): MediaPlaylistQuery | null {
  const from = String(query.from || '');
  const sort = parseSortFromRoute(query);
  if (from === 'library') {
    const kind = String(query.kind || '');
    if (kind === 'video' || kind === 'audio' || kind === 'image') {
      const name = String(query.q || query.nameFilter || '').trim();
      return {
        source: 'library',
        kind,
        ...(name ? { name } : {}),
        ...sort,
      };
    }
  }
  if (from === 'folder') {
    const parentId = query.parentId;
    const fileKinds = String(query.fileKinds || '').trim();
    const base = {
      source: 'folder' as const,
      ...sort,
      ...(fileKinds ? { fileKinds } : {}),
    };
    if (parentId === undefined || parentId === null || parentId === '') {
      return base;
    }
    return { ...base, parentId: String(parentId) };
  }
  return null;
}

function matchMediaExt(ext: string | undefined, mediaKind: 'audio' | 'video') {
  return mediaKind === 'audio' ? isAudioExt(ext) : isVideoExt(ext);
}

export function normalizeMediaPlaylistItems(
  source: Array<MediaPlaylistItem | SystemFileManagerApi.FileItem>,
  mediaKind: 'audio' | 'video',
): SystemFileManagerApi.FileItem[] {
  return source
    .filter((item) => {
      if (!item?.id) return false;
      const ext = item.file_ext || (item as MediaPlaylistItem).fileExt;
      return matchMediaExt(ext, mediaKind);
    })
    .map((item) => {
      const src = item as MediaPlaylistItem & SystemFileManagerApi.FileItem;
      return {
        id: src.id!,
        name: src.name || src.id,
        path: src.path || '',
        file_type: 'file' as const,
        file_ext: src.file_ext || src.fileExt,
        file_size: src.file_size ?? src.size,
        parent_id: src.parent_id ?? undefined,
      } as SystemFileManagerApi.FileItem;
    });
}

export async function fetchMediaPlaylistPage(
  query: MediaPlaylistQuery,
  page: number,
  options: {
    pageSize?: number;
    /** folder 且未带 parentId 时用于解析 */
    resolveParentFromFileId?: string;
    /** folder 模式下按音/视频过滤；library 后端已按 kind 过滤 */
    mediaKind?: 'audio' | 'video';
  } = {},
): Promise<{
  items: SystemFileManagerApi.FileItem[];
  total: number;
  parentId: null | string | undefined;
  /** 本页原始条数（过滤前）；用于 folder 场景判断是否还有下一页 */
  rawPageCount: number;
  /** library 的 total 可信；folder 因客户端过滤音视频，不能用 total 判断 hasMore */
  totalReliable: boolean;
}> {
  const pageSize = options.pageSize ?? MEDIA_PLAYLIST_PAGE_SIZE;
  const mediaKind = options.mediaKind || 'video';

  if (query.source === 'library') {
    const res = await getLibraryFiles(query.kind, {
      page,
      pageSize,
      name: query.name,
      sortBy: query.sortBy || 'default',
      sortOrder: query.sortOrder || 'desc',
    });
    const raw = res?.items || [];
    const items =
      query.kind === 'image'
        ? (raw as SystemFileManagerApi.FileItem[])
        : normalizeMediaPlaylistItems(raw, mediaKind);
    return {
      items,
      total: res?.total ?? items.length,
      parentId: undefined,
      rawPageCount: raw.length,
      totalReliable: true,
    };
  }

  let parentId = query.parentId;
  if (parentId === undefined && options.resolveParentFromFileId) {
    const detail = await getFileDetail(options.resolveParentFromFileId, {
      skipErrorMessage: true,
    });
    parentId = detail?.parent_id ?? null;
  }

  const res = await getFileList({
    parent_id: parentId ?? null,
    type: 'file',
    page,
    pageSize,
    fileKinds: query.fileKinds,
    sortBy: query.sortBy || 'default',
    sortOrder: query.sortOrder || 'desc',
  });
  const raw = res?.items || [];
  const items = normalizeMediaPlaylistItems(raw, mediaKind);
  // 已按 fileKinds 服务端过滤时 total 较可信；否则客户端再滤音视频
  const totalReliable = Boolean(query.fileKinds);
  return {
    items,
    total: totalReliable ? (res?.total ?? items.length) : res?.total ?? raw.length,
    parentId: parentId ?? null,
    rawPageCount: raw.length,
    totalReliable,
  };
}
