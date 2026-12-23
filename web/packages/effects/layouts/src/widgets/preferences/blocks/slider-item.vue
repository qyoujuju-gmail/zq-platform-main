<script setup lang="ts">
import { useSlots } from 'vue';

import { CircleHelp } from '@vben/icons';

import { VbenTooltip } from '@vben-core/shadcn-ui';

defineOptions({
  name: 'PreferenceSliderItem',
});

withDefaults(
  defineProps<{
    disabled?: boolean;
    max?: number;
    min?: number;
    step?: number;
    /** 右侧数值后缀，默认 % */
    suffix?: string;
    tip?: string;
  }>(),
  {
    disabled: false,
    max: 100,
    min: 0,
    step: 1,
    suffix: '%',
    tip: '',
  },
);

const modelValue = defineModel<number>({ default: 0 });

const slots = useSlots();

function handleInput(e: Event) {
  const target = e.target as HTMLInputElement;
  modelValue.value = Number(target.value);
}
</script>

<template>
  <div
    :class="{
      'pointer-events-none opacity-50': disabled,
    }"
    class="preference-slider-item group my-1 w-full rounded-md px-2 py-2.5"
  >
    <div class="mb-2 flex items-center justify-between gap-2">
      <span class="flex items-center text-sm">
        <slot></slot>
        <VbenTooltip v-if="slots.tip || tip" side="bottom">
          <template #trigger>
            <CircleHelp class="ml-1 size-3 cursor-help" />
          </template>
          <slot name="tip">
            <template v-if="tip">
              <p v-for="(line, index) in tip.split('\n')" :key="index">
                {{ line }}
              </p>
            </template>
          </slot>
        </VbenTooltip>
      </span>
      <span class="text-muted-foreground tabular-nums text-xs">
        {{ modelValue }}{{ suffix }}
      </span>
    </div>
    <input
      :disabled="disabled"
      :max="max"
      :min="min"
      :step="step"
      :value="modelValue"
      class="preference-slider w-full cursor-pointer appearance-none bg-transparent"
      type="range"
      @input="handleInput"
    />
  </div>
</template>

<style scoped>
.preference-slider {
  height: 1.25rem;
}

.preference-slider::-webkit-slider-runnable-track {
  height: 0.375rem;
  background: hsl(var(--border));
  border-radius: 9999px;
  transition: background-color 0.15s ease;
}

.preference-slider-item:hover .preference-slider::-webkit-slider-runnable-track,
.preference-slider:hover::-webkit-slider-runnable-track {
  background: hsl(var(--primary) / 35%);
}

.preference-slider::-webkit-slider-thumb {
  width: 0.875rem;
  height: 0.875rem;
  margin-top: -0.25rem;
  appearance: none;
  cursor: pointer;
  background: hsl(var(--primary));
  border: 2px solid hsl(var(--background));
  border-radius: 9999px;
  box-shadow: 0 0 0 1px hsl(var(--primary) / 35%);
  transition:
    transform 0.15s ease,
    box-shadow 0.15s ease;
}

.preference-slider-item:hover .preference-slider::-webkit-slider-thumb,
.preference-slider:hover::-webkit-slider-thumb {
  transform: scale(1.12);
  box-shadow: 0 0 0 3px hsl(var(--primary) / 25%);
}

.preference-slider::-moz-range-track {
  height: 0.375rem;
  background: hsl(var(--border));
  border-radius: 9999px;
  transition: background-color 0.15s ease;
}

.preference-slider-item:hover .preference-slider::-moz-range-track,
.preference-slider:hover::-moz-range-track {
  background: hsl(var(--primary) / 35%);
}

.preference-slider::-moz-range-thumb {
  width: 0.875rem;
  height: 0.875rem;
  cursor: pointer;
  background: hsl(var(--primary));
  border: 2px solid hsl(var(--background));
  border-radius: 9999px;
  box-shadow: 0 0 0 1px hsl(var(--primary) / 35%);
  transition:
    transform 0.15s ease,
    box-shadow 0.15s ease;
}

.preference-slider-item:hover .preference-slider::-moz-range-thumb,
.preference-slider:hover::-moz-range-thumb {
  transform: scale(1.12);
  box-shadow: 0 0 0 3px hsl(var(--primary) / 25%);
}
</style>
