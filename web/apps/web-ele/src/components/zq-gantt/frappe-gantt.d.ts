declare module 'frappe-gantt' {
  export interface GanttTask {
    id: string;
    name: string;
    start: string;
    end: string;
    progress?: number;
    dependencies?: string;
    custom_class?: string;
    [key: string]: unknown;
  }

  export interface GanttOptions {
    view_mode?: string;
    date_format?: string;
    language?: string;
    bar_height?: number;
    bar_corner_radius?: number;
    scroll_to?: string;
    today_button?: boolean;
    view_mode_select?: boolean;
    readonly?: boolean;
    readonly_dates?: boolean;
    readonly_progress?: boolean;
    popup?: ((ctx: any) => false | string | void) | false;
    on_click?: (task: GanttTask) => void;
    on_double_click?: (task: GanttTask) => void;
    on_date_change?: (task: GanttTask, start: Date, end: Date) => void;
    on_progress_change?: (task: GanttTask, progress: number) => void;
    [key: string]: unknown;
  }

  export default class Gantt {
    constructor(
      wrapper: string | HTMLElement | SVGElement,
      tasks: GanttTask[],
      options?: GanttOptions,
    );
    refresh?(tasks: GanttTask[]): void;
    change_view_mode?(mode: string | object, maintainPos?: boolean): void;
    update_options?(options: Partial<GanttOptions>): void;
    scroll_current?(): void;
    update_task?(taskId: string, newDetails: Partial<GanttTask>): void;
  }
}
