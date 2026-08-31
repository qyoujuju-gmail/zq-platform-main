import * as fabric from 'fabric';
import type { Canvas as FabricCanvas } from 'fabric';

import { SNAP_THRESHOLD } from '../constants';

interface GuideLine {
  orientation: 'horizontal' | 'vertical';
  position: number;
}

export class SnapManager {
  private canvas: FabricCanvas | null = null;
  private guideLines: fabric.Line[] = [];
  private isEnabled = true;

  private onMoving = (e: any) => this.handleMoving(e);
  private onModified = () => this.clearGuides();
  private onMouseUp = () => this.clearGuides();

  init(canvas: FabricCanvas) {
    this.canvas = canvas;
    canvas.on('object:moving', this.onMoving);
    canvas.on('object:modified', this.onModified);
    canvas.on('mouse:up', this.onMouseUp);
  }

  setEnabled(enabled: boolean) {
    this.isEnabled = enabled;
  }

  private handleMoving(e: any) {
    if (!this.isEnabled || !this.canvas) return;
    this.clearGuides();

    const target = e.target;
    if (!target) return;

    const targetBounds = target.getBoundingRect();
    const targetCenterX = targetBounds.left + targetBounds.width / 2;
    const targetCenterY = targetBounds.top + targetBounds.height / 2;

    const guides: GuideLine[] = [];
    let snapX: number | null = null;
    let snapY: number | null = null;

    const objects = this.canvas.getObjects().filter(
      (obj) => obj !== target && !this.guideLines.includes(obj as any),
    );

    for (const obj of objects) {
      const bounds = obj.getBoundingRect();
      const centerX = bounds.left + bounds.width / 2;
      const centerY = bounds.top + bounds.height / 2;

      if (Math.abs(targetBounds.left - bounds.left) < SNAP_THRESHOLD) {
        snapX = bounds.left - targetBounds.left;
        guides.push({ orientation: 'vertical', position: bounds.left });
      }
      if (
        Math.abs(
          targetBounds.left + targetBounds.width -
            (bounds.left + bounds.width),
        ) < SNAP_THRESHOLD
      ) {
        snapX =
          bounds.left + bounds.width - targetBounds.width - targetBounds.left;
        guides.push({
          orientation: 'vertical',
          position: bounds.left + bounds.width,
        });
      }
      if (Math.abs(targetCenterX - centerX) < SNAP_THRESHOLD) {
        snapX = centerX - targetBounds.width / 2 - targetBounds.left;
        guides.push({ orientation: 'vertical', position: centerX });
      }

      if (Math.abs(targetBounds.top - bounds.top) < SNAP_THRESHOLD) {
        snapY = bounds.top - targetBounds.top;
        guides.push({ orientation: 'horizontal', position: bounds.top });
      }
      if (
        Math.abs(
          targetBounds.top + targetBounds.height -
            (bounds.top + bounds.height),
        ) < SNAP_THRESHOLD
      ) {
        snapY =
          bounds.top +
          bounds.height -
          targetBounds.height -
          targetBounds.top;
        guides.push({
          orientation: 'horizontal',
          position: bounds.top + bounds.height,
        });
      }
      if (Math.abs(targetCenterY - centerY) < SNAP_THRESHOLD) {
        snapY = centerY - targetBounds.height / 2 - targetBounds.top;
        guides.push({ orientation: 'horizontal', position: centerY });
      }
    }

    if (snapX !== null) {
      target.set('left', (target.left || 0) + snapX);
    }
    if (snapY !== null) {
      target.set('top', (target.top || 0) + snapY);
    }
    if (snapX !== null || snapY !== null) {
      target.setCoords();
    }

    this.drawGuides(guides);
  }

  private drawGuides(guides: GuideLine[]) {
    if (!this.canvas) return;

    const canvasWidth = this.canvas.getWidth();
    const canvasHeight = this.canvas.getHeight();

    for (const guide of guides) {
      const coords =
        guide.orientation === 'vertical'
          ? [guide.position, 0, guide.position, canvasHeight]
          : [0, guide.position, canvasWidth, guide.position];

      const line = new fabric.Line(coords as [number, number, number, number], {
        stroke: '#6366f1',
        strokeWidth: 1,
        strokeDashArray: [4, 4],
        selectable: false,
        evented: false,
        excludeFromExport: true,
      });

      this.canvas.add(line);
      this.guideLines.push(line);
    }

    this.canvas.requestRenderAll();
  }

  private clearGuides() {
    if (!this.canvas) return;
    for (const line of this.guideLines) {
      this.canvas.remove(line);
    }
    this.guideLines = [];
  }

  destroy() {
    this.clearGuides();
    if (this.canvas) {
      this.canvas.off('object:moving', this.onMoving);
      this.canvas.off('object:modified', this.onModified);
      this.canvas.off('mouse:up', this.onMouseUp);
    }
    this.canvas = null;
  }
}
