<script lang="ts" setup>
import { computed, ref, watch } from 'vue';

import { ChevronRight } from '@vben/icons';

const props = withDefaults(
  defineProps<{
    title?: string;
    modelValue?: boolean;
    defaultExpanded?: boolean;
    /** 面板样式：background 背景模式、border 边框模式、plain 无容器样式 */
    variant?: 'background' | 'border' | 'plain';
    /** @deprecated 请使用 variant，true 等同 border，false 等同 plain */
    bordered?: boolean;
    /** 折叠箭头位置，默认右侧 */
    arrowPosition?: 'left' | 'right';
  }>(),
  {
    title: '',
    modelValue: undefined,
    defaultExpanded: true,
    variant: 'border',
    bordered: undefined,
    arrowPosition: 'left',
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
}>();

const innerExpanded = ref(props.defaultExpanded);

watch(
  () => props.defaultExpanded,
  (value) => {
    if (props.modelValue === undefined) {
      innerExpanded.value = value;
    }
  },
);

const expanded = computed({
  get: () =>
    props.modelValue === undefined ? innerExpanded.value : props.modelValue,
  set: (value: boolean) => {
    innerExpanded.value = value;
    emit('update:modelValue', value);
  },
});

const panelVariant = computed(() => {
  if (props.bordered === true) return 'border';
  if (props.bordered === false) return 'plain';
  return props.variant;
});

function toggle() {
  expanded.value = !expanded.value;
}
</script>

<template>
  <div
    class="zq-collapse-panel"
    :class="`zq-collapse-panel--${panelVariant}`"
  >
    <button
      type="button"
      class="zq-collapse-panel__header"
      :class="{ 'is-expanded': expanded }"
      @click="toggle"
    >
      <div
        class="zq-collapse-panel__header-inner"
        :class="`zq-collapse-panel__header-inner--arrow-${arrowPosition}`"
      >
        <ChevronRight
          v-if="arrowPosition === 'left'"
          class="zq-collapse-panel__arrow"
          :class="{ 'is-expanded': expanded }"
        />
        <span class="zq-collapse-panel__title">
          <slot name="title" :expanded="expanded">{{ title }}</slot>
        </span>
        <ChevronRight
          v-if="arrowPosition === 'right'"
          class="zq-collapse-panel__arrow"
          :class="{ 'is-expanded': expanded }"
        />
      </div>
    </button>
    <div v-show="expanded" class="zq-collapse-panel__body">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.zq-collapse-panel {
  display: flex;
  flex-direction: column;
}

.zq-collapse-panel--background {
  padding: 7px;
  background: var(--el-bg-color-page);
  border-radius: 10px;
}

.zq-collapse-panel--background .zq-collapse-panel__header-inner {
  background: transparent;
  padding: 0;
}

.zq-collapse-panel--background .zq-collapse-panel__body {
  padding: 12px 4px 0;
}

.zq-collapse-panel--border {
  padding: 7px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 10px;
}

.zq-collapse-panel--border .zq-collapse-panel__header-inner {
  background: transparent;
  padding: 0;
}

.zq-collapse-panel--border .zq-collapse-panel__body {
  padding: 12px 4px 0;
}

.zq-collapse-panel__header {
  width: 100%;
  padding: 0;
  cursor: pointer;
  background: transparent;
  border: none;
}

.zq-collapse-panel__header-inner {
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: flex-start;
  padding: 0;
  background: transparent;
  border-radius: 0;
  transition: all 0.2s;
}

.zq-collapse-panel__title {
  flex: 1;
  padding: 6px 0;
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
  text-align: left;
  border-radius: 0;
  transition: all 0.2s;
}

.zq-collapse-panel__header:hover .zq-collapse-panel__title {
  color: var(--el-text-color-primary);
}

.zq-collapse-panel__header.is-expanded .zq-collapse-panel__title {
  color: var(--el-color-primary);
}

.zq-collapse-panel__arrow {
  flex-shrink: 0;
  width: 16px;
  height: 16px;
  color: var(--el-text-color-secondary);
  transition:
    transform 0.2s,
    color 0.2s;
}

.zq-collapse-panel__header-inner--arrow-left .zq-collapse-panel__arrow {
  margin-left: 0;
}

.zq-collapse-panel__header-inner--arrow-right .zq-collapse-panel__arrow {
  margin-right: 8px;
}

.zq-collapse-panel__arrow.is-expanded {
  color: var(--el-color-primary);
  transform: rotate(90deg);
}

.zq-collapse-panel__body {
  padding: 12px 4px 4px;
}
</style>
