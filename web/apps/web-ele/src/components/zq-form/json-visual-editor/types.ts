import type {
  JsonVisualEditMode,
  JsonVisualEditorEmits,
} from '#/components/json-visual-editor';

export type { JsonVisualEditMode };

/** 表单内展示方式：内联编辑 / 弹窗编辑 */
export type FormJsonVisualDisplayMode = 'dialog' | 'inline';

export interface FormJsonVisualEditorProps {
  modelValue?: unknown;
  height?: number | string;
  minHeight?: number | string;
  defaultMode?: JsonVisualEditMode;
  /**
   * 展示模式
   * - dialog: 表单内展示摘要，点击后弹窗编辑（默认）
   * - inline: 表单内直接编辑
   * @default 'dialog'
   */
  displayMode?: FormJsonVisualDisplayMode;
  rootAsObject?: boolean;
  visualMaxHeight?: number | string;
  placeholder?: string;
  readonly?: boolean;
  disabled?: boolean;
  /** 弹窗标题（仅 displayMode=dialog） */
  dialogTitle?: string;
  /** 弹窗宽度（仅 displayMode=dialog） */
  dialogWidth?: number | string;
}

export type FormJsonVisualEditorEmits = JsonVisualEditorEmits;
