import type {
  FormImportCheckInput,
  FormImportInput,
} from '#/api/online-dev/form-manager';

import type { ImportTargetSelection } from '#/utils/import-target-selection';

import {
  applyImportTargetSelection,
  canLoadImportSchemas,
  isOracleLikeImportTarget,
  resolveCreateNewImportTargetDefaults,
  resolveDefaultTargetDatabase,
  resolveImportTargetSelection,
  resolveMigrationTargetDatabase,
  resolveVirtualInstanceName,
  supportsDatabaseCatalog,
} from '#/utils/import-target-selection';

export type { ImportTargetSelection };

export {
  applyImportTargetSelection,
  canLoadImportSchemas,
  isOracleLikeImportTarget,
  resolveCreateNewImportTargetDefaults,
  resolveDefaultTargetDatabase,
  resolveImportTargetSelection,
  resolveMigrationTargetDatabase,
  resolveVirtualInstanceName,
  supportsDatabaseCatalog,
};

export function buildImportCheckInput(
  data: FormImportInput,
  target: ImportTargetSelection,
): FormImportCheckInput {
  const applied = applyImportTargetSelection(data, target);
  return {
    code: applied.code,
    db_config: applied.db_config,
    main_table: applied.main_table,
    main_table_schema: applied.main_table_schema || '',
    main_table_database: applied.main_table_database || '',
    sub_tables: applied.sub_tables || [],
    form_config: applied.form_config,
    export_db_type: applied.export_db_type,
    export_version: applied.export_version,
    table_ddl: applied.table_ddl,
  };
}

export function buildImportPayload(
  data: FormImportInput,
  target: ImportTargetSelection,
  extra: Partial<FormImportInput>,
): FormImportInput {
  return {
    ...applyImportTargetSelection(data, target),
    ...extra,
  };
}
