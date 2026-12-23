import type { FormViewCalendarConfig } from '#/views/online-dev/form-manager/views/types';
import type { ZqCalendarEvent } from '#/components/zq-schedule-x-calendar/types';

import dayjs from 'dayjs';

import {
  parseFormDate,
} from '#/views/online-dev/form-render/utils/gantt-record-mapper';
import {
  getRowPk,
  getRowPkString,
} from '#/views/online-dev/form-render/utils/form-pk';

function getRecordValue(record: Record<string, any>, field?: string): any {
  if (!field) return undefined;
  if (record[field] !== undefined) return record[field];
  if (record.main && typeof record.main === 'object') {
    return record.main[field];
  }
  return undefined;
}

function resolveTitle(
  record: Record<string, any>,
  config: FormViewCalendarConfig,
  pkField = 'id',
): string {
  const titleField = config.titleField;
  if (!titleField) return getRowPkString(record, pkField) || '';
  const displayField = `${titleField}_name`;
  const labelField = `${titleField}_label`;
  const candidates = [
    getRecordValue(record, displayField),
    getRecordValue(record, labelField),
    getRecordValue(record, titleField),
  ];
  for (const item of candidates) {
    if (item !== null && item !== undefined && item !== '') {
      if (Array.isArray(item)) {
        return item.map(String).filter(Boolean).join(', ');
      }
      return String(item);
    }
  }
  return getRowPkString(record, pkField) || '';
}

function isTruthy(value: any): boolean {
  return value === true || value === 'true' || value === 1 || value === '1';
}

function resolveAllDay(
  record: Record<string, any>,
  config: FormViewCalendarConfig,
  start: dayjs.Dayjs,
  end: dayjs.Dayjs,
): boolean {
  if (config.allDayField && isTruthy(getRecordValue(record, config.allDayField))) {
    return true;
  }
  const startHasTime =
    start.hour() !== 0 || start.minute() !== 0 || start.second() !== 0;
  const endHasTime =
    end.hour() !== 0 || end.minute() !== 0 || end.second() !== 0;
  return !startHasTime && !endHasTime;
}

function resolveEventColor(
  record: Record<string, any>,
  config: FormViewCalendarConfig,
): string | undefined {
  if (config.colorSource === 'fixed') {
    return (
      config.fixedColor?.trim() ||
      config.defaultEventColor?.trim() ||
      undefined
    );
  }
  if (config.statusField && Array.isArray(config.statusOptions)) {
    const raw = getRecordValue(record, config.statusField);
    const value = Array.isArray(raw) ? raw[0] : raw;
    const matched = config.statusOptions.find(
      (item) => String(item.value) === String(value),
    );
    if (matched?.color?.trim()) {
      return matched.color.trim();
    }
  }
  return config.defaultEventColor?.trim() || undefined;
}

export function mapRecordToCalendarEvent(
  record: Record<string, any>,
  config: FormViewCalendarConfig,
  pkField = 'id',
): ZqCalendarEvent | null {
  const recordId = getRowPkString(record, pkField);
  if (!recordId || !config.startField) return null;
  const startRaw = getRecordValue(record, config.startField);
  const start = parseFormDate(startRaw);
  if (!start) return null;

  let end = start;
  if (config.endField) {
    const endRaw = getRecordValue(record, config.endField);
    const parsedEnd = parseFormDate(endRaw);
    if (parsedEnd) {
      end = parsedEnd.isBefore(start) ? start : parsedEnd;
    }
  }

  let allDay = resolveAllDay(record, config, start, end);

  if (!allDay && end.isSame(start)) {
    end = start.add(1, 'hour');
  }

  if (
    config.endField &&
    config.endField !== config.startField &&
    allDay &&
    end.isBefore(start, 'day')
  ) {
    end = start;
  }

  // Schedule-X 全天事件使用 exclusive end（结束日期的下一天）
  if (allDay) {
    if (config.endField && !end.isSame(start, 'day')) {
      end = end.add(1, 'day');
    } else if (!config.endField || end.isSame(start, 'day')) {
      end = start.add(1, 'day');
    }
  }

  return {
    id: recordId,
    title: resolveTitle(record, config, pkField),
    start: start.toDate(),
    end: end.toDate(),
    allDay,
    color: resolveEventColor(record, config),
    record,
  };
}

export function mapRecordsToCalendarEvents(
  records: Record<string, any>[],
  config: FormViewCalendarConfig,
  pkField = 'id',
): { events: ZqCalendarEvent[]; noDateCount: number } {
  const events: ZqCalendarEvent[] = [];
  let noDateCount = 0;
  for (const record of records || []) {
    const event = mapRecordToCalendarEvent(record, config, pkField);
    if (event) {
      events.push(event);
    } else if (getRowPk(record, pkField) != null) {
      noDateCount += 1;
    }
  }
  return { events, noDateCount };
}

function isDateTimeComponent(component?: string): boolean {
  const value = String(component || '').toLowerCase();
  return value.includes('datetime') || value === 'current-datetime';
}

export function formatCalendarFieldValue(
  date: dayjs.Dayjs,
  component?: string,
  allDay?: boolean,
): string {
  if (allDay && !isDateTimeComponent(component)) {
    return date.format('YYYY-MM-DD');
  }
  if (allDay && isDateTimeComponent(component)) {
    return date.startOf('day').format('YYYY-MM-DD HH:mm:ss');
  }
  return date.format('YYYY-MM-DD HH:mm:ss');
}

export function buildRescheduleFormPayload(
  event: ZqCalendarEvent,
  newStart: Date,
  newEnd: Date,
  config: FormViewCalendarConfig,
  fieldMetaByField: Record<string, { component?: string }>,
): Record<string, any> {
  const payload: Record<string, any> = {};
  const startMeta = fieldMetaByField[config.startField];
  const endField = config.endField || '';
  const endMeta = endField ? fieldMetaByField[endField] : undefined;

  let startDay = dayjs(newStart);
  let endDay = dayjs(newEnd);
  const allDay = event.allDay;

  if (!endDay.isValid() || endDay.isBefore(startDay)) {
    endDay = allDay ? startDay : startDay.add(1, 'hour');
  }

  if (allDay && endField) {
    endDay = endDay.subtract(1, 'day');
    if (endDay.isBefore(startDay, 'day')) {
      endDay = startDay;
    }
  }

  payload[config.startField] = formatCalendarFieldValue(
    startDay,
    startMeta?.component,
    allDay,
  );

  if (endField) {
    payload[endField] = formatCalendarFieldValue(
      endDay,
      endMeta?.component,
      allDay,
    );
  }

  return payload;
}
