import type { Component } from 'vue';

import type { FormViewType } from './types';

export type FormViewTypeMeta = {
  type: FormViewType;
  labelKey: string;
  icon: string;
  available: boolean;
  designerKey:
    | 'calendar'
    | 'comingSoon'
    | 'dataSource'
    | 'form'
    | 'gantt'
    | 'kanban'
    | 'list';
};

export const FORM_VIEW_REGISTRY: Record<FormViewType, FormViewTypeMeta> = {
  list: {
    type: 'list',
    labelKey: 'form-manager.views.types.list',
    icon: 'lucide:table',
    available: true,
    designerKey: 'list',
  },
  form: {
    type: 'form',
    labelKey: 'form-manager.views.types.form',
    icon: 'lucide:file-edit',
    available: true,
    designerKey: 'form',
  },
  kanban: {
    type: 'kanban',
    labelKey: 'form-manager.views.types.kanban',
    icon: 'lucide:columns-3',
    available: true,
    designerKey: 'kanban',
  },
  gantt: {
    type: 'gantt',
    labelKey: 'form-manager.views.types.gantt',
    icon: 'lucide:chart-gantt',
    available: true,
    designerKey: 'gantt',
  },
  calendar: {
    type: 'calendar',
    labelKey: 'form-manager.views.types.calendar',
    icon: 'lucide:calendar',
    available: true,
    designerKey: 'calendar',
  },
  dataSource: {
    type: 'dataSource',
    labelKey: 'form-manager.views.types.dataSource',
    icon: 'lucide:database',
    available: true,
    designerKey: 'dataSource',
  },
};

export const AVAILABLE_VIEW_TYPES = Object.values(FORM_VIEW_REGISTRY).filter(
  (item) => item.available,
);

export type FormViewDesignerMap = Partial<
  Record<FormViewTypeMeta['designerKey'], Component>
>;
