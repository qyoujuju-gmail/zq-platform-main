import type { Canvas as FabricCanvas } from 'fabric';

import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

export class ToolManager {
  private tools = new Map<ToolType, BaseTool>();
  private activeTool: BaseTool | null = null;
  private activeToolType: ToolType = ToolType.Select;
  private canvas: FabricCanvas | null = null;
  private store: any = null;
  private mouseDownHandler: ((e: any) => void) | null = null;
  private mouseMoveHandler: ((e: any) => void) | null = null;
  private mouseUpHandler: ((e: any) => void) | null = null;

  init(canvas: FabricCanvas, store: any) {
    this.canvas = canvas;
    this.store = store;
    this.bindCanvasEvents();
  }

  register(tool: BaseTool) {
    this.tools.set(tool.name, tool);
  }

  activate(type: ToolType): boolean {
    if (!this.canvas) return false;

    const tool = this.tools.get(type);
    if (!tool) return false;

    const ctx = this.getContext();

    if (this.activeTool) {
      this.activeTool.deactivate(ctx);
    }

    this.activeTool = tool;
    this.activeToolType = type;
    this.canvas.defaultCursor = tool.cursor;
    this.canvas.setCursor(tool.cursor);
    tool.activate(ctx);

    return true;
  }

  getActiveType(): ToolType {
    return this.activeToolType;
  }

  getActiveTool(): BaseTool | null {
    return this.activeTool;
  }

  getTool(type: ToolType): BaseTool | undefined {
    return this.tools.get(type);
  }

  private getContext(): ToolContext {
    return {
      canvas: this.canvas!,
      store: this.store,
    };
  }

  private bindCanvasEvents() {
    if (!this.canvas) return;

    this.mouseDownHandler = (e: any) => {
      this.activeTool?.onMouseDown?.(this.getContext(), e);
    };
    this.mouseMoveHandler = (e: any) => {
      this.activeTool?.onMouseMove?.(this.getContext(), e);
    };
    this.mouseUpHandler = (e: any) => {
      this.activeTool?.onMouseUp?.(this.getContext(), e);
    };

    this.canvas.on('mouse:down', this.mouseDownHandler);
    this.canvas.on('mouse:move', this.mouseMoveHandler);
    this.canvas.on('mouse:up', this.mouseUpHandler);
  }

  destroy() {
    if (this.canvas) {
      if (this.mouseDownHandler) {
        this.canvas.off('mouse:down', this.mouseDownHandler);
      }
      if (this.mouseMoveHandler) {
        this.canvas.off('mouse:move', this.mouseMoveHandler);
      }
      if (this.mouseUpHandler) {
        this.canvas.off('mouse:up', this.mouseUpHandler);
      }
      if (this.activeTool) {
        this.activeTool.deactivate(this.getContext());
      }
    }
    this.activeTool = null;
    this.tools.clear();
    this.canvas = null;
    this.store = null;
  }
}
