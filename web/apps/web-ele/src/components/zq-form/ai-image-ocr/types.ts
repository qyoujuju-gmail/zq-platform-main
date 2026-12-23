export interface AiImageOcrProps {
  modelValue?: string | string[];
  multiple?: boolean;
  placeholder?: string;
  disabled?: boolean;
  clearable?: boolean;
  maxSize?: number;
  /** 所属表单编码（有 recordPk 时跟随表单数据权限读图） */
  formCode?: string;
  /** 所属表单记录主键 */
  recordPk?: string;
}

export interface AiImageOcrEmits {
  (e: 'update:modelValue', value: string | string[] | undefined): void;
  (e: 'change', value: string | string[] | undefined): void;
  (
    e: 'ocr-success',
    data: { extractedData: null | Record<string, any>; rawText: string },
  ): void;
  (e: 'fill-fields', data: Record<string, any>): void;
}
