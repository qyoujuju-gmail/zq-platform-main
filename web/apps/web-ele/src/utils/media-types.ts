/**
 * 音视频预览扩展名（单一数据源）
 * - .ogg 归音频，.ogv / .webm 归视频
 */
export const VIDEO_EXTS = new Set([
  '3gp',
  'avi',
  'flv',
  'm4v',
  'mkv',
  'mov',
  'mp4',
  'ogv',
  'webm',
  'wmv',
]);

export const AUDIO_EXTS = new Set([
  'aac',
  'flac',
  'm4a',
  'mp3',
  'oga',
  'ogg',
  'opus',
  'wav',
  'weba',
  'wma',
]);

export function isVideoExt(ext?: string): boolean {
  const e = (ext || '').replace(/^\./, '').toLowerCase();
  return VIDEO_EXTS.has(e);
}

export function isAudioExt(ext?: string): boolean {
  const e = (ext || '').replace(/^\./, '').toLowerCase();
  return AUDIO_EXTS.has(e);
}

export function isMediaExt(ext?: string): boolean {
  return isVideoExt(ext) || isAudioExt(ext);
}

export function getMediaKindByExt(
  ext?: string,
): 'audio' | 'video' | null {
  if (isVideoExt(ext)) return 'video';
  if (isAudioExt(ext)) return 'audio';
  return null;
}
