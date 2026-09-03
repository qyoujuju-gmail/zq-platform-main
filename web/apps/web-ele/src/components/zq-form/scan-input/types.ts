import type { ScanMode } from '../shared/types';

export interface ScanInputProps {
  modelValue?: null | string;
  placeholder?: string;
  disabled?: boolean;
  readonly?: boolean;
  clearable?: boolean;
  maxlength?: number;
  scanMode?: ScanMode;
  autoClose?: boolean;
  continuousScan?: boolean;
  trimValue?: boolean;
  uppercase?: boolean;
  lowercase?: boolean;
  validatePattern?: string;
  dedupeInterval?: number;
  showManualInput?: boolean;
}

export interface ScanInputEmits {
  (e: 'update:modelValue', value: null | string): void;
  (e: 'change', value: null | string): void;
  (e: 'scan', value: string): void;
}
