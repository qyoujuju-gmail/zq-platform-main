import type { Canvas as FabricCanvas } from 'fabric';

import { HISTORY_MAX_STEPS, WHITEBOARD_SERIALIZE_PROPS } from '../constants';

export class HistoryManager {
  private canvas: FabricCanvas | null = null;
  private undoStack: string[] = [];
  private redoStack: string[] = [];
  private isRestoring = false;
  private debounceTimer: ReturnType<typeof setTimeout> | null = null;
  private onChange?: () => void;

  private onAdded = () => this.debouncedSave();
  private onModified = () => this.debouncedSave();
  private onRemoved = () => this.debouncedSave();

  init(canvas: FabricCanvas, onChange?: () => void) {
    this.canvas = canvas;
    this.onChange = onChange;
    this.saveState();

    canvas.on('object:added', this.onAdded);
    canvas.on('object:modified', this.onModified);
    canvas.on('object:removed', this.onRemoved);
  }

  private debouncedSave() {
    if (this.isRestoring) return;
    if (this.debounceTimer) clearTimeout(this.debounceTimer);
    this.debounceTimer = setTimeout(() => this.saveState(), 200);
  }

  private saveState() {
    if (!this.canvas || this.isRestoring) return;

    const json = JSON.stringify(this.canvas.toObject([...WHITEBOARD_SERIALIZE_PROPS]));
    const last = this.undoStack[this.undoStack.length - 1];
    if (json === last) return;

    this.undoStack.push(json);
    if (this.undoStack.length > HISTORY_MAX_STEPS) {
      this.undoStack.shift();
    }
    this.redoStack = [];
    this.onChange?.();
  }

  async undo() {
    if (!this.canvas || this.undoStack.length <= 1) return;

    if (this.debounceTimer) {
      clearTimeout(this.debounceTimer);
      this.debounceTimer = null;
    }
    this.isRestoring = true;
    try {
      const current = this.undoStack.pop()!;
      this.redoStack.push(current);

      const prev = this.undoStack[this.undoStack.length - 1]!;
      await this.canvas.loadFromJSON(prev);
      this.canvas.requestRenderAll();
    } finally {
      this.isRestoring = false;
    }
    this.onChange?.();
  }

  async redo() {
    if (!this.canvas || this.redoStack.length === 0) return;

    if (this.debounceTimer) {
      clearTimeout(this.debounceTimer);
      this.debounceTimer = null;
    }
    this.isRestoring = true;
    try {
      const next = this.redoStack.pop()!;
      this.undoStack.push(next);

      await this.canvas.loadFromJSON(next);
      this.canvas.requestRenderAll();
    } finally {
      this.isRestoring = false;
    }
    this.onChange?.();
  }

  get canUndo(): boolean {
    return this.undoStack.length > 1;
  }

  get canRedo(): boolean {
    return this.redoStack.length > 0;
  }

  clear() {
    this.undoStack = [];
    this.redoStack = [];
    if (this.debounceTimer) clearTimeout(this.debounceTimer);
  }

  /** 外部载入 JSON 后重置撤销栈，仅保留当前画布为基线 */
  resetBaseline() {
    if (!this.canvas) return;
    this.clear();
    this.isRestoring = true;
    try {
      const json = JSON.stringify(this.canvas.toObject([...WHITEBOARD_SERIALIZE_PROPS]));
      this.undoStack.push(json);
    } finally {
      this.isRestoring = false;
    }
    this.onChange?.();
  }

  destroy() {
    if (this.canvas) {
      this.canvas.off('object:added', this.onAdded);
      this.canvas.off('object:modified', this.onModified);
      this.canvas.off('object:removed', this.onRemoved);
    }
    this.clear();
    this.canvas = null;
  }
}
