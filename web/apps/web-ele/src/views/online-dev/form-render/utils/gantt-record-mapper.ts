import type { ZqGanttTask } from '#/components/zq-gantt/types';
import type { FormViewGanttConfig } from '#/views/online-dev/form-manager/views/types';

import dayjs from 'dayjs';

import {
  resolveGanttStatusColor,
  resolveStatusBarCustomClass,
} from '#/views/online-dev/form-manager/utils/gantt-status-options';
import {
  createDefaultGanttProgressLevels,
  resolveProgressColor,
} from '#/views/online-dev/form-manager/utils/gantt-progress-options';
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

/** 解析表单日期字段为 dayjs；无效返回 null */
export function parseFormDate(value: any): dayjs.Dayjs | null {
  if (value === null || value === undefined || value === '') return null;
  if (Array.isArray(value)) {
    return parseFormDate(value[0]);
  }
  if (value instanceof Date) {
    const d = dayjs(value);
    return d.isValid() ? d : null;
  }
  const text = String(value).trim();
  if (!text) return null;
  // 兼容后端常见格式
  const normalized = text.includes('T')
    ? text
    : text.replace(' ', 'T').slice(0, 19);
  const d = dayjs(normalized);
  if (d.isValid()) return d;
  const fallback = dayjs(text);
  return fallback.isValid() ? fallback : null;
}

export function formatGanttDate(value: dayjs.Dayjs | Date | string): string {
  const d = dayjs(value);
  return d.isValid() ? d.format('YYYY-MM-DD') : '';
}

export function clampProgress(value: any): number {
  const num = Number(value);
  if (!Number.isFinite(num)) return 0;
  // 仅将 (0, 1) 开区间小数视为 0-1 比例；整数 1 表示 1% 而非 100%
  if (num > 0 && num < 1) {
    return Math.round(num * 100);
  }
  return Math.max(0, Math.min(100, Math.round(num)));
}

export function isMilestoneRecord(
  record: Record<string, any>,
  config: FormViewGanttConfig,
  start?: dayjs.Dayjs | null,
  end?: dayjs.Dayjs | null,
): boolean {
  if (config.milestoneField) {
    const val = getRecordValue(record, config.milestoneField);
    return val === true || val === 'true' || val === 1 || val === '1';
  }
  // 开始/结束映射到同一字段时视为里程碑；同日不同字段仍是普通任务条
  if (config.startField && config.startField === config.endField) {
    return !!start;
  }
  return false;
}

function resolveTitle(
  record: Record<string, any>,
  config: FormViewGanttConfig,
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

function mapStatusTone(value: any): { key: string; tone: number } | undefined {
  if (value === null || value === undefined || value === '') return undefined;
  const raw = String(Array.isArray(value) ? value[0] : value).trim();
  if (!raw) return undefined;
  // 保留中文，避免「已完成」被洗成空串
  const key = raw
    .toLowerCase()
    .replace(/[^\w\u4e00-\u9fff-]+/g, '-')
    .replace(/^-+|-+$/g, '');
  if (!key) return undefined;
  // frappe-gantt 的 custom_class 在 refresh 时用 classList.add(整串)，不能含空格
  let hash = 0;
  for (let i = 0; i < key.length; i += 1) {
    hash = (hash * 31 + key.charCodeAt(i)) >>> 0;
  }
  return { key, tone: hash % 8 };
}

/**
 * 生成单一 class token（勿用空格拼接多个 class）。
 * 常见状态走语义色；其余按 hash 落入 8 色调色板。
 */
function buildBarCustomClass(
  milestone: boolean,
  statusValue: any,
  config: FormViewGanttConfig,
): string | undefined {
  const customClass = resolveStatusBarCustomClass(
    statusValue,
    config.statusOptions,
    milestone,
  );
  if (customClass) return customClass;

  const status = mapStatusTone(statusValue);
  const semantic = status
    ? SEMANTIC_STATUS_CLASS[status.key] ||
      SEMANTIC_STATUS_CLASS[status.key.replace(/_/g, '-')]
    : undefined;

  if (milestone && semantic) {
    return `bar-milestone-${semantic.replace(/^bar-status-/, '')}`;
  }
  if (milestone && status) return `bar-milestone-t${status.tone}`;
  if (milestone) return 'bar-milestone';
  if (semantic) return semantic;
  if (status) return `bar-status-t${status.tone}`;
  return undefined;
}

const SEMANTIC_STATUS_CLASS: Record<string, string> = {
  done: 'bar-status-done',
  complete: 'bar-status-done',
  completed: 'bar-status-done',
  success: 'bar-status-done',
  finished: 'bar-status-done',
  closed: 'bar-status-done',
  已完成: 'bar-status-done',
  完成: 'bar-status-done',
  成功: 'bar-status-done',
  doing: 'bar-status-doing',
  'in-progress': 'bar-status-doing',
  inprogress: 'bar-status-doing',
  processing: 'bar-status-doing',
  active: 'bar-status-doing',
  进行中: 'bar-status-doing',
  处理中: 'bar-status-doing',
  pending: 'bar-status-pending',
  todo: 'bar-status-pending',
  waiting: 'bar-status-pending',
  open: 'bar-status-pending',
  待处理: 'bar-status-pending',
  未开始: 'bar-status-pending',
  blocked: 'bar-status-blocked',
  failed: 'bar-status-blocked',
  error: 'bar-status-blocked',
  cancelled: 'bar-status-blocked',
  canceled: 'bar-status-blocked',
  已取消: 'bar-status-blocked',
  失败: 'bar-status-blocked',
  阻塞: 'bar-status-blocked',
};

/** 将表单列表记录映射为 frappe-gantt 任务；无开始日期返回 null */
export function mapRecordToGanttTask(
  record: Record<string, any>,
  config: FormViewGanttConfig,
  pkField = 'id',
): ZqGanttTask | null {
  const id = getRowPkString(record, pkField);
  if (!id) return null;

  const start = parseFormDate(getRecordValue(record, config.startField));
  if (!start) return null;

  const endRaw = parseFormDate(getRecordValue(record, config.endField));
  // 允许同日结束；仅当结束早于开始时回退到开始日期
  const end = endRaw && !endRaw.isBefore(start) ? endRaw : start;
  const milestone = isMilestoneRecord(record, config, start, end);

  // frappe-gantt：若 end 仅为 YYYY-MM-DD（00:00），会自动 +24h 视为整天；
  // 同日任务需传同一天，由库扩展为完整一天
  const task: ZqGanttTask = {
    id,
    _recordId: id,
    name: resolveTitle(record, config, pkField),
    start: formatGanttDate(start),
    end: formatGanttDate(milestone ? start : end),
  };

  if (config.progressField) {
    task.progress = clampProgress(getRecordValue(record, config.progressField));
  }

  if (
    config.progressField &&
    config.progressColorByLevel !== false &&
    task.progress !== undefined
  ) {
    const levels = config.progressLevels?.length
      ? config.progressLevels
      : createDefaultGanttProgressLevels();
    const progressColor = resolveProgressColor(task.progress, levels);
    if (progressColor) {
      task.color_progress = progressColor;
    }
  } else if (config.statusField) {
    const statusColor = resolveGanttStatusColor(
      getRecordValue(record, config.statusField),
      config.statusOptions,
    );
    if (statusColor) {
      task.color_progress = statusColor;
    }
  }

  const customClass = buildBarCustomClass(
    milestone,
    config.statusField
      ? getRecordValue(record, config.statusField)
      : undefined,
    config,
  );
  if (customClass) {
    task.custom_class = customClass;
  }

  return task;
}

export function mapRecordsToGanttTasks(
  records: Record<string, any>[],
  config: FormViewGanttConfig,
  pkField = 'id',
): { tasks: ZqGanttTask[]; noDateCount: number } {
  const tasks: ZqGanttTask[] = [];
  let noDateCount = 0;
  for (const record of records || []) {
    const task = mapRecordToGanttTask(record, config, pkField);
    if (task) {
      tasks.push(task);
    } else if (getRowPk(record, pkField) != null) {
      noDateCount += 1;
    }
  }
  return { tasks, noDateCount };
}

/** 将拖拽后的 Date 写回表单字段值（按字段类型尽量保留日期/日期时间） */
export function formatDateForFormField(
  date: Date | dayjs.Dayjs | string,
  fieldMeta?: { component?: string },
): string {
  const d = dayjs(date);
  if (!d.isValid()) return '';
  const component = String(fieldMeta?.component || '').toLowerCase();
  if (
    component.includes('datetime') ||
    component === 'current-datetime'
  ) {
    // 甘特按日粒度；frappe 结束日常为 23:59:59，统一写当日 00:00:00 避免脏时间
    return d.startOf('day').format('YYYY-MM-DD HH:mm:ss');
  }
  return d.format('YYYY-MM-DD');
}
