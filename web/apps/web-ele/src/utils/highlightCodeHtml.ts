import { common, createLowlight } from 'lowlight';

const lowlight = createLowlight(common);

const LANG_ALIASES: Record<string, string> = {
  html: 'xml',
  htm: 'xml',
  vue: 'xml',
  js: 'javascript',
  ts: 'javascript',
};

export function escapeHtmlText(text: string): string {
  return text
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function hastToHtml(node: {
  children?: Array<typeof node>;
  properties?: { className?: string[] };
  type?: string;
  value?: string;
}): string {
  if (!node) return '';
  if (node.type === 'text') return escapeHtmlText(node.value || '');
  const children = (node.children || []).map((child) => hastToHtml(child)).join('');
  if (node.type === 'root') return children;
  if (node.type === 'element') {
    const className = (node.properties?.className || []).join(' ');
    return className
      ? `<span class="${escapeHtmlText(className)}">${children}</span>`
      : `<span>${children}</span>`;
  }
  return children;
}

export function resolveHighlightLang(lang: string): string {
  const key = (lang || 'plaintext').toLowerCase();
  return LANG_ALIASES[key] || key;
}

export function highlightCodeToHtml(code: string, lang = 'plaintext'): string {
  const text = code ?? '';
  if (!text) return '';
  const resolved = resolveHighlightLang(lang);
  if (resolved === 'plaintext' || resolved === 'text') {
    return escapeHtmlText(text);
  }
  try {
    return hastToHtml(lowlight.highlight(resolved, text));
  } catch {
    return escapeHtmlText(text);
  }
}

export function detectScriptSnippetLanguage(document: string, snippet: string): string {
  const source = document || '';
  const needle = snippet?.trim() || '';
  const index = needle ? source.indexOf(needle) : -1;
  if (index >= 0) {
    const before = source.slice(0, index);
    const lastOpen = (tag: string) => {
      const match = before.toLowerCase().lastIndexOf(`<${tag}`);
      const close = before.toLowerCase().lastIndexOf(`</${tag}>`);
      return match > close ? match : -1;
    };
    const styleAt = lastOpen('style');
    const scriptAt = lastOpen('script');
    const templateAt = lastOpen('template');
    const winner = Math.max(styleAt, scriptAt, templateAt);
    if (winner === styleAt && styleAt >= 0) return 'css';
    if (winner === scriptAt && scriptAt >= 0) return 'javascript';
    if (winner === templateAt && templateAt >= 0) return 'html';
  }

  if (/[{;]\s*$/.test(needle) || /:\s*[^;]+;/.test(needle)) return 'css';
  if (/<[a-z][\s\S]*>/i.test(needle)) return 'html';
  return 'javascript';
}
