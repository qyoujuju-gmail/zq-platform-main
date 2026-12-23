import 'temporal-polyfill/global';

import dayjs from 'dayjs';

function localTimeZone(): string {
  return Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
}

export function dateToTemporalStart(date: Date, allDay: boolean) {
  const d = dayjs(date);
  if (!d.isValid()) {
    return Temporal.PlainDate.from('1970-01-01');
  }
  if (allDay) {
    return Temporal.PlainDate.from(d.format('YYYY-MM-DD'));
  }
  const tz = localTimeZone();
  return Temporal.ZonedDateTime.from(
    `${d.format('YYYY-MM-DDTHH:mm:ss')}[${tz}]`,
  );
}

export function dateToTemporalEnd(date: Date, allDay: boolean) {
  const d = dayjs(date);
  if (!d.isValid()) {
    return Temporal.PlainDate.from('1970-01-01');
  }
  if (allDay) {
    return Temporal.PlainDate.from(d.format('YYYY-MM-DD'));
  }
  const tz = localTimeZone();
  return Temporal.ZonedDateTime.from(
    `${d.format('YYYY-MM-DDTHH:mm:ss')}[${tz}]`,
  );
}

export function temporalToDate(
  value: Temporal.PlainDate | Temporal.ZonedDateTime,
): Date {
  if (value instanceof Temporal.PlainDate) {
    return dayjs(value.toString()).toDate();
  }
  return new Date(value.toInstant().epochMilliseconds);
}

export function isAllDayTemporalPair(
  start: Temporal.PlainDate | Temporal.ZonedDateTime,
  end: Temporal.PlainDate | Temporal.ZonedDateTime,
): boolean {
  return (
    start instanceof Temporal.PlainDate && end instanceof Temporal.PlainDate
  );
}

export function eventHasTime(date: Date): boolean {
  const d = dayjs(date);
  return d.hour() !== 0 || d.minute() !== 0 || d.second() !== 0;
}
