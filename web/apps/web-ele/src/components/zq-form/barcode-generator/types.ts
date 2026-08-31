import type {
  BarcodeFormat,
  CodeDisplayBaseProps,
} from '../shared/types';

export interface BarcodeGeneratorProps extends CodeDisplayBaseProps {
  modelValue?: null | string;
  format?: BarcodeFormat;
  height?: number;
  width?: number;
  margin?: number;
  displayValue?: boolean;
  lineColor?: string;
  backgroundColor?: string;
}

export interface BarcodeGeneratorEmits {
  (e: 'update:modelValue', value: null | string): void;
  (e: 'change', value: null | string): void;
  (e: 'generated', content: string): void;
  (e: 'downloaded'): void;
  (e: 'copied'): void;
}
