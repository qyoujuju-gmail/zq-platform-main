export type CodeContentSource = 'field' | 'formula' | 'static';

export type QRCodeType =
  | 'email'
  | 'sms'
  | 'tel'
  | 'text'
  | 'url'
  | 'vcard'
  | 'wifi';

export type BarcodeFormat =
  | 'code128'
  | 'code39'
  | 'ean13'
  | 'ean8'
  | 'upc';

export type ErrorCorrectionLevel = 'H' | 'L' | 'M' | 'Q';

export type ScanMode = 'all' | 'barcode' | 'qr';

/** vCard 联系人信息 */
export interface VCardInfo {
  firstName?: string;
  lastName?: string;
  organization?: string;
  title?: string;
  phone?: string;
  email?: string;
  address?: string;
  website?: string;
}

/** WiFi 配置信息 */
export interface WiFiInfo {
  ssid: string;
  password?: string;
  encryption?: 'nopass' | 'WEP' | 'WPA';
  hidden?: boolean;
}

export interface CodeDisplayBaseProps {
  dataSource?: CodeContentSource;
  boundField?: string;
  formula?: string;
  formData?: Record<string, any>;
  showContent?: boolean;
  enableDownload?: boolean;
  enableCopy?: boolean;
  placeholder?: string;
  disabled?: boolean;
  readonly?: boolean;
  downloadFilename?: string;
}

export interface UseCodeContentOptions {
  dataSource?: CodeContentSource;
  modelValue?: null | string;
  boundField?: string;
  formula?: string;
  formData?: Record<string, any>;
  contentType?: QRCodeType | 'barcode';
  vcardInfo?: VCardInfo;
  wifiInfo?: WiFiInfo;
}
