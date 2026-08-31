import { normalizeAcceptList } from './normalizeAcceptList';

export interface AcceptMatchFileInfo {
  name?: string;
  file_ext?: string;
  mime_type?: string;
}

/** 解析文件扩展名为 .ext 形式 */
export function resolveFileExtension(info: AcceptMatchFileInfo): string {
  const rawExt = info.file_ext?.replace(/^\./, '').toLowerCase();
  if (rawExt) {
    return `.${rawExt}`;
  }
  const namePart = info.name?.split('.').pop();
  return namePart ? `.${namePart.toLowerCase()}` : '';
}

/** 判断文件是否满足 accept 列表（空列表表示不限制） */
export function isFileAcceptedByList(
  accept: unknown,
  info: AcceptMatchFileInfo,
): boolean {
  const acceptList = normalizeAcceptList(accept);
  if (acceptList.length === 0) {
    return true;
  }

  const fileExt = resolveFileExtension(info);
  const fileType = info.mime_type || '';

  return acceptList.some((acceptItem) => {
    const rule = acceptItem.trim();
    if (!rule) return false;

    if (rule.includes('/*')) {
      const typePart = rule.split('/')[0];
      return Boolean(typePart && fileType.startsWith(typePart));
    }

    if (rule.startsWith('.')) {
      return rule.toLowerCase() === fileExt;
    }

    if (rule.includes('/')) {
      return rule === fileType;
    }

    return `.${rule.toLowerCase()}` === fileExt;
  });
}
