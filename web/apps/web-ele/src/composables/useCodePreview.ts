/**
 * 全局代码/文本文件预览状态
 * - App 根节点挂载 CodePreviewHost 后，openCodePreview 走当前页弹层
 * - Host 未挂载时返回 false，由调用方回退到独立编辑页
 *
 * 注意：此处不 import file-preview，避免与 openFileSmart 循环依赖
 */
import { readonly, ref } from 'vue';

import { recordRecentOpened } from '#/api/core/file';

export interface CodePreviewPayload {
  fileId: string;
  fileName?: string;
  fileExt?: string;
  /** 打开完整编辑器时的模式；预览弹层本身始终只读 */
  mode?: 'edit' | 'view';
  /** 表单附件业务上下文（跟随 form:view） */
  formContext?: import('#/composables/useFileUrl').FormFileContext;
}

const visible = ref(false);
const fileId = ref('');
const fileName = ref('');
const fileExt = ref('');
const mode = ref<'edit' | 'view'>('edit');
const formContext = ref<
  import('#/composables/useFileUrl').FormFileContext | undefined
>(undefined);
const hostMounted = ref(false);
/** 支持 HMR / 严格模式多重挂载，避免误判未挂载 */
let hostMountCount = 0;
/** 每次打开递增，确保同文件重开 / 失败后重试会重新加载 */
const openSeq = ref(0);

function normalizeExt(name?: string, ext?: string): string {
  const fromExt = (ext || '').replace(/^\./, '').toLowerCase();
  if (fromExt) return fromExt;
  if (!name?.includes('.')) return '';
  return (name.split('.').pop() || '').toLowerCase();
}

export function setCodePreviewHostMounted(mounted: boolean) {
  if (mounted) {
    hostMountCount += 1;
  } else {
    hostMountCount = Math.max(0, hostMountCount - 1);
  }
  hostMounted.value = hostMountCount > 0;
}

/** 打开全局代码预览弹层；Host 未挂载时返回 false（不写入可见状态，避免残留） */
export function openCodePreview(payload: CodePreviewPayload): boolean {
  if (!payload.fileId) return false;
  if (!hostMounted.value) return false;

  void recordRecentOpened(payload.fileId).catch(() => {
    // ignore
  });

  fileId.value = payload.fileId;
  fileName.value = payload.fileName || '';
  fileExt.value = normalizeExt(payload.fileName, payload.fileExt);
  mode.value = payload.mode || 'edit';
  formContext.value = payload.formContext;
  openSeq.value += 1;
  visible.value = true;
  return true;
}

export function closeCodePreview() {
  visible.value = false;
  formContext.value = undefined;
}

export function useCodePreview() {
  return {
    visible: readonly(visible),
    fileId: readonly(fileId),
    fileName: readonly(fileName),
    fileExt: readonly(fileExt),
    mode: readonly(mode),
    formContext: readonly(formContext),
    openSeq: readonly(openSeq),
    hostMounted: readonly(hostMounted),
    open: openCodePreview,
    close: closeCodePreview,
    setHostMounted: setCodePreviewHostMounted,
  };
}
