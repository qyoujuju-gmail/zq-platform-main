<script setup lang="ts">
import { ref, watch } from 'vue';

import { getFileTypeIcon } from '#/assets/file-icons';

import type { MediaPlaybackMode } from './playback-mode';
import VideoJsPlayer from './VideoJsPlayer.vue';

const props = withDefaults(
  defineProps<{
    src: string;
    fileName?: string;
    fileExt?: string;
    playerKey?: string | number;
    autoplay?: boolean;
    loop?: boolean;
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
  ended: [];
  'update:playbackMode': [value: MediaPlaybackMode];
}>();

/** 均衡器柱数量 */
const EQ_BARS = [0.45, 0.75, 1, 0.65, 0.9, 0.55, 0.85, 0.7, 0.95, 0.5, 0.8, 0.6];

const isPlaying = ref(false);

watch(
  () => [props.src, props.playerKey] as const,
  () => {
    isPlaying.value = false;
  },
);

const handlePlaying = () => {
  isPlaying.value = true;
};
const handlePaused = () => {
  isPlaying.value = false;
};
</script>

<template>
  <div class="audio-shell" :class="{ 'is-playing': isPlaying }">
    <div class="audio-shell__ambiance" aria-hidden="true" />
    <div class="audio-shell__glow" aria-hidden="true" />

    <div class="audio-shell__stage">
      <div class="audio-shell__disc">
        <div class="audio-shell__disc-ring" aria-hidden="true" />
        <div class="audio-shell__disc-core">
          <img
            :src="getFileTypeIcon(fileExt || 'mp3')"
            class="audio-shell__icon"
            alt=""
          />
          <div class="audio-shell__eq" aria-hidden="true">
            <span
              v-for="(scale, idx) in EQ_BARS"
              :key="idx"
              class="audio-shell__eq-bar"
              :style="{
                '--eq-scale': scale,
                '--eq-delay': `${idx * 0.08}s`,
              }"
            />
          </div>
        </div>
      </div>

      <div class="audio-shell__meta">
        <div class="audio-shell__title" :title="fileName">
          {{ fileName || 'Audio' }}
        </div>
        <div v-if="fileExt" class="audio-shell__badge">
          {{ String(fileExt).replace(/^\./, '').toUpperCase() }}
        </div>
      </div>
    </div>

    <div class="audio-shell__controls">
      <VideoJsPlayer
        :key="playerKey"
        class="audio-shell__player"
        :src="src"
        kind="audio"
        :file-ext="fileExt"
        :autoplay="autoplay"
        :loop="loop"
        :playback-mode="playbackMode"
        @error="emit('error')"
        @ready="emit('ready')"
        @playing="handlePlaying"
        @paused="handlePaused"
        @ended="emit('ended')"
        @update:playback-mode="emit('update:playbackMode', $event)"
      />
    </div>
  </div>
</template>

<style scoped>
.audio-shell {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 280px;
  padding: 1.75rem 1.25rem 1.25rem;
  overflow: hidden;
  background: var(--el-bg-color);
  border-radius: 1rem;
}

.audio-shell__ambiance {
  position: absolute;
  inset: -20%;
  z-index: 0;
  pointer-events: none;
  background:
    radial-gradient(
      ellipse 70% 55% at 20% 15%,
      color-mix(in srgb, var(--el-color-primary) 42%, transparent),
      transparent 70%
    ),
    radial-gradient(
      ellipse 60% 50% at 85% 80%,
      color-mix(in srgb, var(--el-color-primary-light-3) 28%, transparent),
      transparent 72%
    ),
    radial-gradient(
      ellipse 50% 40% at 50% 50%,
      color-mix(in srgb, var(--el-color-primary) 10%, transparent),
      transparent 75%
    );
  filter: blur(8px);
  transform: scale(1.05);
}

.audio-shell__glow {
  position: absolute;
  top: 18%;
  left: 50%;
  z-index: 0;
  width: min(280px, 70%);
  height: min(280px, 70%);
  pointer-events: none;
  background: radial-gradient(
    circle,
    color-mix(in srgb, var(--el-color-primary) 35%, transparent),
    transparent 68%
  );
  filter: blur(28px);
  opacity: 0.75;
  transform: translateX(-50%);
}

.audio-shell__stage {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
  align-items: center;
  width: 100%;
  max-width: 28rem;
}

.audio-shell__disc {
  position: relative;
  display: grid;
  place-items: center;
  width: 9.5rem;
  height: 9.5rem;
}

.audio-shell__disc-ring {
  position: absolute;
  inset: 0;
  border: 1px solid color-mix(in srgb, var(--el-color-primary) 35%, transparent);
  border-radius: 50%;
  box-shadow:
    0 0 0 10px color-mix(in srgb, var(--el-color-primary) 8%, transparent),
    0 18px 40px color-mix(in srgb, var(--el-color-primary) 22%, transparent);
  background: color-mix(in srgb, var(--el-bg-color) 55%, transparent);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
}

.audio-shell__disc-core {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  align-items: center;
  justify-content: center;
  width: 7.25rem;
  height: 7.25rem;
  background: color-mix(in srgb, var(--el-bg-color) 78%, #000 8%);
  border: 1px solid color-mix(in srgb, var(--el-border-color) 70%, transparent);
  border-radius: 50%;
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 12%);
}

.audio-shell__icon {
  width: 2.25rem;
  height: 2.25rem;
  object-fit: contain;
  opacity: 0.92;
  transition: opacity 0.25s ease;
}

.audio-shell__eq {
  display: flex;
  gap: 3px;
  align-items: flex-end;
  justify-content: center;
  height: 1.35rem;
}

.audio-shell__eq-bar {
  display: block;
  width: 3px;
  height: 100%;
  background: linear-gradient(
    to top,
    var(--el-color-primary),
    var(--el-color-primary-light-3)
  );
  border-radius: 999px;
  opacity: 0.45;
  transform: scaleY(calc(var(--eq-scale) * 0.35));
  transform-origin: bottom center;
  transition: opacity 0.2s ease;
}

/* 播放中：均衡器跳动 */
.audio-shell.is-playing .audio-shell__eq-bar {
  opacity: 1;
  animation: audio-eq-bounce 0.85s ease-in-out infinite alternate;
  animation-delay: var(--eq-delay);
}

.audio-shell.is-playing .audio-shell__disc-ring {
  animation: audio-disc-pulse 2.4s ease-in-out infinite;
}

.audio-shell.is-playing .audio-shell__icon {
  opacity: 0.35;
}

.audio-shell__meta {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  align-items: center;
  width: 100%;
  padding: 0 0.5rem;
}

.audio-shell__title {
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 0.95rem;
  font-weight: 600;
  line-height: 1.4;
  color: var(--el-text-color-primary);
  text-align: center;
  white-space: nowrap;
}

.audio-shell__badge {
  padding: 0.1rem 0.55rem;
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  color: var(--el-color-primary);
  background: color-mix(in srgb, var(--el-color-primary) 14%, transparent);
  border-radius: 999px;
}

.audio-shell__controls {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 36rem;
}

.audio-shell__player {
  width: 100%;
}

@keyframes audio-eq-bounce {
  0% {
    transform: scaleY(calc(var(--eq-scale) * 0.28));
  }

  100% {
    transform: scaleY(calc(var(--eq-scale) * 1));
  }
}

@keyframes audio-disc-pulse {
  0%,
  100% {
    box-shadow:
      0 0 0 10px color-mix(in srgb, var(--el-color-primary) 8%, transparent),
      0 18px 40px color-mix(in srgb, var(--el-color-primary) 22%, transparent);
  }

  50% {
    box-shadow:
      0 0 0 14px color-mix(in srgb, var(--el-color-primary) 14%, transparent),
      0 22px 48px color-mix(in srgb, var(--el-color-primary) 30%, transparent);
  }
}

@media (prefers-reduced-motion: reduce) {
  .audio-shell.is-playing .audio-shell__eq-bar,
  .audio-shell.is-playing .audio-shell__disc-ring {
    animation: none;
  }

  .audio-shell.is-playing .audio-shell__eq-bar {
    opacity: 1;
    transform: scaleY(calc(var(--eq-scale) * 0.7));
  }
}
</style>
