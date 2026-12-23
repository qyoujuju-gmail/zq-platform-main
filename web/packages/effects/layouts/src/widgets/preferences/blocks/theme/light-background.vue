<script setup lang="ts">
import type { LightBackgroundPreset } from '@vben/preferences';
import type { LightBackgroundType } from '@vben/types';

import { computed, watch } from 'vue';

import { UserRoundPen } from '@vben/icons';
import { $t } from '@vben/locales';
import {
  BUILT_IN_DARK_BACKGROUND_PRESETS,
  BUILT_IN_LIGHT_BACKGROUND_PRESETS,
} from '@vben/preferences';

import ColorAlphaPicker from './color-alpha-picker.vue';
import SliderItem from '../slider-item.vue';

defineOptions({
  name: 'PreferenceLightBackground',
});

const props = withDefaults(
  defineProps<{
    /** 背景模式：选用对应预设与文案命名空间 */
    mode?: 'dark' | 'light';
  }>(),
  {
    mode: 'light',
  },
);

const modelValue = defineModel<LightBackgroundType>({ default: 'default' });
const backgroundFrom = defineModel<string>('backgroundFrom');
const backgroundTo = defineModel<string>('backgroundTo');
const backgroundAngle = defineModel<number>('backgroundAngle', {
  default: 135,
});

const localeKey = computed(() =>
  props.mode === 'dark'
    ? 'preferences.theme.darkBackground'
    : 'preferences.theme.lightBackground',
);

const presets = computed(() =>
  props.mode === 'dark'
    ? [...BUILT_IN_DARK_BACKGROUND_PRESETS]
    : [...BUILT_IN_LIGHT_BACKGROUND_PRESETS],
);

function typeView(name: LightBackgroundType) {
  const ns = localeKey.value;
  switch (name) {
    case 'aurora': {
      return $t(`${ns}.aurora`);
    }
    case 'blue-pink': {
      return $t(`${ns}.bluePink`);
    }
    case 'blue-red': {
      return $t(`${ns}.blueRed`);
    }
    case 'cool-sky': {
      return $t(`${ns}.coolSky`);
    }
    case 'custom': {
      return $t(`${ns}.custom`);
    }
    case 'cyan-coral': {
      return $t(`${ns}.cyanCoral`);
    }
    case 'default': {
      return $t(`${ns}.default`);
    }
    case 'lavender': {
      return $t(`${ns}.lavender`);
    }
    case 'lemon-cream': {
      return $t(`${ns}.lemonCream`);
    }
    case 'mint': {
      return $t(`${ns}.mint`);
    }
    case 'ocean-breeze': {
      return $t(`${ns}.oceanBreeze`);
    }
    case 'peach': {
      return $t(`${ns}.peach`);
    }
    case 'rose-mist': {
      return $t(`${ns}.roseMist`);
    }
    case 'soft-blue': {
      return $t(`${ns}.softBlue`);
    }
    case 'sunrise': {
      return $t(`${ns}.sunrise`);
    }
    case 'sunset-glow': {
      return $t(`${ns}.sunsetGlow`);
    }
    default: {
      return name;
    }
  }
}

function previewStyle(preset: LightBackgroundPreset) {
  if (preset.type === 'default') {
    return { backgroundColor: 'hsl(var(--background-deep))' };
  }
  if (preset.type === 'custom') {
    const from = backgroundFrom.value || preset.from;
    const to = backgroundTo.value || preset.to;
    const angle = backgroundAngle.value ?? preset.angle;
    return {
      backgroundColor: 'hsl(var(--background-deep))',
      backgroundImage: `linear-gradient(${angle}deg, ${from}, ${to})`,
    };
  }
  return {
    backgroundColor: 'hsl(var(--background-deep))',
    backgroundImage: `linear-gradient(${preset.angle}deg, ${preset.from}, ${preset.to})`,
  };
}

function handleSelect(preset: LightBackgroundPreset) {
  modelValue.value = preset.type;
  if (preset.type === 'custom') {
    if (!backgroundFrom.value) {
      backgroundFrom.value = preset.from;
    }
    if (!backgroundTo.value) {
      backgroundTo.value = preset.to;
    }
    if (backgroundAngle.value === undefined) {
      backgroundAngle.value = preset.angle;
    }
  }
}

watch(
  () => modelValue.value,
  (type) => {
    if (type === 'custom') {
      const custom = presets.value.find((item) => item.type === 'custom');
      if (custom) {
        if (!backgroundFrom.value) {
          backgroundFrom.value = custom.from;
        }
        if (!backgroundTo.value) {
          backgroundTo.value = custom.to;
        }
      }
    }
  },
);
</script>

<template>
  <div class="w-full">
    <div class="flex w-full flex-wrap justify-between gap-y-1">
      <template v-for="preset in presets" :key="preset.type">
        <div
          class="flex cursor-pointer flex-col"
          @click="handleSelect(preset)"
        >
          <div
            :class="{
              'outline-box-active': preset.type === modelValue,
            }"
            class="outline-box flex-center group cursor-pointer"
          >
            <div
              :style="previewStyle(preset)"
              class="border-border/40 relative mx-9 my-2 size-5 overflow-hidden rounded-md border"
            >
              <UserRoundPen
                v-if="preset.type === 'custom'"
                class="absolute inset-0 m-auto size-3.5 opacity-60 group-hover:opacity-100"
              />
            </div>
          </div>
          <div class="text-muted-foreground my-2 text-center text-xs">
            {{ typeView(preset.type) }}
          </div>
        </div>
      </template>
    </div>

    <template v-if="modelValue === 'custom'">
      <div class="mt-2 flex w-full items-center justify-between gap-3 px-2">
        <div class="flex flex-1 flex-col items-center gap-1">
          <span class="text-muted-foreground text-xs">
            {{ $t(`${localeKey}.from`) }}
          </span>
          <ColorAlphaPicker v-model="backgroundFrom" />
        </div>
        <div class="flex flex-1 flex-col items-center gap-1">
          <span class="text-muted-foreground text-xs">
            {{ $t(`${localeKey}.to`) }}
          </span>
          <ColorAlphaPicker v-model="backgroundTo" />
        </div>
      </div>
      <SliderItem
        v-model="backgroundAngle"
        :max="360"
        :min="0"
        :step="5"
        class="mt-2"
        suffix="°"
      >
        {{ $t(`${localeKey}.angle`) }}
      </SliderItem>
    </template>
  </div>
</template>
