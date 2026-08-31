import * as fabric from 'fabric';

import {
  DEFAULT_STROKE_COLOR,
  DEFAULT_STROKE_WIDTH,
} from '../constants';
import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

export class LineTool implements BaseTool {
  name = ToolType.Line;
  cursor = 'crosshair';

  private isDrawing = false;
  private startPoint: { x: number; y: number } | null = null;
  private currentLine: fabric.Line | null = null;
  private color = DEFAULT_STROKE_COLOR;
  private width = DEFAULT_STROKE_WIDTH;

  setColor(color: string) {
    this.color = color;
  }

  setWidth(width: number) {
    this.width = width;
  }

  activate(ctx: ToolContext) {
    ctx.canvas.selection = false;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = false;
      obj.evented = false;
    });
  }

  deactivate(ctx: ToolContext) {
    if (this.isDrawing && this.currentLine) {
      ctx.canvas.remove(this.currentLine);
    }
    this.isDrawing = false;
    this.currentLine = null;
    this.startPoint = null;
    ctx.canvas.selection = true;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = true;
      obj.evented = true;
    });
    ctx.canvas.requestRenderAll();
  }

  onMouseDown(ctx: ToolContext, e: any) {
    if (e.e.button !== 0) return;
    const pointer = ctx.canvas.getScenePoint(e.e);
    this.isDrawing = true;
    this.startPoint = { x: pointer.x, y: pointer.y };

    this.currentLine = new fabric.Line(
      [pointer.x, pointer.y, pointer.x, pointer.y],
      {
        stroke: this.color,
        strokeWidth: this.width,
        strokeLineCap: 'round',
        selectable: false,
        evented: false,
        originX: 'center',
        originY: 'center',
      },
    );
    ctx.canvas.add(this.currentLine);
  }

  onMouseMove(ctx: ToolContext, e: any) {
    if (!this.isDrawing || !this.currentLine) return;
    const pointer = ctx.canvas.getScenePoint(e.e);

    let x2 = pointer.x;
    let y2 = pointer.y;

    if (e.e.shiftKey && this.startPoint) {
      const dx = Math.abs(x2 - this.startPoint.x);
      const dy = Math.abs(y2 - this.startPoint.y);
      if (dx > dy) {
        y2 = this.startPoint.y;
      } else {
        x2 = this.startPoint.x;
      }
    }

    this.currentLine.set({ x2, y2 });
    ctx.canvas.requestRenderAll();
  }

  onMouseUp(ctx: ToolContext, _e: any) {
    if (!this.isDrawing || !this.currentLine) return;
    this.isDrawing = false;

    const len = Math.hypot(
      this.currentLine.x2! - this.currentLine.x1!,
      this.currentLine.y2! - this.currentLine.y1!,
    );
    if (len < 3) {
      ctx.canvas.remove(this.currentLine);
    } else {
      this.currentLine.set({ selectable: true, evented: true });
      this.currentLine.setCoords();
      ctx.canvas.setActiveObject(this.currentLine);
    }

    this.currentLine = null;
    this.startPoint = null;
    ctx.canvas.requestRenderAll();
  }
}
