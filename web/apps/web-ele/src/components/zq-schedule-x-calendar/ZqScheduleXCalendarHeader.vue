<script lang="ts" setup>
import { computed } from 'vue';

import { ChevronLeft, ChevronRight } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElDatePicker } from 'element-plus';
import dayjs from 'dayjs';
import isoWeek from 'dayjs/plugin/isoWeek';
import 'temporal-polyfill/global';

import ZqCalendarViewModeTabs from './ZqCalendarViewModeTabs.vue';
import type { ZqCalendarViewModeKey } from './ZqCalendarViewModeTabs.vue';

dayjs.extend(isoWeek);

export interface ScheduleXCalendarApp {
  calendarState: {
    view: { value: string };
    setView: (view: string, date: Temporal.PlainDate) => void;
  };
  datePickerState: {
    selectedDate: { value: Temporal.PlainDate };
  };
}

const props = withDefaults(
  defineProps<{
    app: ScheduleXCalendarApp;
    selectedDate: string;
    currentView: string;
    locale?: string;
    firstDayOfWeek?: 0 | 1;
  }>(),
  {
    locale: 'zh-CN',
    firstDayOfWeek: 1,
  },
);

const emit = defineEmits<{
  'view-change': [view: string];
}>();

function setSelectedDate(date: Temporal.PlainDate) {
  props.app.datePickerState.selectedDate.value = date;
}

const intlLocale = computed(() => {
  const code = props.locale || 'zh-CN';
  if (code.startsWith('en')) return 'en-US';
  if (code === 'zh-TW') return 'zh-TW';
  if (code.startsWith('zh')) return 'zh-CN';
  return code;
});

const periodLabel = computed(() =>
  formatPeriodLabel(
    props.selectedDate,
    props.currentView,
    intlLocale.value,
    props.firstDayOfWeek,
  ),
);

const currentViewModel = computed({
  get: () => props.currentView as ZqCalendarViewModeKey,
  set: (view: ZqCalendarViewModeKey) => {
    if (!view || view === props.currentView) return;
    const date = Temporal.PlainDate.from(props.selectedDate);
    props.app.calendarState.setView(view, date);
    emit('view-change', view);
  },
});

const datePickerValue = computed({
  get: () => props.selectedDate,
  set: (value: string) => {
    if (!value || value === props.selectedDate) return;
    setSelectedDate(Temporal.PlainDate.from(value));
  },
});

function goToday() {
  setSelectedDate(Temporal.Now.plainDateISO());
}

function goPrev() {
  navigate(-1);
}

function goNext() {
  navigate(1);
}

function navigate(direction: -1 | 1) {
  const date = Temporal.PlainDate.from(props.selectedDate);
  let next = date;
  if (props.currentView === 'month-grid') {
    next = date.add({ months: direction });
  } else if (props.currentView === 'week') {
    next = date.add({ days: 7 * direction });
  } else {
    next = date.add({ days: direction });
  }
  setSelectedDate(next);
}

function formatPeriodLabel(
  dateStr: string,
  view: string,
  locale: string,
  firstDayOfWeek: 0 | 1,
): string {
  const anchor = dayjs(dateStr);
  if (!anchor.isValid()) return dateStr;

  if (view === 'month-grid') {
    return new Intl.DateTimeFormat(locale, {
      year: 'numeric',
      month: 'long',
    }).format(anchor.toDate());
  }

  if (view === 'week') {
    const weekStart =
      firstDayOfWeek === 0 ? anchor.startOf('week') : anchor.startOf('isoWeek');
    const weekEnd =
      firstDayOfWeek === 0 ? anchor.endOf('week') : anchor.endOf('isoWeek');
    const sameYear = weekStart.year() === weekEnd.year();
    const startFmt = new Intl.DateTimeFormat(locale, {
      month: 'long',
      day: 'numeric',
      ...(sameYear ? {} : { year: 'numeric' }),
    });
    const endFmt = new Intl.DateTimeFormat(locale, {
      month: 'long',
      day: 'numeric',
      year: 'numeric',
    });
    return `${startFmt.format(weekStart.toDate())} - ${endFmt.format(weekEnd.toDate())}`;
  }

  return new Intl.DateTimeFormat(locale, {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    weekday: 'long',
  }).format(anchor.toDate());
}
</script>

<template>
  <div
    class="zq-calendar-el-header bg-background grid w-full grid-cols-[minmax(0,1fr)_auto] items-center gap-3 px-4 py-3"
  >
    <div class="flex min-w-0 items-center gap-2 overflow-hidden">
      <ElButton @click="goToday">
        {{ $t('form-manager.views.calendarRuntime.today') }}
      </ElButton>
      <ElButton :icon="ChevronLeft" circle @click="goPrev" />
      <ElButton :icon="ChevronRight" circle @click="goNext" />
      <span class="text-foreground truncate text-base font-medium">
        {{ periodLabel }}
      </span>
    </div>

    <div class="flex shrink-0 flex-nowrap items-center justify-end gap-3">
      <ZqCalendarViewModeTabs v-model="currentViewModel" />
      <ElDatePicker
        v-model="datePickerValue"
        type="date"
        format="YYYY/M/D"
        value-format="YYYY-MM-DD"
        class="zq-calendar-header-date"
        :clearable="false"
      />
    </div>
  </div>
</template>

<style scoped>
.zq-calendar-header-date {
  width: 144px;
}

.zq-calendar-header-date :deep(.el-input__wrapper) {
  min-height: 32px;
}
</style>
