/** frappe-gantt 任务模型 */
export interface ZqGanttTask {
  id: string;
  name: string;
  start: string;
  end: string;
  progress?: number;
  dependencies?: string;
  custom_class?: string;
  /** frappe-gantt 原生：任务条底色 */
  color?: string;
  /** frappe-gantt 原生：进度填充色 */
  color_progress?: string;
  /** 透传业务记录 id，便于事件回写 */
  _recordId?: string;
}

export type ZqGanttViewMode = 'Day' | 'Week' | 'Month' | 'Year';

export interface ZqGanttDateChangePayload {
  task: ZqGanttTask;
  start: Date;
  end: Date;
}

export interface ZqGanttProgressChangePayload {
  task: ZqGanttTask;
  progress: number;
}
