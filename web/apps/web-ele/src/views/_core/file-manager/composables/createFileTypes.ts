/** 网盘「新建文件」菜单类型 */

export interface CreateFileTypeOption {
  /** 菜单项前是否加分割线 */
  divided?: boolean;
  /** 自定义类型无固定扩展名 */
  ext: string;
  id: string;
  labelKey: string;
  mime: string;
  office?: boolean;
}

export const CREATE_FILE_TYPES: CreateFileTypeOption[] = [
  {
    id: 'md',
    ext: 'md',
    mime: 'text/markdown',
    divided: true,
    labelKey: 'file-manager.createFileType.md',
  },
  {
    id: 'docx',
    ext: 'docx',
    mime: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    office: true,
    labelKey: 'file-manager.createFileType.docx',
  },
  {
    id: 'xlsx',
    ext: 'xlsx',
    mime: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    office: true,
    labelKey: 'file-manager.createFileType.xlsx',
  },
  {
    id: 'pptx',
    ext: 'pptx',
    mime: 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    office: true,
    labelKey: 'file-manager.createFileType.pptx',
  },
  {
    id: 'json',
    ext: 'json',
    mime: 'application/json',
    divided: true,
    labelKey: 'file-manager.createFileType.json',
  },
  {
    id: 'js',
    ext: 'js',
    mime: 'text/javascript',
    labelKey: 'file-manager.createFileType.js',
  },
  {
    id: 'py',
    ext: 'py',
    mime: 'text/x-python',
    labelKey: 'file-manager.createFileType.py',
  },
  {
    id: 'custom',
    ext: '',
    mime: 'application/octet-stream',
    divided: true,
    labelKey: 'file-manager.createFileType.custom',
  },
];

/** 与后端 BLOCKED_EXTENSIONS 对齐（不含点） */
export const BLOCKED_CREATE_EXTS = new Set([
  'exe',
  'bat',
  'cmd',
  'com',
  'msi',
  'scr',
  'pif',
  'vbs',
  'wsh',
  'wsf',
]);

const INVALID_NAME_CHARS = /[\\/:*?"<>|]/;

export function getCreateFileType(
  id: string,
): CreateFileTypeOption | undefined {
  return CREATE_FILE_TYPES.find((item) => item.id === id);
}

/** 无扩展名但允许作为自定义文件名的常见文件 */
const BARE_FILENAMES = new Set([
  'dockerfile',
  'makefile',
  'gitignore',
  'editorconfig',
  'prettierrc',
]);

export function hasInvalidFileNameChars(name: string): boolean {
  return INVALID_NAME_CHARS.test(name);
}

export function fileExtOf(name: string): string {
  const base = name.replace(/\\/g, '/').split('/').pop() || '';
  const lower = base.toLowerCase();
  const bare = lower.replace(/^\./, '');
  if (!base.includes('.') || base.endsWith('.')) {
    return BARE_FILENAMES.has(lower) || BARE_FILENAMES.has(bare) ? bare : '';
  }
  return (base.split('.').pop() || '').toLowerCase();
}

/**
 * 按所选类型规范化文件名。
 * 自定义类型保留用户输入；预设类型在缺扩展名或扩展名不同时补上对应后缀。
 */
export function normalizeCreateFileName(
  raw: string,
  type: CreateFileTypeOption,
): string {
  const name = raw.trim();
  if (!name) return '';
  if (type.id === 'custom' || !type.ext) return name.replace(/\.$/, '');

  const stem =
    (name.includes('.') ? name.replace(/\.[^.]+$/, '') : name).replace(
      /\.$/,
      '',
    ) || 'untitled';
  return `${stem}.${type.ext}`;
}

export function isBlockedCreateExt(name: string): boolean {
  const ext = fileExtOf(name);
  return Boolean(ext) && BLOCKED_CREATE_EXTS.has(ext);
}

/** 自定义类型必须带扩展名，或使用 Dockerfile 等无后缀文件名 */
export function customNameNeedsExt(name: string): boolean {
  const trimmed = name.trim();
  if (!trimmed) return true;
  const lower = trimmed.toLowerCase();
  const bare = lower.replace(/^\./, '');
  if (BARE_FILENAMES.has(lower) || BARE_FILENAMES.has(bare)) return false;
  return !trimmed.includes('.') || trimmed.endsWith('.');
}
