/**
 * 列表/看板卡片：关联字段 displayField 命名规则（与 list-design 一致）
 */
export function generateDisplayField(fieldName: string): string {
  if (fieldName.endsWith('_id')) {
    return fieldName.replace(/_id$/, '_name');
  }
  if (fieldName.endsWith('Id')) {
    return fieldName.replace(/Id$/, 'Name');
  }
  return `${fieldName}_name`;
}
