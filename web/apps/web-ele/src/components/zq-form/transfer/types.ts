export type TransferKey = string | number;

export interface TransferDataItem {
  key: TransferKey;
  label: string;
  disabled?: boolean;
}

export interface TransferPropAliases {
  key?: string;
  label?: string;
  disabled?: string;
}

export interface TransferConfig {
  minSelected?: number;
  maxSelected?: number;
}

export interface TransferProps {
  modelValue?: TransferKey[];
  data?: TransferDataItem[];
  filterable?: boolean;
  filterPlaceholder?: string;
  titles?: [string, string];
  buttonTexts?: [string, string];
  targetOrder?: 'original' | 'push' | 'unshift';
  width?: string;
  panelHeight?: number;
  disabled?: boolean;
  readonly?: boolean;
  loading?: boolean;
}

export interface TransferEmits {
  (e: 'update:modelValue', value: TransferKey[]): void;
  (e: 'change', value: TransferKey[]): void;
}
