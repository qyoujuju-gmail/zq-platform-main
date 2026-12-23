import audioIcon from './audio.svg';
import cloudIcon from './cloud.svg';
import codeIcon from './code.svg';
import documentsIcon from './documents.svg';
import excelIcon from './excel.svg';
import folderIcon from './folder.svg';
import homeIcon from './home.svg';
import imageIcon from './image.svg';
import myAudioIcon from './my-audio.svg';
import myFilesIcon from './my-files.svg';
import myImagesIcon from './my-images.svg';
import myVideosIcon from './my-videos.svg';
import pdfIcon from './pdf.svg';
import pptIcon from './ppt.svg';
import recentIcon from './recent.svg';
import sharedIcon from './shared.svg';
import trashIcon from './trash.svg';
import txtIcon from './txt.svg';
import unknownIcon from './unknown.svg';
import videoIcon from './video.svg';
import wordIcon from './word.svg';
import zipIcon from './zip.svg';

const EXT_MAP: Record<string, string> = {
  // PDF
  pdf: pdfIcon,
  // Word
  doc: wordIcon,
  docx: wordIcon,
  odt: wordIcon,
  rtf: wordIcon,
  // Excel
  xls: excelIcon,
  xlsx: excelIcon,
  csv: excelIcon,
  ods: excelIcon,
  // PPT
  ppt: pptIcon,
  pptx: pptIcon,
  odp: pptIcon,
  // 图片
  jpg: imageIcon,
  jpeg: imageIcon,
  png: imageIcon,
  gif: imageIcon,
  bmp: imageIcon,
  svg: imageIcon,
  webp: imageIcon,
  ico: imageIcon,
  tiff: imageIcon,
  tif: imageIcon,
  heic: imageIcon,
  avif: imageIcon,
  // 视频
  mp4: videoIcon,
  m4v: videoIcon,
  avi: videoIcon,
  mov: videoIcon,
  mkv: videoIcon,
  webm: videoIcon,
  ogv: videoIcon,
  flv: videoIcon,
  wmv: videoIcon,
  // 音频
  mp3: audioIcon,
  m4a: audioIcon,
  wav: audioIcon,
  ogg: audioIcon,
  oga: audioIcon,
  flac: audioIcon,
  aac: audioIcon,
  opus: audioIcon,
  weba: audioIcon,
  wma: audioIcon,
  // 压缩
  zip: zipIcon,
  rar: zipIcon,
  '7z': zipIcon,
  tar: zipIcon,
  gz: zipIcon,
  bz2: zipIcon,
  xz: zipIcon,
  tgz: zipIcon,
  // 代码
  js: codeIcon,
  ts: codeIcon,
  jsx: codeIcon,
  tsx: codeIcon,
  vue: codeIcon,
  svelte: codeIcon,
  py: codeIcon,
  java: codeIcon,
  c: codeIcon,
  cpp: codeIcon,
  h: codeIcon,
  hpp: codeIcon,
  cs: codeIcon,
  go: codeIcon,
  rs: codeIcon,
  rb: codeIcon,
  php: codeIcon,
  swift: codeIcon,
  kt: codeIcon,
  scala: codeIcon,
  lua: codeIcon,
  r: codeIcon,
  pl: codeIcon,
  sh: codeIcon,
  bash: codeIcon,
  zsh: codeIcon,
  bat: codeIcon,
  cmd: codeIcon,
  ps1: codeIcon,
  html: codeIcon,
  htm: codeIcon,
  css: codeIcon,
  scss: codeIcon,
  sass: codeIcon,
  less: codeIcon,
  sql: codeIcon,
  graphql: codeIcon,
  proto: codeIcon,
  dockerfile: codeIcon,
  makefile: codeIcon,
  cmake: codeIcon,
  json: codeIcon,
  xml: codeIcon,
  yaml: codeIcon,
  yml: codeIcon,
  toml: codeIcon,
  // 纯文本
  txt: txtIcon,
  md: txtIcon,
  markdown: txtIcon,
  log: txtIcon,
  ini: txtIcon,
  conf: txtIcon,
  cfg: txtIcon,
  env: txtIcon,
  // 文件夹
  folder: folderIcon,
};

/**
 * 根据文件扩展名获取对应的文件类型图标
 * @param ext 文件扩展名（带或不带点号）；传 `folder` 可获取文件夹图标
 * @returns SVG 图标路径
 */
export function getFileTypeIcon(ext?: null | string): string {
  if (!ext) return unknownIcon;
  const normalized = ext.toLowerCase().replace(/^\./, '');
  // 兼容 "name.ext" 形式（部分调用方会传入完整文件名）
  const pureExt = normalized.includes('.')
    ? (normalized.split('.').pop() ?? normalized)
    : normalized;
  return EXT_MAP[pureExt] || unknownIcon;
}

/**
 * 根据文件项（文件夹 / 扩展名）获取图标
 */
export function getItemFileIcon(item: {
  file_ext?: null | string;
  file_type?: null | string;
  fileType?: null | string;
  name?: null | string;
  type?: null | string;
}): string {
  const type = item.file_type || item.fileType || item.type;
  if (type === 'folder') return folderIcon;
  return getFileTypeIcon(item.file_ext || item.name);
}

export {
  audioIcon,
  cloudIcon,
  codeIcon,
  documentsIcon,
  excelIcon,
  folderIcon,
  homeIcon,
  imageIcon,
  myAudioIcon,
  myFilesIcon,
  myImagesIcon,
  myVideosIcon,
  pdfIcon,
  pptIcon,
  recentIcon,
  sharedIcon,
  trashIcon,
  txtIcon,
  unknownIcon,
  videoIcon,
  wordIcon,
  zipIcon,
};
