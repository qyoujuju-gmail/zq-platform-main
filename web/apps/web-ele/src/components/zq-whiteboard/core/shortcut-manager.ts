import type { ToolType } from '../types';

interface ShortcutAction {
  key: string;
  ctrl?: boolean;
  shift?: boolean;
  alt?: boolean;
  action: string;
}

interface ShortcutHandlers {
  undo: () => void;
  redo: () => void;
  copy: () => void;
  cut: () => void;
  paste: () => void;
  duplicate: () => void;
  delete: () => void;
  selectAll: () => void;
  group: () => void;
  ungroup: () => void;
  zoomIn: () => void;
  zoomOut: () => void;
  zoomToFit: () => void;
  resetZoom: () => void;
  copyAsImage: () => void;
  copyStyle: () => void;
  pasteStyle: () => void;
  flipH: () => void;
  flipV: () => void;
  setTool: (tool: ToolType) => void;
  enterTextEditing?: () => void;
}

const SHORTCUT_MAP: ShortcutAction[] = [
  { key: 'z', ctrl: true, action: 'undo' },
  { key: 'z', ctrl: true, shift: true, action: 'redo' },
  { key: 'y', ctrl: true, action: 'redo' },
  { key: 'c', ctrl: true, action: 'copy' },
  { key: 'c', ctrl: true, shift: true, action: 'copyAsImage' },
  { key: 'c', ctrl: true, alt: true, action: 'copyStyle' },
  { key: 'v', ctrl: true, alt: true, action: 'pasteStyle' },
  { key: 'x', ctrl: true, action: 'cut' },
  { key: 'v', ctrl: true, action: 'paste' },
  { key: 'd', ctrl: true, action: 'duplicate' },
  { key: 'g', ctrl: true, action: 'group' },
  { key: 'g', ctrl: true, shift: true, action: 'ungroup' },
  { key: 'h', shift: true, action: 'flipH' },
  { key: 'v', shift: true, action: 'flipV' },
  { key: 'Delete', action: 'delete' },
  { key: 'Backspace', action: 'delete' },
  { key: 'a', ctrl: true, action: 'selectAll' },
  { key: '=', ctrl: true, action: 'zoomIn' },
  { key: '-', ctrl: true, action: 'zoomOut' },
  { key: '1', ctrl: true, action: 'zoomToFit' },
  { key: '0', ctrl: true, action: 'resetZoom' },
];

const TOOL_SHORTCUTS: Record<string, ToolType> = {
  v: 'select' as ToolType,
  h: 'hand' as ToolType,
  p: 'pen' as ToolType,
  e: 'eraser' as ToolType,
  r: 'shape' as ToolType,
  l: 'connector' as ToolType,
  t: 'text' as ToolType,
  s: 'stickyNote' as ToolType,
};

export class ShortcutManager {
  private handlers: ShortcutHandlers | null = null;
  private boundHandler: ((e: KeyboardEvent) => void) | null = null;

  init(handlers: ShortcutHandlers) {
    this.handlers = handlers;
    this.boundHandler = this.handleKeyDown.bind(this);
    document.addEventListener('keydown', this.boundHandler);
  }

  private handleKeyDown(e: KeyboardEvent) {
    if (!this.handlers) return;

    const target = e.target as HTMLElement;
    const isInput =
      target.tagName === 'INPUT' ||
      target.tagName === 'TEXTAREA' ||
      target.isContentEditable;

    const ctrl = e.ctrlKey || e.metaKey;

    for (const shortcut of SHORTCUT_MAP) {
      const ctrlMatch = shortcut.ctrl ? ctrl : !ctrl;
      const shiftMatch = shortcut.shift ? e.shiftKey : !e.shiftKey;
      const altMatch = shortcut.alt ? e.altKey : !e.altKey;

      if (e.key.toLowerCase() === shortcut.key.toLowerCase() && ctrlMatch && shiftMatch && altMatch) {
        if (isInput && !shortcut.ctrl) continue;
        if (shortcut.action === 'selectAll' && isInput) continue;

        e.preventDefault();
        const handler = this.handlers[shortcut.action as keyof ShortcutHandlers];
        if (typeof handler === 'function') {
          (handler as () => void)();
        }
        return;
      }
    }

    if (isInput) return;

    if (e.key === 'Enter' && !ctrl && !e.shiftKey && this.handlers.enterTextEditing) {
      this.handlers.enterTextEditing();
      return;
    }

    const toolKey = e.key.toLowerCase();
    if (!ctrl && !e.shiftKey && TOOL_SHORTCUTS[toolKey]) {
      this.handlers.setTool(TOOL_SHORTCUTS[toolKey]!);
    }
  }

  destroy() {
    if (this.boundHandler) {
      document.removeEventListener('keydown', this.boundHandler);
      this.boundHandler = null;
    }
    this.handlers = null;
  }
}
