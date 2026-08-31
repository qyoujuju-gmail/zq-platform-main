import * as fabric from 'fabric';
import { defineStore } from 'pinia';
import { ElMessage } from 'element-plus';
import { markRaw, ref } from 'vue';

import { $t } from '@vben/locales';

import {
  DEFAULT_BACKGROUND,
  DEFAULT_FILL_COLOR,
  DEFAULT_FONT_FAMILY,
  DEFAULT_STROKE_COLOR,
  DEFAULT_STROKE_WIDTH,
  CONNECTOR_LABEL_MAX_WIDTH,
  CONNECTOR_LABEL_MEASURE_WIDTH,
  SHAPE_TEXT_FONT_SIZE,
  SHAPE_TEXT_PADDING,
  WHITEBOARD_VERSION,
} from '../constants';
import { CanvasManager } from '../core/canvas-manager';
import { ClipboardManager } from '../core/clipboard-manager';
import { ExportManager } from '../core/export-manager';
import { HistoryManager } from '../core/history-manager';
import { ShortcutManager } from '../core/shortcut-manager';
import { SnapManager } from '../core/snap-manager';
import { ToolManager } from '../core/tool-manager';
import { ConnectorTool } from '../tools/connector-tool';
import { EraserTool } from '../tools/eraser-tool';
import { HandTool } from '../tools/hand-tool';
import { HighlighterTool } from '../tools/highlighter-tool';
import { ImageTool } from '../tools/image-tool';
import { PenTool } from '../tools/pen-tool';
import { SelectTool } from '../tools/select-tool';
import { ShapeTool } from '../tools/shape-tool';
import { StickyNoteTool } from '../tools/sticky-note-tool';
import { TextTool } from '../tools/text-tool';
import type { ConnectorRouteType, EndpointStyle, ViewportState, WhiteboardData } from '../types';
import { BackgroundType, ConnectorSubType, ShapeSubType, ToolType } from '../types';

export const useWhiteboardStore = defineStore('whiteboard', () => {
  const canvasManager = markRaw(new CanvasManager());
  const toolManager = markRaw(new ToolManager());
  const historyManager = markRaw(new HistoryManager());
  const clipboardManager = markRaw(new ClipboardManager());
  const shortcutManager = markRaw(new ShortcutManager());
  const snapManager = markRaw(new SnapManager());
  const exportManager = markRaw(new ExportManager());

  const canUndo = ref(false);
  const canRedo = ref(false);

  const currentTool = ref<ToolType>(ToolType.Select);
  const currentShapeSubType = ref<ShapeSubType>(ShapeSubType.Rect);
  const currentConnectorSubType = ref<ConnectorSubType>(ConnectorSubType.ElbowConnector);
  const viewport = ref<ViewportState>({ x: 0, y: 0, zoom: 1 });
  const fillColor = ref(DEFAULT_FILL_COLOR);
  const strokeColor = ref(DEFAULT_STROKE_COLOR);
  const strokeWidth = ref(DEFAULT_STROKE_WIDTH);
  const backgroundType = ref<BackgroundType>(DEFAULT_BACKGROUND.type);
  /** 与画布底色一致（含点阵/网格的基色），用于连线标签背景等 */
  const backgroundSolidColor = ref<string>(DEFAULT_BACKGROUND.color);
  const selectedObjectCount = ref(0);
  const selectionVersion = ref(0);
  const isReadonly = ref(false);
  const isCanvasReady = ref(false);

  interface ConnectorLink {
    source: fabric.FabricObject;
    target: fabric.FabricObject;
    path: fabric.Path;
    startStyle: EndpointStyle;
    endStyle: EndpointStyle;
    routeType: ConnectorRouteType;
    label?: fabric.Textbox;
  }
  const connectorLinks: ConnectorLink[] = [];

  function ensureWbId(obj: fabric.FabricObject) {
    const o = obj as any;
    if (o.wbId && typeof o.wbId === 'string') return;
    o.wbId = crypto.randomUUID();
  }

  function copyConnectorPathMetadata(from: fabric.Path, to: fabric.Path) {
    const a = from as any;
    const b = to as any;
    b.connectorLinkId = a.connectorLinkId;
    b.connectorSourceId = a.connectorSourceId;
    b.connectorTargetId = a.connectorTargetId;
    b.connectorRouteType = a.connectorRouteType;
    b.connectorStartStyle = a.connectorStartStyle;
    b.connectorEndStyle = a.connectorEndStyle;
  }

  /** loadFromJSON / undo / redo 后根据对象上的 wbId 与连线元数据重建内存中的 connectorLinks */
  function rebuildConnectorLinks() {
    connectorLinks.length = 0;
    const canvas = canvasManager.canvas;
    if (!canvas) return;

    const byWbId = new Map<string, fabric.FabricObject>();
    for (const o of canvas.getObjects()) {
      const id = (o as any).wbId;
      if (id && typeof id === 'string') byWbId.set(id, o);
    }

    const labelByLinkId = new Map<string, fabric.Textbox>();
    for (const o of canvas.getObjects()) {
      if ((o as any).isConnectorLabel && o instanceof fabric.Textbox) {
        const lid = (o as any).connectorLinkId;
        if (lid && typeof lid === 'string') labelByLinkId.set(lid, o);
      }
    }

    for (const o of canvas.getObjects()) {
      if (!(o as any).isDynamicConnector || !(o instanceof fabric.Path)) continue;
      const p = o as any;
      const sid = p.connectorSourceId;
      const tid = p.connectorTargetId;
      const linkId = p.connectorLinkId;
      if (!sid || !tid || !linkId || typeof sid !== 'string' || typeof tid !== 'string' || typeof linkId !== 'string') {
        continue;
      }
      const source = byWbId.get(sid);
      const target = byWbId.get(tid);
      if (!source || !target) continue;

      connectorLinks.push({
        source,
        target,
        path: o as fabric.Path,
        startStyle: (p.connectorStartStyle ?? 'none') as EndpointStyle,
        endStyle: (p.connectorEndStyle ?? 'arrow') as EndpointStyle,
        routeType: (p.connectorRouteType ?? 'orthogonal') as ConnectorRouteType,
        label: labelByLinkId.get(linkId),
      });
    }
  }

  function getCanvasSolidBackgroundColor(): string {
    return backgroundSolidColor.value;
  }

  /** 连线标签背景与画布基色一致 */
  function syncConnectorLabelBackgroundColors() {
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const bg = backgroundSolidColor.value;
    for (const link of connectorLinks) {
      if (link.label) {
        link.label.set({ backgroundColor: bg, textBackgroundColor: '' });
      }
    }
    for (const obj of canvas.getObjects()) {
      if ((obj as any).isConnectorLabel && obj instanceof fabric.Textbox) {
        obj.set({ backgroundColor: bg, textBackgroundColor: '' });
      }
    }
    canvas.requestRenderAll();
  }

  function initCanvas(canvasEl: HTMLCanvasElement, containerEl: HTMLElement) {
    const canvas = canvasManager.init(canvasEl, containerEl, {
      onViewportChange: (state) => {
        viewport.value = state;
      },
    });

    if (!canvas) return;

    toolManager.init(canvas, { fillColor, strokeColor, strokeWidth, connectObjects, setTool });

    toolManager.register(new SelectTool());
    toolManager.register(new HandTool());
    toolManager.register(new PenTool());
    toolManager.register(new HighlighterTool());
    toolManager.register(new EraserTool());
    toolManager.register(new ShapeTool());
    toolManager.register(new TextTool());
    toolManager.register(new StickyNoteTool());
    toolManager.register(new ImageTool());
    toolManager.register(new ConnectorTool());

    toolManager.activate(ToolType.Select);

    canvas.on('selection:created', updateSelectionCount);
    canvas.on('selection:updated', updateSelectionCount);
    canvas.on('selection:cleared', updateSelectionCount);
    canvas.on('object:moving', onObjectMovingUpdateConnectors);
    canvas.on('object:scaling', onObjectMovingUpdateConnectors);
    canvas.on('object:rotating', onObjectMovingUpdateConnectors);
    canvas.on('object:modified', onObjectMovingUpdateConnectors);
    canvas.on('object:removed', onObjectRemovedCleanConnectors);

    canvas.on('object:added', (e: any) => {
      const t = e.target;
      if (t && !(t as any).isPortIndicator) ensureWbId(t);
      if (t && (t as any).isConnectorLabel && t instanceof fabric.Textbox) {
        t.set({
          backgroundColor: backgroundSolidColor.value,
          textBackgroundColor: '',
        });
        fitConnectorLabelTextboxWidth(t);
        canvas.requestRenderAll();
      }
    });

    canvas.on('text:changed', (e: any) => {
      const t = e.target;
      if (t && (t as any).isConnectorLabel && t instanceof fabric.Textbox) {
        fitConnectorLabelTextboxWidth(t);
        canvas.requestRenderAll();
      }
    });

    canvas.on('mouse:dblclick', (e: any) => {
      if (isReadonly.value || !e.target) return;
      if (e.target instanceof fabric.Group && (e.target as any).shapeSubType) {
        enterShapeTextEditing(e.target);
      } else if ((e.target as any).isDynamicConnector) {
        enterConnectorLabelEditing(e.target);
      }
    });

    canvas.on('object:modified', (e: any) => {
      const target = e.target;
      if (target instanceof fabric.Textbox && (target as any).isConnectorLabel) {
        fitConnectorLabelTextboxWidth(target);
        canvas.requestRenderAll();
        return;
      }
      if (target instanceof fabric.Group && (target as any).shapeSubType) {
        const textbox = ShapeTool.getTextChild(target);
        if (textbox) {
          const shapeChild = target.getObjects()[0];
          const sw = (shapeChild?.width ?? target.width) * (target.scaleX ?? 1);
          textbox.set({ width: Math.max(sw - SHAPE_TEXT_PADDING * 2, 20) });
          target.setCoords();
          canvas.requestRenderAll();
        }
      }
    });

    backgroundSolidColor.value = DEFAULT_BACKGROUND.color;
    canvasManager.setBackground(backgroundType.value, DEFAULT_BACKGROUND.color);

    historyManager.init(canvas, () => {
      canUndo.value = historyManager.canUndo;
      canRedo.value = historyManager.canRedo;
    });
    clipboardManager.init(canvas);
    snapManager.init(canvas);
    exportManager.init(canvas);
    shortcutManager.init({
      undo: () => undo(),
      redo: () => redo(),
      copy: () => clipboardManager.copy(),
      cut: () => clipboardManager.cut(),
      paste: () => clipboardManager.paste(),
      duplicate: () => clipboardManager.duplicate(),
      delete: () => deleteSelected(),
      selectAll: () => selectAll(),
      group: () => groupSelected(),
      ungroup: () => ungroupSelected(),
      zoomIn: () => zoomIn(),
      zoomOut: () => zoomOut(),
      zoomToFit: () => zoomToFit(),
      resetZoom: () => resetZoom(),
      copyAsImage: () => copyAsImage(),
      copyStyle: () => copyStyle(),
      pasteStyle: () => pasteStyle(),
      flipH: () => flipSelected('horizontal'),
      flipV: () => flipSelected('vertical'),
      setTool: (tool) => setTool(tool),
      enterTextEditing: () => handleEnterTextEditing(),
    });

    isCanvasReady.value = true;
  }

  let glowConnector: fabric.FabricObject | null = null;

  function updateSelectionCount() {
    const canvas = canvasManager.canvas;
    if (!canvas) {
      selectedObjectCount.value = 0;
      return;
    }

    if (glowConnector) {
      glowConnector.set({ shadow: null });
      glowConnector = null;
    }

    const activeObjects = canvas.getActiveObjects();
    selectedObjectCount.value = activeObjects.length;
    selectionVersion.value++;

    const active = canvas.getActiveObject();
    if (active && (active as any).isDynamicConnector) {
      active.set({
        shadow: new fabric.Shadow({
          color: 'rgba(74,144,217,0.35)',
          blur: 10,
          offsetX: 0,
          offsetY: 0,
        }),
      });
      glowConnector = active;
    }

    canvas.requestRenderAll();
  }

  function syncBrush(tool: PenTool | HighlighterTool) {
    const canvas = canvasManager.canvas;
    if (canvas) {
      tool.updateBrush({ canvas, store: { fillColor, strokeColor, strokeWidth } });
    }
  }

  function setTool(type: ToolType) {
    if (isReadonly.value) return;
    const success = toolManager.activate(type);
    if (success) {
      currentTool.value = type;
    }
  }

  function setShapeSubType(subType: ShapeSubType) {
    currentShapeSubType.value = subType;
    if (currentTool.value !== ToolType.Shape) {
      setTool(ToolType.Shape);
    }
    const shapeTool = toolManager.getActiveTool();
    if (shapeTool instanceof ShapeTool) {
      shapeTool.setShapeType(subType);
    }
  }

  function setConnectorSubType(subType: ConnectorSubType) {
    currentConnectorSubType.value = subType;
    if (currentTool.value !== ToolType.Connector) {
      setTool(ToolType.Connector);
    }
    const connTool = toolManager.getTool(ToolType.Connector);
    if (connTool instanceof ConnectorTool) {
      connTool.setSubType(subType);
    }
  }

  function handleEnterTextEditing() {
    const canvas = canvasManager.canvas;
    if (!canvas || isReadonly.value) return;
    const active = canvas.getActiveObject();
    if (!active) return;
    if (active instanceof fabric.Group && (active as any).shapeSubType) {
      enterShapeTextEditing(active);
    } else if ((active as any).isDynamicConnector) {
      enterConnectorLabelEditing(active);
    }
  }

  function enterShapeTextEditing(group: fabric.Group) {
    if (isReadonly.value) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const textbox = ShapeTool.getTextChild(group);
    if (!textbox) return;

    group.set({ interactive: true });
    canvas.setActiveObject(textbox);
    textbox.enterEditing();
    textbox.selectAll();
    canvas.requestRenderAll();

    const onExit = () => {
      textbox.off('editing:exited', onExit);
      group.set({ interactive: false });
      canvas.setActiveObject(group);
      canvas.requestRenderAll();
    };
    textbox.on('editing:exited', onExit);
  }

  /**
   * Fabric Textbox 在 initDimensions 时若内容比 width 更宽会放大，但不会随内容变窄；
   * 连线标签背景会因此长期保持创建时的宽度（如 120）。按文字实际占位收紧 width。
   * splitByGrapheme 时 getMinWidth() 等价于「最宽一个词」，中文会退化成单字宽导致每行一字；
   * 先用极大 width 测量自然行宽，再夹在 [minWidth, CONNECTOR_LABEL_MAX_WIDTH]。
   */
  function fitConnectorLabelTextboxWidth(tb: fabric.Textbox) {
    const minW = tb.minWidth ?? 20;
    if (!tb.text?.trim()) {
      tb.set({ width: minW });
      tb.initDimensions();
      tb.setCoords();
      return;
    }
    tb.set({ width: CONNECTOR_LABEL_MEASURE_WIDTH });
    tb.initDimensions();
    const natural = Math.max(minW, tb.calcTextWidth());
    const w = Math.min(natural, CONNECTOR_LABEL_MAX_WIDTH);
    tb.set({ width: w });
    tb.initDimensions();
    tb.setCoords();
  }

  function getConnectorMidpoint(link: ConnectorLink): { x: number; y: number } {
    const points = computeRoute(link.source, link.target, link.routeType);
    if (points.length === 0) return { x: 0, y: 0 };
    if (points.length === 1) return { x: points[0]!.x, y: points[0]!.y };
    const midIdx = Math.floor(points.length / 2);
    const p1 = points[midIdx - 1]!;
    const p2 = points[midIdx]!;
    return { x: (p1.x + p2.x) / 2, y: (p1.y + p2.y) / 2 };
  }

  function enterConnectorLabelEditing(pathObj: fabric.FabricObject) {
    if (isReadonly.value) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const link = findConnectorLink(pathObj);
    if (!link) return;

    if (!link.label) {
      const mid = getConnectorMidpoint(link);
      const label = new fabric.Textbox('', {
        left: mid.x,
        top: mid.y,
        originX: 'center',
        originY: 'center',
        fontSize: SHAPE_TEXT_FONT_SIZE,
        fontFamily: DEFAULT_FONT_FAMILY,
        fill: DEFAULT_STROKE_COLOR,
        textAlign: 'center',
        backgroundColor: backgroundSolidColor.value,
        textBackgroundColor: '',
        width: 20,
        minWidth: 20,
        editable: true,
        splitByGrapheme: true,
        selectable: true,
        evented: true,
      });
      (label as any).isConnectorLabel = true;
      const pathAny = link.path as any;
      if (!pathAny.connectorLinkId) pathAny.connectorLinkId = crypto.randomUUID();
      (label as any).connectorLinkId = pathAny.connectorLinkId;
      canvas.add(label);
      link.label = label;
    }

    canvas.setActiveObject(link.label);
    link.label.enterEditing();
    link.label.selectAll();
    canvas.requestRenderAll();

    const onExit = () => {
      link.label?.off('editing:exited', onExit);
      if (link.label && !link.label.text?.trim()) {
        canvas.remove(link.label);
        link.label = undefined;
      }
      canvas.requestRenderAll();
    };
    link.label.on('editing:exited', onExit);
  }

  function connectObjects(
    source: fabric.FabricObject,
    target: fabric.FabricObject,
    routeType: ConnectorRouteType = 'orthogonal',
    startStyle: EndpointStyle = 'none',
    endStyle: EndpointStyle = 'arrow',
  ): fabric.Path | null {
    const canvas = canvasManager.canvas;
    if (!canvas) return null;

    ensureWbId(source);
    ensureWbId(target);
    const linkId = crypto.randomUUID();
    const points = computeRoute(source, target, routeType);
    const connPath = createConnectorPath(points, startStyle, endStyle);
    connPath.set({ selectable: false, evented: false });
    const p = connPath as any;
    p.connectorLinkId = linkId;
    p.connectorSourceId = (source as any).wbId;
    p.connectorTargetId = (target as any).wbId;
    p.connectorRouteType = routeType;
    p.connectorStartStyle = startStyle;
    p.connectorEndStyle = endStyle;
    canvas.add(connPath);
    canvas.sendObjectToBack(connPath);

    connectorLinks.push({
      source, target, path: connPath,
      startStyle, endStyle, routeType,
    });

    canvas.requestRenderAll();
    return connPath;
  }

  function screenToCanvasPos(screenX: number, screenY: number): { x: number; y: number } | null {
    const canvas = canvasManager.canvas;
    if (!canvas) return null;
    const el = canvas.lowerCanvasEl ?? canvas.upperCanvasEl;
    if (!el) return null;
    const rect = el.getBoundingClientRect();
    const vpt = canvas.viewportTransform;
    const zoom = canvas.getZoom();
    if (!vpt) return null;
    return {
      x: (screenX - rect.left - vpt[4]) / zoom,
      y: (screenY - rect.top - vpt[5]) / zoom,
    };
  }

  function isPointInCanvas(screenX: number, screenY: number): boolean {
    const canvas = canvasManager.canvas;
    if (!canvas) return false;
    const el = canvas.lowerCanvasEl ?? canvas.upperCanvasEl;
    if (!el) return false;
    const rect = el.getBoundingClientRect();
    return screenX >= rect.left && screenX <= rect.right && screenY >= rect.top && screenY <= rect.bottom;
  }

  let dragPreviewShape: fabric.FabricObject | null = null;

  function startDragPreview(subType: ShapeSubType, screenX: number, screenY: number) {
    cancelDragPreview();

    const shapeTool = toolManager.getTool(ToolType.Shape) as ShapeTool | undefined;
    if (!shapeTool || !canvasManager.canvas) return;

    currentShapeSubType.value = subType;
    shapeTool.setShapeType(subType);

    const pos = screenToCanvasPos(screenX, screenY);
    const ctx = { canvas: canvasManager.canvas, store: { fillColor, strokeColor, strokeWidth } };
    dragPreviewShape = shapeTool.createDefaultShape(ctx, pos ?? undefined);
    if (dragPreviewShape) {
      dragPreviewShape.set({ opacity: 0.5, selectable: false, evented: false });
      canvasManager.canvas.discardActiveObject();
      canvasManager.canvas.requestRenderAll();
    }
  }

  function updateDragPreview(screenX: number, screenY: number) {
    if (!dragPreviewShape || !canvasManager.canvas) return;
    const pos = screenToCanvasPos(screenX, screenY);
    if (!pos) return;
    const w = dragPreviewShape.width ?? 120;
    const h = dragPreviewShape.height ?? 100;
    dragPreviewShape.set({
      left: pos.x - w / 2,
      top: pos.y - h / 2,
    });
    dragPreviewShape.setCoords();
    canvasManager.canvas.requestRenderAll();
  }

  function finalizeDragPreview() {
    if (!dragPreviewShape || !canvasManager.canvas) return;
    dragPreviewShape.set({ opacity: 1, selectable: true, evented: true });
    dragPreviewShape.setCoords();
    canvasManager.canvas.setActiveObject(dragPreviewShape);
    canvasManager.canvas.requestRenderAll();
    dragPreviewShape = null;
    setTool(ToolType.Select);
  }

  function cancelDragPreview() {
    if (!dragPreviewShape || !canvasManager.canvas) return;
    canvasManager.canvas.remove(dragPreviewShape);
    canvasManager.canvas.requestRenderAll();
    dragPreviewShape = null;
  }

  function placeShapeOnCanvas(subType: ShapeSubType, screenPos?: { x: number; y: number }) {
    currentShapeSubType.value = subType;

    const shapeTool = toolManager.getTool(ToolType.Shape) as ShapeTool | undefined;
    if (!shapeTool || !canvasManager.canvas) return;

    shapeTool.setShapeType(subType);

    const canvasPos = screenPos ? screenToCanvasPos(screenPos.x, screenPos.y) : undefined;

    const ctx = { canvas: canvasManager.canvas, store: { fillColor, strokeColor, strokeWidth } };
    shapeTool.createDefaultShape(ctx, canvasPos ?? undefined);
    setTool(ToolType.Select);
  }

  function setFillColor(color: string) {
    fillColor.value = color;
    const tool = toolManager.getActiveTool();
    if (tool instanceof ShapeTool) {
      tool.setFill(color);
    }
    const canvas = canvasManager.canvas;
    const active = canvas?.getActiveObject();
    if (active) {
      ShapeTool.getShapeChild(active).set('fill', color);
      canvas?.requestRenderAll();
    }
  }

  function setStrokeColor(color: string) {
    strokeColor.value = color;
    const tool = toolManager.getActiveTool();
    if (tool instanceof ShapeTool) {
      tool.setStroke(color);
    } else if (tool instanceof PenTool) {
      tool.setColor(color);
      syncBrush(tool);
    } else if (tool instanceof HighlighterTool) {
      tool.setColor(color);
      syncBrush(tool);
    }
    const canvas = canvasManager.canvas;
    const active = canvas?.getActiveObject();
    if (active) {
      ShapeTool.getShapeChild(active).set('stroke', color);
      canvas?.requestRenderAll();
    }
  }

  function setStrokeWidth(width: number) {
    strokeWidth.value = width;
    const tool = toolManager.getActiveTool();
    if (tool instanceof ShapeTool) {
      tool.setStrokeWidth(width);
    } else if (tool instanceof PenTool) {
      tool.setWidth(width);
      syncBrush(tool);
    } else if (tool instanceof HighlighterTool) {
      tool.setWidth(width);
      syncBrush(tool);
    }
    const canvas = canvasManager.canvas;
    const active = canvas?.getActiveObject();
    if (active) {
      ShapeTool.getShapeChild(active).set('strokeWidth', width);
      canvas?.requestRenderAll();
    }
  }

  function setBackground(type: BackgroundType) {
    backgroundType.value = type;
    const colorMap: Record<BackgroundType, string> = {
      [BackgroundType.None]: '#ffffff',
      [BackgroundType.Dots]: '#f8f9fa',
      [BackgroundType.Lines]: '#f8f9fa',
      [BackgroundType.Grid]: '#f8f9fa',
    };
    const color = colorMap[type];
    backgroundSolidColor.value = color;
    canvasManager.setBackground(type, color);
    syncConnectorLabelBackgroundColors();
  }

  async function undo() {
    await historyManager.undo();
    rebuildConnectorLinks();
    canUndo.value = historyManager.canUndo;
    canRedo.value = historyManager.canRedo;
  }

  async function redo() {
    await historyManager.redo();
    rebuildConnectorLinks();
    canUndo.value = historyManager.canUndo;
    canRedo.value = historyManager.canRedo;
  }

  function deleteSelected() {
    if (isReadonly.value) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const active = canvas.getActiveObjects();
    if (active.length === 0) return;
    active.forEach((obj) => canvas.remove(obj));
    canvas.discardActiveObject();
    canvas.requestRenderAll();
  }

  function groupSelected() {
    if (isReadonly.value) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const activeObj = canvas.getActiveObject();
    if (!activeObj || !(activeObj instanceof fabric.ActiveSelection)) return;

    const objects = activeObj.getObjects();
    if (objects.length < 2) return;

    canvas.discardActiveObject();
    const group = new fabric.Group(objects, { canvas });
    objects.forEach((obj) => canvas.remove(obj));
    canvas.add(group);
    canvas.setActiveObject(group);
    canvas.requestRenderAll();
  }

  function ungroupSelected() {
    if (isReadonly.value) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const activeObj = canvas.getActiveObject();
    if (!activeObj || !(activeObj instanceof fabric.Group)) return;
    if ((activeObj as any).shapeSubType) return;

    const items = activeObj.getObjects();
    activeObj._restoreObjectsState();
    canvas.remove(activeObj);
    items.forEach((item) => {
      canvas.add(item);
    });
    const sel = new fabric.ActiveSelection(items, { canvas });
    canvas.setActiveObject(sel);
    canvas.requestRenderAll();
  }

  function flipSelected(direction: 'horizontal' | 'vertical') {
    if (isReadonly.value) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const active = canvas.getActiveObject();
    if (!active) return;

    if (direction === 'horizontal') {
      active.set('flipX', !active.flipX);
    } else {
      active.set('flipY', !active.flipY);
    }
    active.setCoords();
    canvas.requestRenderAll();
  }

  function alignObjects(action: string) {
    if (isReadonly.value) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;

    const objects = canvas.getActiveObjects();
    if (objects.length < 2) return;

    const bounds = objects.map((obj) => {
      const b = obj.getBoundingRect();
      return { obj, left: b.left, top: b.top, width: b.width, height: b.height };
    });

    const zoom = canvas.getZoom();

    switch (action) {
      case 'alignLeft': {
        const minLeft = Math.min(...bounds.map((b) => b.left));
        for (const b of bounds) {
          const dx = minLeft - b.left;
          b.obj.set('left', (b.obj.left ?? 0) + dx / zoom);
          b.obj.setCoords();
        }
        break;
      }
      case 'alignRight': {
        const maxRight = Math.max(...bounds.map((b) => b.left + b.width));
        for (const b of bounds) {
          const objRight = b.left + b.width;
          const dx = maxRight - objRight;
          b.obj.set('left', (b.obj.left ?? 0) + dx / zoom);
          b.obj.setCoords();
        }
        break;
      }
      case 'alignCenter': {
        const minLeft = Math.min(...bounds.map((b) => b.left));
        const maxRight = Math.max(...bounds.map((b) => b.left + b.width));
        const centerX = (minLeft + maxRight) / 2;
        for (const b of bounds) {
          const objCenterX = b.left + b.width / 2;
          const dx = centerX - objCenterX;
          b.obj.set('left', (b.obj.left ?? 0) + dx / zoom);
          b.obj.setCoords();
        }
        break;
      }
      case 'alignTop': {
        const minTop = Math.min(...bounds.map((b) => b.top));
        for (const b of bounds) {
          const dy = minTop - b.top;
          b.obj.set('top', (b.obj.top ?? 0) + dy / zoom);
          b.obj.setCoords();
        }
        break;
      }
      case 'alignBottom': {
        const maxBottom = Math.max(...bounds.map((b) => b.top + b.height));
        for (const b of bounds) {
          const objBottom = b.top + b.height;
          const dy = maxBottom - objBottom;
          b.obj.set('top', (b.obj.top ?? 0) + dy / zoom);
          b.obj.setCoords();
        }
        break;
      }
      case 'alignMiddle': {
        const minTop = Math.min(...bounds.map((b) => b.top));
        const maxBottom = Math.max(...bounds.map((b) => b.top + b.height));
        const centerY = (minTop + maxBottom) / 2;
        for (const b of bounds) {
          const objCenterY = b.top + b.height / 2;
          const dy = centerY - objCenterY;
          b.obj.set('top', (b.obj.top ?? 0) + dy / zoom);
          b.obj.setCoords();
        }
        break;
      }
      case 'distributeH': {
        if (objects.length < 3) break;
        const sorted = [...bounds].sort((a, b) => a.left - b.left);
        const totalSpan = sorted[sorted.length - 1]!.left + sorted[sorted.length - 1]!.width - sorted[0]!.left;
        const totalObjWidth = sorted.reduce((s, b) => s + b.width, 0);
        const gap = (totalSpan - totalObjWidth) / (sorted.length - 1);
        let x = sorted[0]!.left;
        for (const b of sorted) {
          const dx = x - b.left;
          b.obj.set('left', (b.obj.left ?? 0) + dx / zoom);
          b.obj.setCoords();
          x += b.width + gap;
        }
        break;
      }
      case 'distributeV': {
        if (objects.length < 3) break;
        const sorted = [...bounds].sort((a, b) => a.top - b.top);
        const totalSpan = sorted[sorted.length - 1]!.top + sorted[sorted.length - 1]!.height - sorted[0]!.top;
        const totalObjHeight = sorted.reduce((s, b) => s + b.height, 0);
        const gap = (totalSpan - totalObjHeight) / (sorted.length - 1);
        let y = sorted[0]!.top;
        for (const b of sorted) {
          const dy = y - b.top;
          b.obj.set('top', (b.obj.top ?? 0) + dy / zoom);
          b.obj.setCoords();
          y += b.height + gap;
        }
        break;
      }
    }

    canvas.requestRenderAll();
  }

  function changeShapeType(newType: ShapeSubType) {
    if (isReadonly.value) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const active = canvas.getActiveObject();
    if (!active) return;

    const shapeTool = toolManager.getTool(ToolType.Shape) as ShapeTool | undefined;
    if (!shapeTool) return;

    const shapeChild = ShapeTool.getShapeChild(active);
    const existingText = ShapeTool.getTextChild(active)?.text ?? '';

    const props = {
      fill: shapeChild.fill,
      stroke: shapeChild.stroke,
      strokeWidth: shapeChild.strokeWidth,
      strokeDashArray: shapeChild.strokeDashArray,
      opacity: active.opacity,
      angle: active.angle,
      selectable: true,
      evented: true,
    };
    const w = active.getScaledWidth?.() ?? (active as any).width ?? 120;
    const h = active.getScaledHeight?.() ?? (active as any).height ?? 100;
    const l = active.left ?? 0;
    const t = active.top ?? 0;

    const linkedConnectors = connectorLinks.filter(
      (link) => link.source === active || link.target === active,
    );

    cleaningConnectors = true;
    canvas.remove(active);
    cleaningConnectors = false;

    shapeTool.setShapeType(newType);
    const newShape = shapeTool.createShapeWithProps(l, t, w, h, props, existingText);
    if (newShape) {
      canvas.add(newShape);
      canvas.setActiveObject(newShape);

      for (const link of linkedConnectors) {
        if (link.source === active) link.source = newShape;
        if (link.target === active) link.target = newShape;
        updateConnectorGeometry(link);
      }

      canvas.requestRenderAll();
    }
    currentShapeSubType.value = newType;
  }

  function setStrokeDash(dash: number[] | null) {
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const objects = canvas.getActiveObjects();
    for (const obj of objects) {
      const target = ShapeTool.getShapeChild(obj);
      target.set('strokeDashArray', dash && dash.length > 0 ? [...dash] : undefined);
    }
    canvas.requestRenderAll();
  }

  let copiedStyle: Record<string, any> | null = null;

  function copyStyle() {
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const active = canvas.getActiveObject();
    if (!active) return;
    const shapeChild = ShapeTool.getShapeChild(active);
    copiedStyle = {
      fill: shapeChild.fill,
      stroke: shapeChild.stroke,
      strokeWidth: shapeChild.strokeWidth,
      strokeDashArray: shapeChild.strokeDashArray,
      opacity: active.opacity,
    };
  }

  function pasteStyle() {
    if (!copiedStyle) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const objects = canvas.getActiveObjects();
    for (const obj of objects) {
      const target = ShapeTool.getShapeChild(obj);
      const { opacity, ...shapeProps } = copiedStyle;
      target.set(shapeProps);
      if (opacity !== undefined) obj.set('opacity', opacity);
    }
    canvas.requestRenderAll();
  }

  function hasCopiedStyle() {
    return copiedStyle !== null;
  }

  async function copyAsImage() {
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const active = canvas.getActiveObject();
    if (!active) return;

    const bound = active.getBoundingRect();
    const zoom = canvas.getZoom();
    const vpt = canvas.viewportTransform;
    if (!vpt) return;

    const left = (bound.left - vpt[4]) / zoom;
    const top = (bound.top - vpt[5]) / zoom;
    const width = bound.width / zoom;
    const height = bound.height / zoom;

    try {
      const dataUrl = canvas.toDataURL({
        format: 'png',
        quality: 1,
        multiplier: 2,
        left,
        top,
        width,
        height,
      });
      const res = await fetch(dataUrl);
      const blob = await res.blob();
      await navigator.clipboard.write([
        new ClipboardItem({ 'image/png': blob }),
      ]);
      ElMessage.success($t('whiteboard.menu.copiedToClipboard'));
    } catch {
      ElMessage.warning($t('whiteboard.menu.copyFailed'));
    }
  }

  function rotateSelected(angle: number) {
    if (isReadonly.value) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const active = canvas.getActiveObject();
    if (!active) return;
    active.rotate((active.angle ?? 0) + angle);
    active.setCoords();
    canvas.requestRenderAll();
  }

  function selectAll() {
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const objects = canvas.getObjects().filter((obj) => {
      if ((obj as any).isPortIndicator) return false;
      if ((obj as any).isConnectorLabel) return false;
      if (!obj.selectable) return false;
      return true;
    });
    if (objects.length === 0) return;
    canvas.discardActiveObject();
    const selection = new fabric.ActiveSelection(objects, { canvas });
    canvas.setActiveObject(selection);
    canvas.requestRenderAll();
  }

  function zoomIn() {
    canvasManager.zoomIn();
    viewport.value = canvasManager.getViewport();
  }

  function zoomOut() {
    canvasManager.zoomOut();
    viewport.value = canvasManager.getViewport();
  }

  function zoomToFit() {
    canvasManager.zoomToFit();
    viewport.value = canvasManager.getViewport();
  }

  function resetZoom() {
    canvasManager.resetZoom();
    viewport.value = canvasManager.getViewport();
  }

  function toJSON(): WhiteboardData {
    return {
      version: WHITEBOARD_VERSION,
      viewport: viewport.value,
      background: {
        type: backgroundType.value,
        color: backgroundSolidColor.value,
      },
      objects: canvasManager.toJSON().objects || [],
      thumbnail: canvasManager.toDataURL({ format: 'png', quality: 0.6 }),
    };
  }

  async function loadFromJSON(data: WhiteboardData) {
    if (!data) return;
    if (data.viewport) {
      viewport.value = data.viewport;
    }
    if (data.background) {
      backgroundType.value = data.background.type;
      backgroundSolidColor.value = data.background.color;
      canvasManager.setBackground(
        data.background.type,
        data.background.color,
      );
    }
    if (data.objects) {
      await canvasManager.loadFromJSON({ objects: data.objects });
    }
    if (data.viewport) {
      canvasManager.setViewport(data.viewport);
    }
    rebuildConnectorLinks();
    syncConnectorLabelBackgroundColors();
    historyManager.resetBaseline();
  }

  function getObjBounds(obj: fabric.FabricObject) {
    const c = obj.getCenterPoint();
    const w = (obj.width ?? 0) * (obj.scaleX ?? 1);
    const h = (obj.height ?? 0) * (obj.scaleY ?? 1);
    return { cx: c.x, cy: c.y, hw: w / 2, hh: h / 2 };
  }

  function edgePoint(
    b: { cx: number; cy: number; hw: number; hh: number },
    dx: number,
    dy: number,
  ): { x: number; y: number } {
    const absDx = Math.abs(dx);
    const absDy = Math.abs(dy);
    if (absDx === 0 && absDy === 0) return { x: b.cx, y: b.cy };
    if (absDx * b.hh > absDy * b.hw) {
      return { x: b.cx + (dx > 0 ? b.hw : -b.hw), y: b.cy + dy * b.hw / absDx };
    }
    return { x: b.cx + dx * b.hh / absDy, y: b.cy + (dy > 0 ? b.hh : -b.hh) };
  }

  function computeOrthogonalRoute(
    source: fabric.FabricObject,
    target: fabric.FabricObject,
  ): { x: number; y: number }[] {
    const s = getObjBounds(source);
    const t = getObjBounds(target);
    const dx = t.cx - s.cx;
    const dy = t.cy - s.cy;
    const absDx = Math.abs(dx);
    const absDy = Math.abs(dy);

    if (absDx >= absDy) {
      const exitX = s.cx + (dx > 0 ? s.hw : -s.hw);
      const entryX = t.cx + (dx > 0 ? -t.hw : t.hw);
      const midX = (exitX + entryX) / 2;
      if (Math.abs(s.cy - t.cy) < 1) {
        return [{ x: exitX, y: s.cy }, { x: entryX, y: t.cy }];
      }
      return [
        { x: exitX, y: s.cy },
        { x: midX, y: s.cy },
        { x: midX, y: t.cy },
        { x: entryX, y: t.cy },
      ];
    }
    const exitY = s.cy + (dy > 0 ? s.hh : -s.hh);
    const entryY = t.cy + (dy > 0 ? -t.hh : t.hh);
    const midY = (exitY + entryY) / 2;
    if (Math.abs(s.cx - t.cx) < 1) {
      return [{ x: s.cx, y: exitY }, { x: t.cx, y: entryY }];
    }
    return [
      { x: s.cx, y: exitY },
      { x: s.cx, y: midY },
      { x: t.cx, y: midY },
      { x: t.cx, y: entryY },
    ];
  }

  function computeStraightRoute(
    source: fabric.FabricObject,
    target: fabric.FabricObject,
  ): { x: number; y: number }[] {
    const s = getObjBounds(source);
    const t = getObjBounds(target);
    const dx = t.cx - s.cx;
    const dy = t.cy - s.cy;
    return [edgePoint(s, dx, dy), edgePoint(t, -dx, -dy)];
  }

  function computeRoute(
    source: fabric.FabricObject,
    target: fabric.FabricObject,
    routeType: ConnectorRouteType,
  ): { x: number; y: number }[] {
    return routeType === 'straight'
      ? computeStraightRoute(source, target)
      : computeOrthogonalRoute(source, target);
  }

  function appendArrowMarker(d: string, tip: { x: number; y: number }, prev: { x: number; y: number }): string {
    const HL = 10;
    const angle = Math.atan2(tip.y - prev.y, tip.x - prev.x);
    const a1x = tip.x - HL * Math.cos(angle - Math.PI / 6);
    const a1y = tip.y - HL * Math.sin(angle - Math.PI / 6);
    const a2x = tip.x - HL * Math.cos(angle + Math.PI / 6);
    const a2y = tip.y - HL * Math.sin(angle + Math.PI / 6);
    return `${d} M ${a1x} ${a1y} L ${tip.x} ${tip.y} L ${a2x} ${a2y}`;
  }

  function buildConnectorPathStr(
    points: { x: number; y: number }[],
    startStyle: EndpointStyle = 'none',
    endStyle: EndpointStyle = 'arrow',
  ): string {
    if (points.length < 2) return '';
    let d = `M ${points[0]!.x} ${points[0]!.y}`;
    for (let i = 1; i < points.length; i++) {
      d += ` L ${points[i]!.x} ${points[i]!.y}`;
    }
    if (endStyle === 'arrow') {
      d = appendArrowMarker(d, points[points.length - 1]!, points[points.length - 2]!);
    }
    if (startStyle === 'arrow') {
      d = appendArrowMarker(d, points[0]!, points[1]!);
    }
    return d;
  }

  function createConnectorPath(
    points: { x: number; y: number }[],
    startStyle: EndpointStyle = 'none',
    endStyle: EndpointStyle = 'arrow',
  ): fabric.Path {
    const d = buildConnectorPathStr(points, startStyle, endStyle);
    const p = new fabric.Path(d, {
      stroke: strokeColor.value,
      strokeWidth: 2,
      strokeLineCap: 'round',
      strokeLineJoin: 'round',
      fill: 'transparent',
      selectable: true,
      evented: true,
      objectCaching: false,
      lockMovementX: true,
      lockMovementY: true,
      hasControls: false,
      hasBorders: false,
      perPixelTargetFind: true,
      strokeUniform: true,
      padding: 8,
    });
    (p as any).isDynamicConnector = true;
    return p;
  }

  function updateConnectorGeometry(link: ConnectorLink, preserveSelection = false) {
    const canvas = canvasManager.canvas;
    if (!canvas) return;
    const points = computeRoute(link.source, link.target, link.routeType);
    const oldPath = link.path;
    const wasSelected = canvas.getActiveObject() === oldPath;

    const prevStroke = oldPath.stroke;
    const prevStrokeWidth = oldPath.strokeWidth;
    const prevDash = oldPath.strokeDashArray;
    const prevOpacity = oldPath.opacity;

    const newPath = createConnectorPath(points, link.startStyle, link.endStyle);
    newPath.set({ stroke: prevStroke, strokeWidth: prevStrokeWidth, strokeDashArray: prevDash, opacity: prevOpacity });
    copyConnectorPathMetadata(oldPath, newPath);

    cleaningConnectors = true;
    canvas.remove(oldPath);
    cleaningConnectors = false;

    canvas.add(newPath);
    canvas.sendObjectToBack(newPath);
    link.path = newPath;

    if (preserveSelection && wasSelected) {
      canvas.setActiveObject(newPath);
    }

    if (link.label) {
      const mid = getConnectorMidpoint(link);
      link.label.set({ left: mid.x, top: mid.y });
      link.label.setCoords();
    }
  }

  function findConnectorLink(pathObj: fabric.FabricObject): ConnectorLink | undefined {
    return connectorLinks.find(link => link.path === pathObj);
  }

  function updateConnectorProp(
    pathObj: fabric.FabricObject,
    props: {
      startStyle?: EndpointStyle;
      endStyle?: EndpointStyle;
      routeType?: ConnectorRouteType;
      stroke?: string;
      strokeWidth?: number;
      strokeDashArray?: number[] | undefined;
      opacity?: number;
    },
  ): fabric.Path | null {
    const link = findConnectorLink(pathObj);
    if (!link) return null;

    const needsRebuild = props.startStyle !== undefined
      || props.endStyle !== undefined
      || props.routeType !== undefined;

    if (props.startStyle !== undefined) link.startStyle = props.startStyle;
    if (props.endStyle !== undefined) link.endStyle = props.endStyle;
    if (props.routeType !== undefined) link.routeType = props.routeType;

    if (needsRebuild) {
      if (props.stroke !== undefined) link.path.set('stroke', props.stroke);
      if (props.strokeWidth !== undefined) link.path.set('strokeWidth', props.strokeWidth);
      if ('strokeDashArray' in props) link.path.set('strokeDashArray', props.strokeDashArray);
      if (props.opacity !== undefined) link.path.set('opacity', props.opacity);
      updateConnectorGeometry(link, true);
    } else {
      if (props.stroke !== undefined) link.path.set('stroke', props.stroke);
      if (props.strokeWidth !== undefined) link.path.set('strokeWidth', props.strokeWidth);
      if ('strokeDashArray' in props) link.path.set('strokeDashArray', props.strokeDashArray);
      if (props.opacity !== undefined) link.path.set('opacity', props.opacity);
      link.path.setCoords();
    }

    canvasManager.canvas?.requestRenderAll();
    return link.path;
  }

  function swapConnectorDirection(pathObj: fabric.FabricObject): fabric.Path | null {
    const link = findConnectorLink(pathObj);
    if (!link) return null;
    [link.source, link.target] = [link.target, link.source];
    [link.startStyle, link.endStyle] = [link.endStyle, link.startStyle];
    const pa = link.path as any;
    if (pa.connectorSourceId && pa.connectorTargetId) {
      const x = pa.connectorSourceId;
      pa.connectorSourceId = pa.connectorTargetId;
      pa.connectorTargetId = x;
    }
    updateConnectorGeometry(link, true);
    canvasManager.canvas?.requestRenderAll();
    return link.path;
  }

  function getAffectedObjects(target: fabric.FabricObject): fabric.FabricObject[] {
    if (target instanceof fabric.ActiveSelection) {
      return target.getObjects();
    }
    return [target];
  }

  function onObjectMovingUpdateConnectors(e: any) {
    const movedObj = e.target;
    if (!movedObj) return;
    const affected = getAffectedObjects(movedObj);
    let updated = false;
    for (const link of connectorLinks) {
      if (affected.includes(link.source) || affected.includes(link.target)) {
        updateConnectorGeometry(link);
        updated = true;
      }
    }
    if (updated) {
      canvasManager.canvas?.requestRenderAll();
    }
  }

  let cleaningConnectors = false;

  function onObjectRemovedCleanConnectors(e: any) {
    if (cleaningConnectors) return;
    const removed = e.target;
    if (!removed) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;

    cleaningConnectors = true;
    try {
      for (let i = connectorLinks.length - 1; i >= 0; i--) {
        const link = connectorLinks[i]!;
        if (link.label === removed) {
          link.label = undefined;
          continue;
        }
        if (link.source === removed || link.target === removed || link.path === removed) {
          if (link.path !== removed) canvas.remove(link.path);
          if (link.label) canvas.remove(link.label);
          connectorLinks.splice(i, 1);
        }
      }
    } finally {
      cleaningConnectors = false;
    }
  }

  type Direction = 'top' | 'right' | 'bottom' | 'left';

  function addConnectedShape(
    sourceObj: fabric.FabricObject,
    direction: Direction,
    subType: ShapeSubType,
  ) {
    if (isReadonly.value) return;
    const canvas = canvasManager.canvas;
    if (!canvas) return;

    const shapeTool = toolManager.getTool(ToolType.Shape) as ShapeTool | undefined;
    if (!shapeTool) return;

    const bound = sourceObj.getBoundingRect();
    const zoom = canvas.getZoom();
    const vpt = canvas.viewportTransform;
    if (!vpt) return;

    const srcLeft = (bound.left - vpt[4]) / zoom;
    const srcTop = (bound.top - vpt[5]) / zoom;
    const srcW = bound.width / zoom;
    const srcH = bound.height / zoom;
    const srcCX = srcLeft + srcW / 2;
    const srcCY = srcTop + srcH / 2;

    const GAP = 80;
    const newW = Math.max(srcW, 60);
    const newH = Math.max(srcH, 40);

    let newCX: number;
    let newCY: number;

    switch (direction) {
      case 'top':
        newCX = srcCX;
        newCY = srcCY - srcH / 2 - GAP - newH / 2;
        break;
      case 'bottom':
        newCX = srcCX;
        newCY = srcCY + srcH / 2 + GAP + newH / 2;
        break;
      case 'left':
        newCX = srcCX - srcW / 2 - GAP - newW / 2;
        newCY = srcCY;
        break;
      case 'right':
      default:
        newCX = srcCX + srcW / 2 + GAP + newW / 2;
        newCY = srcCY;
        break;
    }

    const prevType = shapeTool.shapeType;
    shapeTool.setShapeType(subType);
    const newShape = shapeTool.createShapeWithProps(
      newCX - newW / 2, newCY - newH / 2, newW, newH,
      { fill: fillColor.value, stroke: strokeColor.value, strokeWidth: strokeWidth.value },
    );
    shapeTool.setShapeType(prevType);
    if (!newShape) return;
    newShape.set({ selectable: true, evented: true });
    canvas.add(newShape);
    newShape.setCoords();

    ensureWbId(sourceObj);
    ensureWbId(newShape);
    const linkId = crypto.randomUUID();
    const routePoints = computeOrthogonalRoute(sourceObj, newShape);
    const connPath = createConnectorPath(routePoints, 'none', 'arrow');
    const cp = connPath as any;
    cp.connectorLinkId = linkId;
    cp.connectorSourceId = (sourceObj as any).wbId;
    cp.connectorTargetId = (newShape as any).wbId;
    cp.connectorRouteType = 'orthogonal';
    cp.connectorStartStyle = 'none';
    cp.connectorEndStyle = 'arrow';
    canvas.add(connPath);
    canvas.sendObjectToBack(connPath);

    connectorLinks.push({
      source: sourceObj,
      target: newShape,
      path: connPath,
      startStyle: 'none',
      endStyle: 'arrow',
      routeType: 'orthogonal',
    });

    canvas.setActiveObject(newShape);
    canvas.requestRenderAll();

    return newShape;
  }

  function getCanvas() {
    return canvasManager.canvas;
  }

  function getThumbnail(): string {
    return canvasManager.toDataURL({ format: 'png', quality: 0.6 });
  }

  function exportPNG() {
    exportManager.exportPNG();
  }

  function exportSVG() {
    exportManager.exportSVG();
  }

  function exportJSON() {
    exportManager.exportJSON();
  }

  function destroy() {
    isCanvasReady.value = false;
    shortcutManager.destroy();
    snapManager.destroy();
    clipboardManager.destroy();
    exportManager.destroy();
    historyManager.destroy();
    toolManager.destroy();
    canvasManager.destroy();
  }

  return {
    canvasManager,
    toolManager,
    historyManager,
    clipboardManager,
    snapManager,
    exportManager,
    canUndo,
    canRedo,
    undo,
    redo,
    exportPNG,
    exportSVG,
    exportJSON,
    currentTool,
    currentShapeSubType,
    currentConnectorSubType,
    viewport,
    fillColor,
    strokeColor,
    strokeWidth,
    backgroundType,
    backgroundSolidColor,
    selectedObjectCount,
    selectionVersion,
    isReadonly,
    isCanvasReady,
    initCanvas,
    setTool,
    setShapeSubType,
    setConnectorSubType,
    connectObjects,
    placeShapeOnCanvas,
    startDragPreview,
    updateDragPreview,
    finalizeDragPreview,
    cancelDragPreview,
    isPointInCanvas,
    setFillColor,
    setStrokeColor,
    setStrokeWidth,
    setBackground,
    getCanvasSolidBackgroundColor,
    syncConnectorLabelBackgroundColors,
    changeShapeType,
    setStrokeDash,
    copyStyle,
    pasteStyle,
    hasCopiedStyle,
    deleteSelected,
    groupSelected,
    ungroupSelected,
    flipSelected,
    alignObjects,
    copyAsImage,
    rotateSelected,
    addConnectedShape,
    findConnectorLink,
    updateConnectorProp,
    swapConnectorDirection,
    screenToCanvasPos,
    selectAll,
    zoomIn,
    zoomOut,
    zoomToFit,
    resetZoom,
    toJSON,
    loadFromJSON,
    getCanvas,
    getThumbnail,
    destroy,
  };
});
