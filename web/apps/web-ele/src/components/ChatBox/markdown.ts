/**
 * Markdown 渲染工具
 * 支持流式输出的实时渲染
 */
import DOMPurify from 'dompurify';
import { Marked } from 'marked';

import { highlightCodeToHtml } from '#/utils/highlightCodeHtml';

// 创建 marked 实例
const marked = new Marked({
  breaks: true, // 支持换行
  gfm: true, // 支持 GitHub 风格 Markdown
});

/**
 * 将 Markdown 渲染结果中的 <pre> 包裹为可折叠代码块容器
 */
export function wrapCollapsibleCodeBlocks(html: string): string {
  if (!html) return html;

  return html.replace(
    /<pre\b([^>]*)>\s*<code\b([^>]*)>([\s\S]*?)<\/code>\s*<\/pre>/gi,
    (_match, preAttrs, codeAttrs, codeContent) => {
      const langMatch = String(codeAttrs).match(/language-([\w-]+)/i);
      const lang = langMatch?.[1] || 'text';
      const displayLang = lang === 'text' || lang === 'plaintext' ? 'code' : lang;
      const rawCode = decodeHtmlEntities(stripTags(codeContent));
      const highlighted =
        lang.toLowerCase() === 'diff'
          ? decorateDiffFallback(codeContent)
          : highlightCodeToHtml(rawCode, lang);

      return `<div class="chat-code-block is-collapsed" data-collapsible="true">
<div class="chat-code-block-toolbar">
<span class="chat-code-lang">${escapeHtml(displayLang)}</span>
<button type="button" class="chat-code-toggle" data-action="toggle-code-block" aria-expanded="false"></button>
</div>
<div class="chat-code-block-scroll">
<pre${preAttrs}><code${codeAttrs}>${highlighted}</code></pre>
</div>
</div>`;
    },
  );
}

function stripTags(html: string): string {
  return html.replaceAll(/<[^>]+>/g, '');
}

function decodeHtmlEntities(text: string): string {
  return text
    .replaceAll('&lt;', '<')
    .replaceAll('&gt;', '>')
    .replaceAll('&quot;', '"')
    .replaceAll('&#039;', "'")
    .replaceAll('&amp;', '&');
}

function decorateDiffFallback(codeHtml: string): string {
  return codeHtml
    .split('\n')
    .map((line) => {
      const plain = stripTags(line).replaceAll('&nbsp;', ' ');
      if (plain.startsWith('-') && !plain.startsWith('---')) {
        return `<span class="chat-diff-line is-del">${line || ' '}</span>`;
      }
      if (plain.startsWith('+') && !plain.startsWith('+++')) {
        return `<span class="chat-diff-line is-add">${line || ' '}</span>`;
      }
      return `<span class="chat-diff-line is-ctx">${line || ' '}</span>`;
    })
    .join('');
}

const MARKDOWN_SANITIZE_OPTIONS = {
  ADD_ATTR: [
    'target',
    'rel',
    'data-action',
    'data-collapsible',
    'aria-expanded',
    'class',
  ],
  ADD_TAGS: ['iframe', 'button'],
} as const;

/**
 * 将 (参考[N]) 规范为 [N]
 */
export function normalizeCitationFormat(content: string): string {
  return content.replaceAll(/\(参考\s*\[(\d+)\]\)/g, '[$1]');
}

/**
 * 将正文中的 [N] 渲染为可点击角标（跳过代码块内容）
 */
export function applyCitationBadges(
  html: string,
  maxIndex: number,
  indexRemap?: Record<number, number>,
): string {
  if (!html || maxIndex <= 0) return html;

  const applyToText = (text: string) =>
    text.replaceAll(
      /(?<!\[)\[(\d+)\](?!\()/g,
      (_match, indexValue: string) => {
        const originalIndex = Number(indexValue);
        const remappedIndex = indexRemap?.[originalIndex];
        const citationIndex = remappedIndex ?? originalIndex;
        const invalid = indexRemap
          ? remappedIndex === undefined
          : Number.isNaN(originalIndex) ||
            originalIndex < 1 ||
            originalIndex > maxIndex;
        const className = invalid
          ? 'citation-badge citation-invalid'
          : 'citation-badge';
        const displayIndex = invalid ? originalIndex : citationIndex;
        return `<sup class="${className}" data-citation-index="${displayIndex}">${displayIndex}</sup>`;
      },
    );

  const blockCodePattern = /(<pre\b[^>]*>[\s\S]*?<\/pre>)/gi;
  const parts = html.split(blockCodePattern);

  return parts
    .map((part, index) => {
      if (index % 2 === 1) {
        return part;
      }

      const inlineCodePattern = /(<code\b[^>]*>[\s\S]*?<\/code>)/gi;
      const subparts = part.split(inlineCodePattern);
      return subparts
        .map((subpart, subIndex) =>
          subIndex % 2 === 1 ? subpart : applyToText(subpart),
        )
        .join('');
    })
    .join('');
}

/**
 * 渲染 Markdown 为 HTML
 * 支持流式输出的不完整 Markdown
 */
export function renderMarkdown(content: string): string {
  if (!content) return '';

  try {
    // 处理流式输出中可能不完整的代码块
    const processedContent = handleIncompleteCodeBlocks(content);

    const html = marked.parse(processedContent) as string;
    const wrappedHtml = wrapCollapsibleCodeBlocks(html);

    // 清理 HTML 防止 XSS
    return DOMPurify.sanitize(wrappedHtml, MARKDOWN_SANITIZE_OPTIONS);
  } catch (error) {
    console.error('Markdown 渲染错误:', error);
    return escapeHtml(content);
  }
}

/**
 * 渲染带知识库引用的 Markdown
 */
export function renderMarkdownWithCitations(
  content: string,
  maxCitationIndex = 0,
  indexRemap?: Record<number, number>,
): string {
  const normalized = normalizeCitationFormat(content);
  const html = renderMarkdown(normalized);
  if (!maxCitationIndex) return html;

  return DOMPurify.sanitize(
    applyCitationBadges(html, maxCitationIndex, indexRemap),
    {
      ...MARKDOWN_SANITIZE_OPTIONS,
      ADD_ATTR: [
        ...MARKDOWN_SANITIZE_OPTIONS.ADD_ATTR,
        'data-citation-index',
        'class',
      ],
      ADD_TAGS: ['sup', ...MARKDOWN_SANITIZE_OPTIONS.ADD_TAGS],
    },
  );
}

/**
 * 处理不完整的代码块
 * 流式输出时代码块可能还没闭合
 */
function handleIncompleteCodeBlocks(content: string): string {
  // 计算代码块标记数量
  const codeBlockMatches = content.match(/```/g);
  const codeBlockCount = codeBlockMatches ? codeBlockMatches.length : 0;

  // 如果代码块标记是奇数，说明有未闭合的代码块
  if (codeBlockCount % 2 !== 0) {
    // 添加闭合标记
    return `${content}\n\`\`\``;
  }

  return content;
}

/**
 * 转义 HTML 特殊字符
 */
function escapeHtml(text: string): string {
  const map: Record<string, string> = {
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#039;',
  };
  return text.replaceAll(/[&<>"']/g, (m) => map[m] || m);
}

/**
 * 检查内容是否包含 Markdown 语法
 */
export function hasMarkdownSyntax(content: string): boolean {
  // 常见 Markdown 语法模式
  const patterns = [
    /^#{1,6}\s/m, // 标题
    /\*\*[^*]+\*\*/, // 粗体
    /\*[^*]+\*/, // 斜体
    /`[^`]+`/, // 行内代码
    /```[\s\S]*```/, // 代码块
    /^\s*[-*+]\s/m, // 无序列表
    /^\s*\d+\.\s/m, // 有序列表
    /\[.+\]\(.+\)/, // 链接
    /!\[.*\]\(.+\)/, // 图片
    /^\s*>/m, // 引用
    /\|.+\|/, // 表格
  ];

  return patterns.some((pattern) => pattern.test(content));
}
