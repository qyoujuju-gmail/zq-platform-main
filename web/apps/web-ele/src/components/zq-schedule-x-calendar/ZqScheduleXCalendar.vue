<script lang="ts" setup>
import type { CalendarEventExternal } from '@schedule-x/calendar';
import type {
  ZqCalendarEvent,
  ZqCalendarEventDropPayload,
  ZqCalendarSlotClickPayload,
} from './types';

import { onBeforeUnmount, ref, shallowRef, watch } from 'vue';

import { usePreferences } from '@vben/preferences';

import {
  createCalendar,
  createViewDay,
  createViewMonthGrid,
  createViewWeek,
} from '@schedule-x/calendar';
import { ScheduleXCalendar } from '@schedule-x/vue';
import '@schedule-x/theme-default/dist/index.css';
import 'temporal-polyfill/global';

import ZqScheduleXCalendarHeader from './ZqScheduleXCalendarHeader.vue';
import type { ScheduleXCalendarApp } from './ZqScheduleXCalendarHeader.vue';

import { calendarViewModeToScheduleX } from './types';
import {
  dateToTemporalEnd,
  dateToTemporalStart,
  temporalToDate,
} from './temporal-mapper';
import './zq-schedule-x-theme.css';

const props = withDefaults(
  defineProps<{
    events: ZqCalendarEvent[];
    viewMode?: 'day' | 'month' | 'week';
    firstDayOfWeek?: 0 | 1;
    locale?: string;
    readonly?: boolean;
    enableDrag?: boolean;
    enableSlotCreate?: boolean;
    slotCreateIncludesTime?: boolean;
    showEventTime?: boolean;
  }>(),
  {
    viewMode: 'month',
    firstDayOfWeek: 1,
    locale: 'zh-CN',
    readonly: false,
    enableDrag: false,
    enableSlotCreate: true,
    slotCreateIncludesTime: true,
    showEventTime: true,
  },
);

const emit = defineEmits<{
  'event-click': [event: ZqCalendarEvent];
  'slot-click': [payload: ZqCalendarSlotClickPayload];
  'event-drop': [payload: ZqCalendarEventDropPayload];
}>();

const { isDark } = usePreferences();
const eventsRef = ref<ZqCalendarEvent[]>([]);
const calendarKey = ref(0);
const navSelectedDate = ref(Temporal.Now.plainDateISO().toString());
const navView = ref(calendarViewModeToScheduleX(props.viewMode));

function findEventById(id: string | number): ZqCalendarEvent | undefined {
  return eventsRef.value.find((item) => String(item.id) === String(id));
}

function toScheduleXEvents(items: ZqCalendarEvent[]): CalendarEventExternal[] {
  return items.map((item) => {
    const start = dateToTemporalStart(item.start, item.allDay);
    const end = dateToTemporalEnd(item.end, item.allDay);
    const sxEvent: CalendarEventExternal = {
      id: String(item.id),
      title: item.title,
      start,
      end,
    };
    if (item.color) {
      sxEvent._options = {
        additionalClasses: ['zq-calendar-custom-event'],
        style: {
          backgroundColor: item.color,
          borderColor: item.color,
          color: '#fff',
        },
      };
    }
    if (props.readonly || !props.enableDrag) {
      sxEvent._options = {
        ...sxEvent._options,
        disableDND: true,
        disableResize: true,
      };
    }
    return sxEvent;
  });
}

function createCalendarApp() {
  const weekDay = props.firstDayOfWeek === 0 ? 7 : 1;

  return createCalendar({
    locale: props.locale === 'en-US' ? 'en-US' : 'zh-CN',
    firstDayOfWeek: weekDay as 1 | 7,
    defaultView: calendarViewModeToScheduleX(props.viewMode) as
      | 'day'
      | 'month-grid'
      | 'week',
    views: [createViewMonthGrid(), createViewWeek(), createViewDay()],
    isDark: isDark.value,
    events: toScheduleXEvents(eventsRef.value),
    callbacks: {
      onSelectedDateUpdate(date) {
        navSelectedDate.value = date.toString();
      },
      onRender($app) {
        navView.value = $app.calendarState.view.value;
        navSelectedDate.value = $app.datePickerState.selectedDate.value.toString();
      },
      onEventClick(calendarEvent) {
        const source = findEventById(calendarEvent.id);
        if (source) {
          emit('event-click', source);
        }
      },
      onClickDate(date) {
        if (!props.enableSlotCreate || props.readonly) return;
        emit('slot-click', {
          start: temporalToDate(date),
          allDay: true,
        });
      },
      onClickDateTime(dateTime) {
        if (!props.enableSlotCreate || props.readonly) return;
        if (!props.slotCreateIncludesTime) {
          emit('slot-click', {
            start: temporalToDate(
              Temporal.PlainDate.from(dateTime.toPlainDate().toString()),
            ),
            allDay: true,
          });
          return;
        }
        emit('slot-click', {
          start: temporalToDate(dateTime),
          allDay: false,
        });
      },
      onEventUpdate(calendarEvent) {
        const source = findEventById(calendarEvent.id);
        if (!source || !props.enableDrag || props.readonly) {
          calendarApp.value?.events.set(toScheduleXEvents(eventsRef.value));
          return;
        }
        emit('event-drop', {
          event: source,
          newStart: temporalToDate(calendarEvent.start),
          newEnd: temporalToDate(calendarEvent.end),
        });
      },
    },
  });
}

const calendarApp = shallowRef(createCalendarApp());

function rebuildCalendar() {
  navView.value = calendarViewModeToScheduleX(props.viewMode);
  calendarApp.value?.destroy();
  calendarApp.value = createCalendarApp();
  calendarKey.value += 1;
}

watch(
  () => props.events,
  (items) => {
    eventsRef.value = items;
    calendarApp.value?.events.set(toScheduleXEvents(items));
  },
  { immediate: true, deep: true },
);

watch(
  () => isDark.value,
  (dark) => {
    calendarApp.value?.setTheme(dark ? 'dark' : 'light');
  },
);

watch(
  () =>
    [
      props.viewMode,
      props.firstDayOfWeek,
      props.locale,
      props.readonly,
      props.enableDrag,
      props.enableSlotCreate,
      props.slotCreateIncludesTime,
    ] as const,
  () => {
    rebuildCalendar();
  },
);

onBeforeUnmount(() => {
  calendarApp.value?.destroy();
});
</script>

<template>
  <div
    class="sx-vue-calendar-wrapper"
    :class="{ 'zq-calendar-hide-event-time': !showEventTime }"
  >
    <ScheduleXCalendar
      v-if="calendarApp"
      :key="calendarKey"
      :calendar-app="calendarApp"
    >
      <template #headerContent="slotProps">
        <ZqScheduleXCalendarHeader
          :app="slotProps.$app as ScheduleXCalendarApp"
          :selected-date="navSelectedDate"
          :current-view="navView"
          :locale="locale"
          :first-day-of-week="firstDayOfWeek"
          @view-change="navView = $event"
        />
      </template>
    </ScheduleXCalendar>
  </div>
</template>

<style scoped>
:deep(.zq-calendar-custom-event) {
  opacity: 0.95;
}

.sx-vue-calendar-wrapper.zq-calendar-hide-event-time :deep(.sx__time-grid-event-time),
.sx-vue-calendar-wrapper.zq-calendar-hide-event-time :deep(.sx__month-grid-event-time) {
  display: none;
}
</style>
