import type { FormViewGanttConfig } from '#/views/online-dev/form-manager/views/types';

export const GANTT_LEFT_PANEL_BUILTIN = {
  TASK: '__gantt:task',
  START: '__gantt:start',
  END: '__gantt:end',
  PROGRESS: '__gantt:progress',
} as const;

export type GanttLeftPanelBuiltinId =
  (typeof GANTT_LEFT_PANEL_BUILTIN)[keyof typeof GANTT_LEFT_PANEL_BUILTIN];

export type GanttLeftPanelBuiltinKind = 'end' | 'progress' | 'start' | 'task';

export interface GanttLeftPanelBuiltinColumn {
  field: GanttLeftPanelBuiltinId;
  kind: GanttLeftPanelBuiltinKind;
  label: string;
}

export interface GanttLeftPanelDisplayColumn {
  builtin?: GanttLeftPanelBuiltinKind;
  cellClass: string;
  field?: string;
  id: string;
  kind: 'builtin' | 'field';
}

const BUILTIN_KIND_MAP: Record<GanttLeftPanelBuiltinId, GanttLeftPanelBuiltinKind> =
  {
    [GANTT_LEFT_PANEL_BUILTIN.TASK]: 'task',
    [GANTT_LEFT_PANEL_BUILTIN.START]: 'start',
    [GANTT_LEFT_PANEL_BUILTIN.END]: 'end',
    [GANTT_LEFT_PANEL_BUILTIN.PROGRESS]: 'progress',
  };

export function isGanttLeftPanelBuiltinColumn(
  id: string,
): id is GanttLeftPanelBuiltinId {
  return Object.values(GANTT_LEFT_PANEL_BUILTIN).includes(
    id as GanttLeftPanelBuiltinId,
  );
}

export function resolveGanttLeftPanelBuiltinKind(
  id: GanttLeftPanelBuiltinId,
): GanttLeftPanelBuiltinKind {
  return BUILTIN_KIND_MAP[id];
}

export function getGanttLeftPanelBuiltinCellClass(id: GanttLeftPanelBuiltinId): string {
  switch (id) {
    case GANTT_LEFT_PANEL_BUILTIN.TASK:
      return 'gantt-grid-cell--name';
    case GANTT_LEFT_PANEL_BUILTIN.START:
    case GANTT_LEFT_PANEL_BUILTIN.END:
      return 'gantt-grid-cell--date';
    case GANTT_LEFT_PANEL_BUILTIN.PROGRESS:
      return 'gantt-grid-cell--progress';
    default:
      return 'gantt-grid-cell--extra';
  }
}

export function getGanttLeftPanelBuiltinDefaultLabel(
  id: GanttLeftPanelBuiltinId,
  translate: (key: string) => string,
): string {
  switch (id) {
    case GANTT_LEFT_PANEL_BUILTIN.TASK:
      return translate('form-manager.views.ganttRuntime.colTask');
    case GANTT_LEFT_PANEL_BUILTIN.START:
      return translate('form-manager.views.ganttRuntime.colStart');
    case GANTT_LEFT_PANEL_BUILTIN.END:
      return translate('form-manager.views.ganttRuntime.colEnd');
    case GANTT_LEFT_PANEL_BUILTIN.PROGRESS:
      return translate('form-manager.views.ganttRuntime.colProgress');
    default:
      return id;
  }
}

export function getGanttLeftPanelBuiltinFieldKeyLabel(
  id: GanttLeftPanelBuiltinId,
  translate: (key: string) => string,
): string {
  switch (id) {
    case GANTT_LEFT_PANEL_BUILTIN.TASK:
      return translate('form-manager.views.ganttDesigner.leftPanelBuiltinTaskKey');
    case GANTT_LEFT_PANEL_BUILTIN.START:
      return translate('form-manager.views.ganttDesigner.leftPanelBuiltinStartKey');
    case GANTT_LEFT_PANEL_BUILTIN.END:
      return translate('form-manager.views.ganttDesigner.leftPanelBuiltinEndKey');
    case GANTT_LEFT_PANEL_BUILTIN.PROGRESS:
      return translate('form-manager.views.ganttDesigner.leftPanelBuiltinProgressKey');
    default:
      return id;
  }
}

export function getGanttLeftPanelBuiltinIds(
  config: Pick<FormViewGanttConfig, 'progressField'>,
): GanttLeftPanelBuiltinId[] {
  const ids: GanttLeftPanelBuiltinId[] = [
    GANTT_LEFT_PANEL_BUILTIN.TASK,
    GANTT_LEFT_PANEL_BUILTIN.START,
    GANTT_LEFT_PANEL_BUILTIN.END,
  ];
  if (config.progressField) {
    ids.push(GANTT_LEFT_PANEL_BUILTIN.PROGRESS);
  }
  return ids;
}

export function buildGanttLeftPanelBuiltinColumns(
  config: Pick<FormViewGanttConfig, 'progressField'>,
  translate: (key: string) => string,
): GanttLeftPanelBuiltinColumn[] {
  return getGanttLeftPanelBuiltinIds(config).map((field) => ({
    field,
    kind: resolveGanttLeftPanelBuiltinKind(field),
    label: getGanttLeftPanelBuiltinDefaultLabel(field, translate),
  }));
}

export function ensureGanttLeftPanelDefaults<
  T extends Pick<
    FormViewGanttConfig,
    'leftPanelFieldOrder' | 'leftPanelFields' | 'progressField'
  >,
>(config: T): T {
  const builtinIds = getGanttLeftPanelBuiltinIds(config);
  const nextFields = [...(config.leftPanelFields || [])].filter(Boolean);
  const nextOrder = [...(config.leftPanelFieldOrder || [])].filter(Boolean);
  const legacyMode =
    !nextFields.some(isGanttLeftPanelBuiltinColumn) &&
    !nextOrder.some(isGanttLeftPanelBuiltinColumn);

  if (legacyMode) {
    const extras = nextFields.filter((field) => !isGanttLeftPanelBuiltinColumn(field));
    const mergedOrder = [...builtinIds, ...extras];
    for (const field of extras) {
      if (!mergedOrder.includes(field)) mergedOrder.push(field);
    }
    return {
      ...config,
      leftPanelFields: [...builtinIds, ...extras],
      leftPanelFieldOrder: mergedOrder,
    };
  }

  for (const id of builtinIds) {
    if (!nextOrder.includes(id)) nextOrder.unshift(id);
    if (!nextFields.includes(id)) nextFields.unshift(id);
  }

  const filteredFields = nextFields.filter(
    (field) =>
      isGanttLeftPanelBuiltinColumn(field)
        ? builtinIds.includes(field)
        : true,
  );
  const filteredOrder = nextOrder.filter(
    (field) =>
      isGanttLeftPanelBuiltinColumn(field)
        ? builtinIds.includes(field)
        : true,
  );

  return {
    ...config,
    leftPanelFields: filteredFields,
    leftPanelFieldOrder: filteredOrder,
  };
}

export function resolveGanttLeftPanelDisplayColumns(
  config: Pick<
    FormViewGanttConfig,
    'leftPanelFieldOrder' | 'leftPanelFields' | 'progressField'
  >,
): GanttLeftPanelDisplayColumn[] {
  const normalized = ensureGanttLeftPanelDefaults(config);
  const enabledSet = new Set(normalized.leftPanelFields || []);

  return (normalized.leftPanelFieldOrder || [])
    .filter((id) => enabledSet.has(id))
    .map((id) => {
      if (isGanttLeftPanelBuiltinColumn(id)) {
        return {
          id,
          kind: 'builtin' as const,
          builtin: resolveGanttLeftPanelBuiltinKind(id),
          cellClass: getGanttLeftPanelBuiltinCellClass(id),
        };
      }
      return {
        id,
        kind: 'field' as const,
        field: id,
        cellClass: 'gantt-grid-cell--extra',
      };
    });
}
