<script lang="ts" setup>
import type { FormViewType } from '../views/types';

import { $t } from '@vben/locales';

import { AVAILABLE_VIEW_TYPES } from '../views/registry';

const emit = defineEmits<{
  select: [type: FormViewType];
}>();

function handleSelect(type: FormViewType) {
  emit('select', type);
}
</script>

<template>
  <div class="view-type-picker">
    <button
      v-for="item in AVAILABLE_VIEW_TYPES"
      :key="item.type"
      type="button"
      class="view-type-picker__item"
      @click="handleSelect(item.type)"
    >
      <!-- 列表视图 -->
      <div
        v-if="item.type === 'list'"
        class="view-type-picker__art view-type-picker__art--list"
        aria-hidden="true"
      >
        <div class="list-art__toolbar">
          <span></span><span></span><span></span>
        </div>
        <div class="list-art__head">
          <span></span><span></span><span></span><span></span>
        </div>
        <div class="list-art__row"><span></span><span></span><span></span><span></span></div>
        <div class="list-art__row"><span></span><span></span><span></span><span></span></div>
        <div class="list-art__row list-art__row--dim">
          <span></span><span></span><span></span><span></span>
        </div>
      </div>

      <!-- 表单视图 -->
      <div
        v-else-if="item.type === 'form'"
        class="view-type-picker__art view-type-picker__art--form"
        aria-hidden="true"
      >
        <div class="form-art__title"></div>
        <div class="form-art__field">
          <span class="form-art__label"></span>
          <span class="form-art__input"></span>
        </div>
        <div class="form-art__field">
          <span class="form-art__label form-art__label--short"></span>
          <span class="form-art__input form-art__input--area"></span>
        </div>
        <div class="form-art__field">
          <span class="form-art__label"></span>
          <span class="form-art__input"></span>
        </div>
        <div class="form-art__submit"></div>
      </div>

      <!-- 看板视图 -->
      <div
        v-else-if="item.type === 'kanban'"
        class="view-type-picker__art view-type-picker__art--kanban"
        aria-hidden="true"
      >
        <div class="kanban-art__col kanban-art__col--todo">
          <div class="kanban-art__head"></div>
          <div class="kanban-art__card"></div>
          <div class="kanban-art__card kanban-art__card--short"></div>
        </div>
        <div class="kanban-art__col kanban-art__col--doing">
          <div class="kanban-art__head"></div>
          <div class="kanban-art__card kanban-art__card--accent"></div>
        </div>
        <div class="kanban-art__col kanban-art__col--done">
          <div class="kanban-art__head"></div>
          <div class="kanban-art__card kanban-art__card--dim"></div>
        </div>
      </div>

      <!-- 甘特视图 -->
      <div
        v-else-if="item.type === 'gantt'"
        class="view-type-picker__art view-type-picker__art--gantt"
        aria-hidden="true"
      >
        <div class="gantt-art__sidebar">
          <span></span><span></span><span></span><span></span>
        </div>
        <div class="gantt-art__timeline">
          <div class="gantt-art__scale">
            <span></span><span></span><span></span><span></span>
          </div>
          <div class="gantt-art__row">
            <span class="gantt-art__bar gantt-art__bar--a"></span>
          </div>
          <div class="gantt-art__row">
            <span class="gantt-art__bar gantt-art__bar--b"></span>
          </div>
          <div class="gantt-art__row">
            <span class="gantt-art__bar gantt-art__bar--c"></span>
          </div>
        </div>
      </div>

      <!-- 日历视图 -->
      <div
        v-else-if="item.type === 'calendar'"
        class="view-type-picker__art view-type-picker__art--calendar"
        aria-hidden="true"
      >
        <div class="calendar-art__header">
          <span></span><span class="calendar-art__month"></span><span></span>
        </div>
        <div class="calendar-art__weekdays">
          <span v-for="n in 7" :key="n"></span>
        </div>
        <div class="calendar-art__grid">
          <span v-for="n in 28" :key="n" :class="{ 'is-today': n === 12, 'is-event': n === 8 || n === 19 }"></span>
        </div>
      </div>

      <!-- 数据源视图 -->
      <div
        v-else-if="item.type === 'dataSource'"
        class="view-type-picker__art view-type-picker__art--datasource"
        aria-hidden="true"
      >
        <div class="ds-art__toolbar">
          <span class="ds-art__chip"></span>
          <span class="ds-art__chip ds-art__chip--accent"></span>
        </div>
        <div class="ds-art__head">
          <span></span><span></span><span></span>
        </div>
        <div class="ds-art__row"><span></span><span></span><span></span></div>
        <div class="ds-art__row"><span></span><span></span><span></span></div>
        <div class="ds-art__row ds-art__row--dim">
          <span></span><span></span><span></span>
        </div>
      </div>

      <span class="view-type-picker__label">{{ $t(item.labelKey) }}</span>
    </button>
  </div>
</template>

<style scoped>
.view-type-picker {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  padding: 10px 30px 30px 30px;
  width: 100%;
}

.view-type-picker__item {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  min-width: 0;
  height: 100%;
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

.view-type-picker__item:hover {
  border-color: var(--el-color-primary-light-5);
  box-shadow: 0 4px 12px rgb(64 158 255 / 12%);
  transform: translateY(-1px);
}

.view-type-picker__item:active {
  transform: translateY(0);
}

.view-type-picker__art {
  flex: 0 0 auto;
  height: 88px;
  min-height: 88px;
  max-height: 88px;
  margin-bottom: 8px;
  overflow: hidden;
  border-radius: 6px;
  background: var(--el-fill-color-lighter);
}

.view-type-picker__label {
  font-size: 12px;
  font-weight: 500;
  line-height: 1.25;
  color: var(--el-text-color-regular);
  text-align: center;
}

.view-type-picker__item:hover .view-type-picker__label {
  color: var(--el-color-primary);
}

/* —— List —— */
.view-type-picker__art--list {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 6px;
}

.list-art__toolbar {
  display: flex;
  gap: 3px;
  margin-bottom: 2px;
}

.list-art__toolbar span {
  display: block;
  height: 4px;
  border-radius: 2px;
  background: var(--el-color-primary-light-7);
}

.list-art__toolbar span:first-child {
  flex: 1.2;
  background: var(--el-color-primary-light-5);
}

.list-art__toolbar span:nth-child(2) {
  flex: 0.6;
}

.list-art__toolbar span:nth-child(3) {
  flex: 0.35;
}

.list-art__head,
.list-art__row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 3px;
}

.list-art__head span {
  height: 5px;
  border-radius: 2px;
  background: var(--el-color-primary-light-5);
}

.list-art__row span {
  height: 4px;
  border-radius: 2px;
  background: var(--el-border-color);
}

.list-art__row--dim span {
  opacity: 0.45;
}

/* —— Form —— */
.view-type-picker__art--form {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px 10px;
}

.form-art__title {
  width: 55%;
  height: 5px;
  margin-bottom: 2px;
  border-radius: 2px;
  background: var(--el-color-primary-light-5);
}

.form-art__field {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.form-art__label {
  width: 38%;
  height: 3px;
  border-radius: 2px;
  background: var(--el-text-color-placeholder);
}

.form-art__label--short {
  width: 28%;
}

.form-art__input {
  height: 6px;
  border-radius: 3px;
  background: var(--el-bg-color);
  box-shadow: inset 0 0 0 1px var(--el-border-color-lighter);
}

.form-art__input--area {
  height: 14px;
}

.form-art__submit {
  align-self: flex-start;
  width: 32%;
  height: 6px;
  margin-top: 2px;
  border-radius: 3px;
  background: var(--el-color-primary-light-5);
}

/* —— Kanban —— */
.view-type-picker__art--kanban {
  display: flex;
  gap: 4px;
  padding: 6px;
}

.kanban-art__col {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
  padding: 3px;
  border-radius: 4px;
}

.kanban-art__col--todo {
  background: var(--el-color-info-light-9);
}

.kanban-art__col--doing {
  background: var(--el-color-warning-light-9);
}

.kanban-art__col--done {
  background: var(--el-color-success-light-9);
}

.kanban-art__head {
  height: 4px;
  border-radius: 2px;
  background: var(--el-border-color);
}

.kanban-art__col--todo .kanban-art__head {
  background: var(--el-color-info-light-5);
}

.kanban-art__col--doing .kanban-art__head {
  background: var(--el-color-warning-light-5);
}

.kanban-art__col--done .kanban-art__head {
  background: var(--el-color-success-light-5);
}

.kanban-art__card {
  height: 10px;
  border-radius: 3px;
  background: var(--el-bg-color);
  box-shadow: 0 1px 2px rgb(15 23 42 / 8%);
}

.kanban-art__card--short {
  height: 7px;
  opacity: 0.85;
}

.kanban-art__card--accent {
  box-shadow: 0 0 0 1px var(--el-color-warning-light-5);
}

.kanban-art__card--dim {
  opacity: 0.55;
}

/* —— Gantt —— */
.view-type-picker__art--gantt {
  display: flex;
  gap: 4px;
  padding: 6px;
}

.gantt-art__sidebar {
  display: flex;
  flex: 0 0 26%;
  flex-direction: column;
  gap: 4px;
  justify-content: center;
  padding: 4px;
  background: var(--el-fill-color-blank);
  border-radius: 4px;
}

.gantt-art__sidebar span {
  display: block;
  height: 3px;
  border-radius: 2px;
  background: var(--el-border-color-lighter);
}

.gantt-art__sidebar span:first-child {
  width: 80%;
}

.gantt-art__sidebar span:nth-child(2) {
  width: 65%;
}

.gantt-art__sidebar span:nth-child(3) {
  width: 72%;
}

.gantt-art__sidebar span:nth-child(4) {
  width: 50%;
  opacity: 0.6;
}

.gantt-art__timeline {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.gantt-art__scale {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 2px;
}

.gantt-art__scale span {
  height: 3px;
  border-radius: 2px;
  background: var(--el-color-primary-light-7);
}

.gantt-art__row {
  position: relative;
  height: 8px;
  border-radius: 2px;
  background: var(--el-fill-color-blank);
}

.gantt-art__bar {
  position: absolute;
  top: 2px;
  height: 4px;
  border-radius: 2px;
}

.gantt-art__bar--a {
  left: 8%;
  width: 42%;
  background: var(--el-color-primary-light-5);
}

.gantt-art__bar--b {
  left: 22%;
  width: 55%;
  background: var(--el-color-success-light-5);
}

.gantt-art__bar--c {
  left: 5%;
  width: 28%;
  background: var(--el-color-warning-light-5);
}

/* —— Calendar —— */
.view-type-picker__art--calendar {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 6px;
}

.calendar-art__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 4px;
}

.calendar-art__header span {
  display: block;
  width: 14%;
  height: 4px;
  border-radius: 2px;
  background: var(--el-border-color-lighter);
}

.calendar-art__month {
  flex: 1;
  width: auto !important;
  max-width: 46%;
  background: var(--el-color-primary-light-5) !important;
}

.calendar-art__weekdays {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 2px;
}

.calendar-art__weekdays span {
  height: 3px;
  border-radius: 1px;
  background: var(--el-color-primary-light-7);
}

.calendar-art__grid {
  display: grid;
  flex: 1;
  min-height: 0;
  grid-template-columns: repeat(7, 1fr);
  grid-template-rows: repeat(4, 1fr);
  gap: 2px;
}

.calendar-art__grid span {
  min-height: 0;
  border-radius: 2px;
  background: var(--el-bg-color);
}

.calendar-art__grid span.is-today {
  background: var(--el-color-primary-light-5);
  box-shadow: 0 0 0 1px var(--el-color-primary-light-3);
}

.calendar-art__grid span.is-event {
  position: relative;
}

.calendar-art__grid span.is-event::after {
  position: absolute;
  right: 1px;
  bottom: 1px;
  left: 1px;
  height: 2px;
  content: '';
  border-radius: 1px;
  background: var(--el-color-success-light-5);
}

.view-type-picker__art--datasource {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 6px;
}

.ds-art__toolbar {
  display: flex;
  gap: 4px;
}

.ds-art__chip {
  height: 6px;
  width: 28%;
  border-radius: 3px;
  background: var(--el-color-primary-light-7);
}

.ds-art__chip--accent {
  width: 18%;
  background: var(--el-color-success-light-5);
}

.ds-art__head,
.ds-art__row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 3px;
}

.ds-art__head span,
.ds-art__row span {
  height: 5px;
  border-radius: 2px;
  background: var(--el-border-color-lighter);
}

.ds-art__head span {
  background: var(--el-color-primary-light-7);
}

.ds-art__row--dim span {
  opacity: 0.55;
}

@media (max-width: 860px) {
  .view-type-picker {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 560px) {
  .view-type-picker {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
