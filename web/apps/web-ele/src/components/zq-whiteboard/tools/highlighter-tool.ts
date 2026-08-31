import { PencilBrush } from 'fabric';

import { HIGHLIGHTER_CURSOR } from '../constants';
import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

const DEFAULT_HIGHLIGHTER_COLOR = 'rgba(255, 230, 0, 0.4)';
const DEFAULT_HIGHLIGHTER_WIDTH = 20;

export class HighlighterTool implements BaseTool {
  name = ToolType.Highlighter;
  cursor = HIGHLIGHTER_CURSOR;

  private color = DEFAULT_HIGHLIGHTER_COLOR;
  private width = DEFAULT_HIGHLIGHTER_WIDTH;

  setColor(color: string) {
    this.color = color;
  }

  setWidth(width: number) {
    this.width = width;
  }

  activate(ctx: ToolContext) {
    const { canvas } = ctx;
    canvas.isDrawingMode = true;
    canvas.freeDrawingCursor = HIGHLIGHTER_CURSOR;
    const brush = new PencilBrush(canvas);
    brush.color = this.color;
    brush.width = this.width;
    brush.strokeLineCap = 'square';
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
