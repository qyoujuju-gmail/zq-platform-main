/** JSON 可视化节点类型 */
export type JsonVisualValueType =
  | 'array'
  | 'boolean'
  | 'null'
  | 'number'
  | 'object'
  | 'string';

/** 树形编辑节点（任意嵌套 JSON） */
export interface JsonVisualTreeNode {
  id: string;
  /** object 属性名；array 元素无 key */
  key?: string;
  type: JsonVisualValueType;
  /** 原始类型的值 */
  value?: boolean | null | number | string;
  children?: JsonVisualTreeNode[];
}

export type JsonVisualEditMode = 'json' | 'visual';

export interface JsonVisualEditorProps {
  /** 任意 JSON 值 */
  modelValue?: unknown;
  /** 编辑器高度（JSON 模式） */
  height?: number | string;
  /** 最小高度（JSON 模式） */
  minHeight?: number | string;
  /** 默认编辑模式 */
  defaultMode?: JsonVisualEditMode;
  /** 是否只读 */
  readonly?: boolean;
  /** 是否禁用 */
  disabled?: boolean;
  /** JSON 模式占位符 */
  placeholder?: string;
  /**
   * 根节点是否固定为 object
   * @default false
   */
  rootAsObject?: boolean;
  /**
   * 可视化区域最大高度
   * @default '480px'
   */
  visualMaxHeight?: number | string;
}

export interface JsonVisualEditorEmits {
  (e: 'update:modelValue', value: unknown): void;
  (e: 'change', value: unknown): void;
  (e: 'valid'): void;
  (e: 'invalid', error: string): void;
  (e: 'blur'): void;
}

export interface JsonVisualEditorDialogProps {
  modelValue: boolean;
  /** 正在编辑的 JSON 值 */
  value?: unknown;
  title?: string;
  width?: number | string;
  height?: number | string;
  minHeight?: number | string;
  readonly?: boolean;
  rootAsObject?: boolean;
  defaultMode?: JsonVisualEditMode;
}

export interface JsonVisualEditorDialogEmits {
  (e: 'update:modelValue', value: boolean): void;
  (e: 'update:value', value: unknown): void;
  (e: 'confirm', value: unknown): void;
  (e: 'cancel'): void;
}
