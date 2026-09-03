import * as fabric from 'fabric';
import type { Canvas as FabricCanvas } from 'fabric';

import { WHITEBOARD_SERIALIZE_PROPS } from '../constants';

const PASTE_OFFSET = 20;
const CUSTOM_PROPS = [...WHITEBOARD_SERIALIZE_PROPS];

export class ClipboardManager {
  private canvas: FabricCanvas | null = null;
  private clipboardData: any = null;
  private pasteCount = 0;

  init(canvas: FabricCanvas) {
    this.canvas = canvas;
  }

  async copy() {
    if (!this.canvas) return;
    const active = this.canvas.getActiveObject();
    if (!active) return;
    this.clipboardData = await active.clone(CUSTOM_PROPS);
    this.pasteCount = 0;
  }

  async cut() {
    if (!this.canvas) return;
    await this.copy();
    const active = this.canvas.getActiveObjects();
    active.forEach((obj) => this.canvas!.remove(obj));
    this.canvas.discardActiveObject();
    this.canvas.requestRenderAll();
  }

  async paste() {
    if (!this.canvas || !this.clipboardData) return;

    this.pasteCount++;
    const cloned = await this.clipboardData.clone(CUSTOM_PROPS);
    this.canvas.discardActiveObject();

    const offset = PASTE_OFFSET * this.pasteCount;
    cloned.set({
      left: (cloned.left || 0) + offset,
      top: (cloned.top || 0) + offset,
      evented: true,
    });

    if (cloned instanceof fabric.ActiveSelection) {
      cloned.canvas = this.canvas;
      cloned.forEachObject((obj: any) => {
        this.canvas!.add(obj);
      });
      cloned.setCoords();
    } else {
      this.canvas.add(cloned);
    }

    this.canvas.setActiveObject(cloned);
    this.canvas.requestRenderAll();
  }

  async duplicate() {
    if (!this.canvas) return;
    const active = this.canvas.getActiveObject();
    if (!active) return;

    const cloned = await active.clone(CUSTOM_PROPS);
    cloned.set({
      left: (cloned.left || 0) + PASTE_OFFSET,
      top: (cloned.top || 0) + PASTE_OFFSET,
      evented: true,
    });

    if (cloned instanceof fabric.ActiveSelection) {
      cloned.canvas = this.canvas;
      cloned.forEachObject((obj: any) => {
        this.canvas!.add(obj);
      });
      cloned.setCoords();
    } else {
      this.canvas.add(cloned);
    }

    this.canvas.setActiveObject(cloned);
    this.canvas.requestRenderAll();
  }

  destroy() {
    this.clipboardData = null;
    this.pasteCount = 0;
    this.canvas = null;
  }
}
