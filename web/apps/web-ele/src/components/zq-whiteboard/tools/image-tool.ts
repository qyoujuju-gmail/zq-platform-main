import { FabricImage } from 'fabric';

import type { BaseTool, ToolContext } from '../types';
import { ToolType } from '../types';

export class ImageTool implements BaseTool {
  name = ToolType.Image;
  cursor = 'crosshair';

  private fileInput: HTMLInputElement | null = null;
  private pendingCtx: ToolContext | null = null;

  activate(ctx: ToolContext) {
    this.pendingCtx = ctx;
    this.openFilePicker(ctx);
  }

  deactivate(_ctx: ToolContext) {
    this.pendingCtx = null;
    if (this.fileInput) {
      this.fileInput.remove();
      this.fileInput = null;
    }
  }

  private openFilePicker(ctx: ToolContext) {
    if (this.fileInput) {
      this.fileInput.remove();
      this.fileInput = null;
    }

    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'image/*';
    input.style.display = 'none';
    document.body.appendChild(input);
    this.fileInput = input;

    input.addEventListener('change', (e) => {
      const files = (e.target as HTMLInputElement).files;
      if (files && files[0]) {
        this.loadImage(ctx, files[0]);
      }
      input.remove();
      if (this.fileInput === input) this.fileInput = null;
    });

    input.addEventListener('cancel', () => {
      input.remove();
      if (this.fileInput === input) this.fileInput = null;
    });

    input.click();
  }

  private loadImage(ctx: ToolContext, file: File) {
    const reader = new FileReader();
    reader.onload = (e) => {
      const dataUrl = e.target?.result as string;
      if (!dataUrl) return;

      FabricImage.fromURL(dataUrl).then((img) => {
        const maxSize = 400;
        const scale = Math.min(
          maxSize / (img.width || maxSize),
          maxSize / (img.height || maxSize),
          1,
        );
        img.scale(scale);

        const center = ctx.canvas.getCenterPoint();
        img.set({
          left: center.x,
          top: center.y,
          originX: 'center',
          originY: 'center',
        });

        ctx.canvas.add(img);
        ctx.canvas.setActiveObject(img);
        ctx.canvas.requestRenderAll();
      });
    };
    reader.readAsDataURL(file);
  }

  onMouseDown() {}
  onMouseMove() {}
  onMouseUp() {}
}
