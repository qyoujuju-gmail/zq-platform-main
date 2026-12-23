import { getDefaultCustomBlockRenderMode } from '#/components/form-design/custom-blocks/featureFlags';
import type { ScriptTemplateNode } from '#/components/form-design/utils/parseScriptTemplate';
import { parseScriptTemplateStructure } from '#/components/form-design/utils/parseScriptTemplate';
import {
  FD_FIELD_TYPES_WITHOUT_FIELD,
  hasFdFieldTags,
} from '#/components/form-design/utils/fdFieldTypes';

/** 布局/展示类组件：递归子节点，不作为列表字段 */
export const FORM_LAYOUT_TYPES = new Set([
  'alert',
  'button',
  'button-dropdown',
  'collapse',
  'custom-block',
  'divider',
  'grid',
  'html',
  'spacer',
  'steps',
  'sub-table',
  'tabs',
  'zq-collapse',
  'zq-tabs',
  'text',
  'timeline',
  'title',
  'qrcode-generator',
  'barcode-generator',
]);

export interface FormDesignFieldDescriptor {
  label: string;
  field: string;
  component: string;
  options?: any;
  props?: any;
  dbType?: string;
  isNumeric?: boolean;
  dataSourceType?: string;
  formCode?: string;
  valueField?: string;
  labelField?: string;
  labelFields?: string[];
  labelSeparator?: string;
  dictCode?: string;
  dataSourceCode?: string;
  columns?: any;
  searchFields?: any;
  isSystemField?: boolean;
  source?: 'custom-block' | 'design';
}

export interface ExtractFormDesignFieldsOptions {
  tableConfigs?: any[];
  includeCustomBlockTemplates?: boolean;
  includeSystemFields?: boolean;
}

const SYSTEM_FIELD_NAMES = new Set([
  'sys_create_datetime',
  'sys_creator_id',
  'sys_dept_id',
  'sys_modifier_id',
  'sys_update_datetime',
]);

export function isNumericDbType(dbType: string): boolean {
  if (!dbType) return false;
  const type = dbType.toLowerCase();
  return (
    type.includes('int') ||
    type.includes('decimal') ||
    type.includes('numeric') ||
    type.includes('float') ||
    type.includes('double') ||
    type.includes('real') ||
    type.includes('money')
  );
}

function getFieldDbType(fieldName: string, tableConfigs?: any[]): string {
  const mainTable = tableConfigs?.find((t) => t.type === 'main');
  if (!mainTable) return '';
  const field = mainTable.fields?.find((f: any) => f.name === fieldName);
  return field?.type || '';
}

function isListFieldCandidate(item: any): boolean {
  if (!item?.field) return false;
  if (item.type === 'sub-table') return false;
  if (FD_FIELD_TYPES_WITHOUT_FIELD.has(item.type)) return false;
  if (item.props?.isVirtualField) return false;
  return true;
}

export function formItemToFieldDescriptor(
  item: any,
  tableConfigs?: any[],
  source: FormDesignFieldDescriptor['source'] = 'design',
): FormDesignFieldDescriptor {
  const dbType = getFieldDbType(item.field, tableConfigs);
  return {
    label: item.label || item.field,
    field: item.field,
    component: item.type,
    options: item.options,
    props: item.props,
    dbType,
    isNumeric: isNumericDbType(dbType),
    dataSourceType: item.dataSource?.type || item.props?.dataSourceType,
    formCode:
      item.dataSource?.formCode ||
      item.formSelectorConfig?.formCode ||
      item.props?.formCode,
    valueField:
      item.formSelectorConfig?.valueField ||
      item.props?.valueField ||
      item.dataSource?.formValueField ||
      item.dataSource?.valueField ||
      'id',
    labelField:
      item.formSelectorConfig?.labelFields?.[0] ||
      item.formSelectorConfig?.labelField ||
      item.props?.labelField ||
      item.dataSource?.formLabelFields?.[0] ||
      item.dataSource?.formLabelField ||
      item.dataSource?.labelField ||
      (['api', 'dataSource', 'dict'].includes(item.dataSource?.type)
        ? 'label'
        : 'name'),
    labelFields:
      item.formSelectorConfig?.labelFields ||
      item.dataSource?.formLabelFields ||
      item.dataSource?.labelFields ||
      undefined,
    labelSeparator:
      item.formSelectorConfig?.labelSeparator ||
      item.dataSource?.formLabelSeparator ||
      item.dataSource?.labelSeparator ||
      undefined,
    dictCode: item.dataSource?.dictCode || item.props?.dictCode,
    dataSourceCode:
      item.dataSource?.dataSourceCode || item.props?.dataSourceCode,
    columns: item.props?.columns,
    searchFields: item.props?.searchFields,
    source,
  };
}

function appendSystemFields(
  fields: FormDesignFieldDescriptor[],
  tableConfigs?: any[],
): FormDesignFieldDescriptor[] {
  const mainTable = tableConfigs?.find((t) => t.type === 'main');
  if (!mainTable?.fields?.length) return fields;

  const result = [...fields];
  const existingFieldNames = new Set(result.map((f) => f.field));

  for (const dbField of mainTable.fields) {
    if (
      !SYSTEM_FIELD_NAMES.has(dbField.name) ||
      existingFieldNames.has(dbField.name)
    ) {
      continue;
    }

    const dbType = dbField.type || '';
    let component = 'input';
    let props: any;

    switch (dbField.name) {
      case 'sys_create_datetime':
      case 'sys_update_datetime': {
        component = 'date-picker';
        props = { type: 'datetimerange' };
        break;
      }
      case 'sys_creator_id':
      case 'sys_modifier_id': {
        component = 'user-select';
        break;
      }
      case 'sys_dept_id': {
        component = 'dept-select';
        break;
      }
      default:
        break;
    }

    result.push({
      label: dbField.comment || dbField.name,
      field: dbField.name,
      component,
      options: undefined,
      props,
      dbType,
      isNumeric: isNumericDbType(dbType),
      isSystemField: true,
      source: 'design',
    });
    existingFieldNames.add(dbField.name);
  }

  return result;
}

function walkTemplateFieldSchema(
  schema: any,
  result: any[],
  insideSubTable: boolean,
) {
  if (!schema || schema.type === 'sub-table') {
    return;
  }
  if (!insideSubTable && isListFieldCandidate(schema)) {
    result.push(schema);
  }
  if (schema.columns) {
    schema.columns.forEach((col: any) =>
      walkTemplateFieldSchemas(col.children, result, insideSubTable),
    );
  }
  if (schema.items) {
    schema.items.forEach((item: any) =>
      walkTemplateFieldSchemas(item.children, result, insideSubTable),
    );
  }
  if (schema.children && schema.type !== 'sub-table') {
    walkTemplateFieldSchemas(schema.children, result, insideSubTable);
  }
}

function walkTemplateFieldSchemas(
  schemas: any[] | undefined,
  result: any[],
  insideSubTable: boolean,
) {
  if (!schemas?.length) return;
  for (const schema of schemas) {
    walkTemplateFieldSchema(schema, result, insideSubTable);
  }
}

function walkTemplateNodes(
  nodes: ScriptTemplateNode[],
  result: any[],
  insideSubTable = false,
) {
  for (const node of nodes) {
    if (node.kind === 'field') {
      walkTemplateFieldSchema(node.schema, result, insideSubTable);
    } else if (node.kind === 'wrapper') {
      walkTemplateNodes(node.children, result, insideSubTable);
    }
  }
}

/** 仅 script 模式且含 fd-field 标签的 custom-block 才解析 templateHtml */
export function shouldParseCustomBlockTemplate(item: any): boolean {
  const props = item?.props || {};
  const renderMode = props.renderMode ?? getDefaultCustomBlockRenderMode();
  if (renderMode !== 'script') return false;
  const templateHtml = props.templateHtml || '';
  return templateHtml.trim().length > 0 && hasFdFieldTags(templateHtml);
}

function collectCustomBlockTemplateSchemas(item: any): any[] {
  if (!shouldParseCustomBlockTemplate(item)) return [];
  const templateHtml = item.props?.templateHtml || '';
  const { nodes } = parseScriptTemplateStructure(templateHtml);
  const result: any[] = [];
  walkTemplateNodes(nodes, result);
  return result;
}

/** custom-block template 内可列入列表设计的主表 fd-field schema */
export function getCustomBlockListFieldSchemas(item: any): any[] {
  return collectCustomBlockTemplateSchemas(item);
}

function pushUniqueField(
  fields: FormDesignFieldDescriptor[],
  seenFields: Set<string>,
  descriptor: FormDesignFieldDescriptor,
) {
  if (seenFields.has(descriptor.field)) return;
  seenFields.add(descriptor.field);
  fields.push(descriptor);
}

function walkItems(
  items: any[] | undefined,
  fields: FormDesignFieldDescriptor[],
  seenFields: Set<string>,
  options: ExtractFormDesignFieldsOptions,
) {
  if (!items?.length) return;

  for (const item of items) {
    if (FORM_LAYOUT_TYPES.has(item.type)) {
      if (
        item.type === 'custom-block' &&
        options.includeCustomBlockTemplates !== false
      ) {
        for (const schema of collectCustomBlockTemplateSchemas(item)) {
          pushUniqueField(
            fields,
            seenFields,
            formItemToFieldDescriptor(schema, options.tableConfigs, 'custom-block'),
          );
        }
      }

      if (item.columns) {
        item.columns.forEach((col: any) =>
          walkItems(col.children, fields, seenFields, options),
        );
      }
      if (item.items) {
        item.items.forEach((subItem: any) =>
          walkItems(subItem.children, fields, seenFields, options),
        );
      }
      if (item.children) {
        walkItems(item.children, fields, seenFields, options);
      }
      continue;
    }

    if (isListFieldCandidate(item)) {
      pushUniqueField(
        fields,
        seenFields,
        formItemToFieldDescriptor(item, options.tableConfigs, 'design'),
      );
    }
  }
}

/** 从 form_config.items 提取列表设计可用字段（含 custom-block template fd-field） */
export function extractFormDesignFields(
  items: any[],
  options: ExtractFormDesignFieldsOptions = {},
): FormDesignFieldDescriptor[] {
  const fields: FormDesignFieldDescriptor[] = [];
  const seenFields = new Set<string>();

  walkItems(items, fields, seenFields, options);

  if (options.includeSystemFields !== false) {
    return appendSystemFields(fields, options.tableConfigs);
  }
  return fields;
}

/** 收集 form_config 内所有需参与校验的字段组件（含 custom-block template） */
export function collectFormFieldComponents(
  items: any[],
  parentSubTable?: string,
): Array<{ component: any; parentSubTable?: string }> {
  const result: Array<{ component: any; parentSubTable?: string }> = [];

  const walk = (list: any[] | undefined, subTable?: string) => {
    if (!list?.length) return;

    for (const item of list) {
      result.push({ component: item, parentSubTable: subTable });

      if (item.type === 'custom-block') {
        for (const schema of collectCustomBlockTemplateSchemas(item)) {
          result.push({ component: schema, parentSubTable: subTable });
        }
      }

      if (item.type === 'sub-table' && item.children) {
        walk(item.children, item.field);
        continue;
      }

      if (item.children) walk(item.children, subTable);
      if (item.columns) {
        item.columns.forEach((col: any) => walk(col.children, subTable));
      }
      if (item.items) {
        item.items.forEach((subItem: any) => walk(subItem.children, subTable));
      }
    }
  };

  walk(items, parentSubTable);
  return result;
}

/** 从 form_config.items 提取字段 -> dataSource（含 custom-block template） */
export function extractFieldDataSourceMapFromItems(
  items: any[],
): Record<string, { componentType: string; dataSource: any }> {
  const map: Record<string, { componentType: string; dataSource: any }> = {};

  const assign = (item: any) => {
    if (!item?.field || map[item.field]) return;
    if (item.dataSource) {
      map[item.field] = {
        dataSource: item.dataSource,
        componentType: item.type || '',
      };
      return;
    }
    // form-selector 配置在 formSelectorConfig，合成 dataSource 供列表筛选补全
    if (item.type === 'form-selector' && item.formSelectorConfig) {
      const fsc = item.formSelectorConfig;
      map[item.field] = {
        componentType: item.type,
        dataSource: {
          type: 'formData',
          formCode: fsc.formCode,
          formValueField: fsc.valueField || 'id',
          valueField: fsc.valueField || 'id',
          formLabelField: fsc.labelFields?.[0] || fsc.labelField || 'name',
          formLabelFields: fsc.labelFields,
          formLabelSeparator: fsc.labelSeparator,
          labelField: fsc.labelFields?.[0] || fsc.labelField || 'name',
          labelFields: fsc.labelFields,
          labelSeparator: fsc.labelSeparator,
        },
      };
    }
  };

  const walk = (list: any[] | undefined) => {
    if (!list?.length) return;

    for (const item of list) {
      if (FORM_LAYOUT_TYPES.has(item.type)) {
        if (item.type === 'custom-block') {
          for (const schema of collectCustomBlockTemplateSchemas(item)) {
            assign(schema);
          }
        }
        if (item.columns) {
          item.columns.forEach((col: any) => walk(col.children));
        }
        if (item.items) {
          item.items.forEach((subItem: any) => walk(subItem.children));
        }
        if (item.children) walk(item.children);
        continue;
      }

      assign(item);
    }
  };

  walk(items);
  return map;
}

/** 供 form-selector 等使用的简化字段列表 { label, value } */
export function extractFormFieldOptions(
  items: any[],
): Array<{ label: string; value: string }> {
  return extractFormDesignFields(items, {
    includeSystemFields: false,
  }).map((field) => ({
    label: field.label,
    value: field.field,
  }));
}

export interface FormSubTableFieldDescriptor {
  field: string;
  label: string;
  component: string;
}

function walkSubTableChildren(
  items: any[] | undefined,
  fields: FormSubTableFieldDescriptor[],
  seenFields: Set<string>,
  tableConfigs?: any[],
) {
  if (!items?.length) return;

  for (const item of items) {
    if (FORM_LAYOUT_TYPES.has(item.type)) {
      if (item.type === 'custom-block') {
        for (const schema of collectCustomBlockTemplateSchemas(item)) {
          if (!isListFieldCandidate(schema) || seenFields.has(schema.field)) {
            continue;
          }
          seenFields.add(schema.field);
          const descriptor = formItemToFieldDescriptor(
            schema,
            tableConfigs,
            'custom-block',
          );
          fields.push({
            field: descriptor.field,
            label: descriptor.label,
            component: descriptor.component,
          });
        }
      }

      if (item.columns) {
        item.columns.forEach((col: any) =>
          walkSubTableChildren(col.children, fields, seenFields, tableConfigs),
        );
      }
      if (item.items) {
        item.items.forEach((subItem: any) =>
          walkSubTableChildren(subItem.children, fields, seenFields, tableConfigs),
        );
      }
      if (item.children) {
        walkSubTableChildren(item.children, fields, seenFields, tableConfigs);
      }
      continue;
    }

    if (isListFieldCandidate(item) && !seenFields.has(item.field)) {
      seenFields.add(item.field);
      const descriptor = formItemToFieldDescriptor(item, tableConfigs, 'design');
      fields.push({
        field: descriptor.field,
        label: descriptor.label,
        component: descriptor.component,
      });
    }
  }
}

/** 从 form_config.items 提取子表字段（按 sub-table field 分组） */
export function extractSubTableFieldsMapFromItems(
  items: any[],
  options: Pick<ExtractFormDesignFieldsOptions, 'tableConfigs'> = {},
): Record<string, FormSubTableFieldDescriptor[]> {
  const result: Record<string, FormSubTableFieldDescriptor[]> = {};

  const walk = (list: any[] | undefined) => {
    if (!list?.length) return;

    for (const item of list) {
      if (item.type === 'sub-table' && item.field && item.children) {
        const fields: FormSubTableFieldDescriptor[] = [];
        const seenFields = new Set<string>();
        walkSubTableChildren(
          item.children,
          fields,
          seenFields,
          options.tableConfigs,
        );
        result[item.field] = fields;
        continue;
      }

      if (item.columns) {
        item.columns.forEach((col: any) => walk(col.children));
      }
      if (item.items) {
        item.items.forEach((subItem: any) => walk(subItem.children));
      }
      if (item.children && item.type !== 'sub-table') {
        walk(item.children);
      }
    }
  };

  walk(items);
  return result;
}
