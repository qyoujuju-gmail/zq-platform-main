import * as fabric from 'fabric';

import {
  DEFAULT_ZOOM,
  MAX_ZOOM,
  MIN_ZOOM,
  WHITEBOARD_SERIALIZE_PROPS,
  ZOOM_STEP,
} from '../constants';
import type { BackgroundType, ViewportState } from '../types';

export class CanvasManager {
  canvas: fabric.Canvas | null = null;
  private containerEl: HTMLElement | null = null;
  private resizeObserver: ResizeObserver | null = null;
  private isPanning = false;
  private isSpacePressed = false;
  private lastPanPoint: { x: number; y: number } | null = null;
  private onViewportChange?: (state: ViewportState) => void;

  init(
    canvasEl: HTMLCanvasElement,
    containerEl: HTMLElement,
    options?: {
      onViewportChange?: (state: ViewportState) => void;
    },
  ) {
    this.containerEl = containerEl;
    this.onViewportChange = options?.onViewportChange;

    const { width, height } = containerEl.getBoundingClientRect();

    this.canvas = new fabric.Canvas(canvasEl, {
      width,
      height,
      backgroundColor: '#ffffff',
      selection: true,
      preserveObjectStacking: true,
      stopContextMenu: true,
      fireRightClick: true,
      controlsAboveOverlay: true,
    });

    this.setupSelectionStyle();
    this.setupInfiniteCanvas();
    this.setupResizeObserver();

    return this.canvas;
  }

  private static readonly ACCENT = '#4a90d9';
  private static readonly ACCENT_LIGHT = 'rgba(74,144,217,0.15)';

  private static renderCorner: fabric.Control['render'] = (ctx, left, top, _style, fabricObject) => {
    const size = fabricObject.cornerSize ?? 10;
    ctx.save();
    ctx.translate(left, top);
    ctx.fillStyle = '#ffffff';
    ctx.strokeStyle = CanvasManager.ACCENT;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(-size / 2, -size / 2, size, size, 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  };

  private static renderMid: fabric.Control['render'] = (ctx, left, top, _style, fabricObject) => {
    const radius = (fabricObject.cornerSize ?? 10) * 0.45;
    ctx.save();
    ctx.translate(left, top);
    ctx.fillStyle = CanvasManager.ACCENT_LIGHT;
    ctx.strokeStyle = CanvasManager.ACCENT;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(0, 0, radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  };

  private static renderRotate: fabric.Control['render'] = (ctx, left, top) => {
    const r = 9;
    ctx.save();
    ctx.translate(left, top);

    ctx.fillStyle = '#ffffff';
    ctx.strokeStyle = CanvasManager.ACCENT;
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.arc(0, 0, r, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    ctx.strokeStyle = CanvasManager.ACCENT;
    ctx.lineWidth = 1.6;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    const ar = 4.2;
    const startAngle = -Math.PI * 0.65;
    const endAngle = Math.PI * 0.55;
    ctx.beginPath();
    ctx.arc(0, 0, ar, startAngle, endAngle);
    ctx.stroke();

    const tipAngle = endAngle;
    const tx = Math.cos(tipAngle) * ar;
    const ty = Math.sin(tipAngle) * ar;
    const aLen = 2.8;
    ctx.beginPath();
    ctx.moveTo(tx + aLen * Math.cos(tipAngle - 2.2), ty + aLen * Math.sin(tipAngle - 2.2));
    ctx.lineTo(tx, ty);
    ctx.lineTo(tx + aLen * Math.cos(tipAngle + 0.8), ty + aLen * Math.sin(tipAngle + 0.8));
    ctx.stroke();

    ctx.restore();
  };

  static applyControlStyle(obj: fabric.FabricObject) {
    obj.set({
      borderColor: CanvasManager.ACCENT,
      borderScaleFactor: 1.5,
      cornerColor: '#ffffff',
      cornerStrokeColor: CanvasManager.ACCENT,
      cornerSize: 10,
      cornerStyle: 'rect',
      transparentCorners: false,
      borderOpacityWhenMoving: 0.6,
    });
    const c = obj.controls;
    for (const k of ['tl', 'tr', 'bl', 'br']) {
      if (c[k]) c[k].render = CanvasManager.renderCorner;
    }
    for (const k of ['ml', 'mr', 'mt', 'mb']) {
      if (c[k]) {
        c[k].render = CanvasManager.renderMid;
        c[k].sizeX = 14;
        c[k].sizeY = 14;
      }
    }
    if (c.mtr) {
      c.mtr.render = CanvasManager.renderRotate;
      c.mtr.x = 0.5;
      c.mtr.y = -0.5;
      c.mtr.offsetX = 16;
      c.mtr.offsetY = -16;
      c.mtr.sizeX = 20;
      c.mtr.sizeY = 20;
      c.mtr.withConnection = false;
    }
  }

  private setupSelectionStyle() {
    if (!this.canvas) return;
    this.canvas.selectionColor = CanvasManager.ACCENT_LIGHT;
    this.canvas.selectionBorderColor = CanvasManager.ACCENT;
    this.canvas.selectionLineWidth = 1;
    this.canvas.on('object:added', ({ target }) => {
      if (!(target as any).isPortIndicator) {
        CanvasManager.applyControlStyle(target);
      }
    });
  }

  private setupInfiniteCanvas() {
    if (!this.canvas) return;

    this.canvas.on('mouse:wheel', (opt) => {
      const e = opt.e as WheelEvent;
      e.preventDefault();
      e.stopPropagation();

      if (e.ctrlKey || e.metaKey) {
        const delta = e.deltaY;
        let zoom = this.canvas!.getZoom();
        zoom *= 0.999 ** delta;
        zoom = Math.min(Math.max(zoom, MIN_ZOOM), MAX_ZOOM);

        const point = new fabric.Point(e.offsetX, e.offsetY);
        this.canvas!.zoomToPoint(point, zoom);
      } else {
        const vpt = this.canvas!.viewportTransform!;
        vpt[4] -= e.deltaX;
        vpt[5] -= e.deltaY;
        this.canvas!.setViewportTransform(vpt);
      }

      this.emitViewportChange();
      this.canvas!.requestRenderAll();
    });

    this.canvas.on('mouse:down', (opt) => {
      const e = opt.e as MouseEvent;

      if (e.button === 1 || this.isSpacePressed) {
        this.isPanning = true;
        this.lastPanPoint = { x: e.clientX, y: e.clientY };
        this.canvas!.setCursor('grabbing');
        this.canvas!.selection = false;
      }
    });

    this.canvas.on('mouse:move', (opt) => {
      if (!this.isPanning || !this.lastPanPoint) return;
      const e = opt.e as MouseEvent;
      const vpt = this.canvas!.viewportTransform!;
      vpt[4] += e.clientX - this.lastPanPoint.x;
      vpt[5] += e.clientY - this.lastPanPoint.y;
      this.lastPanPoint = { x: e.clientX, y: e.clientY };
      this.canvas!.setViewportTransform(vpt);
      this.canvas!.requestRenderAll();
    });

    this.canvas.on('mouse:up', () => {
      if (this.isPanning) {
        this.isPanning = false;
        this.lastPanPoint = null;
        this.canvas!.setCursor(this.isSpacePressed ? 'grab' : 'default');
        this.canvas!.selection = true;
        this.emitViewportChange();
      }
    });

    document.addEventListener('keydown', this.handleKeyDown);
    document.addEventListener('keyup', this.handleKeyUp);
    document.addEventListener('mouseup', this.handleDocumentMouseUp);
    window.addEventListener('blur', this.handleWindowBlur);
  }

  private handleKeyDown = (e: KeyboardEvent) => {
    if (e.code === 'Space' && !this.isSpacePressed) {
      const target = e.target as HTMLElement;
      if (
        target.tagName === 'INPUT' ||
        target.tagName === 'TEXTAREA' ||
        target.isContentEditable
      ) {
        return;
      }
      e.preventDefault();
      this.isSpacePressed = true;
      this.canvas?.setCursor('grab');
    }
  };

  private handleKeyUp = (e: KeyboardEvent) => {
    if (e.code === 'Space') {
      this.isSpacePressed = false;
      this.canvas?.setCursor('default');
    }
  };

  private handleDocumentMouseUp = () => {
    if (this.isPanning) {
      this.isPanning = false;
      this.lastPanPoint = null;
      this.canvas?.setCursor(this.isSpacePressed ? 'grab' : 'default');
      if (this.canvas) this.canvas.selection = true;
      this.emitViewportChange();
    }
  };

  private handleWindowBlur = () => {
    this.isPanning = false;
    this.isSpacePressed = false;
    this.lastPanPoint = null;
    if (this.canvas) {
      this.canvas.selection = true;
      this.canvas.setCursor('default');
    }
  };

  private setupResizeObserver() {
    if (!this.containerEl || !this.canvas) return;
    this.resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry || !this.canvas) return;
      const { width, height } = entry.contentRect;
      this.canvas.setDimensions({ width, height });
      this.canvas.requestRenderAll();
    });
    this.resizeObserver.observe(this.containerEl);
  }

  private emitViewportChange() {
    if (!this.canvas || !this.onViewportChange) return;
    const vpt = this.canvas.viewportTransform!;
    this.onViewportChange({
      x: vpt[4],
      y: vpt[5],
      zoom: this.canvas.getZoom(),
    });
  }

  setBackground(type: BackgroundType, color: string) {
    if (!this.canvas) return;
    this.canvas.backgroundColor = color;

    if (type === 'none') {
      this.canvas.backgroundImage = undefined;
      this.canvas.requestRenderAll();
      return;
    }

    const patternCanvas = document.createElement('canvas');
    const size = 20;
    patternCanvas.width = size;
    patternCanvas.height = size;
    const ctx = patternCanvas.getContext('2d')!;

    ctx.fillStyle = color;
    ctx.fillRect(0, 0, size, size);

    if (type === 'dots') {
      ctx.fillStyle = '#ddd';
      ctx.beginPath();
      ctx.arc(size / 2, size / 2, 1, 0, Math.PI * 2);
      ctx.fill();
    } else if (type === 'grid') {
      ctx.strokeStyle = '#e5e5e5';
      ctx.lineWidth = 0.5;
      ctx.beginPath();
      ctx.moveTo(size, 0);
      ctx.lineTo(size, size);
      ctx.moveTo(0, size);
      ctx.lineTo(size, size);
      ctx.stroke();
    } else if (type === 'lines') {
      ctx.strokeStyle = '#e5e5e5';
      ctx.lineWidth = 0.5;
      ctx.beginPath();
      ctx.moveTo(0, size);
      ctx.lineTo(size, size);
      ctx.stroke();
    }

    const pattern = new fabric.Pattern({
      source: patternCanvas,
      repeat: 'repeat',
    });
    this.canvas.backgroundColor = pattern as any;
    this.canvas.requestRenderAll();
  }

  zoomIn() {
    if (!this.canvas) return;
    let zoom = this.canvas.getZoom() + ZOOM_STEP;
    zoom = Math.min(zoom, MAX_ZOOM);
    const center = this.canvas.getCenterPoint();
    this.canvas.zoomToPoint(center, zoom);
    this.emitViewportChange();
  }

  zoomOut() {
    if (!this.canvas) return;
    let zoom = this.canvas.getZoom() - ZOOM_STEP;
    zoom = Math.max(zoom, MIN_ZOOM);
    const center = this.canvas.getCenterPoint();
    this.canvas.zoomToPoint(center, zoom);
    this.emitViewportChange();
  }

  zoomToFit() {
    if (!this.canvas) return;
    const objects = this.canvas.getObjects();
    if (objects.length === 0) {
      this.canvas.setViewportTransform([1, 0, 0, 1, 0, 0]);
      this.emitViewportChange();
      return;
    }

    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (const obj of objects) {
      const b = obj.getBoundingRect();
      minX = Math.min(minX, b.left);
      minY = Math.min(minY, b.top);
      maxX = Math.max(maxX, b.left + b.width);
      maxY = Math.max(maxY, b.top + b.height);
    }

    const boundsW = maxX - minX || 1;
    const boundsH = maxY - minY || 1;
    const canvasW = this.canvas.getWidth();
    const canvasH = this.canvas.getHeight();
    const padding = 40;

    const scaleX = (canvasW - padding * 2) / boundsW;
    const scaleY = (canvasH - padding * 2) / boundsH;
    const zoom = Math.min(scaleX, scaleY, MAX_ZOOM);

    this.canvas.setViewportTransform([1, 0, 0, 1, 0, 0]);
    const centerX = minX + boundsW / 2;
    const centerY = minY + boundsH / 2;
    const center = new fabric.Point(centerX, centerY);
    this.canvas.zoomToPoint(center, zoom);

    const vpt = this.canvas.viewportTransform;
    if (vpt) {
      vpt[4] = canvasW / 2 - centerX * zoom;
      vpt[5] = canvasH / 2 - centerY * zoom;
      this.canvas.setViewportTransform(vpt);
    }
    this.emitViewportChange();
  }

  resetZoom() {
    if (!this.canvas) return;
    this.canvas.setViewportTransform([1, 0, 0, 1, 0, 0]);
    this.emitViewportChange();
    this.canvas.requestRenderAll();
  }

  getZoom(): number {
    return this.canvas?.getZoom() ?? DEFAULT_ZOOM;
  }

  getViewport(): ViewportState {
    if (!this.canvas) return { x: 0, y: 0, zoom: 1 };
    const vpt = this.canvas.viewportTransform!;
    return { x: vpt[4], y: vpt[5], zoom: this.canvas.getZoom() };
  }

  setViewport(state: ViewportState) {
    if (!this.canvas) return;
    const vpt: number[] = [state.zoom, 0, 0, state.zoom, state.x, state.y];
    this.canvas.setViewportTransform(vpt as any);
    this.canvas.requestRenderAll();
  }

  toJSON(): any {
    return this.canvas?.toObject([...WHITEBOARD_SERIALIZE_PROPS]) ?? {};
  }

  async loadFromJSON(data: any): Promise<void> {
    if (!this.canvas || !data) return;
    await this.canvas.loadFromJSON(data);
    this.canvas.requestRenderAll();
  }

  toDataURL(options?: { format?: string; quality?: number }): string {
    if (!this.canvas) return '';
    return this.canvas.toDataURL({
      format: (options?.format as any) || 'png',
      quality: options?.quality ?? 1,
      multiplier: 0.5,
    });
  }

  destroy() {
    document.removeEventListener('keydown', this.handleKeyDown);
    document.removeEventListener('keyup', this.handleKeyUp);
    document.removeEventListener('mouseup', this.handleDocumentMouseUp);
    window.removeEventListener('blur', this.handleWindowBlur);
    this.resizeObserver?.disconnect();
    this.canvas?.dispose();
    this.canvas = null;
    this.containerEl = null;
  }
}
