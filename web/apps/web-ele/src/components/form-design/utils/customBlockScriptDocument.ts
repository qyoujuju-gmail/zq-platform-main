export interface CustomBlockScriptParts {
  templateHtml: string;
  styleCss: string;
  mountedScript: string;
  updatedScript: string;
  unmountedScript: string;
}

const TEMPLATE_RE = /<template>\s*([\s\S]*?)<\/template>/i;
const STYLE_RE = /<style>\s*([\s\S]*?)<\/style>/gi;
const SCRIPT_BLOCK_RE =
  /<script\s+(?:(?:slot|lifecycle)=["']?(mounted|updated|unmounted)["']?|(mounted|updated|unmounted))\s*>\s*([\s\S]*?)<\/script>/gi;

export function parseCustomBlockScriptDocument(
  doc: string,
): CustomBlockScriptParts {
  const source = doc ?? '';
  const result: CustomBlockScriptParts = {
    templateHtml: '',
    styleCss: '',
    mountedScript: '',
    updatedScript: '',
    unmountedScript: '',
  };

  const templateMatch = source.match(TEMPLATE_RE);
  if (templateMatch) {
    result.templateHtml = templateMatch[1]?.trim() || '';
  }

  const styleChunks: string[] = [];
  let styleMatch: RegExpExecArray | null;
  STYLE_RE.lastIndex = 0;
  while ((styleMatch = STYLE_RE.exec(source)) !== null) {
    const content = styleMatch[1]?.trim();
    if (content) styleChunks.push(content);
  }
  if (styleChunks.length) {
    result.styleCss = styleChunks.join('\n\n');
  }

  let foundScript = false;
  let scriptMatch: RegExpExecArray | null;
  SCRIPT_BLOCK_RE.lastIndex = 0;
  while ((scriptMatch = SCRIPT_BLOCK_RE.exec(source)) !== null) {
    foundScript = true;
    const slot = (scriptMatch[1] || scriptMatch[2]) as
      | 'mounted'
      | 'updated'
      | 'unmounted';
    const content = scriptMatch[3]?.trim() || '';
    if (slot === 'mounted') result.mountedScript = content;
    else if (slot === 'updated') result.updatedScript = content;
    else if (slot === 'unmounted') result.unmountedScript = content;
  }

  if (!templateMatch && !foundScript && source.trim()) {
    result.templateHtml = source.trim();
  }

  return result;
}

export function composeCustomBlockScriptDocument(
  parts: Partial<CustomBlockScriptParts>,
): string {
  const chunks: string[] = [];

  if (parts.templateHtml?.trim()) {
    chunks.push('<template>', parts.templateHtml.trim(), '</template>', '');
  }

  const scriptSlots: Array<['mounted' | 'updated' | 'unmounted', string | undefined]> =
    [
      ['mounted', parts.mountedScript],
      ['updated', parts.updatedScript],
      ['unmounted', parts.unmountedScript],
    ];

  for (const [slot, script] of scriptSlots) {
    if (!script?.trim()) continue;
    chunks.push(`<script ${slot}>`, script.trim(), '</script>', '');
  }

  if (parts.styleCss?.trim()) {
    chunks.push('<style>', parts.styleCss.trim(), '</style>', '');
  }

  return chunks.join('\n').trimEnd();
}

export function hasCustomBlockScriptContent(
  parts: Partial<CustomBlockScriptParts>,
): boolean {
  return !!(
    parts.templateHtml?.trim() ||
    parts.styleCss?.trim() ||
    parts.mountedScript?.trim() ||
    parts.updatedScript?.trim() ||
    parts.unmountedScript?.trim()
  );
}

const SCRIPT_BLOCK_OPEN_RE =
  /<script\s+(?:slot\s*=\s*["']?(mounted|updated|unmounted)["']?|(?:lifecycle\s*=\s*["']?(mounted|updated|unmounted)["']?|(mounted|updated|unmounted)))/i;

function extractTemplateBody(doc: string): string {
  const match = doc.match(/<template>\s*([\s\S]*?)<\/template>/i);
  return match?.[1]?.trim() || '';
}

export function isValidCustomBlockScriptDocument(doc: string): boolean {
  const trimmed = doc?.trim();
  if (!trimmed) return false;
  const templateBody = extractTemplateBody(trimmed);
  if (templateBody) return true;
  if (/<template>/i.test(trimmed) || SCRIPT_BLOCK_OPEN_RE.test(trimmed)) {
    return false;
  }
  return false;
}

export function stripMarkdownCodeFences(raw: string): string {
  const text = raw.trim();
  if (!text) return '';

  const closed = text.match(/```[\w-]*\s*\n([\s\S]*?)```/i);
  if (closed?.[1]?.trim()) {
    return closed[1].trim();
  }

  const opened = text.match(/^```[\w-]*\s*\n?([\s\S]*)$/i);
  if (opened?.[1]) {
    return opened[1].replace(/\n```\s*$/, '').trim();
  }

  return text.replace(/```[\w-]*\s*\n[\s\S]*?```/gi, '').trim();
}

export function extractScriptDocumentFromAiOutput(raw: string): string {
  const trimmed = raw?.trim() || '';
  if (!trimmed) return '';

  let candidate = '';

  try {
    const json = JSON.parse(trimmed) as { script_document?: string };
    if (typeof json.script_document === 'string' && json.script_document.trim()) {
      candidate = stripMarkdownCodeFences(json.script_document.trim());
    }
  } catch {
    // not JSON
  }

  if (!candidate) {
    candidate = stripMarkdownCodeFences(trimmed);
  }

  return isValidCustomBlockScriptDocument(candidate) ? candidate : '';
}

export function getDefaultCustomBlockScriptDocument(): string {
  return composeCustomBlockScriptDocument({
    templateHtml: `<div class="custom-block">
  <p>状态：{{ model.status || '—' }}</p>
  <p class="total">合计：—</p>
</div>`,
    mountedScript: `// 挂载后执行一次
const totalEl = $container.querySelector('.total');
if (totalEl) {
  const total =
    (Number(model.amount) || 0) * (Number(model.qty) || 1);
  totalEl.textContent = '合计：' + total.toFixed(2);
}`,
    updatedScript: `// 依赖字段变化时执行（需在属性面板配置 scriptDeps）
const totalEl = $container.querySelector('.total');
if (totalEl) {
  const total =
    (Number(model.amount) || 0) * (Number(model.qty) || 1);
  totalEl.textContent = '合计：' + total.toFixed(2);
}`,
  });
}
