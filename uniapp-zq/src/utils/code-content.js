export function parseFormula(formula, data) {
  return formula.replace(/\{\{(\w+)\}\}/g, (_, key) => String(data?.[key] ?? ''))
}

function escapeVCardValue(value) {
  return String(value).replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,')
}

export function formatVCard(info = {}) {
  const lines = ['BEGIN:VCARD', 'VERSION:3.0']
  const fullName = [info.firstName, info.lastName].filter(Boolean).join(' ')
  if (fullName) lines.push(`FN:${escapeVCardValue(fullName)}`)
  if (info.firstName || info.lastName) {
    lines.push(`N:${escapeVCardValue(info.lastName || '')};${escapeVCardValue(info.firstName || '')};;;`)
  }
  if (info.organization) lines.push(`ORG:${escapeVCardValue(info.organization)}`)
  if (info.title) lines.push(`TITLE:${escapeVCardValue(info.title)}`)
  if (info.phone) lines.push(`TEL:${escapeVCardValue(info.phone)}`)
  if (info.email) lines.push(`EMAIL:${escapeVCardValue(info.email)}`)
  if (info.address) lines.push(`ADR:;;${escapeVCardValue(info.address)};;;;`)
  if (info.website) lines.push(`URL:${escapeVCardValue(info.website)}`)
  lines.push('END:VCARD')
  return lines.join('\n')
}

export function formatWiFi(info = {}) {
  const encryption = info.encryption || 'WPA'
  const hidden = info.hidden ? 'true' : 'false'
  return `WIFI:T:${encryption};S:${info.ssid || ''};P:${info.password || ''};H:${hidden};;`
}

export function formatCodeContent(contentType, content, structured = {}) {
  if (!content && contentType !== 'vcard' && contentType !== 'wifi') return ''

  switch (contentType) {
    case 'email':
      return `mailto:${content}`
    case 'sms':
      return `sms:${content}`
    case 'tel':
      return `tel:${content}`
    case 'url':
      if (content && !content.startsWith('http://') && !content.startsWith('https://')) {
        return `https://${content}`
      }
      return content
    case 'vcard':
      return structured.vcardInfo ? formatVCard(structured.vcardInfo) : content
    case 'wifi':
      return structured.wifiInfo ? formatWiFi(structured.wifiInfo) : content
    default:
      return content
  }
}

export function resolveRawContent(options = {}) {
  const { dataSource = 'static', modelValue, boundField, formula, formData } = options
  switch (dataSource) {
    case 'field':
      return boundField && formData ? String(formData[boundField] ?? '') : ''
    case 'formula':
      return formula && formData ? parseFormula(formula, formData) : ''
    default:
      return modelValue ?? ''
  }
}

export function resolveCodeContent(options = {}) {
  const raw = resolveRawContent(options)
  return formatCodeContent(options.contentType || 'text', raw, {
    vcardInfo: options.vcardInfo,
    wifiInfo: options.wifiInfo,
  })
}
