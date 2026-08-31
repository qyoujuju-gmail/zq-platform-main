import { BackgroundType, ShapeSubType, ToolType } from './types';

export const WHITEBOARD_VERSION = '1.0.0';

export const MIN_ZOOM = 0.1;
export const MAX_ZOOM = 5;
export const ZOOM_STEP = 0.1;
export const DEFAULT_ZOOM = 1;

export const SNAP_THRESHOLD = 5;

export const HISTORY_MAX_STEPS = 50;

export const DEFAULT_STROKE_COLOR = '#1e1e1e';
export const DEFAULT_FILL_COLOR = 'transparent';
export const DEFAULT_STROKE_WIDTH = 2;
export const DEFAULT_FONT_SIZE = 16;
export const DEFAULT_FONT_FAMILY = 'Inter, sans-serif';

export const STICKY_NOTE_COLORS = [
  '#FEF3C7',
  '#DBEAFE',
  '#D1FAE5',
  '#FCE7F3',
  '#E9D5FF',
  '#FED7AA',
  '#CFFAFE',
  '#FEE2E2',
];

export const PRESET_COLORS = [
  '#1e1e1e',
  '#e03131',
  '#2f9e44',
  '#1971c2',
  '#f08c00',
  '#6741d9',
  '#0c8599',
  '#e8590c',
  '#ffffff',
  '#868e96',
  '#fa5252',
  '#40c057',
  '#339af0',
  '#fd7e14',
  '#845ef7',
  '#22b8cf',
];

export const STROKE_WIDTHS = [1, 2, 3, 4, 6, 8];

export const TOOL_CONFIG: Record<
  ToolType,
  { icon: string; label: string; shortcut?: string }
> = {
  [ToolType.Select]: {
    icon: 'MousePointer2',
    label: 'whiteboard.tool.select',
    shortcut: 'V',
  },
  [ToolType.Hand]: {
    icon: 'Hand',
    label: 'whiteboard.tool.hand',
    shortcut: 'H',
  },
  [ToolType.Pen]: {
    icon: 'Pen',
    label: 'whiteboard.tool.pen',
    shortcut: 'P',
  },
  [ToolType.Highlighter]: {
    icon: 'Highlighter',
    label: 'whiteboard.tool.highlighter',
  },
  [ToolType.Eraser]: {
    icon: 'Eraser',
    label: 'whiteboard.tool.eraser',
    shortcut: 'E',
  },
  [ToolType.Shape]: {
    icon: 'Square',
    label: 'whiteboard.tool.shape',
    shortcut: 'R',
  },
  [ToolType.Line]: {
    icon: 'Minus',
    label: 'whiteboard.tool.line',
  },
  [ToolType.Arrow]: {
    icon: 'ArrowRight',
    label: 'whiteboard.tool.arrow',
  },
  [ToolType.Connector]: {
    icon: 'Spline',
    label: 'whiteboard.tool.connector',
  },
  [ToolType.Text]: {
    icon: 'Type',
    label: 'whiteboard.tool.text',
    shortcut: 'T',
  },
  [ToolType.StickyNote]: {
    icon: 'StickyNote',
    label: 'whiteboard.tool.stickyNote',
    shortcut: 'S',
  },
  [ToolType.Image]: {
    icon: 'Image',
    label: 'whiteboard.tool.image',
  },
  [ToolType.Frame]: {
    icon: 'Frame',
    label: 'whiteboard.tool.frame',
    shortcut: 'F',
  },
  [ToolType.Laser]: {
    icon: 'Presentation',
    label: 'whiteboard.tool.laser',
  },
};

export const SHAPE_SUB_TYPES: Record<
  ShapeSubType,
  { icon: string; label: string }
> = {
  [ShapeSubType.Rect]: { icon: 'Square', label: 'whiteboard.shape.rect' },
  [ShapeSubType.RoundedRect]: { icon: 'RectangleHorizontal', label: 'whiteboard.shape.roundedRect' },
  [ShapeSubType.Circle]: { icon: 'Circle', label: 'whiteboard.shape.circle' },
  [ShapeSubType.Diamond]: { icon: 'Diamond', label: 'whiteboard.shape.diamond' },
  [ShapeSubType.Triangle]: { icon: 'Triangle', label: 'whiteboard.shape.triangle' },
  [ShapeSubType.Star]: { icon: 'Star', label: 'whiteboard.shape.star' },
  [ShapeSubType.Hexagon]: { icon: 'Hexagon', label: 'whiteboard.shape.hexagon' },
  [ShapeSubType.Pentagon]: { icon: 'Pentagon', label: 'whiteboard.shape.pentagon' },
  [ShapeSubType.Octagon]: { icon: 'Octagon', label: 'whiteboard.shape.octagon' },
  [ShapeSubType.Parallelogram]: { icon: 'Parentheses', label: 'whiteboard.shape.parallelogram' },
  [ShapeSubType.Cylinder]: { icon: 'Cylinder', label: 'whiteboard.shape.cylinder' },
  [ShapeSubType.ArrowRight]: { icon: 'ArrowBigRight', label: 'whiteboard.shape.arrowRight' },
  [ShapeSubType.ArrowUp]: { icon: 'ArrowBigUp', label: 'whiteboard.shape.arrowUp' },
  [ShapeSubType.Heart]: { icon: 'Heart', label: 'whiteboard.shape.heart' },
  [ShapeSubType.Cloud]: { icon: 'Cloud', label: 'whiteboard.shape.cloud' },
  [ShapeSubType.ChatBubble]: { icon: 'MessageCircle', label: 'whiteboard.shape.chatBubble' },
};

export const DEFAULT_BACKGROUND = {
  type: BackgroundType.Dots,
  color: '#f8f9fa',
};

export const FONT_SIZES = [12, 14, 18, 24, 36, 48, 72, 96];

export const TOOLBAR_FILL_COLORS = [
  'transparent',
  '#ffffff', '#f5f5f5', '#e8dff5', '#dbeafe', '#d1fae5', '#fef3c7', '#fed7aa', '#fce7f3',
  '#000000', '#374151', '#9ca3af', '#8b5cf6', '#3b82f6', '#1e40af', '#16a34a', '#ca8a04', '#dc2626',
];

export const STROKE_DASH_OPTIONS: Array<{ key: string; dash: number[] | null }> = [
  { key: 'none', dash: null },
  { key: 'solid', dash: [] },
  { key: 'dashed', dash: [8, 4] },
  { key: 'dotted', dash: [2, 2] },
];

export const STROKE_WIDTH_PRESETS = [1, 2, 4, 6];

export const SHAPE_TEXT_PADDING = 8;
export const SHAPE_TEXT_FONT_SIZE = 14;

/** 连线标签单行展示的上限宽度；超出则换行，避免背景无限拉长 */
export const CONNECTOR_LABEL_MAX_WIDTH = 240;
/** 测量「自然单行宽度」时使用的临时宽度（需明显大于 MAX） */
export const CONNECTOR_LABEL_MEASURE_WIDTH = 10000;

/**
 * Fabric canvas.toObject / loadFromJSON 需显式包含的自定义字段。
 * 含连线两端 wbId、关联元数据，否则保存后 connectorLinks 无法重建。
 */
export const WHITEBOARD_SERIALIZE_PROPS = [
  'shapeSubType',
  'isDynamicConnector',
  'isConnectorLabel',
  'wbId',
  'connectorLinkId',
  'connectorSourceId',
  'connectorTargetId',
  'connectorRouteType',
  'connectorStartStyle',
  'connectorEndStyle',
] as const;

function svgCursor(svg: string, x: number, y: number): string {
  const encoded = svg
    .replace(/</g, '%3C')
    .replace(/>/g, '%3E')
    .replace(/#/g, '%23');
  return `url("data:image/svg+xml,${encoded}") ${x} ${y}, auto`;
}

export const PEN_CURSOR = svgCursor(
  `<svg xmlns='http://www.w3.org/2000/svg' width='32' height='32' viewBox='0 0 24 24' fill='none'>`
  + `<path d='M17 3a2.85 2.85 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z' stroke='white' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='m15 5 4 4' stroke='white' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='M17 3a2.85 2.85 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z' stroke='#1e1e1e' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='m15 5 4 4' stroke='#1e1e1e' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/>`
  + `</svg>`,
  3, 29,
);

export const HIGHLIGHTER_CURSOR = svgCursor(
  `<svg xmlns='http://www.w3.org/2000/svg' width='32' height='32' viewBox='0 0 24 24' fill='none'>`
  + `<path d='m9 11-6 6v3h9l3-3' stroke='white' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='m22 12-4.6 4.6a2 2 0 0 1-2.8 0l-5.2-5.2a2 2 0 0 1 0-2.8L14 4' stroke='white' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='m9 11-6 6v3h9l3-3' stroke='#1e1e1e' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='m22 12-4.6 4.6a2 2 0 0 1-2.8 0l-5.2-5.2a2 2 0 0 1 0-2.8L14 4' stroke='#1e1e1e' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/>`
  + `</svg>`,
  3, 29,
);

export const ERASER_CURSOR = svgCursor(
  `<svg xmlns='http://www.w3.org/2000/svg' width='32' height='32' viewBox='0 0 24 24' fill='none'>`
  + `<path d='m7 21-4.3-4.3c-1-1-1-2.5 0-3.4l9.6-9.6c1-1 2.5-1 3.4 0l5.6 5.6c1 1 1 2.5 0 3.4L13 21' stroke='white' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='M22 21H7' stroke='white' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='m5 11 9 9' stroke='white' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='m7 21-4.3-4.3c-1-1-1-2.5 0-3.4l9.6-9.6c1-1 2.5-1 3.4 0l5.6 5.6c1 1 1 2.5 0 3.4L13 21' stroke='#1e1e1e' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='M22 21H7' stroke='#1e1e1e' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/>`
  + `<path d='m5 11 9 9' stroke='#1e1e1e' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/>`
  + `</svg>`,
  9, 28,
);
