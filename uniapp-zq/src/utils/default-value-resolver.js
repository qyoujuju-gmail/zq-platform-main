const DATE_TYPE_VALUE_FORMATS = {
  date: 'YYYY-MM-DD',
  datetime: 'YYYY-MM-DD HH:mm:ss',
  month: 'YYYY-MM',
  year: 'YYYY',
  week: 'YYYY-[W]ww',
}

function pad2(value) {
  return String(value).padStart(2, '0')
}

function getISOWeek(date) {
  const utcDate = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()))
  const dayNum = utcDate.getUTCDay() || 7
  utcDate.setUTCDate(utcDate.getUTCDate() + 4 - dayNum)
  const yearStart = new Date(Date.UTC(utcDate.getUTCFullYear(), 0, 1))
  return Math.ceil((((utcDate - yearStart) / 86400000) + 1) / 7)
}

function formatWithPattern(date, format) {
  const year = date.getFullYear()
  const month = date.getMonth() + 1
  const day = date.getDate()
  const hour = date.getHours()
  const minute = date.getMinutes()
  const second = date.getSeconds()
  const week = pad2(getISOWeek(date))

  return format
    .replace(/\[W\]ww/gi, `W${week}`)
    .replace(/\[W\]WW/g, `W${week}`)
    .replace(/\bww\b/gi, week)
    .replace(/\bWW\b/g, week)
    .replace(/YYYY/g, String(year))
    .replace(/MM/g, pad2(month))
    .replace(/DD/g, pad2(day))
    .replace(/HH/g, pad2(hour))
    .replace(/mm/g, pad2(minute))
    .replace(/ss/g, pad2(second))
}

function formatWeekValue(format) {
  const now = new Date()
  if (/(\[W\]|ww|WW)/.test(format)) {
    return formatWithPattern(now, format)
  }
  return formatWithPattern(now, format.replace(/\[W\][wW]+/g, `[W]${getISOWeek(now)}`))
}

function isDateLikeType(type) {
  return type === 'date' || type === 'date-picker'
}

function isTimeLikeType(type) {
  return type === 'time' || type === 'time-picker'
}

/** 日期/时间组件是否启用了「默认当前时间」（范围类型不支持） */
export function supportsDefaultNow(item) {
  if (!item?.props?.defaultNow) return false
  if (isTimeLikeType(item.type)) return true
  if (!isDateLikeType(item.type)) return false
  const dateType = item.props?.type || 'date'
  return !dateType.includes('range')
}

/** 按组件配置生成当前日期/时间的默认值字符串 */
export function resolveDefaultNowValue(item) {
  if (!supportsDefaultNow(item)) return undefined

  const now = new Date()

  if (isTimeLikeType(item.type)) {
    return formatWithPattern(now, item.props?.valueFormat || 'HH:mm:ss')
  }

  const dateType = item.props?.type || 'date'
  const valueFormat =
    item.props?.valueFormat || DATE_TYPE_VALUE_FORMATS[dateType] || 'YYYY-MM-DD'

  if (dateType === 'week') {
    return formatWeekValue(valueFormat)
  }

  return formatWithPattern(now, valueFormat)
}

/** 写入 formData（新增时字段尚未赋值） */
export function applyItemDefaultValue(formData, item) {
  if (!item?.field) return false

  const defaultVal = item.defaultValue
  if (defaultVal !== undefined && defaultVal !== null && defaultVal !== '') {
    if (item.type === 'checkbox' && !Array.isArray(defaultVal)) {
      formData[item.field] = [defaultVal]
    } else {
      formData[item.field] = defaultVal
    }
    return true
  }

  const nowValue = resolveDefaultNowValue(item)
  if (nowValue !== undefined) {
    formData[item.field] = nowValue
    return true
  }

  return false
}
