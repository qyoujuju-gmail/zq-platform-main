import type { FormViewGanttProgressLevel } from '#/views/online-dev/form-manager/views/types';

export const GANTT_PROGRESS_DEFAULT_COLORS = [
  '#8f959e',
  '#4e83fd',
  '#ff991f',
  '#36b37e',
];

export function createDefaultGanttProgressLevels(
  translate?: (key: string) => string,
): FormViewGanttProgressLevel[] {
  const t = translate || ((key: string) => key);
  return [
    {
      id: 'not-started',
      label: t('form-manager.views.ganttDesigner.progressLevelNotStarted'),
      min: 0,
      max: 0,
      color: GANTT_PROGRESS_DEFAULT_COLORS[0],
    },
    {
      id: 'in-progress',
      label: t('form-manager.views.ganttDesigner.progressLevelInProgress'),
      min: 1,
      max: 49,
      color: GANTT_PROGRESS_DEFAULT_COLORS[1],
    },
    {
      id: 'near-done',
      label: t('form-manager.views.ganttDesigner.progressLevelNearDone'),
      min: 50,
      max: 99,
      color: GANTT_PROGRESS_DEFAULT_COLORS[2],
    },
    {
      id: 'done',
      label: t('form-manager.views.ganttDesigner.progressLevelDone'),
      min: 100,
      max: 100,
      color: GANTT_PROGRESS_DEFAULT_COLORS[3],
    },
  ];
}

function isSafeCssColor(color: string): boolean {
  const value = color.trim();
  if (!value) return false;
  return (
    /^#([0-9a-fA-F]{3,8})$/.test(value) ||
    /^rgba?\(\s*[\d.%]+\s*,\s*[\d.%]+\s*,\s*[\d.%]+(\s*,\s*[\d.%]+)?\s*\)$/.test(value) ||
    /^hsla?\(\s*[\d.%]+\s*,\s*[\d.%]+%?\s*,\s*[\d.%]+%?(\s*,\s*[\d.%]+)?\s*\)$/.test(value)
  );
}

export function resolveProgressLevel(
  progress: number | null | undefined,
  levels: FormViewGanttProgressLevel[] | undefined,
): FormViewGanttProgressLevel | undefined {
  if (progress === null || progress === undefined || !levels?.length) return undefined;
  const value = Math.max(0, Math.min(100, Math.round(Number(progress) || 0)));
  return levels.find((level) => value >= level.min && value <= level.max);
}

export function resolveProgressColor(
  progress: number | null | undefined,
  levels: FormViewGanttProgressLevel[] | undefined,
): string | undefined {
  const level = resolveProgressLevel(progress, levels);
  const color = level?.color?.trim();
  return color && isSafeCssColor(color) ? color : undefined;
}

export function mergeProgressLevels(
  existing: FormViewGanttProgressLevel[] | undefined,
  translate?: (key: string) => string,
): FormViewGanttProgressLevel[] {
  if (existing?.length) return existing;
  return createDefaultGanttProgressLevels(translate);
}
