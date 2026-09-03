import { PencilBrush } from 'fabric';

import {
  DEFAULT_STROKE_COLOR,
  DEFAULT_STROKE_WIDTH,
  PEN_CURSOR,
} from '../constants';
import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

export class PenTool implements BaseTool {
  name = ToolType.Pen;
  cursor = PEN_CURSOR;

  private color = DEFAULT_STROKE_COLOR;
  private width = DEFAULT_STROKE_WIDTH;

  setColor(color: string) {
    this.color = color;
  }

  setWidth(width: number) {
    this.width = width;
  }

  activate(ctx: ToolContext) {
    const { canvas } = ctx;
    canvas.isDrawingMode = true;
    canvas.freeDrawingCursor = PEN_CURSOR;
    const brush = new PencilBrush(canvas);
    brush.color = this.color;
    brush.width = this.width;
    brush.strokeLineCap = 'round';
    brush.strokeLineJoin = 'round';
    canvas.freeDrawingBrush = brush;
    canvas.selection = false;
  }

  deactivate(ctx: ToolContext) {
    ctx.canvas.isDrawingMode = false;
    ctx.canvas.selection = true;
  }

  updateBrush(ctx: ToolContext) {
    const brush = ctx.canvas.freeDrawingBrush;
    if (brush) {
      brush.color = this.color;
      brush.width = this.width;
    }
  }

  onMouseDown() {}
  onMouseMove() {}
  onMouseUp() {}
}
