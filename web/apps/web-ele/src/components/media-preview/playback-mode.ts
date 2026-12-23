/** 媒体播放模式 */
export type MediaPlaybackMode = 'auto' | 'loop-one' | 'loop-all' | 'stop';

export const MEDIA_PLAYBACK_MODES: MediaPlaybackMode[] = [
  'auto',
  'loop-one',
  'loop-all',
  'stop',
];

const STORAGE_KEY = 'zq-media-playback-mode';

export function isMediaPlaybackMode(value: unknown): value is MediaPlaybackMode {
  return (
    typeof value === 'string' &&
    (MEDIA_PLAYBACK_MODES as string[]).includes(value)
  );
}

export function readPlaybackMode(): MediaPlaybackMode {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (isMediaPlaybackMode(raw)) return raw;
  } catch {
    // ignore
  }
  return 'auto';
}

export function writePlaybackMode(mode: MediaPlaybackMode) {
  try {
    localStorage.setItem(STORAGE_KEY, mode);
  } catch {
    // ignore
  }
}
