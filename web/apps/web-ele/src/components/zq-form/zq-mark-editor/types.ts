export interface ZqMarkEditorFormProps {
  modelValue?: string;
  placeholder?: string;
  disabled?: boolean;
  readonly?: boolean;
  minHeight?: number | string;
  width?: number | string;
  /** 导出文件名前缀（PDF/HTML/Word 等） */
  documentTitle?: string;
  /** 是否显示顶栏工具栏（大纲 / 撤销 / 导出等菜单） */
  showToolbar?: boolean;
  /** 与 showToolbar 同步；显式 false 时隐藏顶栏 */
  showChromeBar?: boolean;
  showExport?: boolean;
  showSourceToggle?: boolean;
  showOutline?: boolean;
  /** 默认是否展开大纲 */
  outlineDefaultVisible?: boolean;
  /** 大纲默认位置：left | right */
  outlineDefaultPosition?: 'left' | 'right';
}

export interface ZqMarkEditorFormEmits {
  (e: 'update:modelValue', value: string): void;
  (e: 'change', value: string): void;
}
