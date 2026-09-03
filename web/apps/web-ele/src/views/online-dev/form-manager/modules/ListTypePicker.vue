<script lang="ts" setup>
import { $t } from '@vben/locales';

defineProps<{
  modelValue: 'card' | 'split' | 'table';
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: 'card' | 'split' | 'table'): void;
}>();

const options = [
  { value: 'table' as const, label: 'Table' },
  { value: 'card' as const, label: 'Card' },
  {
    value: 'split' as const,
    labelKey: 'form-manager.listDesign.listTypeSplit',
  },
];

function select(value: 'card' | 'split' | 'table') {
  emit('update:modelValue', value);
}
</script>

<template>
  <div class="list-type-picker" role="radiogroup">
    <button
      v-for="opt in options"
      :key="opt.value"
      type="button"
      role="radio"
      class="list-type-picker__item"
      :class="{ 'is-active': modelValue === opt.value }"
      :aria-checked="modelValue === opt.value"
      @click="select(opt.value)"
    >
      <!-- Table：表格式列表 -->
      <div
        v-if="opt.value === 'table'"
        class="list-type-picker__art list-type-picker__art--table"
        aria-hidden="true"
      >
        <div class="table-art__toolbar">
          <span></span><span></span><span></span>
        </div>
        <div class="table-art__head">
          <span></span><span></span><span></span><span></span>
        </div>
        <div class="table-art__row"><span></span><span></span><span></span><span></span></div>
        <div class="table-art__row"><span></span><span></span><span></span><span></span></div>
        <div class="table-art__row table-art__row--dim"><span></span><span></span><span></span><span></span></div>
      </div>

      <!-- Card：卡片网格 -->
      <div
        v-else-if="opt.value === 'card'"
        class="list-type-picker__art list-type-picker__art--card"
        aria-hidden="true"
      >
        <div class="card-art__grid">
          <div class="card-art__cell">
            <div class="card-art__line card-art__line--lg"></div>
            <div class="card-art__line"></div>
          </div>
          <div class="card-art__cell">
            <div class="card-art__line card-art__line--lg"></div>
            <div class="card-art__line"></div>
          </div>
          <div class="card-art__cell">
            <div class="card-art__line"></div>
            <div class="card-art__line card-art__line--short"></div>
          </div>
          <div class="card-art__cell">
            <div class="card-art__line"></div>
            <div class="card-art__line card-art__line--short"></div>
          </div>
        </div>
      </div>

      <!-- Split：分栏筛选 -->
      <div
        v-else
        class="list-type-picker__art list-type-picker__art--split"
        aria-hidden="true"
      >
        <div class="split-art__sidebar">
          <div class="split-art__filter"></div>
          <div class="split-art__filter split-art__filter--short"></div>
          <div class="split-art__chip"></div>
          <div class="split-art__chip"></div>
        </div>
        <div class="split-art__main">
          <div class="split-art__toolbar"></div>
          <div class="split-art__lines">
            <span></span><span></span><span></span>
          </div>
        </div>
      </div>

      <span class="list-type-picker__label">
        {{ opt.labelKey ? $t(opt.labelKey) : opt.label }}
      </span>
    </button>
  </div>
</template>

<style scoped>
.list-type-picker {
  display: flex;
  gap: 10px;
  width: 100%;
}

.list-type-picker__item {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: stretch;
  min-width: 0;
  padding: 10px 8px 8px;
  cursor: pointer;
  background: var(--el-bg-color);
  border: 1.5px solid var(--el-border-color-lighter);
  border-radius: 10px;
  box-shadow: 0 1px 2px rgb(15 23 42 / 4%);
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease,
    background-color 0.2s ease;
}

.list-type-picker__item:hover {
  border-color: var(--el-color-primary-light-5);
  box-shadow: 0 4px 12px rgb(64 158 255 / 12%);
  transform: translateY(-1px);
}

.list-type-picker__item.is-active {
  border-color: var(--el-color-primary);
  background: linear-gradient(
    180deg,
    var(--el-color-primary-light-9) 0%,
    var(--el-bg-color) 72%
  );
  box-shadow:
    0 0 0 1px var(--el-color-primary-light-7),
    0 6px 16px rgb(64 158 255 / 14%);
}

.list-type-picker__art {
  flex: 1;
  min-height: 72px;
  margin-bottom: 8px;
  overflow: hidden;
  border-radius: 6px;
  background: var(--el-fill-color-lighter);
}

.list-type-picker__item.is-active .list-type-picker__art {
  background: var(--el-fill-color-blank);
}

.list-type-picker__label {
  font-size: 12px;
  font-weight: 500;
  line-height: 1.25;
  color: var(--el-text-color-regular);
  text-align: center;
}

.list-type-picker__item.is-active .list-type-picker__label {
  color: var(--el-color-primary);
}

/* —— Table —— */
.list-type-picker__art--table {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 6px;
}

.table-art__toolbar {
  display: flex;
  gap: 3px;
  margin-bottom: 2px;
}

.table-art__toolbar span {
  display: block;
  height: 4px;
  border-radius: 2px;
  background: var(--el-color-primary-light-7);
}

.table-art__toolbar span:first-child {
  flex: 1.2;
  background: var(--el-color-primary-light-5);
}

.table-art__toolbar span:nth-child(2) {
  flex: 0.6;
}

.table-art__toolbar span:nth-child(3) {
  flex: 0.35;
}

.table-art__head,
.table-art__row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 3px;
}

.table-art__head span {
  height: 5px;
  border-radius: 2px;
  background: var(--el-color-primary-light-5);
}

.table-art__row span {
  height: 4px;
  border-radius: 2px;
  background: var(--el-border-color);
}

.table-art__row--dim span {
  opacity: 0.45;
}

.list-type-picker__item.is-active .table-art__row span {
  background: var(--el-color-primary-light-7);
}

/* —— Card —— */
.list-type-picker__art--card {
  padding: 8px;
}

.card-art__grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 5px;
  height: 100%;
}

.card-art__cell {
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  gap: 3px;
  padding: 5px;
  background: var(--el-bg-color);
  border-radius: 4px;
  box-shadow: 0 1px 3px rgb(15 23 42 / 8%);
}

.list-type-picker__item.is-active .card-art__cell {
  box-shadow: 0 2px 6px rgb(64 158 255 / 15%);
}

.card-art__line {
  height: 3px;
  border-radius: 2px;
  background: var(--el-border-color-lighter);
}

.card-art__line--lg {
  height: 4px;
  width: 70%;
  background: var(--el-color-primary-light-7);
}

.card-art__line--short {
  width: 55%;
}

/* —— Split —— */
.list-type-picker__art--split {
  display: flex;
  gap: 4px;
  padding: 6px;
}

.split-art__sidebar {
  display: flex;
  flex: 0 0 28%;
  flex-direction: column;
  gap: 4px;
  padding: 4px;
  background: var(--el-color-primary-light-9);
  border-radius: 4px;
}

.split-art__filter {
  height: 4px;
  border-radius: 2px;
  background: var(--el-color-primary-light-5);
}

.split-art__filter--short {
  width: 75%;
}

.split-art__chip {
  height: 3px;
  margin-top: 1px;
  border-radius: 2px;
  background: var(--el-border-color-lighter);
}

.list-type-picker__item.is-active .split-art__chip {
  background: var(--el-color-primary-light-7);
}

.split-art__main {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 5px;
  padding: 2px 0;
}

.split-art__toolbar {
  height: 5px;
  border-radius: 2px;
  background: var(--el-border-color-lighter);
}

.split-art__lines {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 4px;
  justify-content: center;
}

.split-art__lines span {
  display: block;
  height: 3px;
  border-radius: 2px;
  background: var(--el-border-color);
}

.split-art__lines span:first-child {
  width: 100%;
}

.split-art__lines span:nth-child(2) {
  width: 85%;
}

.split-art__lines span:nth-child(3) {
  width: 65%;
  opacity: 0.6;
}
</style>
