import type { Canvas as FabricCanvas } from 'fabric';

import { WHITEBOARD_SERIALIZE_PROPS } from '../constants';

export class ExportManager {
  private canvas: FabricCanvas | null = null;

  init(canvas: FabricCanvas) {
    this.canvas = canvas;
  }

  exportPNG(filename = 'whiteboard.png') {
    if (!this.canvas) return;
    const dataUrl = this.canvas.toDataURL({
      format: 'png',
      quality: 1,
      multiplier: 2,
    });
    this.downloadFile(dataUrl, filename);
  }

  exportSVG(filename = 'whiteboard.svg') {
    if (!this.canvas) return;
    const svg = this.canvas.toSVG();
    const blob = new Blob([svg], { type: 'image/svg+xml;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    this.downloadFile(url, filename);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  exportJSON(filename = 'whiteboard.json') {
    if (!this.canvas) return;
    const json = JSON.stringify(this.canvas.toObject([...WHITEBOARD_SERIALIZE_PROPS]), null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    this.downloadFile(url, filename);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  getDataURL(format: 'png' | 'jpeg' = 'png', quality = 1): string {
    if (!this.canvas) return '';
    return this.canvas.toDataURL({ format, quality, multiplier: 2 });
  }

  getSVG(): string {
    if (!this.canvas) return '';
    return this.canvas.toSVG();
  }

  private downloadFile(url: string, filename: string) {
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }

  destroy() {
    this.canvas = null;
  }
}
