import type { BarcodeFormat } from './types';

/** CODE128 支持 ASCII 字符（0x00-0x7F） */
const CODE128_PATTERN = /^[\u0000-\u007F]+$/;

/** CODE39 支持大写字母、数字及 - . $ / + % 空格 */
const CODE39_PATTERN = /^[0-9A-Z\-.$/+% ]+$/;

export function validateBarcodeContent(
  format: BarcodeFormat,
  content: string,
): boolean {
  if (!content) return false;

  switch (format) {
    case 'code128': {
      return CODE128_PATTERN.test(content);
    }
    case 'code39': {
      return CODE39_PATTERN.test(content);
    }
    case 'ean13': {
      return /^\d{13}$/.test(content);
    }
    case 'ean8': {
      return /^\d{8}$/.test(content);
    }
    case 'upc': {
      return /^\d{12}$/.test(content);
    }
    default: {
      return content.length > 0;
    }
  }
}

/** 获取校验失败原因，用于 UI 提示 */
export function getBarcodeValidationErrorKey(
  format: BarcodeFormat,
  content: string,
): 'invalidCharset' | 'invalidFormat' | null {
  if (!content) return null;
  if (validateBarcodeContent(format, content)) return null;

  switch (format) {
    case 'code128':
    case 'code39': {
      return 'invalidCharset';
    }
    default: {
      return 'invalidFormat';
    }
  }
}
