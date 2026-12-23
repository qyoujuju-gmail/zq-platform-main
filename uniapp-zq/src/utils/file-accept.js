import { normalizeAcceptList } from './normalize-accept-list.js'

export { normalizeAcceptList }

/** 解析文件扩展名为 .ext 形式 */
export function resolveFileExtension(info) {
  const rawExt = info.file_ext?.replace(/^\./, '').toLowerCase()
  if (rawExt) {
    return `.${rawExt}`
  }
  const namePart = info.name?.split('.').pop()
  return namePart ? `.${namePart.toLowerCase()}` : ''
}

/** 判断文件是否满足 accept 列表（空列表表示不限制） */
export function isFileAcceptedByList(accept, info) {
  const acceptList = normalizeAcceptList(accept)
  if (acceptList.length === 0) {
    return true
  }

  const fileExt = resolveFileExtension(info)
  const fileType = info.mime_type || info.type || ''

  return acceptList.some((acceptItem) => {
    const rule = acceptItem.trim()
    if (!rule) return false

    if (rule.includes('/*')) {
      const typePart = rule.split('/')[0]
      return Boolean(typePart && fileType.startsWith(typePart))
    }

    if (rule.startsWith('.')) {
      return rule.toLowerCase() === fileExt
    }

    if (rule.includes('/')) {
      return rule === fileType
    }

    return `.${rule.toLowerCase()}` === fileExt
  })
}

/** 转为 HTML input accept 字符串 */
export function acceptListToInputString(acceptList) {
  if (!acceptList?.length) return ''
  return acceptList.join(',')
}

/**
 * 微信小程序 chooseMessageFile 参数
 * @returns {{ type: string, extension?: string[] }}
 */
export function acceptListToWeixinOptions(acceptList) {
  if (!acceptList?.length) {
    return { type: 'file' }
  }

  const extensions = acceptList
    .filter((rule) => rule.startsWith('.'))
    .map((rule) => rule.toLowerCase())

  const imageRules = acceptList.filter(
    (rule) => rule.startsWith('image/') || rule === 'image/*',
  )
  const onlyImages =
    acceptList.length > 0 &&
    acceptList.every(
      (rule) =>
        rule.startsWith('image/') ||
        rule === 'image/*' ||
        (rule.startsWith('.') &&
          ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.svg'].includes(
            rule.toLowerCase(),
          )),
    )

  if (onlyImages && !extensions.length) {
    return { type: 'image' }
  }

  if (imageRules.length && !extensions.length) {
    return { type: 'all' }
  }

  return {
    type: 'file',
    extension: extensions.length ? extensions : undefined,
  }
}
