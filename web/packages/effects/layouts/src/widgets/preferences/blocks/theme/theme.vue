<script setup lang="ts">
import type { Component } from 'vue';

import type { ThemeModeType } from '@vben/types';

import { MoonStar, Sun, SunMoon } from '@vben/icons';
import { $t } from '@vben/locales';

import SliderItem from '../slider-item.vue';
import SwitchItem from '../switch-item.vue';

defineOptions({
  name: 'PreferenceTheme',
});

const modelValue = defineModel<string>({ default: 'auto' });
const themeSemiDarkSidebar = defineModel<boolean>('themeSemiDarkSidebar');
const themeSemiDarkHeader = defineModel<boolean>('themeSemiDarkHeader');
const themeGlassLayout = defineModel<boolean>('themeGlassLayout');
const themeGlassBlur = defineModel<number>('themeGlassBlur', {
  default: 20,
});
const themeGlassOpacity = defineModel<number>('themeGlassOpacity', {
  default: 55,
});
const themeGlassSidebarOpacity = defineModel<number>(
  'themeGlassSidebarOpacity',
  {
    default: 38,
  },
);
const themeGlassCard = defineModel<boolean>('themeGlassCard');
const themeGlassCardBlur = defineModel<number>('themeGlassCardBlur', {
  default: 20,
});
const themeGlassElBgOpacity = defineModel<number>('themeGlassElBgOpacity', {
  default: 72,
});
const themeGlassElBgPageOpacity = defineModel<number>(
  'themeGlassElBgPageOpacity',
  {
    default: 72,
  },
);
const themeGlassElFillBlankOpacity = defineModel<number>(
  'themeGlassElFillBlankOpacity',
  {
    default: 72,
  },
);
const themeGlassCardOpacity = defineModel<number>('themeGlassCardOpacity', {
  default: 72,
});
const themeGlassBgOpacity = defineModel<number>('themeGlassBgOpacity', {
  default: 72,
});
const themeGlassOverlay = defineModel<boolean>('themeGlassOverlay');
const themeGlassOverlayBlur = defineModel<number>('themeGlassOverlayBlur', {
  default: 20,
});
const themeGlassOverlayOpacity = defineModel<number>(
  'themeGlassOverlayOpacity',
  {
    default: 72,
  },
);
const themeGlassPopperOpacity = defineModel<number>('themeGlassPopperOpacity', {
  default: 80,
});
const themeGlassMessageOpacity = defineModel<number>(
  'themeGlassMessageOpacity',
  {
    default: 80,
  },
);
const themeGlassNotificationOpacity = defineModel<number>(
  'themeGlassNotificationOpacity',
  {
    default: 80,
  },
);
const themeGlassLoadingOpacity = defineModel<number>(
  'themeGlassLoadingOpacity',
  {
    default: 72,
  },
);
const themeLayoutShadow = defineModel<boolean>('themeLayoutShadow');
const themeLayoutShadowIntensity = defineModel<number>(
  'themeLayoutShadowIntensity',
  {
    default: 24,
  },
);
const themeLayoutShadowBlur = defineModel<number>('themeLayoutShadowBlur', {
  default: 16,
});

const THEME_PRESET: Array<{ icon: Component; name: ThemeModeType }> = [
  {
    icon: Sun,
    name: 'light',
  },
  {
    icon: MoonStar,
    name: 'dark',
  },
  {
    icon: SunMoon,
    name: 'auto',
  },
];

function activeClass(theme: string): string[] {
  return theme === modelValue.value ? ['outline-box-active'] : [];
}

function nameView(name: string) {
  switch (name) {
    case 'auto': {
      return $t('preferences.followSystem');
    }
    case 'dark': {
      return $t('preferences.theme.dark');
    }
    case 'light': {
      return $t('preferences.theme.light');
    }
  }
}
</script>

<template>
  <div class="flex w-full flex-wrap justify-between">
    <template v-for="theme in THEME_PRESET" :key="theme.name">
      <div
        class="flex cursor-pointer flex-col"
        @click="modelValue = theme.name"
      >
        <div
          :class="activeClass(theme.name)"
          class="outline-box flex-center py-4"
        >
          <component :is="theme.icon" class="mx-9 size-5" />
        </div>
        <div class="text-muted-foreground mt-2 text-center text-xs">
          {{ nameView(theme.name) }}
        </div>
      </div>
    </template>

    <SwitchItem
      v-model="themeSemiDarkSidebar"
      :disabled="modelValue === 'dark'"
      class="mt-6"
    >
      {{ $t('preferences.theme.darkSidebar') }}
    </SwitchItem>
    <SwitchItem v-model="themeSemiDarkHeader" :disabled="modelValue === 'dark'">
      {{ $t('preferences.theme.darkHeader') }}
    </SwitchItem>
    <SwitchItem
      v-model="themeGlassLayout"
      :tip="$t('preferences.theme.glassLayoutTip')"
    >
      {{ $t('preferences.theme.glassLayout') }}
    </SwitchItem>
    <template v-if="themeGlassLayout">
      <SliderItem
        v-model="themeGlassBlur"
        :max="48"
        :min="0"
        :step="1"
        suffix="px"
        :tip="$t('preferences.theme.glassBlurTip')"
      >
        {{ $t('preferences.theme.glassBlur') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassSidebarOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassSidebarOpacityTip')"
      >
        {{ $t('preferences.theme.glassSidebarOpacity') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassOpacityTip')"
      >
        {{ $t('preferences.theme.glassOpacity') }}
      </SliderItem>
    </template>
    <SwitchItem
      v-model="themeGlassCard"
      :tip="$t('preferences.theme.glassCardTip')"
    >
      {{ $t('preferences.theme.glassCard') }}
    </SwitchItem>
    <template v-if="themeGlassCard">
      <SliderItem
        v-model="themeGlassCardBlur"
        :max="48"
        :min="0"
        :step="1"
        suffix="px"
        :tip="$t('preferences.theme.glassCardBlurTip')"
      >
        {{ $t('preferences.theme.glassCardBlur') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassElBgOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassElBgOpacityTip')"
      >
        {{ $t('preferences.theme.glassElBgOpacity') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassElBgPageOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassElBgPageOpacityTip')"
      >
        {{ $t('preferences.theme.glassElBgPageOpacity') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassElFillBlankOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassElFillBlankOpacityTip')"
      >
        {{ $t('preferences.theme.glassElFillBlankOpacity') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassCardOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassCardOpacityTip')"
      >
        {{ $t('preferences.theme.glassCardOpacity') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassBgOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassBgOpacityTip')"
      >
        {{ $t('preferences.theme.glassBgOpacity') }}
      </SliderItem>
    </template>
    <SwitchItem
      v-model="themeGlassOverlay"
      :tip="$t('preferences.theme.glassOverlayTip')"
    >
      {{ $t('preferences.theme.glassOverlay') }}
    </SwitchItem>
    <template v-if="themeGlassOverlay">
      <SliderItem
        v-model="themeGlassOverlayBlur"
        :max="48"
        :min="0"
        :step="1"
        suffix="px"
        :tip="$t('preferences.theme.glassOverlayBlurTip')"
      >
        {{ $t('preferences.theme.glassOverlayBlur') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassOverlayOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassOverlayOpacityTip')"
      >
        {{ $t('preferences.theme.glassOverlayOpacity') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassPopperOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassPopperOpacityTip')"
      >
        {{ $t('preferences.theme.glassPopperOpacity') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassMessageOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassMessageOpacityTip')"
      >
        {{ $t('preferences.theme.glassMessageOpacity') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassNotificationOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassNotificationOpacityTip')"
      >
        {{ $t('preferences.theme.glassNotificationOpacity') }}
      </SliderItem>
      <SliderItem
        v-model="themeGlassLoadingOpacity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.glassLoadingOpacityTip')"
      >
        {{ $t('preferences.theme.glassLoadingOpacity') }}
      </SliderItem>
    </template>
    <SwitchItem
      v-model="themeLayoutShadow"
      :tip="$t('preferences.theme.layoutShadowTip')"
    >
      {{ $t('preferences.theme.layoutShadow') }}
    </SwitchItem>
    <template v-if="themeLayoutShadow">
      <SliderItem
        v-model="themeLayoutShadowIntensity"
        :max="100"
        :min="0"
        :step="1"
        :tip="$t('preferences.theme.layoutShadowIntensityTip')"
      >
        {{ $t('preferences.theme.layoutShadowIntensity') }}
      </SliderItem>
      <SliderItem
        v-model="themeLayoutShadowBlur"
        :max="48"
        :min="0"
        :step="1"
        suffix="px"
        :tip="$t('preferences.theme.layoutShadowBlurTip')"
      >
        {{ $t('preferences.theme.layoutShadowBlur') }}
      </SliderItem>
    </template>
  </div>
</template>
