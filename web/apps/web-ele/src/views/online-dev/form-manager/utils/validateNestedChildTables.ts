import { $t } from '@vben/locales';

import {
  collectSubTableSchemas,
  findSubTableSchema,
  normalizeNestedChildTables,
} from '#/components/form-design/utils/nestedChildTables';

export interface NestedChildValidationError {
  type: 'error' | 'warning';
  message: string;
  component?: string;
  category?: string;
}

/**
 * 校验子表嵌套孙表配置（深度仅允许 1：主→从→孙）
 */
export function validateNestedChildTables(
  items: any[],
  tableConfigs: any[],
): NestedChildValidationError[] {
  const errors: NestedChildValidationError[] = [];
  const subTableNameSet = new Set(
    (tableConfigs || [])
      .filter((t) => t?.type === 'sub' && t.tableName)
      .map((t) => String(t.tableName)),
  );
  const subFieldsByTable = new Map<string, Set<string>>();
  const pkStrategyByTable = new Map<string, string>();
  for (const table of tableConfigs || []) {
    if (table?.type !== 'sub' || !table.tableName) continue;
    const fields = new Set<string>();
    for (const f of table.fields || []) {
      if (f?.name) fields.add(String(f.name));
    }
    subFieldsByTable.set(String(table.tableName), fields);
    if (table.pkStrategy) {
      pkStrategyByTable.set(String(table.tableName), String(table.pkStrategy));
    }
  }

  const subSchemas = collectSubTableSchemas(items);
  const nestedEdges: Array<{ from: string; to: string }> = [];

  for (const sub of subSchemas) {
    const parentTable = String(sub.field || '');
    const nestedList = normalizeNestedChildTables(sub.props?.nestedChildTables);
    if (nestedList.length === 0) continue;

    const strategy = pkStrategyByTable.get(parentTable) || 'auto_uuid';
    if (strategy !== 'auto_uuid') {
      // 非 auto_uuid 时新增行没有稳定主键，孙表外键无法可靠关联
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.nestedParentPkStrategyWarning', {
          table: parentTable || sub.label || 'sub-table',
        }),
        component: sub.label || parentTable,
        category: 'form',
      });
    }

    for (const nested of nestedList) {
      if (!nested.childTable) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.nestedChildNoTable', {
            table: parentTable || sub.label || 'sub-table',
          }),
          component: sub.label || parentTable,
          category: 'form',
        });
        continue;
      }

      if (nested.childTable === parentTable) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.nestedChildSelfRef', {
            table: parentTable,
          }),
          component: sub.label || parentTable,
          category: 'form',
        });
        continue;
      }

      if (!subTableNameSet.has(nested.childTable)) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.nestedChildInvalidTable', {
            table: parentTable,
            child: nested.childTable,
          }),
          component: sub.label || parentTable,
          category: 'form',
        });
        continue;
      }

      if (!nested.parentFkField) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.nestedChildNoParentFk', {
            table: parentTable,
            child: nested.childTable,
          }),
          component: sub.label || parentTable,
          category: 'form',
        });
      } else {
        const childFields = subFieldsByTable.get(nested.childTable);
        if (childFields && !childFields.has(nested.parentFkField)) {
          errors.push({
            type: 'error',
            message: $t('form-manager.validator.nestedChildInvalidParentFk', {
              table: parentTable,
              child: nested.childTable,
              field: nested.parentFkField,
            }),
            component: sub.label || parentTable,
            category: 'form',
          });
        }
      }

      const childSchema = findSubTableSchema(items, nested.childTable);
      if (!childSchema) {
        errors.push({
          type: 'error',
          message: $t('form-manager.validator.nestedChildNoSchema', {
            child: nested.childTable,
          }),
          component: sub.label || parentTable,
          category: 'form',
        });
      } else if (nested.parentFkField) {
        // Dialog 会隐藏并回写该外键；后端也会按 nestedChildTables 放行。
        // 未放入 children 时仅警告（便于调试），不阻断设计保存。
        const schemaFields = new Set(
          (childSchema.children || [])
            .map((c: any) => String(c?.field || '').trim())
            .filter(Boolean),
        );
        if (!schemaFields.has(nested.parentFkField)) {
          errors.push({
            type: 'warning',
            message: $t(
              'form-manager.validator.nestedChildParentFkNotInSchema',
              {
                child: nested.childTable,
                field: nested.parentFkField,
              },
            ),
            component: sub.label || parentTable,
            category: 'form',
          });
        }
      }

      nestedEdges.push({ from: parentTable, to: nested.childTable });

      // 建议孙表开启 nestHostOnly，避免主画布混显全部孙表行
      if (childSchema && !childSchema.props?.nestHostOnly) {
        errors.push({
          type: 'warning',
          message: $t('form-manager.validator.nestedChildMissingNestHostOnly', {
            child: nested.childTable,
          }),
          component: childSchema.label || nested.childTable,
          category: 'form',
        });
      }
    }
  }

  // 同一孙表不可被多个父表嵌套引用（extract 侧按 child 只保留一条 FK 映射）
  const childOwners = new Map<string, string[]>();
  for (const edge of nestedEdges) {
    if (!childOwners.has(edge.to)) childOwners.set(edge.to, []);
    childOwners.get(edge.to)!.push(edge.from);
  }
  for (const [child, parents] of childOwners) {
    const uniqueParents = [...new Set(parents)];
    if (uniqueParents.length > 1) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.nestedChildSharedHost', {
          child,
          parents: uniqueParents.join(', '),
        }),
        category: 'form',
      });
    }
  }

  // 深度限制：被声明为孙表的子表不得再配置 nestedChildTables
  const nestedChildSet = new Set(nestedEdges.map((e) => e.to));
  for (const sub of subSchemas) {
    const table = String(sub.field || '');
    if (!nestedChildSet.has(table)) continue;
    const deeper = normalizeNestedChildTables(sub.props?.nestedChildTables);
    if (deeper.length > 0) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.nestedChildDepthExceeded', {
          child: table,
        }),
        component: sub.label || table,
        category: 'form',
      });
    }
  }

  // 简单环检测
  const adj = new Map<string, string[]>();
  for (const edge of nestedEdges) {
    if (!adj.has(edge.from)) adj.set(edge.from, []);
    adj.get(edge.from)!.push(edge.to);
  }
  const visiting = new Set<string>();
  const visited = new Set<string>();
  const dfs = (node: string, path: string[]): boolean => {
    if (visiting.has(node)) {
      errors.push({
        type: 'error',
        message: $t('form-manager.validator.nestedChildCycle', {
          path: [...path, node].join(' → '),
        }),
        category: 'form',
      });
      return true;
    }
    if (visited.has(node)) return false;
    visiting.add(node);
    for (const next of adj.get(node) || []) {
      if (dfs(next, [...path, node])) return true;
    }
    visiting.delete(node);
    visited.add(node);
    return false;
  };
  for (const node of adj.keys()) {
    if (dfs(node, [])) break;
  }

  return errors;
}
