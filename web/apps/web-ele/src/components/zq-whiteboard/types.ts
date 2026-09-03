import type { Canvas as FabricCanvas } from 'fabric';

export enum ToolType {
  Select = 'select',
  Hand = 'hand',
  Pen = 'pen',
  Highlighter = 'highlighter',
  Eraser = 'eraser',
  Shape = 'shape',
  Line = 'line',
  Arrow = 'arrow',
  Connector = 'connector',
  Text = 'text',
  StickyNote = 'stickyNote',
  Image = 'image',
  Frame = 'frame',
  Laser = 'laser',
}

export enum ShapeSubType {
  Rect = 'rect',
  RoundedRect = 'roundedRect',
  Circle = 'circle',
  Diamond = 'diamond',
  Triangle = 'triangle',
  Star = 'star',
  Hexagon = 'hexagon',
  Pentagon = 'pentagon',
  Octagon = 'octagon',
  Parallelogram = 'parallelogram',
  Cylinder = 'cylinder',
  ArrowRight = 'arrowRight',
  ArrowUp = 'arrowUp',
  Heart = 'heart',
  Cloud = 'cloud',
  ChatBubble = 'chatBubble',
}

export enum BackgroundType {
  None = 'none',
  Dots = 'dots',
  Lines = 'lines',
  Grid = 'grid',
}

export interface ViewportState {
  x: number;
  y: number;
  zoom: number;
}

export interface WhiteboardData {
  version: string;
  viewport: ViewportState;
  background: {
    type: BackgroundType;
    color: string;
  };
  objects: any[];
  thumbnail?: string;
}

export interface ToolContext {
  canvas: FabricCanvas;
  store: any;
}

export interface BaseTool {
  name: ToolType;
  cursor: string;
  activate(ctx: ToolContext): void;
  deactivate(ctx: ToolContext): void;
  onMouseDown?(ctx: ToolContext, e: any): void;
  onMouseMove?(ctx: ToolContext, e: any): void;
  onMouseUp?(ctx: ToolContext, e: any): void;
  onKeyDown?(ctx: ToolContext, e: KeyboardEvent): void;
}

export type EndpointStyle = 'none' | 'arrow';
export type ConnectorRouteType = 'orthogonal' | 'straight';

export enum ConnectorSubType {
  StraightLine = 'straightLine',
  StraightArrow = 'straightArrow',
  ElbowConnector = 'elbowConnector',
}

export interface WhiteboardProps {
  modelValue?: WhiteboardData;
  readonly?: boolean;
  width?: number | string;
  height?: number | string;
}

export interface WhiteboardEmits {
  (e: 'update:modelValue', data: WhiteboardData): void;
  (e: 'change', data: WhiteboardData): void;
  (e: 'save', data: WhiteboardData): void;
}
