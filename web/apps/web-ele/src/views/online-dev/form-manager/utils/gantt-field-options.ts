/** 甘特视图设计器：按用途过滤可选表单字段 */

const DATE_COMPONENTS = new Set([
  'date',
  'date-picker',
  'datepicker',
  'datetime',
  'datetime-picker',
  'current-datetime',
  'daterange',
  'datetimerange',
  'date-range',
  'datetime-range',
]);

const PROGRESS_COMPONENTS = new Set([
  'number',
  'input-number',
  'inputnumber',
  'slider',
  'rate',
  'money-input',
]);

const MILESTONE_COMPONENTS = new Set([
  'switch',
  'checkbox',
]);

const STATUS_COMPONENTS = new Set([
  'select',
  'radio',
  'radio-group',
  'checkbox-group',
]);

export interface GanttFieldOption {
  component?: string;
  field: string;
  label: string;
  dbType?: string;
  options?: any;
  props?: Record<string, any>;
  dataSourceType?: string;
  dictCode?: string;
  dataSourceCode?: string;
  formCode?: string;
  valueField?: string;
  labelField?: string;
  columns?: any[];
  searchFields?: any[];
}

function normalizeComponent(component?: string): string {
  return String(component || '')
    .trim()
    .toLowerCase();
}

function normalizeDbType(dbType?: string): string {
  return String(dbType || '')
    .trim()
    .toLowerCase();
}

export function isGanttDateField(field: GanttFieldOption): boolean {
  const component = normalizeComponent(field.component);
  const dbType = normalizeDbType(field.dbType);
  if (DATE_COMPONENTS.has(component)) return true;
  if (component.includes('date') || component.includes('time')) return true;
  // 兼容 timestamp without time zone / datetime2 等未完全标准化的类型
  if (
    dbType === 'date' ||
    dbType === 'datetime' ||
    dbType === 'timestamp' ||
    dbType === 'timestamptz' ||
    dbType === 'time' ||
    dbType.includes('timestamp') ||
    dbType.includes('datetime') ||
    dbType.includes('date')
  ) {
    return true;
  }
  return false;
}

export function isGanttProgressField(field: GanttFieldOption): boolean {
  const component = normalizeComponent(field.component);
  const dbType = normalizeDbType(field.dbType);
  if (PROGRESS_COMPONENTS.has(component)) return true;
  if (
    dbType.includes('int') ||
    dbType.includes('decimal') ||
    dbType.includes('numeric') ||
    dbType.includes('float') ||
    dbType.includes('double') ||
    dbType.includes('real') ||
    dbType === 'number'
  ) {
    return true;
  }
  return false;
}

export function isGanttMilestoneField(field: GanttFieldOption): boolean {
  const component = normalizeComponent(field.component);
  const dbType = normalizeDbType(field.dbType);
  if (MILESTONE_COMPONENTS.has(component)) return true;
  if (['bool', 'boolean'].includes(dbType)) return true;
  return false;
}

export function isGanttStatusField(field: GanttFieldOption): boolean {
  const component = normalizeComponent(field.component);
  if (STATUS_COMPONENTS.has(component)) return true;
  return Array.isArray(field.options) && field.options.length > 0;
}

export function filterGanttDateFields(fields: GanttFieldOption[]): GanttFieldOption[] {
  return fields.filter(isGanttDateField);
}

export function filterGanttProgressFields(fields: GanttFieldOption[]): GanttFieldOption[] {
  return fields.filter(isGanttProgressField);
}

export function filterGanttMilestoneFields(fields: GanttFieldOption[]): GanttFieldOption[] {
  return fields.filter(isGanttMilestoneField);
}

export function filterGanttStatusFields(fields: GanttFieldOption[]): GanttFieldOption[] {
  return fields.filter(isGanttStatusField);
}
