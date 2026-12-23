import { $t } from '@vben/locales';

import { isRegisteredCustomBlock } from '#/components/form-design/custom-blocks/registry';
import {
  collectFormFieldComponents,
} from './extractFormDesignFields';
import { hasFdFieldTags, isFdFieldSupportedType } from '#/components/form-design/utils/fdFieldTypes';
import {
  collectSchemasFromTemplateNodes,
  parseScriptTemplateStructure,
} from '#/components/form-design/utils/parseScriptTemplate';
import { collectDeptSelectorFields } from '#/components/form-design/utils/selectionScope';
import {
  flattenListColumns,
  validateListColumnTree,
} from '#/utils/list-column-tree';
import { validateNestedChildTables } from './validateNestedChildTables';

export { validateNestedChildTables } from './validateNestedChildTables';

export interface ValidationError {
  type: 'error' | 'warning';
  message: string;
  component?: string;
  category?: string; // 错误分类：form, list, subTable, query 等
}

/**
 * 校验表单配置
 * @param items 表单设计器中的组件列表
 * @param tableConfigs 数据表配置列表
 */
export function validateFormConfig(
  items: any[],
  tableConfigs: any[],
): ValidationError[] {
  const errors: ValidationError[] = [];

  // 1. 非空校验
  if (!items || items.length === 0) {
    // 这通常在外部判断，但这里也可以作为一条规则
    // errors.push({ type: 'warning', message: '表单组件为空', component: '全局' });
    return errors;
  }

  // 构建合法字段集
  const validFields = new Set<string>();
  const subTableFields = new Map<string, Set<string>>();

  tableConfigs.forEach((table) => {
    if (table.type === 'main') {
      table.fields.forEach((f: any) => validFields.add(f.name));
    } else {
      const subFields = new Set<string>();
      table.fields.forEach((f: any) => subFields.add(f.name));
      subTableFields.set(table.tableName, subFields);
    }
  });

  const allComponents = collectFormFieldComponents(items);

  // 2. 详细校验
  // 分别记录主表和各从表已使用的字段
  const usedMainFields = new Set<string>();
  const usedSubTableFields = new Map<string, Set<string>>();
  const layoutTypes = new Set([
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
    'tabs',
    'zq-collapse',
    'zq-tabs',
    'text',
    'timeline',
    'title',
    'qrcode-generator',
    'barcode-generator',
  ]);

  for (const { component: comp, parentSubTable } of allComponents) {
    // 跳过布局组件
    if (layoutTypes.has(comp.type)) continue;

    const compName = comp.label || comp.type;

    // 2.1 未绑定字段校验
    if (!comp.field) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.notBound'),
        component: compName,
      });
      continue;
    }

    // 2.2 重复字段校验（区分主表和从表）
    if (parentSubTable) {
      // 从表内的字段
      if (!usedSubTableFields.has(parentSubTable)) {
        usedSubTableFields.set(parentSubTable, new Set());
      }
      const subFields = usedSubTableFields.get(parentSubTable)!;
      if (subFields.has(comp.field)) {
        errors.push({
          type: 'warning',
          message: $t('form-manager.validator.duplicateSubField', {
            table: parentSubTable,
            field: comp.field,
          }),
          component: compName,
        });
      }
      subFields.add(comp.field);
    } else {
      // 主表字段或子表单组件本身
      if (usedMainFields.has(comp.field)) {
        errors.push({
          type: 'warning',
          message: $t('form-manager.validator.duplicateField', {
            field: comp.field,
          }),
          component: compName,
        });
      }
      usedMainFields.add(comp.field);
    }

    // 2.3 非法字段校验 (必须在数据表中存在，虚拟字段跳过)
    const isVirtualField = comp.props?.isVirtualField === true;
    if (isVirtualField) {
      // 虚拟字段不对应数据库列，跳过字段存在性和类型校验
      continue;
    }
    if (comp.type === 'sub-table') {
      // 从表组件校验
      if (!subTableFields.has(comp.field)) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.invalidSubTable', {
            table: comp.field,
          }),
          component: compName,
        });
      }
    } else if (parentSubTable) {
      // 从表内的字段，检查是否在对应从表的字段列表中
      const subFields = subTableFields.get(parentSubTable);
      if (!subFields || !subFields.has(comp.field)) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.fieldNotInSubTable', {
            field: comp.field,
            table: parentSubTable,
          }),
          component: compName,
        });
      }
    } else {
      // 主表字段，检查是否在主表字段列表中
      if (!validFields.has(comp.field)) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.fieldNotInMainTable', {
            field: comp.field,
          }),
          component: compName,
        });
      }
    }

    // 2.4 文件选择和图片组件的数据库类型校验
    if (['file-selector', 'image-selector', 'image-compress-upload'].includes(comp.type)) {
      // 获取字段的数据库类型
      let fieldType = '';

      if (parentSubTable) {
        // 从表字段
        const table = tableConfigs.find((t) => t.tableName === parentSubTable);
        const field = table?.fields.find((f: any) => f.name === comp.field);
        fieldType = field?.type?.toUpperCase() || '';
      } else {
        // 主表字段
        const mainTable = tableConfigs.find((t) => t.type === 'main');
        const field = mainTable?.fields.find((f: any) => f.name === comp.field);
        fieldType = field?.type?.toUpperCase() || '';
      }

      // 判断是否多选
      const isMultiple = comp.props?.multiple === true;

      if (isMultiple) {
        // 多选必须是 JSON 类型
        if (fieldType !== 'JSON' && fieldType !== 'JSONB') {
          errors.push({
            type: 'error',
            message: $t('form-manager.validator.fileMultipleRequiresJson', {
              field: comp.field,
              currentType: fieldType || $t('form-manager.validator.unknown'),
            }),
            component: compName,
          });
        }
      } else {
        // 单选必须是 VARCHAR 类型
        const isVarcharType =
          fieldType.includes('VARCHAR') ||
          fieldType.includes('CHAR') ||
          fieldType.includes('STRING');

        if (!isVarcharType) {
          errors.push({
            type: 'error',
            message: $t('form-manager.validator.fileSingleRequiresVarchar', {
              field: comp.field,
              currentType: fieldType || $t('form-manager.validator.unknown'),
            }),
            component: compName,
          });
        }
      }
    }

    // 2.5 省市区组件的数据库类型校验
    if (comp.type === 'region-selector') {
      // 获取字段的数据库类型
      let fieldType = '';

      if (parentSubTable) {
        // 从表字段
        const table = tableConfigs.find((t) => t.tableName === parentSubTable);
        const field = table?.fields.find((f: any) => f.name === comp.field);
        fieldType = field?.type?.toUpperCase() || '';
      } else {
        // 主表字段
        const mainTable = tableConfigs.find((t) => t.type === 'main');
        const field = mainTable?.fields.find((f: any) => f.name === comp.field);
        fieldType = field?.type?.toUpperCase() || '';
      }

      // 省市区组件必须是 JSON 类型（存储完整路径数组）
      if (fieldType !== 'JSON' && fieldType !== 'JSONB') {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.regionRequiresJson', {
            field: comp.field,
            currentType: fieldType || $t('form-manager.validator.unknown'),
          }),
          component: compName,
        });
      }
    }

    // 2.6 数字类型字段与组件类型匹配校验
    {
      // 获取字段的数据库类型
      let fieldType = '';

      if (parentSubTable) {
        // 从表字段
        const table = tableConfigs.find((t) => t.tableName === parentSubTable);
        const field = table?.fields.find((f: any) => f.name === comp.field);
        fieldType = field?.type?.toLowerCase() || '';
      } else {
        // 主表字段
        const mainTable = tableConfigs.find((t) => t.type === 'main');
        const field = mainTable?.fields.find((f: any) => f.name === comp.field);
        fieldType = field?.type?.toLowerCase() || '';
      }

      // 判断是否为数字类型字段
      const isNumericField =
        fieldType.includes('int') ||
        fieldType.includes('decimal') ||
        fieldType.includes('numeric') ||
        fieldType.includes('float') ||
        fieldType.includes('double') ||
        fieldType.includes('real') ||
        fieldType.includes('money');

      // 整型字段（如 INT/BIGINT）允许使用选项类组件，值通常为 0/1 或数字枚举
      const isIntegerField =
        (fieldType.includes('int') && !fieldType.includes('point')) ||
        fieldType.includes('serial');

      const integerChoiceComponents = ['select', 'radio', 'checkbox', 'transfer'];

      // 非数字类型组件列表（文本、选择等）
      const nonNumericComponents = [
        'input',
        'textarea',
        'select',
        'radio',
        'checkbox',
        'transfer',
        'cascader',
        'tree-select',
        'date-picker',
        'time-picker',
        'time-select',
        'color-picker',
        'switch',
        'file-selector',
        'image-selector',
        'image-compress-upload',
        'region-selector',
        'user-selector',
        'dept-selector',
        'post-selector',
        'role-selector',
        'table-selector',
        'linked-field',
        'scan-input',
        'code-editor',
        'json-visual-editor',
        'zq-mark',
        'current-user',
        'current-datetime',
        'code-generator',
        'ai-image-ocr',
      ];

      if (
        isNumericField &&
        nonNumericComponents.includes(comp.type) &&
        !(isIntegerField && integerChoiceComponents.includes(comp.type))
      ) {
        errors.push({
          type: 'error',
          message: $t(
            'form-manager.validator.numericFieldRequiresNumericComponent',
            {
              field: comp.field,
              fieldType: fieldType.toUpperCase(),
              componentType: comp.type,
            },
          ),
          component: compName,
        });
      }
    }

    // 2.7 字段类型与组件类型匹配校验
    {
      // 获取字段的数据库类型
      let fieldType = '';

      if (parentSubTable) {
        // 从表字段
        const table = tableConfigs.find((t) => t.tableName === parentSubTable);
        const field = table?.fields.find((f: any) => f.name === comp.field);
        fieldType = field?.type?.toLowerCase() || '';
      } else {
        // 主表字段
        const mainTable = tableConfigs.find((t) => t.type === 'main');
        const field = mainTable?.fields.find((f: any) => f.name === comp.field);
        fieldType = field?.type?.toLowerCase() || '';
      }

      if (!fieldType) continue; // 跳过未知类型

      // 判断字段类型类别
      const isStringField =
        fieldType.includes('varchar') ||
        fieldType.includes('char') ||
        fieldType.includes('text') ||
        fieldType.includes('string');

      const isDateTimeField =
        fieldType.includes('timestamp') ||
        fieldType.includes('datetime') ||
        fieldType.includes('date') ||
        fieldType.includes('time');

      const isBooleanField =
        fieldType.includes('bool') || fieldType.includes('boolean');

      const isJsonField =
        fieldType.includes('json') || fieldType.includes('jsonb');

      // 日期时间相关组件
      const dateTimeComponents = ['date', 'time', 'current-datetime'];

      // 布尔相关组件
      const booleanComponents = ['switch'];

      // 字符串类型字段不能使用日期时间组件
      if (isStringField && dateTimeComponents.includes(comp.type)) {
        errors.push({
          type: 'error',
          message: $t(
            'form-manager.validator.stringFieldCannotUseDateComponent',
            {
              field: comp.field,
              fieldType: fieldType.toUpperCase(),
              componentType: comp.type,
            },
          ),
          component: compName,
        });
      }

      // 日期时间类型字段只能使用日期时间组件或文本组件
      const allowedForDateTimeField = [
        ...dateTimeComponents,
        'input',
        'textarea',
        'linked-field',
      ];
      if (isDateTimeField && !allowedForDateTimeField.includes(comp.type)) {
        errors.push({
          type: 'error',
          message: $t(
            'form-manager.validator.dateTimeFieldRequiresDateComponent',
            {
              field: comp.field,
              fieldType: fieldType.toUpperCase(),
              componentType: comp.type,
            },
          ),
          component: compName,
        });
      }

      // 布尔类型字段只能使用开关组件或文本组件
      const allowedForBooleanField = [
        ...booleanComponents,
        'input',
        'select',
        'radio',
        'linked-field',
      ];
      if (isBooleanField && !allowedForBooleanField.includes(comp.type)) {
        errors.push({
          type: 'error',
          message: $t(
            'form-manager.validator.booleanFieldRequiresSwitchComponent',
            {
              field: comp.field,
              fieldType: fieldType.toUpperCase(),
              componentType: comp.type,
            },
          ),
          component: compName,
        });
      }

      // JSON 类型字段只能使用特定组件；select 仅多选模式允许
      const allowedForJsonField = [
        'checkbox',
        'transfer',
        'cascader',
        'tree-select',
        'region-selector',
        'file-selector',
        'image-selector',
        'image-compress-upload',
        'sub-table',
        'textarea',
        'input',
        'code-editor',
        'json-visual-editor',
        'linked-field',
        'table-selector',
        'form-selector',
        'user-selector',
        'dept-selector',
        'post-selector',
        'role-selector',
      ];
      const isAllowedOnJsonField =
        allowedForJsonField.includes(comp.type) ||
        (comp.type === 'select' && comp.props?.multiple === true);
      if (isJsonField && !isAllowedOnJsonField) {
        if (comp.type === 'select' && !comp.props?.multiple) {
          errors.push({
            type: 'error',
            message: $t('form-manager.validator.jsonFieldSelectRequiresMultiple', {
              field: comp.field,
              fieldType: fieldType.toUpperCase(),
            }),
            component: compName,
          });
        } else {
          errors.push({
            type: 'error',
            message: $t('form-manager.validator.jsonFieldRequiresJsonComponent', {
              field: comp.field,
              fieldType: fieldType.toUpperCase(),
              componentType: comp.type,
            }),
            component: compName,
          });
        }
      }

      if (comp.type === 'transfer') {
        const isListStorageField =
          isJsonField ||
          fieldType.includes('varchar') ||
          fieldType.includes('char') ||
          fieldType.includes('text');
        if (!isListStorageField) {
          errors.push({
            type: 'warning',
            message: $t('form-design.validator.transferFieldType', {
              field: comp.field,
              fieldType: fieldType.toUpperCase(),
            }),
            component: compName,
          });
        }
      }
    }

    // 2.7.1 穿梭框选项为空校验
    if (comp.type === 'transfer') {
      const ds = comp.dataSource;
      const hasDynamicSource = ds && ds.type && ds.type !== 'static';
      if (!hasDynamicSource && (!comp.options || comp.options.length === 0)) {
        errors.push({
          type: 'warning',
          message: $t('form-design.validator.transferEmptyOptions', {
            field: comp.field,
          }),
          component: compName,
        });
      }

      const minSelected = comp.transferConfig?.minSelected;
      const maxSelected = comp.transferConfig?.maxSelected;
      if (
        minSelected !== undefined &&
        maxSelected !== undefined &&
        minSelected > maxSelected
      ) {
        errors.push({
          type: 'warning',
          message: $t('form-design.validator.transferMinMaxInvalid', {
            field: comp.field,
            min: minSelected,
            max: maxSelected,
          }),
          component: compName,
        });
      }
    }

    // 2.8 关联自动填充校验（form-selector / select 表单数据源）
    const reverseFill =
      comp.type === 'form-selector'
        ? comp.formSelectorConfig?.reverseAutoFill
        : comp.type === 'select' && comp.dataSource?.type === 'formData'
          ? comp.dataSource?.reverseAutoFill
          : undefined;
    const reverseFillFormCode =
      comp.type === 'form-selector'
        ? comp.formSelectorConfig?.formCode
        : comp.dataSource?.formCode;

    if (reverseFill?.enabled) {
      if (!comp.props?.multiple) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.reverseAutoFillRequiresMultiple', {
            field: comp.field,
          }),
          component: compName,
        });
      }
      if (!reverseFillFormCode) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.reverseAutoFillNoFormCode', {
            field: comp.field,
          }),
          component: compName,
        });
      }
      if (!reverseFill.sourceField) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.reverseAutoFillNoSourceField', {
            field: comp.field,
          }),
          component: compName,
        });
      }
      if (!reverseFill.targetField) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.reverseAutoFillNoTargetField', {
            field: comp.field,
          }),
          component: compName,
        });
      }
      if (reverseFill.sourceField === comp.field) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.reverseAutoFillSelfSource', {
            field: comp.field,
          }),
          component: compName,
        });
      }
      if (comp.props?.enableValueLink) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.reverseAutoFillConflictsValueLink', {
            field: comp.field,
          }),
          component: compName,
        });
      }
    }

    // 2.9 用户/部门选择器范围校验
    if (comp.type === 'user-selector' || comp.type === 'dept-selector') {
      const scope = comp.props?.selectionScope;
      const scopeType = scope?.type || 'all';
      const specifiedType =
        comp.type === 'user-selector' ? 'dept' : 'custom';

      if (scopeType === specifiedType) {
        const deptIds = scope?.deptIds || [];
        if (!deptIds.length) {
          errors.push({
            type: 'warning',
            message: $t('form-design.attribute.selectionScopeDeptRequired'),
            component: compName,
          });
        }
      }

      if (scopeType === 'formField') {
        const formField = scope?.formField;
        if (!formField) {
          errors.push({
            type: 'error',
            message: $t('form-design.attribute.selectionScopeFormFieldRequired'),
            component: compName,
          });
        } else if (formField === comp.field) {
          errors.push({
            type: 'error',
            message: $t('form-design.attribute.selectionScopeFormFieldSelf'),
            component: compName,
          });
        } else {
          const deptFields = collectDeptSelectorFields(items, comp.field);
          const linked = deptFields.some((f) => f.field === formField);
          if (!linked) {
            errors.push({
              type: 'error',
              message: $t('form-design.attribute.selectionScopeFormFieldInvalid'),
              component: compName,
            });
          }
        }
      }
    }
  }

  errors.push(...validateCustomBlocks(items));
  errors.push(...validateNestedChildTables(items, tableConfigs));

  return errors;
}

/**
 * 校验模板中的 fd-field 声明式组件
 */
function validateFdFieldTemplate(
  templateHtml: string,
  compName: string,
): ValidationError[] {
  const errors: ValidationError[] = [];
  if (!hasFdFieldTags(templateHtml)) return errors;

  const { nodes, errors: parseErrors } = parseScriptTemplateStructure(templateHtml);
  for (const msg of parseErrors) {
    errors.push({
      type: 'error',
      message: msg,
      component: compName,
      category: 'customBlock',
    });
  }

  const schemas = collectSchemasFromTemplateNodes(nodes);
  const walk = (list: typeof schemas) => {
    for (const schema of list) {
      if (!isFdFieldSupportedType(schema.type)) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.fdFieldUnknownType', {
            type: schema.type,
          }),
          component: compName,
          category: 'customBlock',
        });
      }
      if (schema.type === 'sub-table') {
        for (const col of schema.children || []) {
          if (!col.field) {
            errors.push({
              type: 'warning',
              message: $t('form-manager.validator.fdFieldSubTableColumnNoField'),
              component: compName,
              category: 'customBlock',
            });
          }
        }
      }
      if (schema.children) walk(schema.children);
      if (schema.columns) {
        schema.columns.forEach((col) => walk(col.children || []));
      }
      if (schema.items) {
        schema.items.forEach((item) => walk(item.children || []));
      }
    }
  };
  walk(schemas);
  return errors;
}

/**
 * 校验自定义区块配置
 */
export function validateCustomBlocks(items: any[]): ValidationError[] {
  const errors: ValidationError[] = [];

  const traverse = (list: any[]) => {
    if (!list?.length) return;
    for (const item of list) {
      if (item.type === 'custom-block') {
        const compName = item.label || $t('form-design.material.components.customBlock');
        const props = item.props || {};
        const renderMode = props.renderMode;

        if (!renderMode) {
          errors.push({
            type: 'error',
            message: $t('form-manager.validator.customBlockNoRenderMode'),
            component: compName,
            category: 'customBlock',
          });
        } else if (renderMode === 'registered') {
          if (!props.componentKey) {
            errors.push({
              type: 'error',
              message: $t('form-manager.validator.customBlockNoComponent'),
              component: compName,
              category: 'customBlock',
            });
          } else if (!isRegisteredCustomBlock(props.componentKey)) {
            errors.push({
              type: 'error',
              message: $t('form-manager.validator.customBlockUnknownComponent'),
              component: compName,
              category: 'customBlock',
            });
          }
        } else if (renderMode === 'script') {
          const hasMounted = !!props.mountedScript?.trim();
          const hasTemplate = !!props.templateHtml?.trim();
          if (!hasMounted && !hasTemplate) {
            errors.push({
              type: 'error',
              message: $t('form-manager.validator.customBlockScriptEmpty'),
              component: compName,
              category: 'customBlock',
            });
          }
          if (props.scriptDeps?.length && !props.updatedScript?.trim()) {
            errors.push({
              type: 'warning',
              message: $t('form-manager.validator.customBlockUpdatedScriptMissing'),
              component: compName,
              category: 'customBlock',
            });
          }
          if (props.templateHtml?.trim()) {
            errors.push(...validateFdFieldTemplate(props.templateHtml, compName));
          }
        }

        if (renderMode === 'registered') {
          const componentProps = props.componentProps;
          if (
            componentProps != null &&
            (typeof componentProps !== 'object' || Array.isArray(componentProps))
          ) {
            errors.push({
              type: 'error',
              message: $t('form-manager.validator.customBlockInvalidProps'),
              component: compName,
              category: 'customBlock',
            });
          }
        }
      }

      if (item.children) traverse(item.children);
      if (item.columns) {
        item.columns.forEach((col: any) => traverse(col.children || []));
      }
      if (item.items) {
        item.items.forEach((sub: any) => traverse(sub.children || []));
      }
    }
  };

  traverse(items);
  return errors;
}

/**
 * 保存前的整体校验
 * @param formConfig 表单配置（包含 items）
 * @param tableConfigs 数据表配置列表
 * @param listConfig 列表设计配置
 * @param formFields 提取的表单字段列表
 */
export function validateBeforeSave(
  formConfig: { items: any[] },
  tableConfigs: any[],
  listConfig: any,
  formFields: any[],
  viewsConfig?: any,
): ValidationError[] {
  const errors: ValidationError[] = [];

  // 1. 先执行表单配置校验
  const formErrors = validateFormConfig(formConfig.items, tableConfigs);
  formErrors.forEach((e) => {
    e.category = 'form';
    errors.push(e);
  });

  // 1.1 表单内按钮动作配置校验
  const formButtonErrors = validateFormActionButtons(formConfig.items);
  errors.push(...formButtonErrors);

  // 2. 校验列表设计中的列配置
  const columnErrors = validateListColumns(
    listConfig,
    formFields,
    tableConfigs,
  );
  errors.push(...columnErrors);

  // 3. 校验查询字段配置
  const queryErrors = validateQueryFields(listConfig, formFields, tableConfigs);
  errors.push(...queryErrors);

  // 4. 校验子表按钮配置
  const subTableErrors = validateSubTableButtons(listConfig, tableConfigs);
  errors.push(...subTableErrors);

  // 5. 校验自定义按钮配置
  const customButtonErrors = validateCustomButtons(listConfig);
  errors.push(...customButtonErrors);

  // 6. 校验列表固定按钮操作钩子
  const buttonHookErrors = validateButtonHooks(listConfig);
  errors.push(...buttonHookErrors);

  // 7. 校验数据源视图
  const dataSourceViewErrors = validateDataSourceViews(viewsConfig);
  errors.push(...dataSourceViewErrors);

  // 8. 校验主键配置
  errors.push(...validateTablePrimaryKeys(tableConfigs, formConfig.items));

  return errors;
}

function collectWritableFormFields(items: any[]): Set<string> {
  const fields = new Set<string>();
  const walk = (list: any[]) => {
    for (const item of list || []) {
      if (item?.field) fields.add(item.field);
      if (Array.isArray(item?.children)) walk(item.children);
      if (Array.isArray(item?.items)) {
        for (const sub of item.items) {
          if (Array.isArray(sub?.children)) walk(sub.children);
        }
      }
      if (Array.isArray(item?.columns)) {
        for (const col of item.columns) {
          if (Array.isArray(col?.children)) walk(col.children);
        }
      }
    }
  };
  walk(items);
  return fields;
}

/** 校验 tableConfigs 单列主键与 form_field 策略 */
export function validateTablePrimaryKeys(
  tableConfigs: any[],
  formItems: any[] = [],
): ValidationError[] {
  const errors: ValidationError[] = [];
  const writable = collectWritableFormFields(formItems);

  for (const table of tableConfigs || []) {
    if (!table?.tableName) continue;
    const fields = table.fields || [];
    const pkNames = fields
      .filter((f: any) => f?.isPrimaryKey && f?.name)
      .map((f: any) => f.name as string);
    const fieldNames = new Set(
      fields.map((f: any) => f?.name).filter(Boolean) as string[],
    );
    if (pkNames.length === 0) {
      // 兼容旧配置：有 id 列或无字段定义时回退 id，不阻断
      if (fieldNames.size > 0 && !fieldNames.has('id')) {
        errors.push({
          type: 'error',
          category: 'database',
          message: `表 ${table.tableName} 未标记主键且无 id 列，请勾选唯一主键字段`,
          component: table.tableName,
        });
      }
    } else if (pkNames.length > 1) {
      errors.push({
        type: 'error',
        category: 'database',
        message: `表 ${table.tableName} 不支持复合主键（当前 ${pkNames.length} 个）`,
        component: table.tableName,
      });
    } else {
      const strategy =
        table.pkStrategy ||
        (pkNames[0] === 'id' ? 'auto_uuid' : 'form_field');
      if (
        strategy === 'form_field' &&
        table.type === 'main' &&
        formItems?.length &&
        !writable.has(pkNames[0])
      ) {
        errors.push({
          type: 'warning',
          category: 'database',
          message: `表 ${table.tableName} 策略为「由表单字段填写」时，主键列 ${pkNames[0]} 建议出现在表单可写字段中`,
          component: pkNames[0],
        });
      }
    }
  }
  return errors;
}

/**
 * 校验数据源视图：已创建的 dataSource View 必须配置 dataSourceCode
 */
function validateDataSourceViews(viewsConfig: any): ValidationError[] {
  const errors: ValidationError[] = [];
  const views = Array.isArray(viewsConfig?.views) ? viewsConfig.views : [];
  for (const view of views) {
    if (view?.type !== 'dataSource') continue;
    const code = String(view?.config?.dataSourceCode || '').trim();
    if (!code) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.dataSourceViewNoCode', {
          name: view?.name || $t('form-manager.views.types.dataSource'),
        }),
        component: view?.name || $t('form-manager.views.types.dataSource'),
        category: 'views',
      });
    }
  }
  return errors;
}

/**
 * 校验列表列配置
 */
function validateListColumns(
  listConfig: any,
  formFields: any[],
  tableConfigs: any[],
): ValidationError[] {
  const errors: ValidationError[] = [];

  if (!listConfig?.columns || !Array.isArray(listConfig.columns)) {
    return errors;
  }

  const validFields = new Set<string>();
  formFields.forEach((f) => {
    if (f.field) validFields.add(f.field);
  });

  const mainTable = tableConfigs.find((t: any) => t.type === 'main');
  if (mainTable?.fields) {
    mainTable.fields.forEach((f: any) => {
      if (f.name) validFields.add(f.name);
    });
  }

  const treeIssues = validateListColumnTree(listConfig.columns);
  for (const issue of treeIssues) {
    if (issue.message === 'columnNoField') {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.columnNoField'),
        component: issue.field || $t('form-manager.validator.unknownColumn'),
        category: 'list',
      });
    } else if (issue.message === 'duplicateField' && issue.field) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.duplicateListColumnField', {
          field: issue.field,
        }),
        component: issue.field,
        category: 'list',
      });
    } else if (issue.message === 'emptyGroupLabel') {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.emptyGroupLabel'),
        component: $t('form-manager.listDesign.columnGroup'),
        category: 'list',
      });
    } else if (issue.message === 'emptyGroup') {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.emptyGroup'),
        component: $t('form-manager.listDesign.columnGroup'),
        category: 'list',
      });
    } else if (issue.message === 'duplicateGroupId') {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.duplicateGroupId'),
        category: 'list',
      });
    }
  }

  flattenListColumns(listConfig.columns).forEach((col) => {
    if (!col.field) return;
    if (!validFields.has(col.field)) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.columnFieldNotExist', {
          field: col.field,
        }),
        component: col.label || col.field,
        category: 'list',
      });
    }
  });

  return errors;
}

/**
 * 校验查询字段配置
 */
function validateQueryFields(
  listConfig: any,
  formFields: any[],
  tableConfigs: any[],
): ValidationError[] {
  const errors: ValidationError[] = [];

  if (!listConfig?.queryFields || !Array.isArray(listConfig.queryFields)) {
    return errors;
  }

  // 构建有效字段集合
  const validFields = new Set<string>();
  formFields.forEach((f) => {
    if (f.field) validFields.add(f.field);
  });

  // 添加数据库中的所有字段
  const mainTable = tableConfigs.find((t: any) => t.type === 'main');
  if (mainTable?.fields) {
    mainTable.fields.forEach((f: any) => {
      if (f.name) validFields.add(f.name);
    });
  }

  // 调试日志
  console.log('[validateQueryFields] validFields:', [...validFields]);
  console.log(
    '[validateQueryFields] queryFields:',
    listConfig.queryFields.map((q: any) => q.field),
  );

  // 校验每个查询字段
  listConfig.queryFields.forEach((qf: any) => {
    if (!qf.field) {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.queryFieldNoField'),
        component: qf.label || $t('form-manager.validator.unknownQueryField'),
        category: 'query',
      });
      return;
    }

    // 检查字段是否存在
    if (!validFields.has(qf.field)) {
      console.log('[validateQueryFields] Field not found:', qf.field);
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.queryFieldNotExist', {
          field: qf.field,
        }),
        component: qf.label || qf.field,
        category: 'query',
      });
    }
  });

  return errors;
}

/**
 * 校验表单设计器内按钮 / 下拉菜单项的动作配置
 */
function validateFormActionButtons(items: any[]): ValidationError[] {
  const errors: ValidationError[] = [];

  const checkAction = (
    action: { actionType?: string; actionPrintTemplateIds?: unknown },
    componentName: string,
  ) => {
    if (action?.actionType !== 'printTemplate') return;
    const ids = Array.isArray(action.actionPrintTemplateIds)
      ? action.actionPrintTemplateIds.filter(Boolean)
      : [];
    if (ids.length === 0) {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.formButtonNoPrintTemplate'),
        component: componentName,
        category: 'form',
      });
    }
  };

  const walk = (list: any[]) => {
    if (!list?.length) return;
    for (const item of list) {
      if (item?.type === 'button') {
        const name =
          item.props?.buttonText ||
          item.label ||
          $t('form-manager.validator.formButton');
        checkAction(item.props || {}, name);
      } else if (item?.type === 'button-dropdown') {
        const dropdownName =
          item.props?.triggerText ||
          item.label ||
          $t('form-manager.validator.formButtonDropdown');
        for (const menuItem of item.items || []) {
          const menuName =
            menuItem?.label ||
            `${dropdownName} / ${$t('form-manager.validator.formButtonMenuItem')}`;
          checkAction(menuItem || {}, menuName);
        }
      }

      if (Array.isArray(item?.children)) walk(item.children);
      if (Array.isArray(item?.items)) {
        for (const sub of item.items) {
          if (Array.isArray(sub?.children)) walk(sub.children);
        }
      }
      if (Array.isArray(item?.columns)) {
        for (const col of item.columns) {
          if (Array.isArray(col?.children)) walk(col.children);
        }
      }
    }
  };

  walk(items);
  return errors;
}

/**
 * 校验子表按钮配置
 */
function validateSubTableButtons(
  listConfig: any,
  tableConfigs: any[],
): ValidationError[] {
  const errors: ValidationError[] = [];

  if (
    !listConfig?.subTableButtons ||
    !Array.isArray(listConfig.subTableButtons)
  ) {
    return errors;
  }

  // 获取配置的子表列表
  const configuredSubTables = new Set<string>();
  tableConfigs
    .filter((t: any) => t.type === 'sub')
    .forEach((t: any) => configuredSubTables.add(t.tableName));

  listConfig.subTableButtons.forEach((btn: any, index: number) => {
    const btnName =
      btn.buttonText ||
      `${$t('form-manager.validator.subTableButton')} ${index + 1}`;

    // 校验按钮文本
    if (!btn.buttonText) {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.subTableButtonNoText'),
        component: btnName,
        category: 'subTable',
      });
    }

    // 校验子表单编码
    if (!btn.subFormCode) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.subTableButtonNoFormCode'),
        component: btnName,
        category: 'subTable',
      });
    }

    // 校验外键字段
    if (!btn.foreignKeyField) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.subTableButtonNoForeignKey'),
        component: btnName,
        category: 'subTable',
      });
    }
  });

  return errors;
}

/**
 * 校验自定义按钮配置
 */
function validateCustomButtons(listConfig: any): ValidationError[] {
  const errors: ValidationError[] = [];

  if (!listConfig?.customButtons || !Array.isArray(listConfig.customButtons)) {
    return errors;
  }

  listConfig.customButtons.forEach((btn: any, index: number) => {
    const btnName =
      btn.name || `${$t('form-manager.validator.customButton')} ${index + 1}`;

    // 校验按钮名称
    if (!btn.name) {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.customButtonNoName'),
        component: btnName,
        category: 'customButton',
      });
    }

    // 校验操作类型配置
    if (btn.actionType === 'agent') {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.customButtonAgentDeprecated'),
        component: btnName,
        category: 'customButton',
      });
    }

    if (btn.actionType === 'link' && !btn.actionConfig?.url) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.customButtonLinkNoUrl'),
        component: btnName,
        category: 'customButton',
      });
    }

    if (btn.actionType === 'redirect' && !btn.actionConfig?.url) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.customButtonRedirectNoUrl'),
        component: btnName,
        category: 'customButton',
      });
    }

    if (
      btn.actionType === 'script' &&
      !btn.actionConfig?.script?.trim()
    ) {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.customButtonNoScript'),
        component: btnName,
        category: 'customButton',
      });
    }

    if (btn.actionType === 'dataSource' && !btn.actionConfig?.dataSourceCode) {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.customButtonNoDataSource'),
        component: btnName,
        category: 'customButton',
      });
    }

    if (btn.actionType === 'workflow' && !btn.actionConfig?.workflowId) {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.customButtonNoWorkflow'),
        component: btnName,
        category: 'customButton',
      });
    }

    if (btn.actionType === 'page' && !btn.actionConfig?.pageCode) {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.customButtonNoPage'),
        component: btnName,
        category: 'customButton',
      });
    }

    if (btn.actionType === 'print_template') {
      const rawIds =
        btn.actionConfig?.printTemplateIds ?? btn.actionConfig?.templateIds;
      const ids = Array.isArray(rawIds) ? rawIds.filter(Boolean) : [];
      if (ids.length === 0) {
        errors.push({
          type: 'warning',
          message: $t('form-manager.validator.customButtonNoPrintTemplate'),
          component: btnName,
          category: 'customButton',
        });
      }
    }
  });

  return errors;
}

const LIST_BUTTON_KEYS = new Set([
  'add',
  'view',
  'edit',
  'delete',
  'batchDelete',
  'export',
  'import',
]);

const LIST_BUTTON_EVENTS = new Set([
  'beforeClick',
  'afterClickSuccess',
  'afterClickFail',
]);

const ACTION_TYPES = new Set([
  'script',
  'dataSource',
  'redirect',
  'message',
  'workflow',
]);

function validateButtonHooks(listConfig: any): ValidationError[] {
  const errors: ValidationError[] = [];

  if (!listConfig?.buttonHooks || !Array.isArray(listConfig.buttonHooks)) {
    return errors;
  }

  listConfig.buttonHooks.forEach((hook: any, index: number) => {
    const hookName = `${$t('form-manager.listDesign.buttonHooks.title')} ${index + 1}`;

    if (!hook.button || !LIST_BUTTON_KEYS.has(hook.button)) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.buttonHookInvalidButton'),
        component: hookName,
        category: 'buttonHook',
      });
    }

    if (!hook.event || !LIST_BUTTON_EVENTS.has(hook.event)) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.buttonHookInvalidEvent'),
        component: hookName,
        category: 'buttonHook',
      });
    }

    if (!hook.actionType || !ACTION_TYPES.has(hook.actionType)) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.buttonHookInvalidAction'),
        component: hookName,
        category: 'buttonHook',
      });
    }

    if (hook.actionType === 'dataSource' && !hook.actionConfig?.dataSourceCode) {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.buttonHookNoDataSource'),
        component: hookName,
        category: 'buttonHook',
      });
    }

    if (hook.actionType === 'workflow' && !hook.actionConfig?.workflowId) {
      errors.push({
        type: 'warning',
        message: $t('form-manager.validator.buttonHookNoWorkflow'),
        component: hookName,
        category: 'buttonHook',
      });
    }
  });

  return errors;
}
