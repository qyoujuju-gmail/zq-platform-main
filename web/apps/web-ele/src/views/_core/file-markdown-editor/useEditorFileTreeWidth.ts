import { onBeforeUnmount, ref } from 'vue';

const DEFAULT_WIDTH_KEY = 'zq-editor-file-tree-width';
const DEFAULT_COLLAPSED_KEY = 'zq-editor-file-tree-collapsed';
const DEFAULT_WIDTH = 260;
const MIN_WIDTH = 180;
const MAX_WIDTH = 520;

export type EditorFileTreeWidthOptions = {
  /** localStorage 宽度 key */
  widthKey?: string;
  /** localStorage 折叠 key */
  collapsedKey?: string;
  /** 无本地记录时是否默认折叠 */
  defaultCollapsed?: boolean;
};

function readStoredWidth(widthKey: string): number {
  try {
    const raw = Number(localStorage.getItem(widthKey));
    if (Number.isFinite(raw) && raw >= MIN_WIDTH && raw <= MAX_WIDTH) {
      return raw;
    }
  } catch {
    /* ignore */
  }
  return DEFAULT_WIDTH;
}

function readStoredCollapsed(
  collapsedKey: string,
  defaultCollapsed: boolean,
): boolean {
  try {
    const raw = localStorage.getItem(collapsedKey);
    if (raw === null) return defaultCollapsed;
    return raw === '1';
  } catch {
    return defaultCollapsed;
  }
}

function persistWidth(widthKey: string, width: number) {
  try {
    localStorage.setItem(widthKey, String(width));
  } catch {
    /* ignore */
  }
}

function persistCollapsed(collapsedKey: string, collapsed: boolean) {
  try {
    localStorage.setItem(collapsedKey, collapsed ? '1' : '0');
  } catch {
    /* ignore */
  }
}

/**
 * 编辑器左侧文件树宽度 / 折叠：可拖动、可折叠，并持久化。
 */
export function useEditorFileTreeWidth(options?: EditorFileTreeWidthOptions) {
  const widthKey = options?.widthKey ?? DEFAULT_WIDTH_KEY;
  const collapsedKey = options?.collapsedKey ?? DEFAULT_COLLAPSED_KEY;
  const defaultCollapsed = options?.defaultCollapsed ?? false;

  const treeWidth = ref(readStoredWidth(widthKey));
  const treeCollapsed = ref(
    readStoredCollapsed(collapsedKey, defaultCollapsed),
  );
  const treeResizing = ref(false);

  let onMove: ((ev: MouseEvent) => void) | null = null;
  let onUp: (() => void) | null = null;

  function stopResize() {
    if (onMove) window.removeEventListener('mousemove', onMove);
    if (onUp) window.removeEventListener('mouseup', onUp);
    onMove = null;
    onUp = null;
    treeResizing.value = false;
    document.body.style.cursor = '';
    document.body.style.removeProperty('user-select');
    persistWidth(widthKey, treeWidth.value);
  }

  function toggleTreeCollapsed() {
    treeCollapsed.value = !treeCollapsed.value;
    persistCollapsed(collapsedKey, treeCollapsed.value);
  }

  function startTreeResize(e: MouseEvent) {
    e.preventDefault();
    e.stopPropagation();

    // 折叠态：拖动或按住分割线即展开，再按拖动调整
    if (treeCollapsed.value) {
      treeCollapsed.value = false;
      persistCollapsed(collapsedKey, false);
    }

    treeResizing.value = true;
    const startX = e.clientX;
    const startW = treeWidth.value;

    onMove = (ev: MouseEvent) => {
      treeWidth.value = Math.min(
        MAX_WIDTH,
        Math.max(MIN_WIDTH, startW + (ev.clientX - startX)),
      );
    };
    onUp = () => stopResize();

    document.body.style.cursor = 'col-resize';
    document.body.style.userSelect = 'none';
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
  }

  onBeforeUnmount(() => {
    if (treeResizing.value) stopResize();
  });

  return {
    treeWidth,
    treeCollapsed,
    treeResizing,
    startTreeResize,
    toggleTreeCollapsed,
  };
}
