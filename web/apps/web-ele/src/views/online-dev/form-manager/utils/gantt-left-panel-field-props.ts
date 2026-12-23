import type { FormViewKanbanCardFieldProps } from '#/views/online-dev/form-manager/views/types';

import {
  getGanttLeftPanelBuiltinDefaultLabel,
  isGanttLeftPanelBuiltinColumn,
} from './gantt-left-panel-columns';
import {
  createListColumnFromFormField,
  isRelationComponent,
  isUserSelectorComponent,
  listColumnToKanbanFieldProps,
  resolveColumnOptionsForField,
  type FormFieldLike,
} from './list-column-field-props';
import { generateDisplayField } from './list-field-display';

export function resolveGanttLeftPanelFieldProps(
  field: string,
  meta: FormFieldLike | undefined,
  stored?: FormViewKanbanCardFieldProps,
  translate?: (key: string) => string,
): FormViewKanbanCardFieldProps {
  const current = stored || {};
  const baseOptions = meta ? resolveColumnOptionsForField(meta, translate) : undefined;

  const next: FormViewKanbanCardFieldProps = meta
    ? listColumnToKanbanFieldProps(createListColumnFromFormField(meta, translate))
    : {
        showDisplayName: isRelationComponent(meta?.component),
        showAsAvatar: isUserSelectorComponent(meta?.component),
        showAsTag: false,
        formatter: 'none',
        prefix: '',
        suffix: '',
        options: baseOptions,
      };

  const merged: FormViewKanbanCardFieldProps = {
    ...next,
    ...current,
  };

  if (!merged.columnLabel?.trim() && meta?.label?.trim()) {
    merged.columnLabel = meta.label.trim();
  }

  if (!merged.options?.length && current.options?.length) {
    merged.options = current.options;
  }

  if (
    (isUserSelectorComponent(meta?.component) || isRelationComponent(meta?.component)) &&
    !merged.displayField
  ) {
    merged.displayField = generateDisplayField(field);
  }

  return merged;
}

export function getGanttLeftPanelColumnLabel(
  field: string,
  meta: FormFieldLike | undefined,
  stored?: FormViewKanbanCardFieldProps,
  translate?: (key: string) => string,
): string {
  const label = stored?.columnLabel?.trim();
  if (label) return label;
  if (isGanttLeftPanelBuiltinColumn(field) && translate) {
    return getGanttLeftPanelBuiltinDefaultLabel(field, translate);
  }
  return meta?.label?.trim() || field;
}

export function ensureGanttLeftPanelFieldPropsMap(
  fields: string[],
  availableFields: FormFieldLike[],
  current: Record<string, FormViewKanbanCardFieldProps> | undefined,
  translate?: (key: string) => string,
): Record<string, FormViewKanbanCardFieldProps> {
  const next: Record<string, FormViewKanbanCardFieldProps> = {
    ...(current || {}),
  };
  for (const field of fields) {
    if (isGanttLeftPanelBuiltinColumn(field)) {
      next[field] = {
        ...(current?.[field] || {}),
        columnLabel:
          current?.[field]?.columnLabel?.trim() ||
          (translate
            ? getGanttLeftPanelBuiltinDefaultLabel(field, translate)
            : ''),
      };
      continue;
    }
    const meta = availableFields.find((item) => item.field === field);
    next[field] = resolveGanttLeftPanelFieldProps(
      field,
      meta,
      current?.[field],
      translate,
    );
  }
  return next;
}
