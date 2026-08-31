import * as fabric from 'fabric';

import {
  DEFAULT_STROKE_COLOR,
  DEFAULT_STROKE_WIDTH,
} from '../constants';
import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

export class ArrowTool implements BaseTool {
  name = ToolType.Arrow;
  cursor = 'crosshair';

  private isDrawing = false;
  private startPoint: { x: number; y: number } | null = null;
  private linePart: fabric.Line | null = null;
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
    if (this.isDrawing && this.linePart) {
      ctx.canvas.remove(this.linePart);
    }
    this.cleanup();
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

    this.linePart = new fabric.Line(
      [pointer.x, pointer.y, pointer.x, pointer.y],
      {
        stroke: this.color,
        strokeWidth: this.width,
        strokeLineCap: 'round',
        selectable: false,
        evented: false,
      },
    );
    ctx.canvas.add(this.linePart);
  }

  onMouseMove(ctx: ToolContext, e: any) {
    if (!this.isDrawing || !this.linePart || !this.startPoint) return;
    const pointer = ctx.canvas.getScenePoint(e.e);

    let x2 = pointer.x;
    let y2 = pointer.y;

    if (e.e.shiftKey) {
      const dx = Math.abs(x2 - this.startPoint.x);
      const dy = Math.abs(y2 - this.startPoint.y);
      if (dx > dy) {
        y2 = this.startPoint.y;
      } else {
        x2 = this.startPoint.x;
      }
    }

    this.linePart.set({ x2, y2 });
    ctx.canvas.requestRenderAll();
  }

  onMouseUp(ctx: ToolContext, _e: any) {
    if (!this.isDrawing || !this.linePart || !this.startPoint) return;
    this.isDrawing = false;

    const x1 = this.linePart.x1!;
    const y1 = this.linePart.y1!;
    const x2 = this.linePart.x2!;
    const y2 = this.linePart.y2!;
    const len = Math.hypot(x2 - x1, y2 - y1);

    if (len < 5) {
      ctx.canvas.remove(this.linePart);
      this.cleanup();
      return;
    }

    ctx.canvas.remove(this.linePart);

    const headLen = Math.max(10, this.width * 4);
    const angle = Math.atan2(y2 - y1, x2 - x1);

    const headPoints = [
      { x: x2, y: y2 },
      {
        x: x2 - headLen * Math.cos(angle - Math.PI / 6),
        y: y2 - headLen * Math.sin(angle - Math.PI / 6),
      },
      {
        x: x2 - headLen * Math.cos(angle + Math.PI / 6),
        y: y2 - headLen * Math.sin(angle + Math.PI / 6),
      },
    ];

    const line = new fabric.Line([x1, y1, x2, y2], {
      stroke: this.color,
      strokeWidth: this.width,
      strokeLineCap: 'round',
    });

    const head = new fabric.Polygon(headPoints, {
      fill: this.color,
      stroke: this.color,
      strokeWidth: 1,
    });

    const group = new fabric.Group([line, head], {
      selectable: true,
      evented: true,
    });

    ctx.canvas.add(group);
    ctx.canvas.setActiveObject(group);
    ctx.canvas.requestRenderAll();
    this.cleanup();
  }

  private cleanup() {
    this.isDrawing = false;
    this.startPoint = null;
    this.linePart = null;
  }
}
