import { buildScriptAiStreamDisplayContent } from '#/utils/scriptAiStreamDisplay';

import {
  detectScriptSnippetLanguage,
  escapeHtmlText,
  highlightCodeToHtml,
} from './highlightCodeHtml';

export type ScriptAiEditMode = 'replace' | 'write';

export type ScriptAiReplacement = {
  old_string: string;
  new_string: string;
};

type DiffLineKind = 'add' | 'ctx' | 'del';

type DiffLine = {
  kind: DiffLineKind;
  lineNo: number;
  text: string;
};

const MAX_DIFF_SNIPPET_LINES = 24;

function truncateLines(text: string, maxLines = MAX_DIFF_SNIPPET_LINES): string[] {
  const lines = text.split('\n');
  if (lines.length <= maxLines) return lines;
  return [...lines.slice(0, maxLines), '…'];
}

export function findSnippetStartLine(source: string, snippet: string): number {
  const doc = source || '';
  const needle = snippet || '';
  if (!doc || !needle.trim()) return 1;
  let index = doc.indexOf(needle);
  if (index < 0) {
    const firstLine = needle.split('\n')[0] || '';
    index = firstLine ? doc.indexOf(firstLine) : -1;
  }
  if (index < 0) return 1;
  return doc.slice(0, index).split('\n').length;
}

function buildDiffLineHtml(line: DiffLine, lang: string): string {
  const kindClass =
    line.kind === 'del' ? 'is-del' : line.kind === 'add' ? 'is-add' : 'is-ctx';
  const sign = line.kind === 'del' ? '-' : line.kind === 'add' ? '+' : ' ';
  const highlighted =
    line.text === '…'
      ? escapeHtmlText(line.text)
      : highlightCodeToHtml(line.text, lang);
  return `<div class="chat-diff-line ${kindClass}"><span class="chat-diff-gutter">${line.lineNo}</span><span class="chat-diff-sign">${sign}</span><span class="chat-diff-code">${highlighted}</span></div>`;
}

function buildDiffBlockHtml(options: {
  added: number;
  lang: string;
  lines: DiffLine[];
  removed: number;
  title?: string;
}): string {
  const title = options.title
    ? `<div class="chat-diff-title">${escapeHtmlText(options.title)}</div>`
    : '';
  const lineHtml = options.lines.map((line) => buildDiffLineHtml(line, options.lang)).join('');
  return `<div class="chat-code-block chat-script-diff is-collapsed" data-collapsible="true">
<div class="chat-code-block-toolbar">
<span class="chat-code-lang">${escapeHtmlText(options.lang)}</span>
<span class="chat-diff-stats"><span class="is-del">−${options.removed}</span><span class="is-add">+${options.added}</span></span>
<button type="button" class="chat-code-toggle" data-action="toggle-code-block" aria-expanded="false"></button>
</div>
${title}
<div class="chat-code-block-scroll"><div class="chat-diff-body">${lineHtml}</div></div>
</div>`;
}

function buildReplacementDiffHtml(
  replacements: ScriptAiReplacement[],
  previousScript: string,
  newScript: string,
  preferredLanguage = 'html',
): string {
  return replacements
    .map((item, index) => {
      const oldLines = truncateLines(item.old_string.replace(/\n$/, ''));
      const newLines = truncateLines(item.new_string.replace(/\n$/, ''));
      const oldStart = findSnippetStartLine(previousScript, item.old_string);
      const newStart = findSnippetStartLine(newScript || previousScript, item.new_string);
      const lang =
        preferredLanguage && preferredLanguage !== 'html'
          ? preferredLanguage
          : detectScriptSnippetLanguage(
              previousScript || newScript,
              item.old_string || item.new_string,
            );
      const lines: DiffLine[] = [
        ...oldLines.map((text, offset) => ({
          kind: 'del' as const,
          lineNo: oldStart + offset,
          text,
        })),
        ...newLines.map((text, offset) => ({
          kind: 'add' as const,
          lineNo: newStart + offset,
          text,
        })),
      ];
      return buildDiffBlockHtml({
        lang,
        title: replacements.length > 1 ? `修改 ${index + 1}` : '',
        removed: oldLines.filter((line) => line !== '…').length,
        added: newLines.filter((line) => line !== '…').length,
        lines,
      });
    })
    .join('\n\n');
}

function lcsLineDiff(previousScript: string, newScript: string): DiffLine[] {
  const oldLines = previousScript.split('\n');
  const newLines = newScript.split('\n');
  const n = oldLines.length;
  const m = newLines.length;
  const dp: number[][] = Array.from({ length: n + 1 }, () => Array.from({ length: m + 1 }, () => 0));
  for (let i = n - 1; i >= 0; i -= 1) {
    for (let j = m - 1; j >= 0; j -= 1) {
      dp[i]![j] =
        oldLines[i] === newLines[j]
          ? (dp[i + 1]?.[j + 1] || 0) + 1
          : Math.max(dp[i + 1]?.[j] || 0, dp[i]?.[j + 1] || 0);
    }
  }

  const raw: DiffLine[] = [];
  let i = 0;
  let j = 0;
  while (i < n && j < m) {
    if (oldLines[i] === newLines[j]) {
      raw.push({ kind: 'ctx', lineNo: j + 1, text: oldLines[i] || '' });
      i += 1;
      j += 1;
    } else if ((dp[i + 1]?.[j] || 0) >= (dp[i]?.[j + 1] || 0)) {
      raw.push({ kind: 'del', lineNo: i + 1, text: oldLines[i] || '' });
      i += 1;
    } else {
      raw.push({ kind: 'add', lineNo: j + 1, text: newLines[j] || '' });
      j += 1;
    }
  }
  while (i < n) {
    raw.push({ kind: 'del', lineNo: i + 1, text: oldLines[i] || '' });
    i += 1;
  }
  while (j < m) {
    raw.push({ kind: 'add', lineNo: j + 1, text: newLines[j] || '' });
    j += 1;
  }

  const keep = new Set<number>();
  raw.forEach((line, index) => {
    if (line.kind === 'ctx') return;
    for (let offset = -2; offset <= 2; offset += 1) {
      const next = index + offset;
      if (next >= 0 && next < raw.length) keep.add(next);
    }
  });

  const compact: DiffLine[] = [];
  raw.forEach((line, index) => {
    if (!keep.has(index)) return;
    const prevKept = compact.length ? compact[compact.length - 1] : null;
    if (prevKept && index > 0 && !keep.has(index - 1)) {
      compact.push({ kind: 'ctx', lineNo: line.lineNo, text: '…' });
    }
    compact.push(line);
  });
  return compact.slice(0, MAX_DIFF_SNIPPET_LINES * 2);
}

function buildWriteModeDiffHtml(
  previousScript: string,
  newScript: string,
  language = 'html',
): string {
  if (!previousScript.trim()) {
    return buildScriptAiStreamDisplayContent('', newScript, language);
  }

  const lines = lcsLineDiff(previousScript, newScript);
  if (!lines.some((line) => line.kind !== 'ctx')) {
    return '_（与上一版相比无行级差异）_';
  }

  return buildDiffBlockHtml({
    lang:
      language === 'html'
        ? detectScriptSnippetLanguage(newScript, newScript.slice(0, 80))
        : language,
    removed: lines.filter((line) => line.kind === 'del').length,
    added: lines.filter((line) => line.kind === 'add').length,
    lines,
  });
}

export function buildScriptAiEditAssistantContent(options: {
  thought: string;
  editMode?: ScriptAiEditMode | null;
  replacements?: ScriptAiReplacement[];
  previousScript?: string;
  newScript?: string;
  suffix?: string;
  language?: string;
  /** 返回 false 时不渲染 diff（例如非法文档/说明文字） */
  isValidCode?: (code: string) => boolean;
}): string {
  const parts: string[] = [];
  const thought = options.thought.trim();
  if (thought) parts.push(thought);

  const editMode = options.editMode;
  const newScript = options.newScript?.trim() || '';
  const replacements = options.replacements || [];
  const previousScript = options.previousScript || '';
  const language = options.language || 'html';
  const isValid = options.isValidCode ?? ((code: string) => !!code.trim());
  const hasValidScript = !!newScript && isValid(newScript);

  if (editMode === 'replace' && replacements.length && hasValidScript) {
    parts.push(
      buildReplacementDiffHtml(
        replacements,
        previousScript,
        newScript,
        language,
      ),
    );
  } else if (hasValidScript) {
    parts.push(buildWriteModeDiffHtml(previousScript, newScript, language));
  }

  if (options.suffix?.trim()) {
    parts.push(options.suffix.trim());
  }

  return parts.join('\n\n').trim();
}

/** @deprecated 使用 buildScriptAiEditAssistantContent */
export function buildScriptAiDocumentAssistantContent(
  options: Parameters<typeof buildScriptAiEditAssistantContent>[0],
): string {
  return buildScriptAiEditAssistantContent(options);
}

export function buildScriptAiExpandableDocumentBlock(script: string): string {
  if (!script.trim()) return '';
  return buildScriptAiStreamDisplayContent('', script, 'html');
}
