import { IText } from 'fabric';

import {
  DEFAULT_FONT_FAMILY,
  DEFAULT_FONT_SIZE,
  DEFAULT_STROKE_COLOR,
} from '../constants';
import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

export class TextTool implements BaseTool {
  name = ToolType.Text;
  cursor = 'text';

  private color = DEFAULT_STROKE_COLOR;
  private fontSize = DEFAULT_FONT_SIZE;
  private fontFamily = DEFAULT_FONT_FAMILY;

  setColor(color: string) {
    this.color = color;
  }

  setFontSize(size: number) {
    this.fontSize = size;
  }

  setFontFamily(family: string) {
    this.fontFamily = family;
  }

  activate(ctx: ToolContext) {
    ctx.canvas.selection = false;
    ctx.canvas.defaultCursor = this.cursor;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = false;
      obj.evented = false;
    });
  }

  deactivate(ctx: ToolContext) {
    ctx.canvas.selection = true;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = true;
      obj.evented = true;
    });
  }

  onMouseDown(ctx: ToolContext, e: any) {
    if (e.e.button !== 0) return;
    if (e.target && e.target instanceof IText) return;

    const pointer = ctx.canvas.getScenePoint(e.e);

    const text = new IText('', {
      left: pointer.x,
      top: pointer.y,
      fontSize: this.fontSize,
      fontFamily: this.fontFamily,
      fill: this.color,
      editable: true,
      cursorColor: this.color,
      cursorWidth: 2,
      padding: 8,
    });

    ctx.canvas.add(text);
    ctx.canvas.setActiveObject(text);
    text.enterEditing();
    ctx.canvas.requestRenderAll();

    ctx.store.setTool?.(ToolType.Select);
  }

  onMouseMove() {}
  onMouseUp() {}
}
