import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

export class HandTool implements BaseTool {
  name = ToolType.Hand;
  cursor = 'grab';

  private isPanning = false;
  private lastPoint: { x: number; y: number } | null = null;

  activate(ctx: ToolContext) {
    ctx.canvas.selection = false;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = false;
      obj.evented = false;
    });
    ctx.canvas.setCursor('grab');
  }

  deactivate(ctx: ToolContext) {
    this.isPanning = false;
    this.lastPoint = null;
    ctx.canvas.selection = true;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = true;
      obj.evented = true;
    });
    ctx.canvas.setCursor('default');
  }

  onMouseDown(ctx: ToolContext, e: any) {
    if (e.e.button !== 0) return;
    this.isPanning = true;
    this.lastPoint = { x: e.e.clientX, y: e.e.clientY };
    ctx.canvas.setCursor('grabbing');
  }

  onMouseMove(ctx: ToolContext, e: any) {
    if (!this.isPanning || !this.lastPoint) return;
    const vpt = ctx.canvas.viewportTransform;
    if (!vpt) return;
    vpt[4] += e.e.clientX - this.lastPoint.x;
    vpt[5] += e.e.clientY - this.lastPoint.y;
    this.lastPoint = { x: e.e.clientX, y: e.e.clientY };
    ctx.canvas.setViewportTransform(vpt);
    ctx.canvas.requestRenderAll();
  }

  onMouseUp(ctx: ToolContext, _e: any) {
    this.isPanning = false;
    this.lastPoint = null;
    ctx.canvas.setCursor('grab');
  }
}
