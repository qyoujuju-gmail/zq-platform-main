<script setup lang="ts">
import { computed, ref } from 'vue';

import { Check, Repeat } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElPopover } from 'element-plus';

import {
  MEDIA_PLAYBACK_MODES,
  type MediaPlaybackMode,
} from './playback-mode';

const props = withDefaults(
  defineProps<{
    modelValue: MediaPlaybackMode;
    /** bar: 控制条图标按钮；default: 带文字 */
    variant?: 'bar' | 'default';
  }>(),
  {
    variant: 'default',
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: MediaPlaybackMode];
}>();

const visible = ref(false);

const modeLabelKey: Record<MediaPlaybackMode, string> = {
  auto: 'file-manager.mediaPlayModeAuto',
  'loop-one': 'file-manager.mediaPlayModeLoopOne',
  'loop-all': 'file-manager.mediaPlayModeLoopAll',
  stop: 'file-manager.mediaPlayModeStop',
};

const currentLabel = computed(() => $t(modeLabelKey[props.modelValue]));

const selectMode = (mode: MediaPlaybackMode) => {
  if (mode !== props.modelValue) {
    emit('update:modelValue', mode);
  }
  visible.value = false;
};
</script>

<template>
  <ElPopover
    v-model:visible="visible"
    :placement="variant === 'bar' ? 'top' : 'bottom-end'"
    :width="variant === 'bar' ? 108 : 200"
    :trigger="variant === 'bar' ? 'hover' : 'click'"
    :show-arrow="false"
    :teleported="true"
    :offset="8"
    :hide-after="variant === 'bar' ? 180 : 200"
    :popper-class="
      variant === 'bar'
        ? 'media-play-mode-popper is-bar'
        : 'media-play-mode-popper'
    "
  >
    <template #reference>
      <button
        type="button"
        class="media-play-mode-trigger"
        :class="[`is-${variant}`]"
        :title="`${$t('file-manager.mediaPlayMode')}: ${currentLabel}`"
      >
        <Repeat class="media-play-mode-trigger__icon" />
        <span v-if="variant !== 'bar'" class="media-play-mode-trigger__text">
          {{ currentLabel }}
        </span>
      </button>
    </template>

    <div
      class="media-play-mode-menu"
      :class="{ 'is-bar': variant === 'bar' }"
      role="menu"
    >
      <button
        v-for="mode in MEDIA_PLAYBACK_MODES"
        :key="mode"
        type="button"
        class="media-play-mode-menu__item"
        :class="{ 'is-active': mode === modelValue }"
        role="menuitemradio"
        :aria-checked="mode === modelValue"
        @click="selectMode(mode)"
      >
        <span
          v-if="variant !== 'bar'"
          class="media-play-mode-menu__check"
          aria-hidden="true"
        >
          <Check v-if="mode === modelValue" class="size-3.5" />
        </span>
        <span class="media-play-mode-menu__label">
          {{ $t(modeLabelKey[mode]) }}
        </span>
      </button>
    </div>
  </ElPopover>
</template>

<style scoped>
.media-play-mode-trigger {
  display: inline-flex;
  gap: 0.3rem;
  align-items: center;
  justify-content: center;
  padding: 0.2rem 0.45rem;
  font-size: 0.75rem;
  line-height: 1.2;
  color: rgb(255 255 255 / 88%);
  cursor: pointer;
  background: rgb(255 255 255 / 8%);
  border: 0;
  border-radius: 0.375rem;
  transition:
    color 0.15s ease,
    background-color 0.15s ease;
}

.media-play-mode-trigger.is-bar {
  width: 100%;
  height: 100%;
  padding: 0;
  font-size: inherit;
  line-height: 1;
  color: inherit;
  background: transparent;
  border-radius: 0;
}

.media-play-mode-trigger:not(.is-bar):hover {
  color: #fff;
  background: rgb(255 255 255 / 14%);
}

.media-play-mode-trigger__icon {
  width: 1.1rem;
  height: 1.1rem;
  flex-shrink: 0;
}

.media-play-mode-trigger.is-bar .media-play-mode-trigger__icon {
  width: 1.35em;
  height: 1.35em;
}

.media-play-mode-trigger__text {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.media-play-mode-menu {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  padding: 0.25rem;
}

.media-play-mode-menu.is-bar {
  gap: 0;
  padding: 0;
}

.media-play-mode-menu__item {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  width: 100%;
  padding: 0.55rem 0.6rem;
  font-size: 0.8125rem;
  line-height: 1.3;
  color: rgb(255 255 255 / 88%);
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: 0;
  border-radius: 0.4rem;
  transition: background-color 0.15s ease;
}

.media-play-mode-menu.is-bar .media-play-mode-menu__item {
  justify-content: center;
  padding: 0.15em 0.35em;
  font-size: 0.8em;
  line-height: 1.75em;
  text-align: center;
  border-radius: 0;
  white-space: nowrap;
}

.media-play-mode-menu__item:hover {
  background: rgb(255 255 255 / 10%);
}

.media-play-mode-menu.is-bar .media-play-mode-menu__item:hover,
.media-play-mode-menu.is-bar .media-play-mode-menu__item:focus {
  background: rgb(255 255 255 / 12%);
}

.media-play-mode-menu__item.is-active {
  color: #fff;
  background: rgb(255 255 255 / 14%);
}

.media-play-mode-menu.is-bar .media-play-mode-menu__item.is-active,
.media-play-mode-menu.is-bar .media-play-mode-menu__item.is-active:hover,
.media-play-mode-menu.is-bar .media-play-mode-menu__item.is-active:focus {
  color: #fff;
  background: rgb(255 255 255 / 18%);
}

.media-play-mode-menu__check {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 0.9rem;
  height: 0.9rem;
  color: #fff;
}

.media-play-mode-menu__label {
  min-width: 0;
}

.media-play-mode-menu.is-bar .media-play-mode-menu__label {
  flex: none;
  text-align: center;
}
</style>

<style>
.media-play-mode-popper.el-popper {
  z-index: 4000 !important;
  padding: 0.2rem !important;
  color: #fff;
  background: rgb(22 22 22 / 96%) !important;
  border: 1px solid rgb(255 255 255 / 12%) !important;
  border-radius: 0.65rem !important;
  box-shadow: 0 10px 28px rgb(0 0 0 / 45%) !important;
}

/* 与倍速菜单表面一致 */
.media-play-mode-popper.el-popper.is-bar {
  padding: 0.35em 0 !important;
  background: rgb(22 22 22 / 96%) !important;
  border: 1px solid rgb(255 255 255 / 12%) !important;
  border-radius: 12px !important;
  box-shadow: 0 8px 24px rgb(0 0 0 / 45%) !important;
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
}

.media-play-mode-popper.el-popper .el-popper__arrow {
  display: none;
}
</style>
