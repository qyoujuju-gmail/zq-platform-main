import * as fabric from 'fabric';

import {
  DEFAULT_FILL_COLOR,
  DEFAULT_FONT_FAMILY,
  DEFAULT_STROKE_COLOR,
  DEFAULT_STROKE_WIDTH,
  SHAPE_TEXT_FONT_SIZE,
  SHAPE_TEXT_PADDING,
} from '../constants';
import type { BaseTool, ToolContext } from '../types';
import { ShapeSubType, ToolType } from '../types';

function getShapeDimensions(shape: fabric.FabricObject): { width: number; height: number } {
  if (shape instanceof fabric.Ellipse) {
    return { width: (shape.rx ?? 0) * 2, height: (shape.ry ?? 0) * 2 };
  }
  return { width: shape.width ?? 0, height: shape.height ?? 0 };
}

const GROUP_LEVEL_KEYS = new Set(['opacity', 'angle', 'selectable', 'evented']);

function makePolygonPoints(sides: number, w: number, h: number): Array<{ x: number; y: number }> {
  const points: Array<{ x: number; y: number }> = [];
  const cx = w / 2;
  const cy = h / 2;
  for (let i = 0; i < sides; i++) {
    const angle = (2 * Math.PI * i) / sides - Math.PI / 2;
    points.push({
      x: cx + cx * Math.cos(angle),
      y: cy + cy * Math.sin(angle),
    });
  }
  return points;
}

function makeStarPoints(points: number, w: number, h: number, innerRatio = 0.4): Array<{ x: number; y: number }> {
  const result: Array<{ x: number; y: number }> = [];
  const cx = w / 2;
  const cy = h / 2;
  for (let i = 0; i < points * 2; i++) {
    const angle = (Math.PI * i) / points - Math.PI / 2;
    const r = i % 2 === 0 ? 1 : innerRatio;
    result.push({
      x: cx + cx * r * Math.cos(angle),
      y: cy + cy * r * Math.sin(angle),
    });
  }
  return result;
}

function makeHeartPoints(w: number, h: number): Array<{ x: number; y: number }> {
  const pts: Array<{ x: number; y: number }> = [];
  const steps = 30;
  for (let i = 0; i <= steps; i++) {
    const t = (2 * Math.PI * i) / steps;
    const x = 16 * Math.sin(t) ** 3;
    const y = -(13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t));
    pts.push({ x: ((x + 16) / 32) * w, y: ((y + 16) / 32) * h });
  }
  return pts;
}

function makeCloudPoints(w: number, h: number): Array<{ x: number; y: number }> {
  const pts: Array<{ x: number; y: number }> = [];
  const steps = 36;
  for (let i = 0; i < steps; i++) {
    const t = (2 * Math.PI * i) / steps;
    const wobble = 0.15 * Math.sin(5 * t) + 0.1 * Math.sin(3 * t);
    const r = 0.4 + wobble;
    pts.push({
      x: w / 2 + w * r * Math.cos(t),
      y: h / 2 + h * r * Math.sin(t),
    });
  }
  return pts;
}

function makeArrowRightPoints(w: number, h: number): Array<{ x: number; y: number }> {
  const aw = w * 0.4;
  const sh = h * 0.3;
  return [
    { x: 0, y: sh },
    { x: w - aw, y: sh },
    { x: w - aw, y: 0 },
    { x: w, y: h / 2 },
    { x: w - aw, y: h },
    { x: w - aw, y: h - sh },
    { x: 0, y: h - sh },
  ];
}

function makeArrowUpPoints(w: number, h: number): Array<{ x: number; y: number }> {
  const ah = h * 0.4;
  const sw = w * 0.3;
  return [
    { x: w / 2, y: 0 },
    { x: w, y: ah },
    { x: w - sw, y: ah },
    { x: w - sw, y: h },
    { x: sw, y: h },
    { x: sw, y: ah },
    { x: 0, y: ah },
  ];
}

function makeChatBubblePoints(w: number, h: number): Array<{ x: number; y: number }> {
  const r = Math.min(w, h) * 0.15;
  const tailH = h * 0.2;
  const bodyH = h - tailH;
  return [
    { x: r, y: 0 },
    { x: w - r, y: 0 },
    { x: w, y: r },
    { x: w, y: bodyH - r },
    { x: w - r, y: bodyH },
    { x: w * 0.35, y: bodyH },
    { x: w * 0.15, y: h },
    { x: w * 0.25, y: bodyH },
    { x: r, y: bodyH },
    { x: 0, y: bodyH - r },
    { x: 0, y: r },
  ];
}

export class ShapeTool implements BaseTool {
  name = ToolType.Shape;
  cursor = 'crosshair';

  shapeType: ShapeSubType = ShapeSubType.Rect;
  private isDrawing = false;
  private startPoint: { x: number; y: number } | null = null;
  private currentShape: fabric.FabricObject | null = null;

  private fillColor = DEFAULT_FILL_COLOR;
  private strokeColor = DEFAULT_STROKE_COLOR;
  private strokeWidth = DEFAULT_STROKE_WIDTH;

  static getShapeChild(obj: fabric.FabricObject): fabric.FabricObject {
    if (obj instanceof fabric.Group && (obj as any).shapeSubType) {
      return obj.getObjects()[0] ?? obj;
    }
    return obj;
  }

  static getTextChild(obj: fabric.FabricObject): fabric.Textbox | null {
    if (obj instanceof fabric.Group && (obj as any).shapeSubType) {
      const found = obj.getObjects().find((o) => o instanceof fabric.Textbox);
      return (found as fabric.Textbox) ?? null;
    }
    return null;
  }

  private wrapShapeWithText(shape: fabric.FabricObject, text = ''): fabric.Group {
    const { width, height } = getShapeDimensions(shape);
    const left = shape.left ?? 0;
    const top = shape.top ?? 0;

    const textbox = new fabric.Textbox(text, {
      width: Math.max(width - SHAPE_TEXT_PADDING * 2, 20),
      fontSize: SHAPE_TEXT_FONT_SIZE,
      fontFamily: DEFAULT_FONT_FAMILY,
      fill: DEFAULT_STROKE_COLOR,
      textAlign: 'center',
      originX: 'center',
      originY: 'center',
      left: left + width / 2,
      top: top + height / 2,
      editable: true,
      splitByGrapheme: true,
    });

    const group = new fabric.Group([shape, textbox], {
      subTargetCheck: true,
      interactive: false,
    });
    (group as any).shapeSubType = (shape as any).shapeSubType;
    return group;
  }

  setShapeType(type: ShapeSubType) {
    this.shapeType = type;
  }

  setFill(color: string) {
    this.fillColor = color;
  }

  setStroke(color: string) {
    this.strokeColor = color;
  }

  setStrokeWidth(width: number) {
    this.strokeWidth = width;
  }

  activate(ctx: ToolContext) {
    ctx.canvas.selection = false;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = false;
      obj.evented = false;
    });
    ctx.canvas.setCursor(this.cursor);
  }

  deactivate(ctx: ToolContext) {
    if (this.isDrawing && this.currentShape) {
      ctx.canvas.remove(this.currentShape);
    }
    this.isDrawing = false;
    this.currentShape = null;
    this.startPoint = null;
    ctx.canvas.selection = true;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = true;
      obj.evented = true;
    });
    ctx.canvas.requestRenderAll();
  }

  createDefaultShape(ctx: ToolContext, position?: { x: number; y: number }): fabric.FabricObject | null {
    const w = 120;
    const h = 100;
    let left: number;
    let top: number;
    if (position) {
      left = position.x - w / 2;
      top = position.y - h / 2;
    } else {
      const center = ctx.canvas.getCenterPoint();
      left = center.x - w / 2;
      top = center.y - h / 2;
    }
    const shape = this.createShape(left, top, w, h);
    if (shape) {
      const group = this.wrapShapeWithText(shape);
      group.set({ selectable: true, evented: true });
      ctx.canvas.add(group);
      group.setCoords();
      ctx.canvas.setActiveObject(group);
      ctx.canvas.requestRenderAll();
      return group;
    }
    return null;
  }

  onMouseDown(ctx: ToolContext, e: any) {
    if (e.e.button !== 0) return;
    const pointer = ctx.canvas.getScenePoint(e.e);
    this.isDrawing = true;
    this.startPoint = { x: pointer.x, y: pointer.y };
    this.currentShape = this.createShape(pointer.x, pointer.y, 0, 0);

    if (this.currentShape) {
      ctx.canvas.add(this.currentShape);
      ctx.canvas.requestRenderAll();
    }
  }

  onMouseMove(ctx: ToolContext, e: any) {
    if (!this.isDrawing || !this.startPoint || !this.currentShape) return;

    const pointer = ctx.canvas.getScenePoint(e.e);
    const width = Math.abs(pointer.x - this.startPoint.x);
    const height = Math.abs(pointer.y - this.startPoint.y);
    const left = Math.min(pointer.x, this.startPoint.x);
    const top = Math.min(pointer.y, this.startPoint.y);

    this.updateShape(this.currentShape, left, top, width, height);
    ctx.canvas.requestRenderAll();
  }

  onMouseUp(ctx: ToolContext, _e: any) {
    if (!this.isDrawing || !this.currentShape) return;

    this.isDrawing = false;

    const bounds = this.currentShape.getBoundingRect();
    if (bounds.width < 3 && bounds.height < 3) {
      ctx.canvas.remove(this.currentShape);
    } else {
      ctx.canvas.remove(this.currentShape);
      const group = this.wrapShapeWithText(this.currentShape);
      group.set({ selectable: true, evented: true });
      ctx.canvas.add(group);
      group.setCoords();
      ctx.canvas.setActiveObject(group);
    }

    this.currentShape = null;
    this.startPoint = null;
    ctx.canvas.requestRenderAll();
  }

  private createShape(
    left: number,
    top: number,
    width: number,
    height: number,
  ): fabric.FabricObject | null {
    const baseOpts = {
      left,
      top,
      fill: this.fillColor,
      stroke: this.strokeColor,
      strokeWidth: this.strokeWidth,
      strokeUniform: true,
      originX: 'left' as const,
      originY: 'top' as const,
    };

    let shape: fabric.FabricObject;
    switch (this.shapeType) {
      case ShapeSubType.RoundedRect:
        shape = new fabric.Rect({ ...baseOpts, width, height, rx: 12, ry: 12 });
        break;
      case ShapeSubType.Circle:
        shape = new fabric.Ellipse({ ...baseOpts, rx: width / 2, ry: height / 2 });
        break;
      case ShapeSubType.Diamond:
        shape = new fabric.Polygon(
          [{ x: width / 2, y: 0 }, { x: width, y: height / 2 }, { x: width / 2, y: height }, { x: 0, y: height / 2 }],
          baseOpts,
        );
        break;
      case ShapeSubType.Triangle:
        shape = new fabric.Triangle({ ...baseOpts, width, height });
        break;
      case ShapeSubType.Star:
        shape = new fabric.Polygon(makeStarPoints(5, width, height), baseOpts);
        break;
      case ShapeSubType.Hexagon:
        shape = new fabric.Polygon(makePolygonPoints(6, width, height), baseOpts);
        break;
      case ShapeSubType.Pentagon:
        shape = new fabric.Polygon(makePolygonPoints(5, width, height), baseOpts);
        break;
      case ShapeSubType.Octagon:
        shape = new fabric.Polygon(makePolygonPoints(8, width, height), baseOpts);
        break;
      case ShapeSubType.Parallelogram: {
        const offset = width * 0.2;
        shape = new fabric.Polygon(
          [{ x: offset, y: 0 }, { x: width, y: 0 }, { x: width - offset, y: height }, { x: 0, y: height }],
          baseOpts,
        );
        break;
      }
      case ShapeSubType.Cylinder:
        shape = new fabric.Ellipse({ ...baseOpts, rx: width / 2, ry: height / 2 });
        break;
      case ShapeSubType.ArrowRight:
        shape = new fabric.Polygon(makeArrowRightPoints(width, height), baseOpts);
        break;
      case ShapeSubType.ArrowUp:
        shape = new fabric.Polygon(makeArrowUpPoints(width, height), baseOpts);
        break;
      case ShapeSubType.Heart:
        shape = new fabric.Polygon(makeHeartPoints(width, height), baseOpts);
        break;
      case ShapeSubType.Cloud:
        shape = new fabric.Polygon(makeCloudPoints(width, height), baseOpts);
        break;
      case ShapeSubType.ChatBubble:
        shape = new fabric.Polygon(makeChatBubblePoints(width, height), baseOpts);
        break;
      default:
        shape = new fabric.Rect({ ...baseOpts, width, height });
    }
    (shape as any).shapeSubType = this.shapeType;
    return shape;
  }

  createShapeWithProps(
    left: number, top: number, width: number, height: number,
    overrides?: Record<string, any>,
    existingText?: string,
  ): fabric.FabricObject | null {
    const shape = this.createShape(left, top, width, height);
    if (!shape) return null;

    if (overrides) {
      const shapeOverrides: Record<string, any> = {};
      for (const [key, value] of Object.entries(overrides)) {
        if (!GROUP_LEVEL_KEYS.has(key)) shapeOverrides[key] = value;
      }
      if (Object.keys(shapeOverrides).length > 0) {
        shape.set(shapeOverrides);
      }
    }

    const group = this.wrapShapeWithText(shape, existingText);

    if (overrides) {
      const groupOverrides: Record<string, any> = {};
      for (const key of GROUP_LEVEL_KEYS) {
        if (key in overrides) groupOverrides[key] = (overrides as any)[key];
      }
      if (Object.keys(groupOverrides).length > 0) {
        group.set(groupOverrides);
      }
    }

    group.setCoords();
    return group;
  }

  private updateShape(
    shape: fabric.FabricObject,
    left: number,
    top: number,
    width: number,
    height: number,
  ) {
    if (shape instanceof fabric.Ellipse) {
      shape.set({ left, top, rx: width / 2, ry: height / 2 });
    } else if (shape instanceof fabric.Polygon) {
      const newPoints = this.getPointsForType(width, height);
      if (newPoints) {
        shape.set({ left, top, points: newPoints });
      } else {
        shape.set({ left, top });
      }
    } else {
      shape.set({ left, top, width, height });
    }
    shape.setCoords();
  }

  private getPointsForType(w: number, h: number): Array<{ x: number; y: number }> | null {
    switch (this.shapeType) {
      case ShapeSubType.Diamond:
        return [{ x: w / 2, y: 0 }, { x: w, y: h / 2 }, { x: w / 2, y: h }, { x: 0, y: h / 2 }];
      case ShapeSubType.Star:
        return makeStarPoints(5, w, h);
      case ShapeSubType.Hexagon:
        return makePolygonPoints(6, w, h);
      case ShapeSubType.Pentagon:
        return makePolygonPoints(5, w, h);
      case ShapeSubType.Octagon:
        return makePolygonPoints(8, w, h);
      case ShapeSubType.Parallelogram:
        return [{ x: w * 0.2, y: 0 }, { x: w, y: 0 }, { x: w * 0.8, y: h }, { x: 0, y: h }];
      case ShapeSubType.ArrowRight:
        return makeArrowRightPoints(w, h);
      case ShapeSubType.ArrowUp:
        return makeArrowUpPoints(w, h);
      case ShapeSubType.Heart:
        return makeHeartPoints(w, h);
      case ShapeSubType.Cloud:
        return makeCloudPoints(w, h);
      case ShapeSubType.ChatBubble:
        return makeChatBubblePoints(w, h);
      default:
        return null;
    }
  }
}
