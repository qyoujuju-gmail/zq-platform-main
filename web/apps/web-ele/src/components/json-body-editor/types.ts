export type JsonBodyValueType = 'boolean' | 'number' | 'string';

export interface JsonBodyItem {
  key: string;
  value: string;
  type: JsonBodyValueType;
  enabled: boolean;
}

export interface JsonBodyEditorProps {
  modelValue?: Record<string, any>;
  height?: number | string;
  minHeight?: number | string;
  placeholder?: string;
  hint?: string;
}

export interface JsonBodyEditorEmits {
  (e: 'update:modelValue', value: Record<string, any>): void;
  (e: 'change', value: Record<string, any>): void;
}
