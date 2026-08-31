import * as fabric from 'fabric';

import {
  DEFAULT_FONT_FAMILY,
  STICKY_NOTE_COLORS,
} from '../constants';
import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

const STICKY_SIZE = 160;
const STICKY_FONT_SIZE = 14;
const STICKY_PADDING = 12;
const STICKY_RADIUS = 8;

export class StickyNoteTool implements BaseTool {
  name = ToolType.StickyNote;
  cursor = 'crosshair';

  private colorIndex = 0;

  activate(ctx: ToolContext) {
    ctx.canvas.selection = false;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = false;
      obj.evented = false;
    });
    ctx.canvas.setCursor(this.cursor);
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
    const pointer = ctx.canvas.getScenePoint(e.e);
    const color = STICKY_NOTE_COLORS[this.colorIndex % STICKY_NOTE_COLORS.length]!;
    this.colorIndex++;

    const bg = new fabric.Rect({
      width: STICKY_SIZE,
      height: STICKY_SIZE,
      fill: color,
      rx: STICKY_RADIUS,
      ry: STICKY_RADIUS,
      shadow: new fabric.Shadow({
        color: 'rgba(0,0,0,0.1)',
        blur: 8,
        offsetX: 2,
        offsetY: 2,
      }),
    });

    const text = new fabric.Textbox('', {
      width: STICKY_SIZE - STICKY_PADDING * 2,
      fontSize: STICKY_FONT_SIZE,
      fontFamily: DEFAULT_FONT_FAMILY,
      fill: '#1e1e1e',
      left: STICKY_PADDING,
      top: STICKY_PADDING,
      editable: true,
      splitByGrapheme: true,
    });

    const group = new fabric.Group([bg, text], {
      left: pointer.x - STICKY_SIZE / 2,
      top: pointer.y - STICKY_SIZE / 2,
      subTargetCheck: true,
    });

    ctx.canvas.add(group);
    ctx.canvas.setActiveObject(group);
    ctx.canvas.requestRenderAll();
  }

  onMouseMove() {}
  onMouseUp() {}
}
