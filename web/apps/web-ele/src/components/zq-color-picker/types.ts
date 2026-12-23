export interface ZqColorPickerProps {
  modelValue?: string;
  showAlpha?: boolean;
  size?: 'default' | 'small';
  disabled?: boolean;
}

export interface ZqColorPickerEmits {
  (event: 'change', value: string): void;
  (event: 'update:modelValue', value: string): void;
}
