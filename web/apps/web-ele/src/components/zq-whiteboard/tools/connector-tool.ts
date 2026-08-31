import * as fabric from 'fabric';

import type { BaseTool, ConnectorRouteType, EndpointStyle, ToolContext } from '../types';
import { ConnectorSubType, ToolType } from '../types';

interface SnapPort {
  x: number;
  y: number;
  dir: 'top' | 'right' | 'bottom' | 'left';
}

const SNAP_DIST = 20;
const HOVER_MARGIN = 30;
const PORT_R = 4;
const PORT_R_ACTIVE = 6;

export class ConnectorTool implements BaseTool {
  name = ToolType.Connector;
  cursor = 'crosshair';
  subType = ConnectorSubType.ElbowConnector;

  private isDrawing = false;
  private sourceObj: fabric.FabricObject | null = null;
  private sourcePort: SnapPort | null = null;
  private previewPath: fabric.Path | null = null;
  private portDots: fabric.Circle[] = [];

  get routeType(): ConnectorRouteType {
    return this.subType === ConnectorSubType.ElbowConnector
      ? 'orthogonal'
      : 'straight';
  }

  get endStyle(): EndpointStyle {
    return this.subType === ConnectorSubType.StraightLine ? 'none' : 'arrow';
  }

  setSubType(st: ConnectorSubType) {
    this.subType = st;
  }

  activate(ctx: ToolContext) {
    ctx.canvas.selection = false;
    ctx.canvas.defaultCursor = this.cursor;
    ctx.canvas.forEachObject((obj) => {
      obj.selectable = false;
      obj.evented = false;
    });
    for (let i = 0; i < 4; i++) {
      const dot = new fabric.Circle({
        radius: PORT_R,
        fill: 'rgba(74,144,217,0.6)',
        stroke: '#fff',
        strokeWidth: 1.5,
        visible: false,
        selectable: false,
        evented: false,
        originX: 'center',
        originY: 'center',
        objectCaching: false,
      });
      (dot as any).isPortIndicator = true;
      this.portDots.push(dot);
      ctx.canvas.add(dot);
    }
  }

  deactivate(ctx: ToolContext) {
    this.cleanup(ctx);
    ctx.canvas.selection = true;
    ctx.canvas.forEachObject((obj) => {
      if (!(obj as any).isPortIndicator) {
        obj.selectable = true;
        obj.evented = true;
      }
    });
    ctx.canvas.requestRenderAll();
  }

  onMouseDown(ctx: ToolContext, e: any) {
    if (e.e.button !== 0) return;
    const p = ctx.canvas.getScenePoint(e.e);
    const { shape, port } = this.nearestPort(ctx, p);
    this.isDrawing = true;
    this.sourceObj = shape;
    this.sourcePort = port ?? { x: p.x, y: p.y, dir: 'right' };
  }

  onMouseMove(ctx: ToolContext, e: any) {
    const p = ctx.canvas.getScenePoint(e.e);
    if (this.isDrawing) {
      this.drawPreview(ctx, p);
      this.showPorts(ctx, p, this.sourceObj);
    } else {
      this.showPorts(ctx, p);
    }
  }

  onMouseUp(ctx: ToolContext, e: any) {
    if (!this.isDrawing) return;
    this.isDrawing = false;
    const p = ctx.canvas.getScenePoint(e.e);

    if (this.previewPath) {
      ctx.canvas.remove(this.previewPath);
      this.previewPath = null;
    }

    const { shape: tgt } = this.nearestPort(
      ctx,
      p,
      this.sourceObj ?? undefined,
    );

    let created = false;

    if (this.sourceObj && tgt && tgt !== this.sourceObj) {
      ctx.store.connectObjects?.(
        this.sourceObj,
        tgt,
        this.routeType,
        'none' as EndpointStyle,
        this.endStyle,
      );
      created = true;
    } else if (this.sourcePort) {
      const len = Math.hypot(
        p.x - this.sourcePort.x,
        p.y - this.sourcePort.y,
      );
      if (len >= 5) {
        this.createStaticPath(ctx, this.sourcePort, p);
        created = true;
      }
    }

    this.sourceObj = null;
    this.sourcePort = null;
    this.hidePorts();
    ctx.canvas.requestRenderAll();

    if (created) {
      ctx.store.setTool?.(ToolType.Select);
    }
  }

  /* ---------- internal helpers ---------- */

  private getShapePorts(obj: fabric.FabricObject): SnapPort[] {
    const c = obj.getCenterPoint();
    const hw = ((obj.width ?? 0) * (obj.scaleX ?? 1)) / 2;
    const hh = ((obj.height ?? 0) * (obj.scaleY ?? 1)) / 2;
    return [
      { x: c.x, y: c.y - hh, dir: 'top' },
      { x: c.x + hw, y: c.y, dir: 'right' },
      { x: c.x, y: c.y + hh, dir: 'bottom' },
      { x: c.x - hw, y: c.y, dir: 'left' },
    ];
  }

  private isHelper(obj: fabric.FabricObject): boolean {
    return !!(
      (obj as any).isPortIndicator ||
      (obj as any).isDynamicConnector ||
      (obj as any).isConnectorLabel ||
      obj === this.previewPath
    );
  }

  private nearestPort(
    ctx: ToolContext,
    pt: { x: number; y: number },
    exclude?: fabric.FabricObject,
  ): { shape: fabric.FabricObject | null; port: SnapPort | null } {
    let best: { shape: fabric.FabricObject; port: SnapPort } | null = null;
    let bestD = SNAP_DIST;
    for (const obj of ctx.canvas.getObjects()) {
      if (this.isHelper(obj) || obj === exclude) continue;
      for (const sp of this.getShapePorts(obj)) {
        const d = Math.hypot(pt.x - sp.x, pt.y - sp.y);
        if (d < bestD) {
          bestD = d;
          best = { shape: obj, port: sp };
        }
      }
    }
    return best ?? { shape: null, port: null };
  }

  private nearestShape(
    ctx: ToolContext,
    pt: { x: number; y: number },
    exclude?: fabric.FabricObject,
  ): fabric.FabricObject | null {
    let best: fabric.FabricObject | null = null;
    let bestD = Infinity;
    for (const obj of ctx.canvas.getObjects()) {
      if (this.isHelper(obj) || obj === exclude) continue;
      const c = obj.getCenterPoint();
      const hw = ((obj.width ?? 0) * (obj.scaleX ?? 1)) / 2;
      const hh = ((obj.height ?? 0) * (obj.scaleY ?? 1)) / 2;
      if (
        pt.x < c.x - hw - HOVER_MARGIN ||
        pt.x > c.x + hw + HOVER_MARGIN ||
        pt.y < c.y - hh - HOVER_MARGIN ||
        pt.y > c.y + hh + HOVER_MARGIN
      )
        continue;
      const d = Math.hypot(pt.x - c.x, pt.y - c.y);
      if (d < bestD) {
        bestD = d;
        best = obj;
      }
    }
    return best;
  }

  private showPorts(
    ctx: ToolContext,
    pt: { x: number; y: number },
    exclude?: fabric.FabricObject | null,
  ) {
    const shape = this.nearestShape(ctx, pt, exclude ?? undefined);
    if (!shape) {
      this.hidePorts();
      ctx.canvas.requestRenderAll();
      return;
    }
    const ports = this.getShapePorts(shape);
    const { port: nearPort } = this.nearestPort(
      ctx,
      pt,
      exclude ?? undefined,
    );
    for (let i = 0; i < 4; i++) {
      const dot = this.portDots[i]!;
      const sp = ports[i]!;
      const active =
        nearPort &&
        Math.abs(nearPort.x - sp.x) < 1 &&
        Math.abs(nearPort.y - sp.y) < 1;
      dot.set({
        left: sp.x,
        top: sp.y,
        visible: true,
        radius: active ? PORT_R_ACTIVE : PORT_R,
        fill: active ? '#4a90d9' : 'rgba(74,144,217,0.5)',
      });
      dot.setCoords();
    }
    ctx.canvas.requestRenderAll();
  }

  private hidePorts() {
    for (const d of this.portDots) d.set({ visible: false });
  }

  private drawPreview(ctx: ToolContext, end: { x: number; y: number }) {
    if (this.previewPath) ctx.canvas.remove(this.previewPath);
    if (!this.sourcePort) return;
    const { port: snapPort } = this.nearestPort(
      ctx,
      end,
      this.sourceObj ?? undefined,
    );
    const to = snapPort ?? end;
    const s = this.sourcePort;
    let d: string;

    if (this.routeType === 'orthogonal') {
      const dx = to.x - s.x;
      const dy = to.y - s.y;
      if (Math.abs(dx) >= Math.abs(dy)) {
        const mx = (s.x + to.x) / 2;
        d = `M ${s.x} ${s.y} L ${mx} ${s.y} L ${mx} ${to.y} L ${to.x} ${to.y}`;
      } else {
        const my = (s.y + to.y) / 2;
        d = `M ${s.x} ${s.y} L ${s.x} ${my} L ${to.x} ${my} L ${to.x} ${to.y}`;
      }
    } else {
      d = `M ${s.x} ${s.y} L ${to.x} ${to.y}`;
    }

    this.previewPath = new fabric.Path(d, {
      stroke: '#4a90d9',
      strokeWidth: 2,
      strokeDashArray: [6, 3],
      fill: 'transparent',
      selectable: false,
      evented: false,
      objectCaching: false,
    });
    ctx.canvas.add(this.previewPath);
  }

  private createStaticPath(
    ctx: ToolContext,
    start: SnapPort,
    end: { x: number; y: number },
  ) {
    let d: string;
    if (this.routeType === 'orthogonal') {
      const dx = end.x - start.x;
      const dy = end.y - start.y;
      if (Math.abs(dx) >= Math.abs(dy)) {
        const mx = (start.x + end.x) / 2;
        d = `M ${start.x} ${start.y} L ${mx} ${start.y} L ${mx} ${end.y} L ${end.x} ${end.y}`;
      } else {
        const my = (start.y + end.y) / 2;
        d = `M ${start.x} ${start.y} L ${start.x} ${my} L ${end.x} ${my} L ${end.x} ${end.y}`;
      }
    } else {
      d = `M ${start.x} ${start.y} L ${end.x} ${end.y}`;
    }

    if (this.endStyle === 'arrow') {
      const pts =
        this.routeType === 'orthogonal'
          ? this.getOrthogonalPoints(start, end)
          : [start, end];
      const last = pts[pts.length - 1]!;
      const prev = pts[pts.length - 2]!;
      const angle = Math.atan2(last.y - prev.y, last.x - prev.x);
      const HL = 10;
      const a1x = last.x - HL * Math.cos(angle - Math.PI / 6);
      const a1y = last.y - HL * Math.sin(angle - Math.PI / 6);
      const a2x = last.x - HL * Math.cos(angle + Math.PI / 6);
      const a2y = last.y - HL * Math.sin(angle + Math.PI / 6);
      d += ` M ${a1x} ${a1y} L ${last.x} ${last.y} L ${a2x} ${a2y}`;
    }

    const path = new fabric.Path(d, {
      stroke: ctx.store.strokeColor?.value ?? '#1e1e1e',
      strokeWidth: ctx.store.strokeWidth?.value ?? 2,
      strokeLineCap: 'round',
      strokeLineJoin: 'round',
      fill: 'transparent',
      selectable: true,
      evented: true,
      objectCaching: false,
      perPixelTargetFind: true,
      strokeUniform: true,
      padding: 8,
      hasBorders: false,
      hasControls: false,
      lockMovementX: true,
      lockMovementY: true,
    });
    (path as any).isDynamicConnector = true;
    ctx.canvas.add(path);
  }

  private getOrthogonalPoints(
    start: { x: number; y: number },
    end: { x: number; y: number },
  ): { x: number; y: number }[] {
    const dx = end.x - start.x;
    const dy = end.y - start.y;
    if (Math.abs(dx) >= Math.abs(dy)) {
      const mx = (start.x + end.x) / 2;
      return [
        start,
        { x: mx, y: start.y },
        { x: mx, y: end.y },
        end,
      ];
    }
    const my = (start.y + end.y) / 2;
    return [
      start,
      { x: start.x, y: my },
      { x: end.x, y: my },
      end,
    ];
  }

  private cleanup(ctx: ToolContext) {
    for (const dot of this.portDots) ctx.canvas.remove(dot);
    this.portDots = [];
    if (this.previewPath) {
      ctx.canvas.remove(this.previewPath);
      this.previewPath = null;
    }
    this.isDrawing = false;
    this.sourceObj = null;
    this.sourcePort = null;
  }
}
