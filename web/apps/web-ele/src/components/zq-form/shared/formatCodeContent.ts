import type { QRCodeType, VCardInfo, WiFiInfo } from './types';

export function parseFormula(
  formula: string,
  data: Record<string, any>,
): string {
  return formula.replaceAll(/\{\{(\w+)\}\}/g, (_, key) => {
    return String(data[key] ?? '');
  });
}

function escapeVCardValue(value: string): string {
  return value.replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,');
}

export function formatVCard(info: VCardInfo): string {
  const lines = ['BEGIN:VCARD', 'VERSION:3.0'];
  const fullName = [info.firstName, info.lastName].filter(Boolean).join(' ');
  if (fullName) lines.push(`FN:${escapeVCardValue(fullName)}`);
  if (info.firstName || info.lastName) {
    lines.push(
      `N:${escapeVCardValue(info.lastName || '')};${escapeVCardValue(info.firstName || '')};;;`,
    );
  }
  if (info.organization) {
    lines.push(`ORG:${escapeVCardValue(info.organization)}`);
  }
  if (info.title) lines.push(`TITLE:${escapeVCardValue(info.title)}`);
  if (info.phone) lines.push(`TEL:${escapeVCardValue(info.phone)}`);
  if (info.email) lines.push(`EMAIL:${escapeVCardValue(info.email)}`);
  if (info.address) lines.push(`ADR:;;${escapeVCardValue(info.address)};;;;`);
  if (info.website) lines.push(`URL:${escapeVCardValue(info.website)}`);
  lines.push('END:VCARD');
  return lines.join('\n');
}

export function formatWiFi(info: WiFiInfo): string {
  const encryption = info.encryption || 'WPA';
  const hidden = info.hidden ? 'true' : 'false';
  const password = info.password || '';
  return `WIFI:T:${encryption};S:${info.ssid};P:${password};H:${hidden};;`;
}

export function formatCodeContent(
  contentType: QRCodeType | 'barcode',
  content: string,
  structured?: { vcardInfo?: VCardInfo; wifiInfo?: WiFiInfo },
): string {
  if (!content && contentType !== 'vcard' && contentType !== 'wifi') {
    return '';
  }

  switch (contentType) {
    case 'barcode': {
      return content;
    }
    case 'email': {
      return `mailto:${content}`;
    }
    case 'sms': {
      return `sms:${content}`;
    }
    case 'tel': {
      return `tel:${content}`;
    }
    case 'url': {
      if (
        content &&
        !content.startsWith('http://') &&
        !content.startsWith('https://')
      ) {
        return `https://${content}`;
      }
      return content;
    }
    case 'vcard': {
      return structured?.vcardInfo
        ? formatVCard(structured.vcardInfo)
        : content;
    }
    case 'wifi': {
      return structured?.wifiInfo
        ? formatWiFi(structured.wifiInfo)
        : content;
    }
    default: {
      return content;
    }
  }
}

export function resolveRawContent(options: {
  dataSource?: 'field' | 'formula' | 'static';
  modelValue?: null | string;
  boundField?: string;
  formula?: string;
  formData?: Record<string, any>;
}): string {
  const {
    dataSource = 'static',
    modelValue,
    boundField,
    formula,
    formData,
  } = options;

  switch (dataSource) {
    case 'field': {
      if (boundField && formData) {
        return String(formData[boundField] ?? '');
      }
      return '';
    }
    case 'formula': {
      if (formula && formData) {
        return parseFormula(formula, formData);
      }
      return '';
    }
    case 'static': {
      return modelValue ?? '';
    }
    default: {
      return '';
    }
  }
}
