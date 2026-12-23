<script setup lang="ts">
import { computed } from 'vue';

import { IconifyIcon } from '@vben/icons';

import { normalizeScriptIconName, sanitizeScriptIconColorValue } from '../utils/scriptIconHelpers';

defineOptions({ name: 'ScriptTemplateIcon' });

const props = defineProps<{
  icon: string;
  className?: string;
  size?: string;
  color?: string;
}>();

const normalizedIcon = computed(() => normalizeScriptIconName(props.icon));

const iconClass = computed(() => {
  if (props.className?.trim()) return props.className;
  if (props.size && !/^\d+$/.test(props.size)) return props.size;
  return 'inline-block align-middle size-4';
});

const iconStyle = computed(() => {
  const style: Record<string, string> = {};
  const safeColor = sanitizeScriptIconColorValue(props.color);
  if (safeColor && safeColor !== 'currentColor') {
    style.color = safeColor;
  } else if (props.color?.trim()) {
    style.color = 'currentColor';
  }
  if (props.size && /^\d+$/.test(props.size)) {
    style.width = `${props.size}px`;
    style.height = `${props.size}px`;
  }
  return Object.keys(style).length ? style : undefined;
});
</script>

<template>
  <IconifyIcon
    :icon="normalizedIcon"
    :class="iconClass"
    :style="iconStyle"
  />
</template>
