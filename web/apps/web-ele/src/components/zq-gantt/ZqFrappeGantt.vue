<script lang="ts" setup>
import type {
  ZqGanttDateChangePayload,
  ZqGanttProgressChangePayload,
  ZqGanttTask,
  ZqGanttViewMode,
} from './types';

import {
  nextTick,
  onBeforeUnmount,
  onMounted,
  shallowRef,
  watch,
} from 'vue';

import Gantt from 'frappe-gantt';
import 'frappe-gantt/dist/frappe-gantt.css';
import './zq-gantt-theme.css';

const props = withDefaults(
  defineProps<{
    tasks: ZqGanttTask[];
    viewMode?: ZqGanttViewMode;
    readonly?: boolean;
    readonlyDates?: boolean;
    readonlyProgress?: boolean;
    barHeight?: number;
    barCornerRadius?: number;
    /** 与左侧表格行高对齐：rowHeight = barHeight + padding */
    padding?: number;
    upperHeaderHeight?: number;
    lowerHeaderHeight?: number;
    scrollTo?: 'today' | 'start' | 'end' | string;
    language?: string;
    /** 开启左侧任务列表时隐藏条上文字，避免与自定义侧栏重复 */
    hideBarLabel?: boolean;
  }>(),
  {
    viewMode: 'Day',
    readonly: false,
    readonlyDates: false,
    readonlyProgress: false,
    barHeight: 28,
    barCornerRadius: 4,
    padding: 18,
    upperHeaderHeight: 40,
    lowerHeaderHeight: 28,
    scrollTo: 'today',
    language: 'en',
    hideBarLabel: false,
  },
);

const emit = defineEmits<{
  dateChange: [payload: ZqGanttDateChangePayload];
  progressChange: [payload: ZqGanttProgressChangePayload];
  taskClick: [task: ZqGanttTask];
  taskDoubleClick: [task: ZqGanttTask];
  scroll: [event: Event];
  ready: [];
}>();

const rootRef = shallowRef<HTMLElement | null>(null);
const ganttInstance = shallowRef<InstanceType<typeof Gantt> | null>(null);
let refreshing = false;
let lastTasksFingerprint = '';
let scrollEl: HTMLElement | null = null;

function buildTasksFingerprint(tasks: ZqGanttTask[]): string {
  return (tasks || [])
    .map(
      (task) =>
        `${task.id}|${task.name}|${task.start}|${task.end}|${task.progress ?? ''}|${task.custom_class ?? ''}|${task.color_progress ?? ''}|${task.dependencies ?? ''}`,
    )
    .join(';');
}

/** 与 mapRecordToGanttTask / formatGanttDate 对齐，便于拖拽后 fingerprint 命中 */
function toGanttDateString(value: Date): string {
  const y = value.getFullYear();
  const m = String(value.getMonth() + 1).padStart(2, '0');
  const d = String(value.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

/**
 * 拖拽改期/进度后 frappe 已就地改图；父级回写 listItems 会触发 tasks watch。
 * 先乐观更新 fingerprint，避免整表 refresh 导致滚动位置丢失。
 */
function acknowledgeTaskPatch(
  taskId: string,
  patch: Partial<Pick<ZqGanttTask, 'start' | 'end' | 'progress'>>,
) {
  const next = (props.tasks || []).map((task) =>
    String(task.id) === String(taskId) ? { ...task, ...patch } : task,
  );
  lastTasksFingerprint = buildTasksFingerprint(next);
}

function acknowledgeTasks(tasks?: ZqGanttTask[]) {
  lastTasksFingerprint = buildTasksFingerprint(
    Array.isArray(tasks) ? tasks : props.tasks || [],
  );
}

function unbindScroll() {
  if (scrollEl) {
    scrollEl.removeEventListener('scroll', onScrollElScroll);
    scrollEl = null;
  }
}

function onScrollElScroll(event: Event) {
  emit('scroll', event);
}

function bindScroll() {
  unbindScroll();
  const el = rootRef.value?.querySelector(
    '.gantt-container',
  ) as HTMLElement | null;
  if (!el) return;
  scrollEl = el;
  scrollEl.addEventListener('scroll', onScrollElScroll, { passive: true });
}

function buildOptions() {
  return {
    view_mode: props.viewMode,
    date_format: 'YYYY-MM-DD',
    language: props.language,
    bar_height: props.barHeight,
    bar_corner_radius: props.barCornerRadius,
    padding: props.padding,
    upper_header_height: props.upperHeaderHeight,
    lower_header_height: props.lowerHeaderHeight,
    scroll_to: props.scrollTo,
    today_button: props.scrollTo === 'today',
    view_mode_select: false,
    readonly: props.readonly,
    readonly_dates: props.readonlyDates || props.readonly,
    readonly_progress: props.readonlyProgress || props.readonly,
    popup: () => false,
    on_click: (task: ZqGanttTask) => {
      if (refreshing) return;
      emit('taskClick', task);
    },
    on_double_click: (task: ZqGanttTask) => {
      if (refreshing) return;
      emit('taskDoubleClick', task);
    },
    on_date_change: (task: ZqGanttTask, start: Date, end: Date) => {
      if (refreshing) return;
      acknowledgeTaskPatch(String(task.id), {
        start: toGanttDateString(start),
        end: toGanttDateString(end),
      });
      emit('dateChange', { task, start, end });
    },
    on_progress_change: (task: ZqGanttTask, progress: number) => {
      if (refreshing) return;
      const normalized = Math.max(
        0,
        Math.min(100, Math.round(Number(progress) || 0)),
      );
      acknowledgeTaskPatch(String(task.id), { progress: normalized });
      emit('progressChange', { task, progress: normalized });
    },
  };
}

function destroyGantt() {
  unbindScroll();
  if (rootRef.value) {
    rootRef.value.innerHTML = '';
  }
  ganttInstance.value = null;
  lastTasksFingerprint = '';
}

function initGantt() {
  if (!rootRef.value) return;
  destroyGantt();
  const tasks = Array.isArray(props.tasks) ? props.tasks : [];
  lastTasksFingerprint = buildTasksFingerprint(tasks);
  // 空任务时不初始化，避免无意义 DOM；由父级展示空状态
  if (tasks.length === 0) return;
  ganttInstance.value = new Gantt(rootRef.value, tasks, buildOptions());
  void nextTick(() => {
    bindScroll();
    emit('ready');
  });
}

function refreshTasks() {
  const tasks = Array.isArray(props.tasks) ? props.tasks : [];
  const fingerprint = buildTasksFingerprint(tasks);
  if (fingerprint === lastTasksFingerprint && ganttInstance.value) {
    return;
  }
  lastTasksFingerprint = fingerprint;

  if (tasks.length === 0) {
    destroyGantt();
    return;
  }

  const instance = ganttInstance.value as any;
  if (!instance) {
    initGantt();
    return;
  }
  refreshing = true;
  try {
    if (typeof instance.refresh === 'function') {
      instance.refresh(tasks);
    } else {
      initGantt();
    }
  } finally {
    void nextTick(() => {
      refreshing = false;
      bindScroll();
    });
  }
}

function changeViewMode(mode: ZqGanttViewMode) {
  const instance = ganttInstance.value as any;
  if (!instance) return;
  if (typeof instance.change_view_mode === 'function') {
    instance.change_view_mode(mode, true);
  } else {
    initGantt();
  }
}

function getScrollEl() {
  return (
    scrollEl ||
    (rootRef.value?.querySelector('.gantt-container') as HTMLElement | null)
  );
}

function setScrollTop(top: number) {
  const el = getScrollEl();
  if (el) el.scrollTop = top;
}

function getScrollTop() {
  return getScrollEl()?.scrollTop ?? 0;
}

onMounted(() => {
  initGantt();
});

onBeforeUnmount(() => {
  destroyGantt();
});

watch(
  () => props.tasks,
  () => {
    refreshTasks();
  },
  { deep: true },
);

watch(
  () => props.viewMode,
  (mode) => {
    if (mode) changeViewMode(mode);
  },
);

watch(
  () => [
    props.readonly,
    props.readonlyDates,
    props.readonlyProgress,
    props.barHeight,
    props.barCornerRadius,
    props.padding,
    props.upperHeaderHeight,
    props.lowerHeaderHeight,
    props.language,
    props.scrollTo,
  ],
  () => {
    initGantt();
  },
);

defineExpose({
  refresh: refreshTasks,
  changeViewMode,
  acknowledgeTasks,
  getInstance: () => ganttInstance.value,
  getScrollEl,
  setScrollTop,
  getScrollTop,
});
</script>

<template>
  <div
    ref="rootRef"
    class="zq-frappe-gantt-root"
    :class="{ 'zq-gantt-hide-bar-label': hideBarLabel }"
  />
</template>
