import type { CalendarViewMode } from '#/views/online-dev/form-manager/views/types';

export interface ZqCalendarEvent {
  id: string;
  title: string;
  start: Date;
  end: Date;
  allDay: boolean;
  color?: string;
  record?: Record<string, any>;
}

export type { CalendarViewMode };

export interface ZqCalendarSlotClickPayload {
  start: Date;
  end?: Date;
  allDay: boolean;
}

export interface ZqCalendarEventDropPayload {
  event: ZqCalendarEvent;
  newStart: Date;
  newEnd: Date;
}

export function calendarViewModeToScheduleX(mode: CalendarViewMode): string {
  switch (mode) {
    case 'week':
      return 'week';
    case 'day':
      return 'day';
    default:
      return 'month-grid';
  }
}

export function scheduleXViewToCalendarMode(viewName: string): CalendarViewMode {
  if (viewName === 'week') return 'week';
  if (viewName === 'day') return 'day';
  return 'month';
}
