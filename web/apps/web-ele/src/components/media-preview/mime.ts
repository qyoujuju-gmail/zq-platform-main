/** 扩展名 → MIME；未知返回 undefined，交由浏览器嗅探 */
export function mimeFromExt(ext?: string): string | undefined {
  const e = (ext || '').replace(/^\./, '').toLowerCase();
  const map: Record<string, string> = {
    '3gp': 'video/3gpp',
    aac: 'audio/aac',
    avi: 'video/x-msvideo',
    flac: 'audio/flac',
    flv: 'video/x-flv',
    m4a: 'audio/mp4',
    m4v: 'video/mp4',
    mkv: 'video/x-matroska',
    mov: 'video/quicktime',
    mp3: 'audio/mpeg',
    mp4: 'video/mp4',
    oga: 'audio/ogg',
    ogg: 'audio/ogg',
    ogv: 'video/ogg',
    opus: 'audio/opus',
    wav: 'audio/wav',
    weba: 'audio/webm',
    webm: 'video/webm',
    wma: 'audio/x-ms-wma',
    wmv: 'video/x-ms-wmv',
  };
  return map[e];
}
