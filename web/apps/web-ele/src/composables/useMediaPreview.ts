/**
 * 全局音视频预览状态
 * - App 根节点挂载 MediaPreviewHost 后，openMediaPreview 走当前页弹层
 * - Host 未挂载时返回 false，由调用方回退到独立预览页
 *
 * 注意：此处不 import file-preview，避免与 openFileSmart 循环依赖
 */
import { computed, readonly, ref } from 'vue';

import { recordRecentOpened } from '#/api/core/file';
import { getMediaKindByExt } from '#/utils/media-types';

import type {
  MediaPlaylistItem,
  MediaPlaylistQuery,
} from './mediaPlaylist';

export type { MediaPlaylistItem, MediaPlaylistQuery } from './mediaPlaylist';

export interface MediaPreviewPayload {
  fileId: string;
  fileName?: string;
  fileExt?: string;
  /** 不传则按扩展名推断 */
  kind?: 'audio' | 'video';
  /**
   * 播放列表查询条件（主流：按条件分页续载）。
   * - 传入：使用该数据源
   * - 不传：新开弹层时清空并回退「同目录」；侧栏内切换时保留
   */
  playlistQuery?: MediaPlaylistQuery;
  /**
   * @deprecated 请优先传 playlistQuery；若传入则作为首屏乐观列表
   */
  playlist?: MediaPlaylistItem[];
  /** 表单附件业务上下文（跟随 form:view） */
  formContext?: import('#/composables/useFileUrl').FormFileContext;
}

const visible = ref(false);
const fileId = ref('');
const fileName = ref('');
const fileExt = ref('');
const kind = ref<'audio' | 'video'>('video');
/** 列表数据源；null 表示同目录（由 Dialog 解析 parent） */
const playlistQuery = ref<MediaPlaylistQuery | null>(null);
/** 首屏乐观数据，首包返回后会被替换 */
const playlistSeed = ref<MediaPlaylistItem[] | null>(null);
const formContext = ref<
  import('#/composables/useFileUrl').FormFileContext | undefined
>(undefined);
const hostMounted = ref(false);
/** 支持 HMR / 严格模式多重挂载，避免误判未挂载 */
let hostMountCount = 0;
/** 每次打开递增，确保同文件重开 / 失败后重试会重新拉流 */
const openSeq = ref(0);

function normalizeExt(name?: string, ext?: string): string {
  const fromExt = (ext || '').replace(/^\./, '').toLowerCase();
  if (fromExt) return fromExt;
  if (!name?.includes('.')) return '';
  return (name.split('.').pop() || '').toLowerCase();
}

export function setMediaPreviewHostMounted(mounted: boolean) {
  if (mounted) {
    hostMountCount += 1;
  } else {
    hostMountCount = Math.max(0, hostMountCount - 1);
  }
  hostMounted.value = hostMountCount > 0;
}

/** 打开全局音视频预览；Host 未挂载时返回 false（不写入可见状态，避免残留） */
export function openMediaPreview(payload: MediaPreviewPayload): boolean {
  if (!payload.fileId) return false;
  if (!hostMounted.value) return false;

  const ext = normalizeExt(payload.fileName, payload.fileExt);
  const mediaKind =
    payload.kind || getMediaKindByExt(ext) || 'video';
  const wasVisible = visible.value;

  if (payload.formContext) {
    // 表单附件仅播当前文件，不续载同目录其它文件
    playlistQuery.value = null;
    playlistSeed.value = null;
  } else if (payload.playlistQuery !== undefined) {
    playlistQuery.value = payload.playlistQuery;
    playlistSeed.value = payload.playlist?.length
      ? payload.playlist.map((item) => ({
          ...item,
          file_ext: item.file_ext || item.fileExt,
        }))
      : null;
  } else if (payload.playlist !== undefined) {
    // 兼容旧调用：静态首屏，仍走同目录续载？改为仅 seed + folder 默认
    playlistSeed.value =
      payload.playlist.length > 0
        ? payload.playlist.map((item) => ({
            ...item,
            file_ext: item.file_ext || item.fileExt,
          }))
        : null;
    if (!wasVisible) {
      playlistQuery.value = { source: 'folder' };
    }
  } else if (!wasVisible) {
    playlistQuery.value = { source: 'folder' };
    playlistSeed.value = null;
  }
  // wasVisible && 未传 query → 侧栏切换，保留数据源

  void recordRecentOpened(payload.fileId).catch(() => {
    // ignore
  });

  fileId.value = payload.fileId;
  fileName.value = payload.fileName || '';
  fileExt.value = ext;
  kind.value = mediaKind;
  formContext.value = payload.formContext;
  openSeq.value += 1;
  visible.value = true;
  return true;
}

export function closeMediaPreview() {
  visible.value = false;
  playlistQuery.value = null;
  playlistSeed.value = null;
  formContext.value = undefined;
}

export function useMediaPreview() {
  return {
    visible: readonly(visible),
    fileId: readonly(fileId),
    fileName: readonly(fileName),
    fileExt: readonly(fileExt),
    kind: readonly(kind),
    playlistQuery: readonly(playlistQuery),
    playlistSeed: readonly(playlistSeed),
    formContext: readonly(formContext),
    openSeq: readonly(openSeq),
    hostMounted: readonly(hostMounted),
    isVideo: computed(() => kind.value === 'video'),
    isAudio: computed(() => kind.value === 'audio'),
    open: openMediaPreview,
    close: closeMediaPreview,
    setHostMounted: setMediaPreviewHostMounted,
  };
}
