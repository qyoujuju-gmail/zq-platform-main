import { unref } from 'vue';

import {
  applyInputTrimFromSchema,
  applyInputTrimToSubTableRows,
} from '#/components/form-design/utils/inputValueTransform';
import {
  applyItemDefaultValue,
  shouldResolveIndexDefault,
} from '#/components/form-design/utils/defaultValueResolver';
import {
  coerceExpandMultipleToRowsCellValue,
  getAutoFillFields,
  getSubTableInitialRowCount,
  healExpandMultipleToRowsRows,
  isExpandMultipleToRowsField,
  isMultipleStorageField,
} from '#/components/form-design/utils/subTableHelpers';
import {
  collectSchemasFromTemplateNodes,
  parseScriptTemplateStructure,
} from '#/components/form-design/utils/parseScriptTemplate';
import {
  collectNestedChildEdges,
  collectParentRowKeys,
  collectSubTableSchemas,
  ensureSubTableRowAutoUuid,
  filterOrphanNestedChildRows,
  findSubTableSchema,
  normalizeNestedChildTables,
  resolveSubTablePkField,
} from '#/components/form-design/utils/nestedChildTables';
import {
  isJsonStringListValue,
  normalizeSelectModelValue,
} from '#/components/zq-form/shared/parseListLikeValue';

const INTERNAL_FORM_DATA_KEYS = new Set(['__fieldStates__']);

function isMultipleValueField(item: {
  props?: { expandMultipleToRows?: boolean; multiple?: boolean };
  type?: string;
}): boolean {
  return isMultipleStorageField(item);
}

/** 遍历表单 schema 树（含 custom-block 模板内 fd-field） */
function visitFormSchemas(items: any[], visitor: (item: any) => void) {
  if (!items?.length) return;

  for (const item of items) {
    visitor(item);

    if (item.type === 'custom-block') {
      const templateHtml = item.props?.templateHtml || '';
      if (templateHtml.trim()) {
        const { nodes } = parseScriptTemplateStructure(templateHtml);
        visitFormSchemas(collectSchemasFromTemplateNodes(nodes), visitor);
      }
    }

    if (item.columns) {
      item.columns.forEach((col: any) => visitFormSchemas(col.children || [], visitor));
    }
    if (item.items) {
      item.items.forEach((sub: any) => visitFormSchemas(sub.children || [], visitor));
    }
    if (item.children && item.type !== 'sub-table') {
      visitFormSchemas(item.children, visitor);
    }
  }
}

/**
 * 将详情/默认值中的多选字段规范为数组（兼容 varchar 存 JSON 字符串）。
 * 覆盖主表字段与子表行内字段。
 */
export function normalizeMultipleFieldsInFormData(
  data: Record<string, any>,
  items: any[],
) {
  if (!data || !items?.length) return;

  visitFormSchemas(items, (item) => {
    if (!item.field) return;

    if (item.type === 'sub-table') {
      const rows = data[item.field];
      if (!Array.isArray(rows) || !item.children?.length) return;
      data[item.field] = healExpandMultipleToRowsRows(rows, item.children);
      data[item.field].forEach((row: Record<string, any>) => {
        if (!row || typeof row !== 'object') return;
        item.children.forEach((col: any) => {
          if (!col?.field) return;
          const raw = row[col.field];
          if (raw === undefined) return;
          if (isExpandMultipleToRowsField(col)) {
            row[col.field] = coerceExpandMultipleToRowsCellValue(raw);
            return;
          }
          if (!isMultipleValueField(col)) return;
          if (
            raw === null ||
            raw === '' ||
            Array.isArray(raw) ||
            isJsonStringListValue(raw)
          ) {
            row[col.field] = normalizeSelectModelValue(raw, true);
          } else if (col.props?.multiple && raw != null) {
            row[col.field] = normalizeSelectModelValue(raw, true);
          }
        });
      });
      return;
    }

    if (!isMultipleValueField(item)) return;
    const raw = data[item.field];
    if (raw === undefined) return;
    if (
      raw === null ||
      raw === '' ||
      Array.isArray(raw) ||
      isJsonStringListValue(raw)
    ) {
      data[item.field] = normalizeSelectModelValue(raw, true);
    } else if (item.props?.multiple && raw != null) {
      // 历史单值写入多选字段时包成数组
      data[item.field] = normalizeSelectModelValue(raw, true);
    }
  });
}

/**
 * 表单数据处理 Hook
 * 封装数据的初始化、提取主表数据、提取子表数据等逻辑
 * @param formData 响应式表单数据对象 (reactive)
 */
export function useFormData(formData: Record<string, any>) {
  /**
   * 递归初始化表单数据
   * @param items 表单配置项列表
   * @param tableConfigs 可选数据源配置（用于嵌套父表主键字段对齐）
   */
  function initFormData(items: any[], tableConfigs?: any[]) {
    if (!items || !Array.isArray(items)) return;

    items.forEach((item: any) => {
      // 处理容器组件
      switch (item.type) {
        case 'collapse': {
          item.items?.forEach((panel: any) => {
            initFormData(panel.children || [], tableConfigs);
          });

          break;
        }
        case 'zq-collapse': {
          initFormData(item.children || [], tableConfigs);

          break;
        }
        case 'grid': {
          item.columns?.forEach((col: any) => {
            initFormData(col.children || [], tableConfigs);
          });

          break;
        }
        case 'tabs':
        case 'zq-tabs': {
          item.items?.forEach((tab: any) => {
            initFormData(tab.children || [], tableConfigs);
          });

          break;
        }
        case 'steps': {
          item.items?.forEach((step: any) => {
            initFormData(step.children || [], tableConfigs);
          });

          break;
        }
        case 'custom-block': {
          const templateHtml = item.props?.templateHtml || '';
          if (templateHtml.trim()) {
            const { nodes } = parseScriptTemplateStructure(templateHtml);
            const schemas = collectSchemasFromTemplateNodes(nodes);
            initFormData(schemas, tableConfigs);
          }

          break;
        }
        // No default
      }

      // 处理字段组件
      if (item.field) {
        const existing = formData[item.field];
        const staticOptions = item.options || [];

        // 编辑回显或已有业务值：跳过（序号模式下若误写入序号则允许纠正）
        if (
          existing !== undefined &&
          !shouldResolveIndexDefault(item, existing, staticOptions)
        ) {
          return;
        }

        // 根据类型初始化默认值（优先使用组件配置的 defaultValue）
        if (applyItemDefaultValue(formData, item, staticOptions)) {
          // index + 动态选项在 PreviewItem 选项加载后补全
        } else if (isMultipleValueField(item)) {
          formData[item.field] = [];
        } else if (['input-number', 'rate', 'slider'].includes(item.type)) {
          formData[item.field] = 0;
        } else if (item.type === 'switch') {
          formData[item.field] = false;
        } else if (item.type === 'code-editor' || item.type === 'zq-mark') {
          formData[item.field] = '';
        } else if (item.type === 'json-visual-editor') {
          formData[item.field] =
            item.props?.rootAsObject === false ? null : {};
        } else if (item.type === 'sub-table') {
          formData[item.field] = [];
          // 同步主表字段：仅在创建这一行时读取，之后该行与主表脱钩（本地补丁 §023）
          const fillSet = new Set(
            getAutoFillFields(item).map((m: any) => m.target),
          );
          const min = getSubTableInitialRowCount(item.props);
          const hasNestedChildren =
            normalizeNestedChildTables(item.props?.nestedChildTables).length >
            0;
          const pkField = resolveSubTablePkField(item, tableConfigs, 'id');
          for (let i = 0; i < min; i++) {
            const newRow: any = {
              _id: `${Date.now()}_${Math.random()}`,
              _isEditing: true,
            };
            item.children?.forEach((col: any) => {
              // 同步主表字段：命中名单且主表有值时直接取主表值（深拷贝）
              const inherited =
                col.field && fillSet.has(col.field)
                  ? formData[col.field]
                  : undefined;
              if (
                inherited !== undefined &&
                inherited !== null &&
                inherited !== ''
              ) {
                newRow[col.field] = JSON.parse(JSON.stringify(inherited));
                return;
              }
              const colDefaults: Record<string, any> = {};
              if (applyItemDefaultValue(colDefaults, col, col.options)) {
                newRow[col.field] = isExpandMultipleToRowsField(col)
                  ? coerceExpandMultipleToRowsCellValue(colDefaults[col.field])
                  : colDefaults[col.field];
              } else if (col.defaultValue !== undefined && col.defaultValue !== null && col.defaultValue !== '') {
                const cloned = JSON.parse(JSON.stringify(col.defaultValue));
                newRow[col.field] = isExpandMultipleToRowsField(col)
                  ? coerceExpandMultipleToRowsCellValue(cloned)
                  : cloned;
              } else if (col.props?.multiple && !col.props?.expandMultipleToRows) {
                newRow[col.field] = [];
              } else if (col.type === 'code-editor' || col.type === 'zq-mark') {
                newRow[col.field] = '';
              } else if (col.type === 'json-visual-editor') {
                newRow[col.field] =
                  col.props?.rootAsObject === false ? null : {};
              } else {
                newRow[col.field] = null;
              }
            });
            if (hasNestedChildren) {
              ensureSubTableRowAutoUuid(newRow, pkField);
            }
            formData[item.field].push(newRow);
          }
        } else {
          formData[item.field] = null;
        }
      }
    });
  }

  /**
   * 提取子表数据
   * @param items 表单配置项列表
   * @param tableConfigs 可选数据源配置（用于识别父行主键以剔除孤儿孙表行）
   * @returns 子表数据对象 { tableName: rows[] }
   */
  function extractSubTables(
    items: any[],
    tableConfigs?: any[],
  ): Record<string, any[]> {
    const subTables: Record<string, any[]> = {};
    const schemaItems = unref(items);
    const nestedEdges = collectNestedChildEdges(schemaItems);
    const parentKeysByChild = new Map<string, Set<string>>();
    const parentFkByChild = new Map<string, string>();

    for (const edge of nestedEdges) {
      parentFkByChild.set(edge.childTable, edge.parentFkField);
      const parentSchema = findSubTableSchema(schemaItems, edge.parentTable);
      const pkField = resolveSubTablePkField(
        parentSchema || { field: edge.parentTable },
        tableConfigs,
        'id',
      );
      const keys = collectParentRowKeys(formData[edge.parentTable], pkField);
      const existing = parentKeysByChild.get(edge.childTable);
      if (existing) {
        for (const k of keys) existing.add(k);
      } else {
        parentKeysByChild.set(edge.childTable, new Set(keys));
      }
    }

    visitFormSchemas(schemaItems, (item) => {
      if (item.type === 'sub-table' && item.field) {
        let rows = formData[item.field] || [];
        const parentFk = parentFkByChild.get(item.field);
        const parentKeys = parentKeysByChild.get(item.field);
        if (parentFk && parentKeys) {
          // 嵌套孙表：剔除缺 FK 或父行已不存在的孤儿行
          rows = filterOrphanNestedChildRows(rows, parentFk, parentKeys);
        }
        if (item.children?.length) {
          const healed = healExpandMultipleToRowsRows(rows, item.children);
          if (healed.length > rows.length) {
            formData[item.field] = healed;
          }
          rows = healed;
        }
        subTables[item.field] = rows.map((row: any) => {
          const { _id, _isEditing, _originalData, ...rest } = row;
          const cleaned = { ...rest };
          for (const col of item.children || []) {
            if (!col?.field || !isExpandMultipleToRowsField(col)) continue;
            if (cleaned[col.field] === undefined) continue;
            cleaned[col.field] = coerceExpandMultipleToRowsCellValue(
              cleaned[col.field],
            );
          }
          return cleaned;
        });
      }
    });

    applyInputTrimToSubTableRows(schemaItems, subTables, 'submit');
    return subTables;
  }

  /**
   * 提取主表数据（排除子表字段）
   * @param items 表单配置项列表
   * @returns 主表数据对象
   */
  function extractMainData(items: any[]): Record<string, any> {
    const subTableFields = new Set<string>();
    const virtualFields = new Set<string>();

    // 1. 找出所有子表字段名和虚拟字段名
    function findExcludedFields(list: any[]) {
      visitFormSchemas(list, (item) => {
        if (item.type === 'sub-table' && item.field) {
          subTableFields.add(item.field);
        }
        if (item.field && item.props?.isVirtualField) {
          virtualFields.add(item.field);
        }
      });
    }

    findExcludedFields(unref(items));

    // 2. 过滤掉子表字段和虚拟字段，只保留主表字段
    // 将 undefined 转为 null，确保 JSON.stringify 不会丢失该字段
    const mainData: Record<string, any> = {};
    Object.keys(formData).forEach((key) => {
      if (INTERNAL_FORM_DATA_KEYS.has(key)) {
        return;
      }
      if (!subTableFields.has(key) && !virtualFields.has(key)) {
        mainData[key] = formData[key] === undefined ? null : formData[key];
      }
    });

    applyInputTrimFromSchema(unref(items), mainData, 'submit');

    return mainData;
  }

  /**
   * 重置表单数据
   */
  function resetFormData() {
    Object.keys(formData).forEach((key) => delete formData[key]);
  }

  return {
    initFormData,
    extractSubTables,
    extractMainData,
    resetFormData,
  };
}
