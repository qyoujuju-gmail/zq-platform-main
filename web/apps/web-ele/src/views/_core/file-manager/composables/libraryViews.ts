/** 左侧「智能分类」扁平浏览视图（主流网盘：我的视频/图片/音频/文档） */

export const LIBRARY_VIEWS = [
  'videos',
  'images',
  'audio',
  'documents',
] as const;

export type LibraryViewMode = (typeof LIBRARY_VIEWS)[number];

/** 后端 /library/{kind} 路径段 */
export const LIBRARY_API_KIND: Record<LibraryViewMode, string> = {
  videos: 'video',
  images: 'image',
  audio: 'audio',
  documents: 'document',
};

export function isLibraryView(
  view: null | string | undefined,
): view is LibraryViewMode {
  return Boolean(view && (LIBRARY_VIEWS as readonly string[]).includes(view));
}

/** 无文件夹树、不可在此视图直接上传的扁平列表 */
export function isFlatBrowseView(view: null | string | undefined): boolean {
  return view === 'recent' || view === 'trash' || isLibraryView(view);
}
