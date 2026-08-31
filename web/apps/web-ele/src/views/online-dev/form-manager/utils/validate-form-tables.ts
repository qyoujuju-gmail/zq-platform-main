import type { TableConfig } from '../modules/data-source-config.vue';

import { $t } from '@vben/locales';

import { validateFormTablesApi } from '#/api/online-dev/form-manager';

export async function validateFormTablesBeforeSave(
  tableConfigs: TableConfig[],
): Promise<{ ok: boolean; message?: string }> {
  const mainTable = tableConfigs.find((t) => t.type === 'main');
  if (!mainTable?.tableName) {
    return { ok: false, message: $t('form-manager.dataSource.mainTableRequired') };
  }

  const subTables = tableConfigs
    .filter((t) => t.type === 'sub')
    .map((t) => ({
      table_name: t.tableName,
      table_schema: t.meta?.schema || '',
      table_database: t.meta?.database || '',
      foreign_key: t.foreignKey || '',
    }));

  const result = await validateFormTablesApi({
    db_config: mainTable.meta?.dbName || 'default',
    main_table: mainTable.tableName,
    main_table_schema: mainTable.meta?.schema || '',
    main_table_database: mainTable.meta?.database || '',
    sub_tables: subTables,
  });

  if (!result.connection_ok) {
    return {
      ok: false,
      message:
        result.connection_message ||
        $t('form-manager.dataSource.connectionUnavailable'),
    };
  }
  if (!result.main_table_exists) {
    return {
      ok: false,
      message: $t('form-manager.dataSource.mainTableNotFound', {
        table: mainTable.tableName,
      }),
    };
  }
  const missingSub = result.sub_table_checks.find((c) => !c.exists);
  if (missingSub) {
    return {
      ok: false,
      message: $t('form-manager.dataSource.subTableNotFound', {
        table: missingSub.table_name,
      }),
    };
  }
  return { ok: true };
}
