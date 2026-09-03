import type {
  CodeDisplayBaseProps,
  ErrorCorrectionLevel,
  QRCodeType,
  VCardInfo,
  WiFiInfo,
} from '../shared/types';

export type { QRCodeType, ErrorCorrectionLevel, VCardInfo, WiFiInfo };

export type QRCodeDataSource = 'field' | 'formula' | 'static';

export interface QRCodeGeneratorProps extends CodeDisplayBaseProps {
  modelValue?: null | string;
  qrcodeType?: QRCodeType;
  size?: number;
  errorCorrectionLevel?: ErrorCorrectionLevel;
  foregroundColor?: string;
  backgroundColor?: string;
  logoUrl?: string;
  logoSize?: number;
  margin?: number;
  vcardInfo?: VCardInfo;
  wifiInfo?: WiFiInfo;
}

export interface QRCodeGeneratorEmits {
  (e: 'update:modelValue', value: null | string): void;
  (e: 'change', value: null | string): void;
  (e: 'generated', content: string): void;
  (e: 'downloaded'): void;
  (e: 'copied'): void;
}
