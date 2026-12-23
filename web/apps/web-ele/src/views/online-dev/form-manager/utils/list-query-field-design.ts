import { $t } from '@vben/locales';

import { enrichSelectorFilterField } from '#/views/online-dev/form-render/utils/list-filter-fields';

export function mapQueryComponent(componentType: string): string {
  if (
    [
      'department-selector',
      'dept-select',
      'dept-selector',
      'form-selector',
      'position-selector',
      'post-selector',
      'table-selector',
      'user-select',
      'user-selector',
    ].includes(componentType)
  ) {
    return componentType;
  }
  if (componentType === 'switch') {
    return 'select';
  }
  const selectTypes = [
    'select',
    'radio',
    'checkbox',
    'transfer',
    'cascader',
    'tree-select',
  ];
  if (selectTypes.includes(componentType)) {
    return 'select';
  }
  if (['date', 'date-picker', 'time'].includes(componentType)) {
    return 'date';
  }
  return 'input';
}

export function getDefaultQueryType(componentType: string): string {
  if (
    [
      'department-selector',
      'dept-select',
      'dept-selector',
      'form-selector',
      'position-selector',
      'post-selector',
      'table-selector',
      'user-select',
      'user-selector',
    ].includes(componentType)
  ) {
    return 'in';
  }
  if (componentType === 'switch') {
    return 'eq';
  }
  const selectTypes = [
    'select',
    'radio',
    'checkbox',
    'transfer',
    'cascader',
    'tree-select',
  ];
  if (selectTypes.includes(componentType)) {
    return 'eq';
  }
  if (['date', 'date-picker', 'time'].includes(componentType)) {
    return 'range';
  }
  return 'like';
}

export function isSelectorComponent(componentType: string): boolean {
  return [
    'department-selector',
    'dept-select',
    'dept-selector',
    'form-selector',
    'position-selector',
    'post-selector',
    'table-selector',
    'user-select',
    'user-selector',
  ].includes(componentType);
}

export function isDateComponent(componentType: string): boolean {
  return [
    'date',
    'date-picker',
    'datetime',
    'datetime-picker',
    'time',
    'time-picker',
  ].includes(componentType);
}

export function getComponentLabel(component: string): string {
  const labels: Record<string, string> = {
    input: $t('form-manager.listDesign.compInput'),
    select: $t('form-manager.listDesign.compSelect'),
    date: $t('form-manager.listDesign.compDate'),
    time: $t('form-manager.listDesign.compTime'),
  };

  if (labels[component]) {
    return labels[component];
  }

  let normalizedComponent = component;
  if (component.endsWith('-selector')) {
    normalizedComponent = component.replace('-selector', '-select');
  }

  const capitalizedComponent =
    normalizedComponent.charAt(0).toUpperCase() + normalizedComponent.slice(1);

  return $t(`form-manager.listDesign.comp${capitalizedComponent}`);
}

export function createListFilterFieldFromFormField(field: any) {
  const queryComponent = mapQueryComponent(field.component);
  const queryType = getDefaultQueryType(field.component);

  const isDatetimeField =
    field.dbType?.toLowerCase().includes('timestamp') ||
    field.dbType?.toLowerCase().includes('datetime') ||
    (field.component === 'date-picker' && field.props?.type?.includes('time'));

  const switchOptions =
    field.component === 'switch'
      ? [
          { label: $t('common.yes'), value: true },
          { label: $t('common.no'), value: false },
        ]
      : undefined;

  const dataSourceType =
    field.dataSourceType || field.props?.dataSourceType || '';
  const isStaticOptions = !dataSourceType || dataSourceType === 'static';

  return {
    label: field.label,
    field: field.field,
    type: queryType,
    component: queryComponent,
    originalComponent: field.component,
    options: switchOptions || (isStaticOptions ? field.options : undefined),
    props: field.props,
    dbType: field.dbType,
    width: 6,
    defaultValue: '',
    hidden: false,
    multiple: isSelectorComponent(field.component)
      ? true
      : field.props?.multiple || false,
    showTime: isDatetimeField,
    caseSensitive: true,
    formCode: field.formCode || '',
    valueField: field.valueField || field.props?.valueField || 'id',
    labelField: field.labelField || field.props?.labelField || 'name',
    labelFields: field.labelFields,
    labelSeparator: field.labelSeparator,
    dataSourceType,
    dictCode: field.dictCode || '',
    dataSourceCode: field.dataSourceCode || '',
    columns: field.columns,
    searchFields: field.searchFields,
  };
}

export function mapFilterFieldsFromData(
  fields: any[] | undefined,
  availableFields: any[],
) {
  return (fields || []).map((qf: any) =>
    enrichSelectorFilterField(qf, availableFields),
  );
}

export function buildFilterQueryParamsFromValues(
  formValues: Record<string, any> | undefined,
  queryFields: any[],
): Record<string, any> {
  const queryParams: Record<string, any> = {};
  if (!formValues) return queryParams;

  const fieldConfigMap = new Map(
    (queryFields || []).map((field) => [field.field, field]),
  );

  Object.entries(formValues).forEach(([key, value]) => {
    if (value === undefined || value === null || value === '') return;

    const fieldConfig = fieldConfigMap.get(key);
    const queryType = fieldConfig?.type || 'like';

    if (queryType === 'range' && Array.isArray(value) && value.length === 2) {
      if (value[0]) queryParams[`${key}__gte`] = value[0];
      if (value[1]) queryParams[`${key}__lte`] = value[1];
    } else if (
      queryType === 'in' ||
      (Array.isArray(value) && value.length > 0)
    ) {
      queryParams[`filter_${key}`] = Array.isArray(value)
        ? value.join(',')
        : value;
    } else if (queryType === 'eq') {
      queryParams[`${key}__eq`] = value;
      if (fieldConfig?.caseSensitive === false) {
        queryParams[`${key}__case_sensitive`] = 'false';
      }
    } else if (queryType === 'like') {
      queryParams[`${key}__like`] = value;
      if (fieldConfig?.caseSensitive === false) {
        queryParams[`${key}__case_sensitive`] = 'false';
      }
    } else if (queryType === 'space_like_and') {
      queryParams[`${key}__space_like_and`] = value;
      if (fieldConfig?.caseSensitive === false) {
        queryParams[`${key}__case_sensitive`] = 'false';
      }
    } else if (queryType === 'space_like_or') {
      queryParams[`${key}__space_like_or`] = value;
      if (fieldConfig?.caseSensitive === false) {
        queryParams[`${key}__case_sensitive`] = 'false';
      }
    } else if (queryType === 'space_eq_and') {
      queryParams[`${key}__space_eq_and`] = value;
      if (fieldConfig?.caseSensitive === false) {
        queryParams[`${key}__case_sensitive`] = 'false';
      }
    } else if (queryType === 'space_eq_or') {
      queryParams[`${key}__space_eq_or`] = value;
      if (fieldConfig?.caseSensitive === false) {
        queryParams[`${key}__case_sensitive`] = 'false';
      }
    } else {
      queryParams[key] = value;
    }
  });

  return queryParams;
}
