import { ERASER_CURSOR } from '../constants';
import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

const ERASER_RADIUS = 10;

export class EraserTool implements BaseTool {
  name = ToolType.Eraser;
  cursor = ERASER_CURSOR;

  private isErasing = false;
  private erasedObjects = new Set<any>();
  private originalOpacity = new Map<any, number>();

  activate(ctx: ToolContext) {
    ctx.canvas.selection = false;
    ctx.canvas.defaultCursor = this.cursor;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = false;
      obj.evented = false;
    });
  }

  deactivate(ctx: ToolContext) {
    if (this.isErasing) {
      this.restoreOpacity(ctx);
    }
    this.isErasing = false;
    this.erasedObjects.clear();
    this.originalOpacity.clear();
    ctx.canvas.selection = true;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = true;
      obj.evented = true;
    });
    ctx.canvas.requestRenderAll();
  }

  private restoreOpacity(ctx: ToolContext) {
    for (const [obj, opacity] of this.originalOpacity) {
      obj.set('opacity', opacity);
    }
    ctx.canvas.requestRenderAll();
  }

  onMouseDown(_ctx: ToolContext, e: any) {
    if (e.e.button !== 0) return;
    this.isErasing = true;
    this.erasedObjects.clear();
    this.originalOpacity.clear();
    this.eraseAtPoint(_ctx, e);
  }

  onMouseMove(ctx: ToolContext, e: any) {
    if (!this.isErasing) return;
    this.eraseAtPoint(ctx, e);
  }

  onMouseUp(ctx: ToolContext, _e: any) {
    if (!this.isErasing) return;
    this.isErasing = false;

    if (this.erasedObjects.size > 0) {
      this.erasedObjects.forEach((obj) => {
        ctx.canvas.remove(obj);
      });
      ctx.canvas.requestRenderAll();
    }
    this.erasedObjects.clear();
    this.originalOpacity.clear();
  }

  private eraseAtPoint(ctx: ToolContext, e: any) {
    const pointer = ctx.canvas.getScenePoint(e.e);
    const objects = ctx.canvas.getObjects();

    for (const obj of objects) {
      if (this.erasedObjects.has(obj)) continue;
      const bound = obj.getBoundingRect();
      const inBounds =
        pointer.x >= bound.left - ERASER_RADIUS &&
        pointer.x <= bound.left + bound.width + ERASER_RADIUS &&
        pointer.y >= bound.top - ERASER_RADIUS &&
        pointer.y <= bound.top + bound.height + ERASER_RADIUS;

      if (inBounds) {
        this.originalOpacity.set(obj, (obj.opacity as number) ?? 1);
        this.erasedObjects.add(obj);
        obj.set('opacity', 0.3);
        ctx.canvas.requestRenderAll();
      }
    }
  }
}
