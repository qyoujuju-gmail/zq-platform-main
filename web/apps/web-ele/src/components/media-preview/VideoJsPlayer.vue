<script lang="ts">
/** 模块级语言缓存，避免每个播放器实例重复加载 */
const loadedLanguages = new Set<string>(['en']);

const PREFS_KEY = 'zq-media-player-prefs';

type PlayerPrefs = {
  volume?: number;
  muted?: boolean;
  rate?: number;
};

function loadPrefs(): PlayerPrefs {
  try {
    return JSON.parse(localStorage.getItem(PREFS_KEY) || '{}') as PlayerPrefs;
  } catch {
    return {};
  }
}

function savePrefs(partial: PlayerPrefs) {
  try {
    localStorage.setItem(PREFS_KEY, JSON.stringify({ ...loadPrefs(), ...partial }));
  } catch {
    // ignore quota / private mode
  }
}
</script>

<script setup lang="ts">
import type Player from 'video.js/dist/types/player';

import {
  createVNode,
  getCurrentInstance,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  render,
  watch,
} from 'vue';

import { preferences } from '@vben/preferences';
import videojs from 'video.js';

import { mimeFromExt } from './mime';
import type { MediaPlaybackMode } from './playback-mode';
import PlaybackModeMenu from './PlaybackModeMenu.vue';

import 'video.js/dist/video-js.css';
import './videojs-player.css';

const props = withDefaults(
  defineProps<{
    src: string;
    kind: 'audio' | 'video';
    fileExt?: string;
    poster?: string;
    /** 加载完成后自动播放（用于列表连播/切换） */
    autoplay?: boolean;
    /** 单集循环 */
    loop?: boolean;
    /** 传入后在控制条右侧挂载播放模式 */
    playbackMode?: MediaPlaybackMode;
  }>(),
  {
    autoplay: false,
    loop: false,
  },
);

const emit = defineEmits<{
  error: [];
  ready: [];
  playing: [];
  paused: [];
  ended: [];
  'update:playbackMode': [value: MediaPlaybackMode];
}>();

const instance = getCurrentInstance();
const containerRef = ref<HTMLDivElement | null>(null);
let player: null | Player = null;
let initSeq = 0;
let suppressError = false;
let keydownHandler: ((event: KeyboardEvent) => void) | null = null;
let prefsHandlers: Array<[string, (...args: any[]) => void]> = [];
let theaterFsCleanup: (() => void) | null = null;
let modeMountEl: HTMLElement | null = null;

const PLAYBACK_STEPS = [0.5, 0.75, 1, 1.25, 1.5, 2];

function resolveVideoJsLanguage(): string {
  const locale = String(preferences.app.locale || 'zh-CN');
  if (
    locale === 'zh-TW' ||
    locale.startsWith('zh-Hant') ||
    locale === 'zh-HK'
  ) {
    return 'zh-TW';
  }
  if (locale.startsWith('zh')) return 'zh-CN';
  return 'en';
}

async function loadVideoJsLanguage(lang: string) {
  if (loadedLanguages.has(lang)) return;
  try {
    if (lang === 'zh-TW') {
      const mod = await import('video.js/dist/lang/zh-TW.json');
      videojs.addLanguage('zh-TW', (mod as any).default ?? mod);
    } else if (lang === 'zh-CN') {
      const mod = await import('video.js/dist/lang/zh-CN.json');
      videojs.addLanguage('zh-CN', (mod as any).default ?? mod);
    }
    loadedLanguages.add(lang);
  } catch (error) {
    console.warn('Video.js language pack load failed', error);
    loadedLanguages.add(lang);
  }
}

function resolveSource(
  src: string,
  ext?: string,
): { src: string; type?: string } {
  const mime = mimeFromExt(ext);
  const e = (ext || '').replace(/^\./, '').toLowerCase();
  const safeTypes = new Set([
    'mp4',
    'm4v',
    'webm',
    'ogv',
    'mp3',
    'm4a',
    'aac',
    'wav',
    'ogg',
    'oga',
    'flac',
    'opus',
    'weba',
  ]);
  if (mime && safeTypes.has(e)) {
    return { src, type: mime };
  }
  return { src };
}

function buildPlayerOptions(
  source: { src: string; type?: string },
  lang: string,
) {
  const isVideo = props.kind === 'video';
  const prefs = loadPrefs();
  return {
    controls: true,
    autoplay: !!props.autoplay,
    loop: !!props.loop,
    preload: 'auto',
    fluid: false,
    fill: true,
    responsive: false,
    audioOnlyMode: !isVideo,
    // 官方 SVG 图标（replay-10 / forward-10 / PiP / fullscreen 等）
    experimentalSvgIcons: true,
    language: lang,
    poster: props.poster || undefined,
    sources: [source],
    playbackRates: PLAYBACK_STEPS,
    // 音频常驻控制条；视频仍可自动隐藏
    inactivityTimeout: isVideo ? 2500 : 0,
    muted: !!prefs.muted,
    userActions: {
      doubleClick: isVideo,
      hotkeys: true,
      click: true,
    },
    controlBar: {
      // 与官方控制条顺序一致：左操作 + 进度 + 右操作
      children: [
        'playToggle',
        'skipBackward',
        'skipForward',
        'currentTimeDisplay',
        'progressControl',
        'remainingTimeDisplay',
        'volumePanel',
        'playbackRateMenuButton',
        ...(isVideo ? ['pictureInPictureToggle', 'fullscreenToggle'] : []),
      ],
      skipButtons: {
        backward: 10,
        forward: 10,
      },
      volumePanel: {
        inline: false,
      },
    },
  };
}

function stepPlaybackRate(p: Player, delta: number) {
  const current = p.playbackRate() || 1;
  let idx = PLAYBACK_STEPS.findIndex((rate) => Math.abs(rate - current) < 0.01);
  if (idx < 0) idx = PLAYBACK_STEPS.indexOf(1);
  const next =
    PLAYBACK_STEPS[
      Math.max(0, Math.min(PLAYBACK_STEPS.length - 1, idx + delta))
    ];
  if (next !== undefined) p.playbackRate(next);
}

function bindExtraHotkeys(p: Player) {
  const el = p.el() as HTMLElement | undefined;
  if (!el) return;
  el.setAttribute('tabindex', '0');

  keydownHandler = (event: KeyboardEvent) => {
    if (!player || player !== p) return;
    const tag = (event.target as HTMLElement | null)?.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

    const duration = p.duration() || 0;
    const current = p.currentTime() || 0;
    const volume = p.volume() ?? 1;
    const key = event.key;

    // 0-9：跳转到对应百分比（YouTube 风格）
    if (/^[0-9]$/.test(key) && duration > 0) {
      event.preventDefault();
      p.currentTime((duration * Number(key)) / 10);
      return;
    }

    switch (key) {
      case 'ArrowLeft': {
        event.preventDefault();
        p.currentTime(Math.max(0, current - 5));
        break;
      }
      case 'ArrowRight': {
        event.preventDefault();
        p.currentTime(Math.min(duration, current + 5));
        break;
      }
      case 'ArrowUp': {
        event.preventDefault();
        p.volume(Math.min(1, volume + 0.05));
        p.muted(false);
        break;
      }
      case 'ArrowDown': {
        event.preventDefault();
        p.volume(Math.max(0, volume - 0.05));
        break;
      }
      case 'Home': {
        event.preventDefault();
        p.currentTime(0);
        break;
      }
      case 'End': {
        event.preventDefault();
        if (duration > 0) p.currentTime(duration);
        break;
      }
      case 'j':
      case 'J': {
        event.preventDefault();
        p.currentTime(Math.max(0, current - 10));
        break;
      }
      case 'l':
      case 'L': {
        event.preventDefault();
        p.currentTime(Math.min(duration, current + 10));
        break;
      }
      case '<':
      case ',': {
        event.preventDefault();
        stepPlaybackRate(p, -1);
        break;
      }
      case '>':
      case '.': {
        event.preventDefault();
        stepPlaybackRate(p, 1);
        break;
      }
      default: {
        break;
      }
    }
  };

  el.addEventListener('keydown', keydownHandler);
}

function unbindExtraHotkeys(p: Player | null) {
  if (!p || !keydownHandler) return;
  const el = p.el() as HTMLElement | undefined;
  el?.removeEventListener('keydown', keydownHandler);
  keydownHandler = null;
}

function applyStoredPrefs(p: Player) {
  const prefs = loadPrefs();
  try {
    if (typeof prefs.volume === 'number' && Number.isFinite(prefs.volume)) {
      p.volume(Math.min(1, Math.max(0, prefs.volume)));
    }
    if (typeof prefs.muted === 'boolean') {
      p.muted(prefs.muted);
    }
    if (typeof prefs.rate === 'number' && PLAYBACK_STEPS.includes(prefs.rate)) {
      p.playbackRate(prefs.rate);
    }
  } catch {
    // ignore
  }
}

function bindPrefsPersistence(p: Player) {
  const onVolume = () => {
    savePrefs({ volume: p.volume() ?? 1, muted: !!p.muted() });
  };
  const onRate = () => {
    savePrefs({ rate: p.playbackRate() || 1 });
  };
  prefsHandlers = [
    ['volumechange', onVolume],
    ['ratechange', onRate],
  ];
  for (const [event, handler] of prefsHandlers) {
    p.on(event, handler);
  }
}

function unbindPrefsPersistence(p: Player | null) {
  if (!p) {
    prefsHandlers = [];
    return;
  }
  for (const [event, handler] of prefsHandlers) {
    p.off(event, handler);
  }
  prefsHandlers = [];
}

/**
 * 全屏目标改为包含播放列表的 .media-theater，
 * 避免仅 video-js 全屏后侧栏不可用。
 */
function bindTheaterFullscreen(p: Player) {
  unbindTheaterFullscreen();

  const api = (p as any).fsApi_ as
    | {
        requestFullscreen?: string;
        exitFullscreen?: string;
        fullscreenElement?: string;
        fullscreenchange?: string;
        fullscreen?: string;
        prefixed?: boolean;
      }
    | undefined;

  if (!api?.requestFullscreen || !api.fullscreenElement || !api.fullscreenchange) {
    return;
  }

  const getRoot = (): HTMLElement => {
    const theater = containerRef.value?.closest(
      '.media-theater',
    ) as HTMLElement | null;
    return theater || (p.el() as HTMLElement);
  };

  const syncFsState = () => {
    if (!player || player !== p) return;
    const root = getRoot();
    const fsEl = (document as any)[api.fullscreenElement!] as Element | null;
    let isFs = !!fsEl && (fsEl === root || fsEl === p.el());
    if (!isFs && root?.matches && api.fullscreen) {
      try {
        isFs = root.matches(`:${api.fullscreen}`);
      } catch {
        // ignore
      }
    }
    if (!!p.isFullscreen() !== isFs) {
      p.isFullscreen(isFs);
    }
    // 全屏后重新计算尺寸，避免控制条/画面错位
    if (isFs) {
      window.setTimeout(() => forcePlayerLayout(), 50);
    }
  };

  (p as any).requestFullscreenHelper_ = function requestTheaterFullscreen(
    fullscreenOptions?: Record<string, unknown>,
  ) {
    let fsOptions: Record<string, unknown> | undefined;
    if (!api.prefixed) {
      fsOptions =
        ((p as any).options_?.fullscreen?.options as
          | Record<string, unknown>
          | undefined) || {};
      if (fullscreenOptions !== undefined) {
        fsOptions = fullscreenOptions;
      }
    }

    const root = getRoot();
    const requestFn = (root as any)[api.requestFullscreen!];
    if (typeof requestFn !== 'function') {
      return undefined;
    }
    const promise = requestFn.call(root, fsOptions);
    if (promise?.then) {
      promise.then(
        () => p.isFullscreen(true),
        () => p.isFullscreen(false),
      );
    }
    return promise;
  };

  // 覆盖检测逻辑：theater 全屏时也视为播放器全屏
  (p as any).documentFullscreenChange_ = syncFsState;
  // 若切换视频时 theater 已在全屏，同步按钮状态
  syncFsState();

  theaterFsCleanup = () => {
    theaterFsCleanup = null;
  };
}

function unbindTheaterFullscreen() {
  theaterFsCleanup?.();
  theaterFsCleanup = null;
}

function unmountPlaybackModeControl() {
  if (!modeMountEl) return;
  try {
    render(null, modeMountEl);
  } catch {
    // ignore
  }
  modeMountEl.remove();
  modeMountEl = null;
}

function renderPlaybackModeMenu() {
  if (!modeMountEl || props.playbackMode == null) return;
  const vnode = createVNode(PlaybackModeMenu, {
    modelValue: props.playbackMode,
    variant: 'bar',
    'onUpdate:modelValue': (mode: MediaPlaybackMode) => {
      emit('update:playbackMode', mode);
    },
  });
  if (instance?.appContext) {
    vnode.appContext = instance.appContext;
  }
  render(vnode, modeMountEl);
}

/** 将播放模式挂到控制条右侧（倍速之后、PiP/全屏之前） */
function mountPlaybackModeControl(p: Player) {
  unmountPlaybackModeControl();
  if (props.playbackMode == null) return;

  const controlBar = (p as any).controlBar?.el?.() as HTMLElement | undefined;
  if (!controlBar) return;

  modeMountEl = document.createElement('div');
  modeMountEl.className = 'vjs-playback-mode-control vjs-control';

  const rateEl = controlBar.querySelector('.vjs-playback-rate');
  const pipEl = controlBar.querySelector('.vjs-picture-in-picture-control');
  const fsEl = controlBar.querySelector('.vjs-fullscreen-control');
  const anchor = (rateEl?.nextSibling as Element | null) || pipEl || fsEl;

  if (anchor) {
    controlBar.insertBefore(modeMountEl, anchor);
  } else {
    controlBar.append(modeMountEl);
  }

  renderPlaybackModeMenu();
}

function disposePlayer() {
  suppressError = true;
  unbindExtraHotkeys(player);
  unbindPrefsPersistence(player);
  unbindTheaterFullscreen();
  unmountPlaybackModeControl();
  if (player) {
    try {
      player.pause();
    } catch {
      // ignore
    }
    try {
      player.dispose();
    } catch {
      // ignore
    }
    player = null;
  }
  if (containerRef.value) {
    containerRef.value.innerHTML = '';
  }
}

function forcePlayerLayout() {
  if (!player || !containerRef.value) return;
  try {
    const rect = containerRef.value.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      player.dimensions(Math.floor(rect.width), Math.floor(rect.height));
    }
    player.trigger('resize');
  } catch {
    // ignore
  }
}

async function tryAutoplay(p: Player) {
  if (!props.autoplay) return;
  try {
    const playPromise = p.play();
    if (playPromise && typeof (playPromise as Promise<void>).then === 'function') {
      await playPromise;
    }
  } catch {
    // 浏览器拦截自动播放时忽略，用户可手动点播放
  }
}

function createVideoElement(): HTMLVideoElement {
  const videoEl = document.createElement('video');
  videoEl.className = 'video-js vjs-big-play-centered vjs-fill';
  videoEl.setAttribute('playsinline', 'true');
  videoEl.setAttribute('webkit-playsinline', 'true');
  videoEl.setAttribute('preload', 'auto');
  videoEl.setAttribute('controls', 'true');
  if (props.loop) {
    videoEl.setAttribute('loop', 'true');
  } else {
    videoEl.removeAttribute('loop');
  }
  return videoEl;
}

function mountNativePlayer(
  source: { src: string; type?: string },
  seq: number,
) {
  if (!containerRef.value || seq !== initSeq) return;
  containerRef.value.innerHTML = '';
  const videoEl = createVideoElement();
  if (source.type) videoEl.setAttribute('type', source.type);
  videoEl.src = source.src;
  containerRef.value.append(videoEl);
  videoEl.addEventListener(
    'error',
    () => {
      if (seq === initSeq) emit('error');
    },
    { once: true },
  );
  videoEl.addEventListener('play', () => {
    if (seq === initSeq) emit('playing');
  });
  videoEl.addEventListener('playing', () => {
    if (seq === initSeq) emit('playing');
  });
  videoEl.addEventListener('pause', () => {
    if (seq === initSeq) emit('paused');
  });
  videoEl.addEventListener('ended', () => {
    if (seq === initSeq) {
      emit('paused');
      emit('ended');
    }
  });
  videoEl.load();
  emit('ready');
  if (props.autoplay) {
    void videoEl.play().catch(() => undefined);
  }
}

async function mountPlayer() {
  if (!props.src || !containerRef.value) return;

  const seq = ++initSeq;
  const source = resolveSource(props.src, props.fileExt);

  try {
    if (player) {
      suppressError = true;
      player.src(source);
      player.load();
      suppressError = false;
      forcePlayerLayout();
      void tryAutoplay(player);
      return;
    }

    disposePlayer();
    if (seq !== initSeq || !containerRef.value) return;

    const lang = resolveVideoJsLanguage();
    await loadVideoJsLanguage(lang);
    if (seq !== initSeq || !containerRef.value) return;

    const videoEl = createVideoElement();
    containerRef.value.append(videoEl);

    player = videojs(videoEl, buildPlayerOptions(source, lang));

    if (seq !== initSeq) {
      disposePlayer();
      return;
    }

    suppressError = false;

    player.ready(() => {
      if (seq !== initSeq || !player) return;
      applyStoredPrefs(player);
      bindPrefsPersistence(player);
      bindExtraHotkeys(player);
      mountPlaybackModeControl(player);
      if (props.kind === 'video') {
        bindTheaterFullscreen(player);
      }
      forcePlayerLayout();
      window.setTimeout(() => {
        if (seq === initSeq) forcePlayerLayout();
      }, 200);
      try {
        (player.el() as HTMLElement)?.focus?.({ preventScroll: true });
      } catch {
        // ignore
      }
      void tryAutoplay(player);
      emit('ready');
    });

    player.on('loadedmetadata', () => {
      if (seq === initSeq) forcePlayerLayout();
    });

    player.on('play', () => {
      if (seq === initSeq) emit('playing');
    });
    player.on('playing', () => {
      if (seq === initSeq) emit('playing');
    });
    player.on('pause', () => {
      if (seq === initSeq) emit('paused');
    });
    player.on('ended', () => {
      if (seq === initSeq) {
        emit('paused');
        emit('ended');
      }
    });
    player.on('waiting', () => {
      // 缓冲中保持“播放中”态，避免律动停顿闪烁
      if (seq === initSeq && !player?.paused()) emit('playing');
    });

    player.on('error', () => {
      if (suppressError || seq !== initSeq) return;
      if (!player?.error()) return;
      emit('error');
    });
  } catch (error) {
    console.error('Video.js init failed, fallback to native video', error);
    player = null;
    if (seq === initSeq) {
      mountNativePlayer(source, seq);
    }
  }
}

onMounted(async () => {
  await nextTick();
  if (props.src) {
    await mountPlayer();
  }
});

watch(
  () => [props.src, props.kind, props.fileExt, props.poster] as const,
  async ([src], prev) => {
    if (!src) {
      initSeq += 1;
      disposePlayer();
      return;
    }
    if (prev && prev[1] !== props.kind) {
      initSeq += 1;
      disposePlayer();
      await nextTick();
    }
    await mountPlayer();
  },
);

watch(
  () => props.loop,
  (loop) => {
    if (!player) return;
    try {
      player.loop(!!loop);
    } catch {
      // ignore
    }
  },
);

watch(
  () => props.playbackMode,
  () => {
    renderPlaybackModeMenu();
  },
);

onBeforeUnmount(() => {
  initSeq += 1;
  disposePlayer();
});
</script>

<template>
  <div
    ref="containerRef"
    class="zq-videojs-player"
    :class="kind === 'audio' ? 'is-audio' : 'is-video'"
  ></div>
</template>
