import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

export class SelectTool implements BaseTool {
  name = ToolType.Select;
  cursor = 'default';

  activate(ctx: ToolContext) {
    const { canvas } = ctx;
    canvas.selection = true;
    canvas.forEachObject((obj) => {
      obj.selectable = true;
      obj.evented = true;
    });
    canvas.setCursor(this.cursor);
  }

  deactivate(ctx: ToolContext) {
    ctx.canvas.discardActiveObject();
    ctx.canvas.requestRenderAll();
  }

  onMouseDown(_ctx: ToolContext, _e: any) {}
  onMouseMove(_ctx: ToolContext, _e: any) {}
  onMouseUp(_ctx: ToolContext, _e: any) {}
}
