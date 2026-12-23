/**
 * 将助手回复中的「菜单名 (/path)」转为 Markdown 链接，便于点击打开。
 * 跳过代码块 / 已有 Markdown 链接，避免误改。
 */
const MENU_PATH_PATTERN =
  /(?<!\]\()([^\n\[\]（）()]{1,48}?)\s*[（(](\/[a-zA-Z0-9][a-zA-Z0-9/_\-.]*)[）)]/g;

function linkifyTextChunk(text: string): string {
  return text.replace(MENU_PATH_PATTERN, (match, title: string, path: string) => {
    let name = String(title || '')
      .trim()
      .replace(/^[-*+•]\s+/, '')
      .replace(/^\d+[.)、]\s*/, '');
    if (!name) return match;
    // 已是链接文本、纯路径、或外链说明时跳过
    if (name.startsWith('http') || name.startsWith('/')) return match;
    if (/^https?:\/\//i.test(path)) return match;
    return `[${name}](${path})`;
  });
}

export function linkifyInternalMenuPaths(content: string): string {
  if (!content) return content;
  if (!content.includes('(/') && !content.includes('（/')) return content;

  const blockPattern = /(```[\s\S]*?```|`[^`]+`)/g;
  const parts = content.split(blockPattern);
  return parts
    .map((part, index) => {
      if (index % 2 === 1) return part;
      return linkifyTextChunk(part);
    })
    .join('');
}

/** 判断是否为可站内导航的 href */
export function isInternalNavHref(href: string): boolean {
  const raw = (href || '').trim();
  if (!raw.startsWith('/') || raw.startsWith('//')) return false;
  if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(raw)) return false;
  if (raw.includes('\\') || raw.split('/').includes('..')) return false;
  return true;
}
