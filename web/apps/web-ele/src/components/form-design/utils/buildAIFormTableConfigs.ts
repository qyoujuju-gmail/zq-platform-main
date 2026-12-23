import type { AIFormTableConfig } from '#/api/online-dev/form-manager';

import type { TableConfig, TableField } from '../store/formDesignStore';

function mapTableField(field: TableField) {
  return {
    name: field.name,
    type: field.type,
    comment: field.comment,
    nullable: field.nullable,
    isPrimaryKey: field.isPrimaryKey,
    maxLength: field.maxLength,
    precision: field.precision,
    scale: field.scale,
  };
}

/** 将表单设计器 dataSource 转为 AI 可用的主表/从表配置 */
export function buildAIFormTableConfigsFromDataSource(dataSource: {
  mainTable: null | TableConfig;
  subTables: TableConfig[];
}): AIFormTableConfig[] {
  const configs: AIFormTableConfig[] = [];
  const { mainTable, subTables } = dataSource;

  if (mainTable) {
    configs.push({
      id: mainTable.id,
      type: 'main',
      tableName: mainTable.tableName,
      alias: mainTable.alias,
      fields: (mainTable.fields || []).map(mapTableField),
    });
  }

  for (const sub of subTables || []) {
    configs.push({
      id: sub.id,
      type: 'sub',
      tableName: sub.tableName,
      alias: sub.alias,
      foreignKey: sub.foreignKey,
      relatedField: sub.relatedField,
      relationType: sub.relationType,
      fields: (sub.fields || []).map(mapTableField),
    });
  }

  return configs;
}
