import type { CodeLanguage } from '#/components/zq-form/code-editor/types';

export interface JsonCodeEditorProps {
  /** 字符串内容 */
  modelValue?: string;
  /** 编辑模式：json 启用 JSON 校验，text 为纯文本（Raw） */
  mode?: 'json' | 'text';
  /** 语言类型，未指定时 json 模式为 json，text 模式无语法高亮 */
  language?: CodeLanguage | string;
  /** 编辑器高度 */
  height?: number | string;
  /** 最小高度 */
  minHeight?: number | string;
  /** 最大高度 */
  maxHeight?: number | string;
  /** 占位符 */
  placeholder?: string;
  /** 是否只读 */
  readonly?: boolean;
  /** 是否禁用 */
  disabled?: boolean;
  /** 是否显示 JSON 校验错误（仅 json 模式有效） */
  showValidation?: boolean;
  /** 是否自动换行 */
  lineWrapping?: boolean;
  /** 是否显示代码折叠 */
  foldGutter?: boolean;
  /** 是否显示括号匹配 */
  bracketMatching?: boolean;
}

export interface JsonCodeEditorEmits {
  (e: 'update:modelValue', value: string): void;
  (e: 'change', value: string): void;
  (e: 'valid'): void;
  (e: 'invalid', error: string): void;
}
