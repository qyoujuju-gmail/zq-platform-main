import { getOnlyOfficeStatus, recordRecentOpened } from '#/api/core/file';
import { playlistQueryToRouteParams } from '#/composables/mediaPlaylist';
import { getFileUrl, type FormFileContext } from '#/composables/useFileUrl';
import { openMediaPreview } from '#/composables/useMediaPreview';
import {
  getMediaKindByExt,
  isAudioExt,
  isMediaExt,
  isVideoExt,
} from '#/utils/media-types';

export type { FormFileContext };

function appendFormFileContext(
  query: URLSearchParams,
  formContext?: FormFileContext,
) {
  if (formContext?.formCode && formContext?.pk) {
    query.set('formCode', formContext.formCode);
    query.set('pk', formContext.pk);
  }
}

export function formFileContextFromQuery(
  query: Record<string, unknown>,
): FormFileContext | undefined {
  const formCode = String(query.formCode || '').trim();
  const pk = String(query.pk || '').trim();
  if (formCode && pk) {
    return { formCode, pk };
  }
  return undefined;
}

/** 记录最近打开（静默，不打断主流程） */
function trackRecentOpened(fileId?: string) {
  if (!fileId) return;
  void recordRecentOpened(fileId).catch(() => {
    // ignore
  });
}

/** 浏览器可灯箱预览的图片（不含 heic/heif：多数环境无法解码） */
const IMAGE_EXTS = new Set([
  'bmp',
  'gif',
  'ico',
  'jpeg',
  'jpg',
  'png',
  'svg',
  'tif',
  'tiff',
  'webp',
]);

/** 分类库会列出但不宜走 img 灯箱的格式 */
const IMAGE_DOWNLOAD_ONLY_EXTS = new Set(['heic', 'heif']);

/**
 * 代码/文本在线编辑支持的扩展名（与后端 CODE_EDITABLE_EXTS 对齐）
 * 含 html/md/txt/xml 等：openFileSmart 优先于 OnlyOffice
 */
const CODE_EXTS = new Set([
  'bash',
  'c',
  'cfg',
  'cjs',
  'cmake',
  'conf',
  'cpp',
  'cs',
  'css',
  'cts',
  'dockerfile',
  'editorconfig',
  'env',
  'fish',
  'gitignore',
  'go',
  'graphql',
  'h',
  'hpp',
  'htm',
  'html',
  'ini',
  'java',
  'js',
  'json',
  'jsx',
  'kt',
  'less',
  'log',
  'lua',
  'makefile',
  'mdx',
  'mjs',
  'mts',
  'php',
  'pl',
  'prettierrc',
  'proto',
  'ps1',
  'py',
  'r',
  'rb',
  'rs',
  'sass',
  'scala',
  'scss',
  'sh',
  'sql',
  'styl',
  'svelte',
  'swift',
  'toml',
  'ts',
  'tsx',
  'txt',
  'vue',
  'xhtml',
  'xml',
  'yaml',
  'yml',
  'zsh',
]);

/** 无扩展名但应按代码文件打开的文件名（与后端 CODE_EDITABLE_BASENAMES 对齐） */
const CODE_BASENAMES = new Set([
  'dockerfile',
  'makefile',
  'gitignore',
  'editorconfig',
  'prettierrc',
]);

/** OnlyOffice Docs 支持的格式（与后端 OFFICE_EXT_MAP 对齐；不含图片） */
const OFFICE_EXTS = new Set([
  // word
  'doc',
  'docm',
  'docx',
  'dot',
  'dotm',
  'dotx',
  'epub',
  'fb2',
  'fodt',
  'hml',
  'htm',
  'html',
  'hwp',
  'hwpx',
  'mht',
  'mhtml',
  'odt',
  'ott',
  'pages',
  'rtf',
  'stw',
  'sxw',
  'txt',
  'wps',
  'wpt',
  'xml',
  // cell
  'csv',
  'et',
  'ett',
  'fods',
  'numbers',
  'ods',
  'ots',
  'sxc',
  'tsv',
  'xls',
  'xlsb',
  'xlsm',
  'xlsx',
  'xlt',
  'xltm',
  'xltx',
  // slide
  'dps',
  'dpt',
  'fodp',
  'key',
  'odg',
  'odp',
  'otp',
  'pot',
  'potm',
  'potx',
  'pps',
  'ppsm',
  'ppsx',
  'ppt',
  'pptm',
  'pptx',
  'sxi',
  // pdf
  'djvu',
  'docxf',
  'oform',
  'oxps',
  'pdf',
  'xps',
  // diagram
  'vsdm',
  'vsdx',
  'vssm',
  'vssx',
  'vstm',
  'vstx',
]);

let onlyOfficeEnabledCache: boolean | null = null;
let onlyOfficeStatusPromise: null | Promise<boolean> = null;

export function getFileExtFromName(
  fileName?: string,
  fileType?: string,
): string {
  const normalize = (value?: string) => {
    let raw = (value || '').replace(/^\./, '').toLowerCase();
    if (raw === 'markdown') return 'md';
    if (raw.includes('/')) {
      const mimeExt = raw.split('/').pop() || '';
      return mimeExt === 'markdown' ? 'md' : mimeExt;
    }
    return raw;
  };

  const fromType = normalize(fileType);
  // 显式扩展名优先（避免文件名无后缀或不含点时误判）
  if (fromType && /^[a-z0-9]{1,10}$/.test(fromType)) {
    return fromType;
  }

  const fromName = fileName?.includes('.')
    ? normalize(fileName.split('.').pop())
    : '';
  if (fromName || fromType) {
    return fromName || fromType;
  }

  // Dockerfile / Makefile 等无扩展名文件
  const base =
    (fileName || '').replace(/\\/g, '/').split('/').pop()?.toLowerCase() || '';
  const bare = base.replace(/^\./, '');
  if (CODE_BASENAMES.has(base) || CODE_BASENAMES.has(bare)) {
    return bare;
  }
  return '';
}

export function isMarkdownFile(fileName?: string, fileType?: string): boolean {
  const ext = getFileExtFromName(fileName, fileType);
  if (ext === 'md' || ext === 'markdown') return true;
  const fromType = (fileType || '').replace(/^\./, '').toLowerCase();
  return fromType === 'md' || fromType === 'markdown';
}

export function isImageFile(fileName?: string, fileType?: string): boolean {
  return IMAGE_EXTS.has(getFileExtFromName(fileName, fileType));
}

/** HEIC 等浏览器难以直接预览的图片格式（分类库仍会列出） */
export function isImageDownloadOnlyFile(
  fileName?: string,
  fileType?: string,
): boolean {
  return IMAGE_DOWNLOAD_ONLY_EXTS.has(getFileExtFromName(fileName, fileType));
}

export function isVideoFile(fileName?: string, fileType?: string): boolean {
  return isVideoExt(getFileExtFromName(fileName, fileType));
}

export function isAudioFile(fileName?: string, fileType?: string): boolean {
  return isAudioExt(getFileExtFromName(fileName, fileType));
}

export function isMediaFile(fileName?: string, fileType?: string): boolean {
  return isMediaExt(getFileExtFromName(fileName, fileType));
}

export function getMediaKind(
  fileName?: string,
  fileType?: string,
): 'audio' | 'video' | null {
  return getMediaKindByExt(getFileExtFromName(fileName, fileType));
}

export function isOfficeFile(fileName?: string, fileType?: string): boolean {
  const fromType = (fileType || '').replace(/^\./, '').toLowerCase();
  if (fromType && OFFICE_EXTS.has(fromType)) {
    return true;
  }
  return OFFICE_EXTS.has(getFileExtFromName(fileName, fileType));
}

export function isCodeFile(fileName?: string, fileType?: string): boolean {
  // Markdown 走 ZQ Mark 编辑器，不再视为代码文件
  if (isMarkdownFile(fileName, fileType)) {
    return false;
  }
  const fromType = (fileType || '').replace(/^\./, '').toLowerCase();
  if (fromType && CODE_EXTS.has(fromType)) {
    return true;
  }
  if (CODE_EXTS.has(getFileExtFromName(fileName, fileType))) {
    return true;
  }
  const base =
    (fileName || '').replace(/\\/g, '/').split('/').pop()?.toLowerCase() || '';
  const bare = base.replace(/^\./, '');
  return CODE_BASENAMES.has(base) || CODE_BASENAMES.has(bare);
}

/** 代码编辑器可打开的扩展名（不含 md） */
export function getCodeEditableExts(): string[] {
  return [...CODE_EXTS].sort();
}

/** 无扩展名但可按代码打开的文件名 */
export function getCodeEditableBasenames(): string[] {
  return [...CODE_BASENAMES].sort();
}

/** `<input accept>`：与 isCodeFile 对齐 */
export function getCodeFileAcceptAttr(): string {
  const exts = getCodeEditableExts()
    .map((e) => `.${e}`)
    .join(',');
  const basenames = getCodeEditableBasenames()
    .map((n) => {
      if (n === 'dockerfile') return 'Dockerfile,.dockerfile';
      if (n === 'makefile') return 'Makefile,.makefile';
      return `.${n}`;
    })
    .join(',');
  return `${exts},${basenames},text/plain`;
}

export function getMarkdownFileAcceptAttr(): string {
  return '.md,.markdown,text/markdown';
}

/** 列表 API fileExts：Markdown 树 */
export function getMarkdownTreeFileExts(): string[] {
  return ['md', 'markdown'];
}

/** 列表 API fileExts：代码树（不含 md） */
export function getCodeTreeFileExts(): string[] {
  return getCodeEditableExts();
}

/** OnlyOffice 可打开的扩展名列表 */
export function getOfficeEditableExts(): string[] {
  return [...OFFICE_EXTS].sort();
}

/** 列表 API fileExts：办公文档树 */
export function getOfficeTreeFileExts(): string[] {
  return getOfficeEditableExts();
}

/** `<input accept>`：与 isOfficeFile 对齐 */
export function getOfficeFileAcceptAttr(): string {
  return getOfficeEditableExts()
    .map((e) => `.${e}`)
    .join(',');
}

/** 扩展名 → CodeMirror 语言（未映射则走纯文本） */
export function getCodeLanguageFromExt(ext?: string): string {
  const e = (ext || '').replace(/^\./, '').toLowerCase();
  const map: Record<string, string> = {
    js: 'javascript',
    jsx: 'javascript',
    mjs: 'javascript',
    cjs: 'javascript',
    ts: 'typescript',
    tsx: 'typescript',
    mts: 'typescript',
    cts: 'typescript',
    vue: 'html',
    svelte: 'html',
    py: 'python',
    sql: 'sql',
    json: 'json',
    html: 'html',
    htm: 'html',
    xhtml: 'html',
    css: 'css',
    scss: 'css',
    less: 'css',
    sass: 'css',
    styl: 'css',
    md: 'markdown',
    markdown: 'markdown',
    mdx: 'markdown',
    xml: 'xml',
    yaml: 'yaml',
    yml: 'yaml',
    txt: 'plaintext',
  };
  return map[e] || 'plaintext';
}

export async function isOnlyOfficeEnabled(): Promise<boolean> {
  if (onlyOfficeEnabledCache !== null) {
    return onlyOfficeEnabledCache;
  }
  if (!onlyOfficeStatusPromise) {
    onlyOfficeStatusPromise = getOnlyOfficeStatus()
      .then((res: any) => {
        const data = res?.data ?? res;
        onlyOfficeEnabledCache = Boolean(data?.enabled);
        return onlyOfficeEnabledCache!;
      })
      .catch(() => {
        // 网络/鉴权失败不写入缓存，避免整页会话内永久回退到本地预览
        return false;
      })
      .finally(() => {
        onlyOfficeStatusPromise = null;
      });
  }
  return onlyOfficeStatusPromise;
}

export function clearOnlyOfficeStatusCache() {
  onlyOfficeEnabledCache = null;
}

/** 在新标签页打开 ZQ 文件预览页（vue-office） */
export function openFilePreviewPage(
  fileId: string,
  fileName?: string,
  fileExt?: string,
  formContext?: FormFileContext,
): void {
  const ext = getFileExtFromName(fileName, fileExt);
  const query = new URLSearchParams({
    name: fileName || '',
    ext,
  });
  appendFormFileContext(query, formContext);
  window.open(`/file-preview/${fileId}?${query.toString()}`, '_blank');
}

/** 在新标签页打开音视频预览页（全局 Host 不可用时的回退） */
export function openMediaPreviewPage(
  fileId: string,
  fileName?: string,
  fileExt?: string,
  options?: {
    playlistQuery?: import('#/composables/mediaPlaylist').MediaPlaylistQuery;
    formContext?: FormFileContext;
  },
): void {
  const ext = getFileExtFromName(fileName, fileExt);
  const query = new URLSearchParams({
    name: fileName || '',
    ext,
  });
  const ctx = playlistQueryToRouteParams(options?.playlistQuery);
  Object.entries(ctx).forEach(([key, value]) => {
    if (value != null && value !== '') query.set(key, String(value));
  });
  appendFormFileContext(query, options?.formContext);
  window.open(`/file-media-preview/${fileId}?${query.toString()}`, '_blank');
}

/** 在新标签页打开 OnlyOffice 编辑/预览页 */
export function openFileEditorPage(
  fileId: string,
  fileName?: string,
  fileExt?: string,
  mode: 'edit' | 'view' = 'edit',
  options?: { rootId?: string; rootName?: string },
): void {
  const ext = getFileExtFromName(fileName, fileExt);
  const query = new URLSearchParams({
    name: fileName || '',
    ext,
    mode,
  });
  if (options?.rootId) {
    query.set('rootId', options.rootId);
    if (options.rootName) query.set('rootName', options.rootName);
  }
  window.open(`/file-editor/${fileId}?${query.toString()}`, '_blank');
}

/** 在新标签页打开代码编辑/预览页 */
export function openFileCodeEditorPage(
  fileId: string,
  fileName?: string,
  fileExt?: string,
  mode: 'edit' | 'view' = 'edit',
  formContext?: FormFileContext,
  options?: { rootId?: string; rootName?: string },
): void {
  const ext = getFileExtFromName(fileName, fileExt);
  const query = new URLSearchParams({
    name: fileName || '',
    ext,
    mode,
  });
  if (options?.rootId) {
    query.set('rootId', options.rootId);
    if (options.rootName) query.set('rootName', options.rootName);
  }
  appendFormFileContext(query, formContext);
  window.open(`/file-code-editor/${fileId}?${query.toString()}`, '_blank');
}

/** 文件夹模式路由占位 id（未选定具体 Markdown / 代码 / 办公文件） */
export const MARKDOWN_EDITOR_FOLDER_SENTINEL = '__folder__';
export const CODE_EDITOR_FOLDER_SENTINEL = '__folder__';
export const OFFICE_EDITOR_FOLDER_SENTINEL = '__folder__';

/** 在新标签页打开 Markdown（ZQ Mark）编辑页 */
export function openFileMarkdownEditorPage(
  fileId: string,
  fileName?: string,
  fileExt?: string,
  mode: 'edit' | 'view' = 'edit',
  formContext?: FormFileContext,
  options?: { rootId?: string; rootName?: string },
): void {
  const ext = getFileExtFromName(fileName, fileExt) || 'md';
  const query = new URLSearchParams({
    name: fileName || '',
    ext,
    mode,
  });
  if (options?.rootId) {
    query.set('rootId', options.rootId);
    if (options.rootName) query.set('rootName', options.rootName);
  }
  appendFormFileContext(query, formContext);
  window.open(`/file-markdown-editor/${fileId}?${query.toString()}`, '_blank');
}

/**
 * 以指定网盘文件夹为树根，打开 Markdown 编辑页（右侧先为空，从左侧选文件）。
 */
export function openFileMarkdownEditorFolder(
  folderId: string,
  folderName?: string,
): void {
  const query = new URLSearchParams({
    rootId: folderId,
  });
  if (folderName) query.set('rootName', folderName);
  window.open(
    `/file-markdown-editor/${MARKDOWN_EDITOR_FOLDER_SENTINEL}?${query.toString()}`,
    '_blank',
  );
}

/**
 * 以指定网盘文件夹为树根，打开代码编辑页（右侧先为空，从左侧选文件）。
 */
export function openFileCodeEditorFolder(
  folderId: string,
  folderName?: string,
): void {
  const query = new URLSearchParams({
    rootId: folderId,
  });
  if (folderName) query.set('rootName', folderName);
  window.open(
    `/file-code-editor/${CODE_EDITOR_FOLDER_SENTINEL}?${query.toString()}`,
    '_blank',
  );
}

/**
 * 以指定网盘文件夹为树根，打开 OnlyOffice 编辑页（右侧先为空，从左侧选文件）。
 */
export function openFileEditorFolder(
  folderId: string,
  folderName?: string,
): void {
  const query = new URLSearchParams({
    rootId: folderId,
  });
  if (folderName) query.set('rootName', folderName);
  window.open(
    `/file-editor/${OFFICE_EDITOR_FOLDER_SENTINEL}?${query.toString()}`,
    '_blank',
  );
}

/** 全文件预览工作区文件夹占位 id */
export const WORKSPACE_PREVIEW_FOLDER_SENTINEL = '__folder__';

/** 在新标签页打开全文件工作区（有权限时可编辑） */
export function openFileWorkspacePreviewPage(
  fileId: string,
  fileName?: string,
  fileExt?: string,
  options?: { rootId?: string; rootName?: string },
): void {
  const ext = getFileExtFromName(fileName, fileExt);
  const query = new URLSearchParams({
    name: fileName || '',
    ext,
  });
  if (options?.rootId) {
    query.set('rootId', options.rootId);
    if (options.rootName) query.set('rootName', options.rootName);
  }
  window.open(
    `/file-workspace/${fileId}?${query.toString()}`,
    '_blank',
  );
}

/**
 * 以指定网盘文件夹为树根，打开全文件工作区（右侧先为空，从左侧选文件）。
 */
export function openFileWorkspacePreviewFolder(
  folderId: string,
  folderName?: string,
): void {
  const query = new URLSearchParams({
    rootId: folderId,
  });
  if (folderName) query.set('rootName', folderName);
  window.open(
    `/file-workspace/${WORKSPACE_PREVIEW_FOLDER_SENTINEL}?${query.toString()}`,
    '_blank',
  );
}

/**
 * 网盘列表默认打开：
 * - 图片不走此处（由调用方灯箱处理）
 * - 音视频 → 弹层播放器（Host 未挂载时回退独立全屏预览页）
 * - 其余 → 全文件工作区（有编辑权限时可编辑）
 */
export async function openFileFromFileManager(
  fileId: string,
  fileName?: string,
  fileExt?: string,
  options?: {
    /** 播放列表查询条件（分类库 / 同目录分页续载） */
    playlistQuery?: import('#/composables/mediaPlaylist').MediaPlaylistQuery;
    /** 全面预览工作区左侧树根文件夹（通常为文件所在目录） */
    rootId?: string;
    rootName?: string;
  },
): Promise<'media' | 'workspace'> {
  if (!fileId) return 'workspace';
  const id = String(fileId);
  const ext = getFileExtFromName(fileName, fileExt);
  if (!isImageFile(fileName, ext) && isMediaFile(fileName, ext)) {
    const playlistQuery =
      options?.playlistQuery ?? ({ source: 'folder' as const });
    const opened = openMediaPreview({
      fileId: id,
      fileName,
      fileExt: ext,
      playlistQuery,
    });
    if (!opened) {
      trackRecentOpened(id);
      openMediaPreviewPage(id, fileName, ext, { playlistQuery });
    }
    return 'media';
  }
  trackRecentOpened(id);
  openFileWorkspacePreviewPage(id, fileName, ext, {
    rootId: options?.rootId,
    rootName: options?.rootName,
  });
  return 'workspace';
}

/**
 * 智能打开：
 * - 图片不走此处（由调用方灯箱处理）
 * - 音视频 → Video.js 全局播放器（Host 未挂载时回退新标签页）
 * - Markdown（.md / .markdown）→ ZQ Mark 全页编辑器
 * - 其他代码/文本 → CodeMirror（优先于 OnlyOffice）
 * - OnlyOffice 已启用且为办公格式 → 编辑/预览页
 * - 否则 → vue-office 本地预览页
 *
 * 有 formContext 时：跟随表单数据权限；跳过 OnlyOffice（其配置仍走文件 ACL）。
 */
export async function openFileSmart(
  fileId: string,
  fileName?: string,
  fileExt?: string,
  options?: {
    mode?: 'edit' | 'view';
    /** 播放列表查询条件（分类库 / 同目录分页续载） */
    playlistQuery?: import('#/composables/mediaPlaylist').MediaPlaylistQuery;
    /** 首屏乐观列表（可选） */
    playlist?: import('#/composables/useMediaPreview').MediaPlaylistItem[];
    /** 表单附件业务上下文 */
    formContext?: FormFileContext;
    /** Markdown / 代码编辑页左侧树根文件夹（通常为文件所在目录） */
    rootId?: string;
    rootName?: string;
  },
): Promise<'code' | 'editor' | 'markdown' | 'media' | 'preview'> {
  const ext = getFileExtFromName(fileName, fileExt);
  const formContext = options?.formContext;
  if (!isImageFile(fileName, ext) && isMediaFile(fileName, ext)) {
    // 必须静态导入同一模块实例；动态 import 在 Vite/HMR 下可能拿到另一份
    // hostMounted，导致误判未挂载并 window.open 新标签页
    // 记账：弹层由 openMediaPreview 负责；独立页在此补记（避免双记）
    // 外部打开一律带上 playlistQuery；侧栏内切曲不传以保留当前数据源
    const playlistQuery = formContext
      ? undefined
      : options?.playlistQuery ?? {
          source: 'folder' as const,
        };
    const opened = openMediaPreview({
      fileId,
      fileName,
      fileExt: ext,
      ...(playlistQuery ? { playlistQuery } : {}),
      formContext,
      ...(!formContext && options?.playlist?.length
        ? { playlist: options.playlist }
        : {}),
    });
    if (!opened) {
      trackRecentOpened(fileId);
      openMediaPreviewPage(fileId, fileName, ext, {
        ...(playlistQuery ? { playlistQuery } : {}),
        formContext,
      });
    }
    return 'media';
  }
  if (!isImageFile(fileName, ext) && isMarkdownFile(fileName, ext)) {
    trackRecentOpened(fileId);
    openFileMarkdownEditorPage(
      fileId,
      fileName,
      ext,
      options?.mode || 'edit',
      formContext,
      options?.rootId
        ? { rootId: options.rootId, rootName: options.rootName }
        : undefined,
    );
    return 'markdown';
  }
  if (!isImageFile(fileName, ext) && isCodeFile(fileName, ext)) {
    // 与 Markdown 一致：直接打开全页代码工作区（不再优先弹层预览）
    trackRecentOpened(fileId);
    openFileCodeEditorPage(
      fileId,
      fileName,
      ext,
      options?.mode || 'edit',
      formContext,
      options?.rootId
        ? { rootId: options.rootId, rootName: options.rootName }
        : undefined,
    );
    return 'code';
  }
  trackRecentOpened(fileId);
  openFilePreviewPage(fileId, fileName, ext, formContext);
  return 'preview';
}

export interface OpenKnowledgeFilePreviewOptions {
  fileId: string;
  fileName?: string;
  fileType?: string;
  onImagePreview?: (url: string) => void | Promise<void>;
}

/** 打开知识库文档原文件（图片走回调，其余走智能打开） */
export async function openKnowledgeFilePreview(
  options: OpenKnowledgeFilePreviewOptions,
): Promise<'editor' | 'image' | 'media' | 'page'> {
  const { fileId, fileName, fileType, onImagePreview } = options;

  if (isImageFile(fileName, fileType) && onImagePreview) {
    const url = await getFileUrl(fileId);
    await onImagePreview(url);
    return 'image';
  }

  const kind = await openFileSmart(fileId, fileName, fileType);
  if (kind === 'media') return 'media';
  return kind === 'editor' || kind === 'code' || kind === 'markdown'
    ? 'editor'
    : 'page';
}
