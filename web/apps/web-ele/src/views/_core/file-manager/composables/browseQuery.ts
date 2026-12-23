/** 文件浏览排序 / 类型筛选（与后端 browse_query 对齐） */

import type { SystemFileManagerApi } from '#/api/core/file';

export type BrowseSortBy = SystemFileManagerApi.BrowseSortBy;
export type BrowseSortOrder = SystemFileManagerApi.BrowseSortOrder;
export type BrowseFileKind = SystemFileManagerApi.BrowseFileKind;

export const BROWSE_FILE_KINDS: BrowseFileKind[] = [
  'video',
  'doc',
  'image',
  'audio',
  'torrent',
  'archive',
];

export const BROWSE_SORT_FIELDS: BrowseSortBy[] = [
  'default',
  'name',
  'type',
  'updated',
  'created',
  'size',
];

export function fileKindsParam(
  kinds: BrowseFileKind[] | null | undefined,
): string | undefined {
  if (!kinds?.length) return undefined;
  return kinds.join(',');
}
