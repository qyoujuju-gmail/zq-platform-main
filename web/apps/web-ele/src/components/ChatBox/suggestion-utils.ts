/**
 * 助手「下一步建议」解析与剥离
 *
 * 约定格式（优先）：
 * <<<SUGGESTIONS>>>
 * 建议一
 * 建议二
 * <<<END>>>
 *
 * 兼容：可以做什么 / 下一步、文末短列表、markdown 列表
 */

const BLOCK_RE =
  /<<<\s*SUGGESTIONS\s*>>>([\s\S]*?)<<<\s*END\s*>>>/i;

const OPENING_RE = /<<<\s*SUGGESTIONS\s*>>>([\s\S]*)$/i;

const FENCE_RE =
  /```(?:suggestions|suggest|follow-?ups?)\s*\n([\s\S]*?)```/i;

const HEURISTIC_HEADING_RE =
  /(?:^|\n)\s*(?:可以做什么|你可以这样|你可以问|下一步(?:建议)?|试试这样问|建议你(?:可以)?|相关问题)[：:：]?\s*\n([\s\S]+)$/i;

function normalizeLines(raw: string): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const line of String(raw || '').split(/\r?\n/)) {
    let text = line
      .replace(/^\s*[-*•·▪◦]\s+/, '')
      .replace(/^\s*\d+[.)、]\s*/, '')
      .replace(/^["「『]|["」』]$/g, '')
      .trim();
    if (!text) continue;
    if (text.length < 2 || text.length > 48) continue;
    if (/^[`{<#|]/.test(text)) continue;
    if (/^(建议|如下|例如|比如)[：:：]?$/.test(text)) continue;
    if (seen.has(text)) continue;
    seen.add(text);
    out.push(text);
    if (out.length >= 6) break;
  }
  return out;
}

/** 文末连续短行列表（无标题时的兜底） */
function extractTrailingShortList(text: string): string[] {
  const lines = text.split(/\r?\n/).map((l) => l.trimEnd());
  const candidates: string[] = [];
  for (let i = lines.length - 1; i >= 0; i -= 1) {
    const line = lines[i]?.trim() || '';
    if (!line) {
      if (candidates.length >= 2) break;
      continue;
    }
    // 碰到明显正文长句则停止
    const plain = line
      .replace(/^\s*[-*•·]\s+/, '')
      .replace(/^\s*\d+[.)、]\s*/, '')
      .trim();
    if (plain.length > 48) break;
    if (/[。！？；]$/.test(plain) && plain.length > 24) break;
    if (/^(#{1,6}\s|\|)/.test(line)) break;
    candidates.unshift(line);
    if (candidates.length >= 6) break;
  }
  const normalized = normalizeLines(candidates.join('\n'));
  return normalized.length >= 2 ? normalized : [];
}

export function parseSuggestedReplies(content: string): {
  cleanContent: string;
  suggestions: string[];
} {
  const text = String(content || '');
  if (!text.trim()) {
    return { cleanContent: text, suggestions: [] };
  }

  const block = text.match(BLOCK_RE);
  if (block) {
    const suggestions = normalizeLines(block[1] || '');
    return {
      cleanContent: text.replace(BLOCK_RE, '').trimEnd(),
      suggestions,
    };
  }

  const fence = text.match(FENCE_RE);
  if (fence) {
    const suggestions = normalizeLines(fence[1] || '');
    if (suggestions.length) {
      return {
        cleanContent: text.replace(FENCE_RE, '').trimEnd(),
        suggestions,
      };
    }
  }

  // 流式未闭合：隐藏尾巴，避免露出标记
  if (/<<<\s*SUGGESTIONS\s*>>>/i.test(text) && !/<<<\s*END\s*>>>/i.test(text)) {
    return {
      cleanContent: text.replace(OPENING_RE, '').trimEnd(),
      suggestions: [],
    };
  }

  const heuristic = text.match(HEURISTIC_HEADING_RE);
  if (heuristic) {
    const suggestions = normalizeLines(heuristic[1] || '');
    if (suggestions.length >= 1) {
      return {
        cleanContent: text.replace(HEURISTIC_HEADING_RE, '').trimEnd(),
        suggestions,
      };
    }
  }

  const trailing = extractTrailingShortList(text);
  if (trailing.length) {
    // 不剥离正文，避免误删；只提取 chips
    return { cleanContent: text, suggestions: trailing };
  }

  return { cleanContent: text, suggestions: [] };
}

/** 仅用于展示：去掉建议块，保留正文 */
export function stripSuggestedReplies(content: string): string {
  return parseSuggestedReplies(content).cleanContent;
}
