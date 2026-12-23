<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type {
  DatabaseConfig,
  DatabaseInfo,
} from '#/api/core/database-manager';
import type {
  FormImportCheckResult,
  FormImportInput,
  TableCheckResult,
  TableRenameMapping,
} from '#/api/online-dev/form-manager';

import { computed, ref, watch } from 'vue';

import { CheckCircle, LoaderCircle, Upload, XCircle } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElDescriptions,
  ElDescriptionsItem,
  ElInput,
  ElMessage,
  ElOption,
  ElProgress,
  ElSelect,
  ElSwitch,
  ElTag,
  ElUpload,
} from 'element-plus';

import {
  getDatabaseConfigsApi,
  getDatabasesApi,
} from '#/api/core/database-manager';
import {
  checkImportFormApi,
  importFormConfigApi,
} from '#/api/online-dev/form-manager';

import { useAppContextStore } from '#/store/app-context';
import {
  normalizeDbType,
  supportsSchemaOps,
} from '#/views/_core/database-manager/utils/db-type-capabilities';
import {
  applyImportTargetSelection,
  buildImportCheckInput,
  buildImportPayload,
  isOracleLikeImportTarget,
  resolveImportTargetSelection,
  resolveMigrationTargetDatabase,
  resolveVirtualInstanceName,
  supportsDatabaseCatalog,
} from '../utils/build-import-target-payload';

interface Props {
  modelValue: boolean;
}

interface TableRenameState {
  enabled: boolean;
  newName: string;
  newSchema: string;
}

interface BatchItemState {
  data: FormImportInput;
  checkResult: FormImportCheckResult | null;
  newCode: string;
  targetDbConfig: string;
  targetDatabase: string;
  recheckPending: boolean;
  autoCreateTables: boolean;
  createSchemaIfNotExists: boolean;
  mainTableRename: TableRenameState;
  subTableRenames: Record<string, TableRenameState>;
  status:
    | 'checking'
    | 'done'
    | 'error'
    | 'importing'
    | 'pending'
    | 'ready'
    | 'skipped';
  importError?: string;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  imported: [];
  'update:modelValue': [value: boolean];
}>();

const appContextStore = useAppContextStore();

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

type Step = 'batch-check' | 'batch-result' | 'check' | 'result' | 'upload';

const step = ref<Step>('upload');
const loading = ref(false);

// single mode
const importData = ref<FormImportInput | null>(null);
const checkResult = ref<FormImportCheckResult | null>(null);
const newCode = ref('');
const autoCreateTables = ref(false);
const createSchemaIfNotExists = ref(false);
const mainTableRename = ref<TableRenameState>({
  enabled: false,
  newName: '',
  newSchema: '',
});
const subTableRenames = ref<Record<string, TableRenameState>>({});

const connectionList = ref<DatabaseConfig[]>([]);
const targetDbConfig = ref('default');
const targetDatabase = ref('');
const databaseOptions = ref<DatabaseInfo[]>([]);
const databaseOptionsLoading = ref(false);
const recheckPending = ref(false);

// batch mode
const isBatchMode = ref(false);
const batchItems = ref<BatchItemState[]>([]);
const currentBatchIndex = ref(0);

const pendingFiles = ref<File[]>([]);
let batchTimer: null | ReturnType<typeof setTimeout> = null;
let singleDatabaseCheckTimer: null | ReturnType<typeof setTimeout> = null;
const batchDatabaseCheckTimers = new Map<number, ReturnType<typeof setTimeout>>();

function resetState() {
  step.value = 'upload';
  loading.value = false;
  importData.value = null;
  checkResult.value = null;
  newCode.value = '';
  autoCreateTables.value = false;
  createSchemaIfNotExists.value = false;
  mainTableRename.value = { enabled: false, newName: '', newSchema: '' };
  subTableRenames.value = {};
  connectionList.value = [];
  targetDbConfig.value = 'default';
  targetDatabase.value = '';
  databaseOptions.value = [];
  databaseOptionsLoading.value = false;
  recheckPending.value = false;
  isBatchMode.value = false;
  batchItems.value = [];
  currentBatchIndex.value = 0;
  pendingFiles.value = [];
  if (batchTimer) {
    clearTimeout(batchTimer);
    batchTimer = null;
  }
  if (singleDatabaseCheckTimer) {
    clearTimeout(singleDatabaseCheckTimer);
    singleDatabaseCheckTimer = null;
  }
  for (const timer of batchDatabaseCheckTimers.values()) {
    clearTimeout(timer);
  }
  batchDatabaseCheckTimers.clear();
}

watch(dialogVisible, async (val) => {
  if (!val) {
    resetState();
    return;
  }
  try {
    connectionList.value = await getDatabaseConfigsApi();
  } catch {
    connectionList.value = [];
  }
});

function getConnectionDbType(
  dbConfig: string,
  fallbackDbType?: string,
): string {
  const conn = connectionList.value.find((c) => c.db_name === dbConfig);
  return normalizeDbType(conn?.db_type || fallbackDbType || '');
}

function getTargetDbType(dbConfig: string, fallbackDbType?: string): string {
  return getConnectionDbType(dbConfig, fallbackDbType);
}

async function loadDatabaseOptions(dbConfig: string, dbType?: string) {
  const type = normalizeDbType(dbType || getConnectionDbType(dbConfig));
  if (!supportsDatabaseCatalog(type)) {
    databaseOptions.value = [];
    return;
  }
  databaseOptionsLoading.value = true;
  try {
    databaseOptions.value = await getDatabasesApi(dbConfig);
  } catch {
    databaseOptions.value = [];
  } finally {
    databaseOptionsLoading.value = false;
  }
}

function getImportTargetSelection(
  dbConfig: string,
  database: string,
  dbType?: string,
) {
  return {
    dbConfig: (dbConfig || 'default').trim() || 'default',
    database: (database || '').trim(),
    dbType: dbType ? normalizeDbType(dbType) : undefined,
  };
}

function clearSingleDatabaseCheckTimer() {
  if (singleDatabaseCheckTimer) {
    clearTimeout(singleDatabaseCheckTimer);
    singleDatabaseCheckTimer = null;
  }
}

function clearBatchDatabaseCheckTimer(index: number) {
  const existing = batchDatabaseCheckTimers.get(index);
  if (existing) {
    clearTimeout(existing);
    batchDatabaseCheckTimers.delete(index);
  }
}

function scheduleSingleTargetDatabaseCheck() {
  clearSingleDatabaseCheckTimer();
  recheckPending.value = true;
  singleDatabaseCheckTimer = setTimeout(() => {
    singleDatabaseCheckTimer = null;
    runSingleCheck().finally(() => {
      recheckPending.value = false;
    });
  }, 400);
}

function scheduleBatchTargetDatabaseCheck(index: number) {
  clearBatchDatabaseCheckTimer(index);
  const item = batchItems.value[index];
  if (item) {
    item.recheckPending = true;
  }
  const timer = setTimeout(() => {
    batchDatabaseCheckTimers.delete(index);
    runBatchItemCheck(index).finally(() => {
      const current = batchItems.value[index];
      if (current) {
        current.recheckPending = false;
      }
    });
  }, 400);
  batchDatabaseCheckTimers.set(index, timer);
}

function resolveSingleImportTarget() {
  const database = singleTargetIsOracleLike.value
    ? singleTargetInstanceName.value
    : targetDatabase.value;
  return getImportTargetSelection(
    targetDbConfig.value,
    database,
    getTargetDbType(targetDbConfig.value, checkResult.value?.target_db_type),
  );
}

function resolveBatchImportTarget(item: BatchItemState) {
  const database = isBatchTargetOracleLike(item)
    ? getBatchTargetInstanceName(item)
    : item.targetDatabase;
  return getImportTargetSelection(
    item.targetDbConfig,
    database,
    getTargetDbType(item.targetDbConfig, item.checkResult?.target_db_type),
  );
}

async function flushSingleTargetCheck() {
  clearSingleDatabaseCheckTimer();
  if (recheckPending.value) {
    recheckPending.value = false;
    await runSingleCheck();
  }
}

async function flushBatchTargetCheck(index: number) {
  clearBatchDatabaseCheckTimer(index);
  const item = batchItems.value[index];
  if (item?.recheckPending) {
    item.recheckPending = false;
    await runBatchItemCheck(index);
  }
}

async function handleSingleTargetConnectionChange(dbConfig: string) {
  if (!importData.value) return;
  clearSingleDatabaseCheckTimer();
  recheckPending.value = false;
  const conn = connectionList.value.find((c) => c.db_name === dbConfig);
  targetDbConfig.value = dbConfig;
  targetDatabase.value = resolveMigrationTargetDatabase(
    conn,
    importData.value.main_table_database || '',
    dbConfig === (importData.value.db_config || 'default'),
  );
  await loadDatabaseOptions(dbConfig, conn?.db_type);
  await runSingleCheck();
}

function handleSingleTargetDatabaseInput() {
  scheduleSingleTargetDatabaseCheck();
}

async function handleSingleTargetDatabaseSelectChange() {
  await runSingleCheck();
}

async function handleBatchTargetConnectionChange(
  index: number,
  dbConfig: string,
) {
  const item = batchItems.value[index];
  if (!item) return;
  clearBatchDatabaseCheckTimer(index);
  item.recheckPending = false;
  item.targetDbConfig = dbConfig;
  const conn = connectionList.value.find((c) => c.db_name === dbConfig);
  item.targetDatabase = resolveMigrationTargetDatabase(
    conn,
    item.data.main_table_database || '',
    dbConfig === (item.data.db_config || 'default'),
  );
  if (index === currentBatchIndex.value) {
    await loadDatabaseOptions(dbConfig, conn?.db_type);
  }
  await runBatchItemCheck(index);
}

async function handleBatchTargetDatabaseChange(index: number) {
  await runBatchItemCheck(index);
}

function handleBatchTargetDatabaseInput(index: number) {
  scheduleBatchTargetDatabaseCheck(index);
}

/** 收集导入目标涉及的 Schema 名称 */
function collectTargetSchemas(
  data: FormImportInput,
  mainRename?: TableRenameState,
  subRenames?: Record<string, TableRenameState>,
): string[] {
  const schemas = new Set<string>();
  const mainSchema =
    mainRename?.enabled && mainRename.newSchema.trim()
      ? mainRename.newSchema.trim()
      : (data.main_table_schema || '').trim();
  if (mainSchema) {
    schemas.add(mainSchema);
  }
  for (const sub of data.sub_tables || []) {
    const rename = subRenames?.[sub.table_name];
    const subSchema =
      rename?.enabled && rename.newSchema.trim()
        ? rename.newSchema.trim()
        : (sub.table_schema || data.main_table_schema || '').trim();
    if (subSchema) {
      schemas.add(subSchema);
    }
  }
  return [...schemas];
}

function hasMissingTargetSchema(
  check: FormImportCheckResult,
  schemas: string[],
): boolean {
  return schemas.some(
    (s) => s && !check.available_schemas.includes(s),
  );
}

function applyDefaultCreateSchemaSwitch(
  check: FormImportCheckResult,
  data: FormImportInput,
  mainRename?: TableRenameState,
  subRenames?: Record<string, TableRenameState>,
): boolean {
  if (!supportsSchemaOps(check.target_db_type)) {
    return false;
  }
  const schemas = collectTargetSchemas(data, mainRename, subRenames);
  return schemas.length > 0 && hasMissingTargetSchema(check, schemas);
}

function tableHasSchema(row: TableCheckResult): boolean {
  return row.has_table_schema ?? row.has_ddl ?? false;
}

function hasRenameEnabled(
  mainRename: TableRenameState,
  subRenames: Record<string, TableRenameState>,
): boolean {
  if (mainRename.enabled) return true;
  return Object.values(subRenames).some((rename) => rename.enabled);
}

/** 表已存在但启用重命名时，也应视为需要自动建表 */
function resolveAutoCreateTables(
  check: FormImportCheckResult | null,
  autoCreate: boolean,
  mainRename: TableRenameState,
  subRenames: Record<string, TableRenameState>,
): boolean {
  if (autoCreate) return true;
  if (!check?.auto_create_eligible) return false;
  return hasRenameEnabled(mainRename, subRenames);
}

function isCrossDialectImport(
  data: FormImportInput | null | undefined,
  check: FormImportCheckResult | null | undefined,
  autoCreate: boolean,
): boolean {
  if (!autoCreate || !data || !check) return false;
  const exportType = normalizeDbType(data.export_db_type || '');
  const targetType = normalizeDbType(check.target_db_type || '');
  if (!exportType || !targetType) return false;
  return exportType !== targetType;
}

function formatImportError(message?: string): string {
  const raw = message || '';
  if (raw.includes('TABLE_SCHEMA_INCOMPLETE:')) {
    return $t('form-manager.importExport.tableSchemaIncomplete');
  }
  if (raw.includes('CROSS_DIALECT_AUTO_CREATE:')) {
    const match = raw.match(
      /导出库类型为\s*(\w+).*目标连接类型为\s*(\w+)/,
    );
    if (match) {
      return $t('form-manager.importExport.crossDialectAutoCreate', {
        source: match[1]!,
        target: match[2]!,
      });
    }
    return $t('form-manager.importExport.crossDialectAutoCreate', {
      source: '?',
      target: '?',
    });
  }
  return raw || $t('form-manager.importExport.importFailed');
}

// ---- computed for single mode ----
const targetSchemas = computed(() => {
  if (!importData.value) return [];
  return collectTargetSchemas(
    importData.value,
    mainTableRename.value,
    subTableRenames.value,
  );
});

const showCreateSchemaSwitch = computed(
  () =>
    targetSchemas.value.length > 0 &&
    supportsSchemaOps(checkResult.value?.target_db_type),
);

const crossDialectInfo = computed(() => {
  const autoCreate = resolveAutoCreateTables(
    checkResult.value,
    autoCreateTables.value,
    mainTableRename.value,
    subTableRenames.value,
  );
  if (checkResult.value?.cross_dialect && autoCreate) {
    return true;
  }
  return isCrossDialectImport(importData.value, checkResult.value, autoCreate);
});

const databaseWarnings = computed(
  () => checkResult.value?.database_warnings || [],
);

const singleTargetDbType = computed(() =>
  getTargetDbType(targetDbConfig.value, checkResult.value?.target_db_type),
);

const singleSupportsDatabaseCatalog = computed(() =>
  supportsDatabaseCatalog(singleTargetDbType.value),
);

const singleTargetIsOracleLike = computed(() =>
  isOracleLikeImportTarget(singleTargetDbType.value),
);

const singleTargetConnection = computed(() =>
  connectionList.value.find((c) => c.db_name === targetDbConfig.value),
);

const singleTargetInstanceName = computed(() =>
  resolveVirtualInstanceName(
    singleTargetDbType.value,
    singleTargetConnection.value?.database,
  ),
);

function getBatchTargetDbType(item: BatchItemState): string {
  return getTargetDbType(item.targetDbConfig, item.checkResult?.target_db_type);
}

function isBatchTargetOracleLike(item: BatchItemState): boolean {
  return isOracleLikeImportTarget(getBatchTargetDbType(item));
}

function getBatchTargetInstanceName(item: BatchItemState): string {
  const conn = connectionList.value.find(
    (c) => c.db_name === item.targetDbConfig,
  );
  return resolveVirtualInstanceName(getBatchTargetDbType(item), conn?.database);
}

const missingTablesWithoutSchema = computed(() => {
  if (!checkResult.value) return false;
  const { main_table_check, sub_table_checks } = checkResult.value;
  if (
    !main_table_check.exists &&
    !tableHasSchema(main_table_check) &&
    !mainTableRename.value.enabled
  )
    return true;
  return sub_table_checks.some((c) => {
    const rename = subTableRenames.value[c.table_name];
    return !c.exists && !tableHasSchema(c) && !rename?.enabled;
  });
});

const needsAutoCreate = computed(() => {
  if (!checkResult.value) return false;
  const { main_table_check, sub_table_checks } = checkResult.value;
  const mainNeedsCreate =
    (!main_table_check.exists && !mainTableRename.value.enabled) ||
    mainTableRename.value.enabled;
  const subNeedsCreate = sub_table_checks.some((c) => {
    const rename = subTableRenames.value[c.table_name];
    return !c.exists || rename?.enabled;
  });
  return mainNeedsCreate || subNeedsCreate;
});

const canConfirmImport = computed(() => {
  if (!checkResult.value || !importData.value) return false;
  if (loading.value || recheckPending.value) return false;
  const { code_exists } = checkResult.value;
  if (code_exists && !newCode.value.trim()) return false;
  if (mainTableRename.value.enabled && !mainTableRename.value.newName.trim())
    return false;
  for (const [, rename] of Object.entries(subTableRenames.value)) {
    if (rename.enabled && !rename.newName.trim()) return false;
  }
  if (missingTablesWithoutSchema.value) return false;
  if (
    needsAutoCreate.value &&
    !resolveAutoCreateTables(
      checkResult.value,
      autoCreateTables.value,
      mainTableRename.value,
      subTableRenames.value,
    )
  ) {
    return false;
  }
  return true;
});

// ---- computed for batch mode ----
const currentBatchItem = computed(
  () => batchItems.value[currentBatchIndex.value] || null,
);

function batchItemMissingSchema(item: BatchItemState): boolean {
  if (!item.checkResult) return false;
  const { main_table_check, sub_table_checks } = item.checkResult;
  if (
    !main_table_check.exists &&
    !tableHasSchema(main_table_check) &&
    !item.mainTableRename.enabled
  )
    return true;
  return sub_table_checks.some((c) => {
    const rename = item.subTableRenames[c.table_name];
    return !c.exists && !tableHasSchema(c) && !rename?.enabled;
  });
}

function batchItemNeedsAutoCreate(item: BatchItemState): boolean {
  if (!item.checkResult) return false;
  const { main_table_check, sub_table_checks } = item.checkResult;
  const mainNeedsCreate =
    (!main_table_check.exists && !item.mainTableRename.enabled) ||
    item.mainTableRename.enabled;
  const subNeedsCreate = sub_table_checks.some((c) => {
    const rename = item.subTableRenames[c.table_name];
    return !c.exists || rename?.enabled;
  });
  return mainNeedsCreate || subNeedsCreate;
}

function canConfirmBatchItem(item: BatchItemState): boolean {
  if (!item.checkResult) return false;
  if (item.status === 'done' || item.status === 'skipped') return false;
  if (item.recheckPending) return false;
  const { code_exists } = item.checkResult;
  if (code_exists && !item.newCode.trim()) return false;
  if (item.mainTableRename.enabled && !item.mainTableRename.newName.trim())
    return false;
  for (const [, rename] of Object.entries(item.subTableRenames)) {
    if (rename.enabled && !rename.newName.trim()) return false;
  }
  if (batchItemMissingSchema(item)) return false;
  if (
    batchItemNeedsAutoCreate(item) &&
    !resolveAutoCreateTables(
      item.checkResult,
      item.autoCreateTables,
      item.mainTableRename,
      item.subTableRenames,
    )
  ) {
    return false;
  }
  return true;
}

function batchItemCrossDialectInfo(item: BatchItemState): boolean {
  const autoCreate = resolveAutoCreateTables(
    item.checkResult,
    item.autoCreateTables,
    item.mainTableRename,
    item.subTableRenames,
  );
  if (item.checkResult?.cross_dialect && autoCreate) {
    return true;
  }
  return isCrossDialectImport(item.data, item.checkResult, autoCreate);
}

function batchItemDatabaseWarnings(item: BatchItemState): string[] {
  return item.checkResult?.database_warnings || [];
}

function batchItemShowCreateSchema(item: BatchItemState): boolean {
  const schemas = collectTargetSchemas(
    item.data,
    item.mainTableRename,
    item.subTableRenames,
  );
  return (
    schemas.length > 0 && supportsSchemaOps(item.checkResult?.target_db_type)
  );
}

const allBatchItemsProcessed = computed(() =>
  batchItems.value.every(
    (item) =>
      item.status === 'done' ||
      item.status === 'error' ||
      item.status === 'skipped',
  ),
);

const batchDoneCount = computed(
  () => batchItems.value.filter((i) => i.status === 'done').length,
);
const batchErrorCount = computed(
  () => batchItems.value.filter((i) => i.status === 'error').length,
);
const batchSkippedCount = computed(
  () => batchItems.value.filter((i) => i.status === 'skipped').length,
);

const dialogTitle = computed(() => {
  if (isBatchMode.value) {
    if (step.value === 'batch-result') {
      return $t('form-manager.importExport.batchImportTitle');
    }
    return `${$t('form-manager.importExport.batchImportTitle')} (${currentBatchIndex.value + 1}/${batchItems.value.length})`;
  }
  return $t('form-manager.importExport.importTitle');
});

const dialogWidth = computed(() => {
  if (isBatchMode.value && step.value === 'batch-check') return '900px';
  return '680px';
});

const showFooter = computed(() => {
  return (
    step.value === 'result' ||
    step.value === 'batch-check' ||
    step.value === 'batch-result'
  );
});

const batchRightLoading = computed(() => {
  if (!currentBatchItem.value) return false;
  const s = currentBatchItem.value.status;
  return s === 'checking' || s === 'importing' || s === 'pending';
});

function getFieldCount(data: FormImportInput): number {
  const items = data.form_config?.items || [];
  let count = 0;
  function traverse(list: any[]) {
    for (const item of list) {
      if (item.field) count++;
      if (item.children) traverse(item.children);
      if (item.columns) {
        for (const col of item.columns) {
          if (col.children) traverse(col.children);
        }
      }
      if (item.items) {
        for (const sub of item.items) {
          if (sub.children) traverse(sub.children);
        }
      }
    }
  }
  traverse(items);
  return count;
}

// ---- file handling ----
function readFileAsJson(file: File): Promise<any> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.addEventListener('load', (e) => {
      try {
        resolve(JSON.parse(e.target?.result as string));
      } catch {
        reject(new Error('parse'));
      }
    });
    reader.onerror = () => reject(new Error('read'));
    reader.readAsText(file);
  });
}

function handleFileChange(file: any) {
  const rawFile = file.raw || file;
  if (!rawFile) return;
  pendingFiles.value.push(rawFile);
  if (batchTimer) clearTimeout(batchTimer);
  batchTimer = setTimeout(() => processPendingFiles(), 100);
}

async function processPendingFiles() {
  const files = [...pendingFiles.value];
  pendingFiles.value = [];
  if (files.length === 0) return;

  if (!connectionList.value.length) {
    try {
      connectionList.value = await getDatabaseConfigsApi();
    } catch {
      connectionList.value = [];
    }
  }

  if (files.length === 1) {
    try {
      const data = await readFileAsJson(files[0]!);
      if (!data.name || !data.code || !data.main_table) {
        ElMessage.error($t('form-manager.importExport.fileParseError'));
        return;
      }
      isBatchMode.value = false;
      importData.value = data;
      newCode.value = data.code;
      const initialTarget = resolveImportTargetSelection(
        data,
        connectionList.value,
      );
      targetDbConfig.value = initialTarget.dbConfig;
      targetDatabase.value = initialTarget.database;
      step.value = 'check';
      await loadDatabaseOptions(targetDbConfig.value);
      await runSingleCheck();
    } catch {
      ElMessage.error($t('form-manager.importExport.fileParseError'));
    }
    return;
  }

  const items: BatchItemState[] = [];
  for (const f of files) {
    try {
      const data = await readFileAsJson(f);
      if (!data.name || !data.code || !data.main_table) {
        ElMessage.error($t('form-manager.importExport.fileParseError'));
        return;
      }
      const initialTarget = resolveImportTargetSelection(
        data,
        connectionList.value,
      );
      items.push({
        data,
        checkResult: null,
        newCode: data.code,
        targetDbConfig: initialTarget.dbConfig,
        targetDatabase: initialTarget.database,
        recheckPending: false,
        autoCreateTables: false,
        createSchemaIfNotExists: false,
        mainTableRename: { enabled: false, newName: '', newSchema: '' },
        subTableRenames: {},
        status: 'pending',
      });
    } catch {
      ElMessage.error($t('form-manager.importExport.fileParseError'));
      return;
    }
  }

  isBatchMode.value = true;
  batchItems.value = items;
  currentBatchIndex.value = 0;
  step.value = 'batch-check';
  await runBatchItemCheck(0);
}

// ---- single mode check ----
async function runSingleCheck() {
  if (!importData.value) return;
  loading.value = true;
  try {
    const target = resolveSingleImportTarget();
    const result = await checkImportFormApi(
      buildImportCheckInput(importData.value, target),
    );
    checkResult.value = result;
    await loadDatabaseOptions(targetDbConfig.value, result.target_db_type);
    mainTableRename.value = { enabled: false, newName: '', newSchema: '' };
    subTableRenames.value = {};
    for (const sub of result.sub_table_checks) {
      subTableRenames.value[sub.table_name] = {
        enabled: false,
        newName: '',
        newSchema: '',
      };
    }
    const allTablesExist =
      result.main_table_check.exists &&
      result.sub_table_checks.every((c) => c.exists);
    if (!allTablesExist) {
      autoCreateTables.value = result.auto_create_eligible ?? false;
    } else {
      autoCreateTables.value = false;
    }
    createSchemaIfNotExists.value = applyDefaultCreateSchemaSwitch(
      result,
      applyImportTargetSelection(importData.value!, resolveSingleImportTarget()),
      mainTableRename.value,
      subTableRenames.value,
    );
    step.value = 'result';
  } catch (error: any) {
    checkResult.value = null;
    step.value = 'result';
    ElMessage.error(formatImportError(error?.message));
  } finally {
    loading.value = false;
    recheckPending.value = false;
  }
}

// ---- batch mode check ----
async function runBatchItemCheck(index: number) {
  const item = batchItems.value[index];
  if (!item) return;
  item.status = 'checking';
  try {
    const target = resolveBatchImportTarget(item);
    const result = await checkImportFormApi(
      buildImportCheckInput(item.data, target),
    );
    item.checkResult = result;
    item.subTableRenames = {};
    for (const sub of result.sub_table_checks) {
      item.subTableRenames[sub.table_name] = {
        enabled: false,
        newName: '',
        newSchema: '',
      };
    }
    const allTablesExist =
      result.main_table_check.exists &&
      result.sub_table_checks.every((c) => c.exists);
    if (!allTablesExist) {
      item.autoCreateTables = result.auto_create_eligible ?? false;
    } else {
      item.autoCreateTables = false;
    }
    item.createSchemaIfNotExists = applyDefaultCreateSchemaSwitch(
      result,
      applyImportTargetSelection(item.data, resolveBatchImportTarget(item)),
      item.mainTableRename,
      item.subTableRenames,
    );
    item.status = 'ready';
    if (index === currentBatchIndex.value) {
      await loadDatabaseOptions(item.targetDbConfig, result.target_db_type);
    }
  } catch {
    item.checkResult = null;
    item.status = 'error';
    item.importError = $t('form-manager.importExport.checkFailed');
  } finally {
    item.recheckPending = false;
  }
}

function selectBatchItem(index: number) {
  currentBatchIndex.value = index;
  const item = batchItems.value[index];
  if (item && item.status === 'pending') {
    runBatchItemCheck(index);
    return;
  }
  if (item?.checkResult) {
    loadDatabaseOptions(item.targetDbConfig, item.checkResult.target_db_type);
  }
}

function skipCurrentBatchItem() {
  const item = currentBatchItem.value;
  if (item) {
    item.status = 'skipped';
  }
  goToNextUnprocessed();
}

function goToNextUnprocessed() {
  const nextIndex = batchItems.value.findIndex(
    (item, idx) =>
      idx > currentBatchIndex.value &&
      item.status !== 'done' &&
      item.status !== 'skipped' &&
      item.status !== 'error',
  );
  if (nextIndex === -1) {
    const anyLeft = batchItems.value.findIndex(
      (item) =>
        item.status !== 'done' &&
        item.status !== 'skipped' &&
        item.status !== 'error',
    );
    if (anyLeft !== -1) {
      selectBatchItem(anyLeft);
    }
  } else {
    selectBatchItem(nextIndex);
  }
}

function buildItemRenameMappings(item: BatchItemState): TableRenameMapping[] {
  const mappings: TableRenameMapping[] = [];
  if (item.mainTableRename.enabled && item.mainTableRename.newName.trim()) {
    mappings.push({
      original_name: item.data.main_table,
      new_name: item.mainTableRename.newName.trim(),
      new_schema: item.mainTableRename.newSchema || undefined,
    });
  }
  for (const [originalName, rename] of Object.entries(item.subTableRenames)) {
    if (rename.enabled && rename.newName.trim()) {
      mappings.push({
        original_name: originalName,
        new_name: rename.newName.trim(),
        new_schema: rename.newSchema || undefined,
      });
    }
  }
  return mappings;
}

async function confirmCurrentBatchItem() {
  const item = currentBatchItem.value;
  if (!item) return;
  await flushBatchTargetCheck(currentBatchIndex.value);
  if (!canConfirmBatchItem(item)) return;
  item.status = 'importing';
  try {
    const target = resolveBatchImportTarget(item);
    const payload = buildImportPayload(item.data, target, {
      application_id: appContextStore.currentApp?.id,
      code: item.checkResult?.code_exists
        ? item.newCode.trim()
        : item.data.code,
      auto_create_tables: resolveAutoCreateTables(
        item.checkResult,
        item.autoCreateTables,
        item.mainTableRename,
        item.subTableRenames,
      ),
      create_schema_if_not_exists: item.createSchemaIfNotExists,
      table_rename_mappings: buildItemRenameMappings(item),
    });
    await importFormConfigApi(payload);
    item.status = 'done';
    emit('imported');
  } catch (error: any) {
    item.status = 'error';
    item.importError = formatImportError(error?.message);
  }
  goToNextUnprocessed();
}

async function importAllRemaining() {
  loading.value = true;
  step.value = 'batch-result';

  for (const [index, item] of batchItems.value.entries()) {
    if (item.status !== 'ready') continue;
    await flushBatchTargetCheck(index);
    if (!canConfirmBatchItem(item)) {
      item.status = 'skipped';
      continue;
    }
    item.status = 'importing';
    try {
      const target = resolveBatchImportTarget(item);
      const payload = buildImportPayload(item.data, target, {
        application_id: appContextStore.currentApp?.id,
        code: item.checkResult?.code_exists
          ? item.newCode.trim()
          : item.data.code,
        auto_create_tables: resolveAutoCreateTables(
          item.checkResult,
          item.autoCreateTables,
          item.mainTableRename,
          item.subTableRenames,
        ),
        create_schema_if_not_exists: item.createSchemaIfNotExists,
        table_rename_mappings: buildItemRenameMappings(item),
      });
      await importFormConfigApi(payload);
      item.status = 'done';
    } catch (error: any) {
      item.status = 'error';
      item.importError = formatImportError(error?.message);
    }
  }

  loading.value = false;
  if (batchDoneCount.value > 0) emit('imported');
}

function getBatchItemStatusIcon(item: BatchItemState) {
  switch (item.status) {
    case 'done': {
      return { icon: CheckCircle, class: 'text-[var(--el-color-success)]' };
    }
    case 'error': {
      return { icon: XCircle, class: 'text-[var(--el-color-danger)]' };
    }
    case 'skipped': {
      return { icon: XCircle, class: 'text-[var(--el-color-info)]' };
    }
    default: {
      return null;
    }
  }
}

// ---- single mode ----
function buildRenameMappings(): TableRenameMapping[] {
  const mappings: TableRenameMapping[] = [];
  if (
    mainTableRename.value.enabled &&
    mainTableRename.value.newName.trim() &&
    importData.value
  ) {
    mappings.push({
      original_name: importData.value.main_table,
      new_name: mainTableRename.value.newName.trim(),
      new_schema: mainTableRename.value.newSchema || undefined,
    });
  }
  for (const [originalName, rename] of Object.entries(subTableRenames.value)) {
    if (rename.enabled && rename.newName.trim()) {
      mappings.push({
        original_name: originalName,
        new_name: rename.newName.trim(),
        new_schema: rename.newSchema || undefined,
      });
    }
  }
  return mappings;
}

async function handleConfirmImport() {
  await flushSingleTargetCheck();
  if (!importData.value || !canConfirmImport.value) return;
  loading.value = true;
  try {
    const target = resolveSingleImportTarget();
    const payload = buildImportPayload(importData.value, target, {
      application_id: appContextStore.currentApp?.id,
      code: checkResult.value?.code_exists
        ? newCode.value.trim()
        : importData.value.code,
      auto_create_tables: resolveAutoCreateTables(
        checkResult.value,
        autoCreateTables.value,
        mainTableRename.value,
        subTableRenames.value,
      ),
      create_schema_if_not_exists: createSchemaIfNotExists.value,
      table_rename_mappings: buildRenameMappings(),
    });
    await importFormConfigApi(payload);
    ElMessage.success($t('form-manager.importExport.importSuccess'));
    dialogVisible.value = false;
    emit('imported');
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('form-manager.importExport.importFailed'),
    );
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <ZqDialog
    v-model="dialogVisible"
    :title="dialogTitle"
    :confirm-loading="loading"
    :width="dialogWidth"
    :show-footer="showFooter"
    @confirm="handleConfirmImport"
  >
    <template #footer>
      <!-- 单文件模式 footer -->
      <template v-if="step === 'result'">
        <ElButton @click="resetState">
          {{ $t('form-manager.formData.import.reselect') }}
        </ElButton>
        <ElButton
          type="primary"
          :loading="loading"
          :disabled="!canConfirmImport"
          @click="handleConfirmImport"
        >
          {{ $t('form-manager.importExport.confirmImport') }}
        </ElButton>
      </template>

      <!-- 批量检查模式 footer -->
      <template v-if="step === 'batch-check' && currentBatchItem">
        <div class="flex w-full items-center justify-between">
          <ElButton
            @click="skipCurrentBatchItem"
            :disabled="
              batchRightLoading ||
              currentBatchItem.status === 'done' ||
              currentBatchItem.status === 'skipped'
            "
          >
            {{ $t('form-manager.importExport.batchSkip') }}
          </ElButton>
          <div class="flex items-center gap-2">
            <ElButton
              type="primary"
              :disabled="
                !currentBatchItem || !canConfirmBatchItem(currentBatchItem)
              "
              @click="confirmCurrentBatchItem"
            >
              {{ $t('form-manager.importExport.batchConfirmAndNext') }}
            </ElButton>
            <ElButton
              type="success"
              :disabled="
                batchItems.some(
                  (i) => i.status === 'pending' || i.status === 'checking',
                )
              "
              @click="importAllRemaining"
            >
              {{ $t('form-manager.importExport.batchImportAll') }}
            </ElButton>
          </div>
        </div>
      </template>

      <!-- 批量结果模式 footer -->
      <template v-if="step === 'batch-result' && !loading">
        <ElButton @click="resetState">
          {{ $t('form-manager.formData.import.reselect') }}
        </ElButton>
        <ElButton type="primary" @click="dialogVisible = false">
          {{ $t('common.close') }}
        </ElButton>
      </template>
    </template>

    <!-- Step 1: 上传文件 -->
    <div v-if="step === 'upload'" class="py-4">
      <ElUpload
        drag
        multiple
        :auto-upload="false"
        :show-file-list="false"
        accept=".json"
        :on-change="handleFileChange"
      >
        <div class="flex flex-col items-center gap-3 py-6">
          <Upload class="text-muted-foreground h-10 w-10" />
          <div class="text-sm">
            {{ $t('form-manager.importExport.dragOrClick') }}
          </div>
          <div class="text-muted-foreground text-xs">
            {{ $t('form-manager.importExport.dragOrClickMulti') }}
          </div>
        </div>
      </ElUpload>
    </div>

    <!-- Step 2: 检查中 (single) -->
    <div
      v-if="step === 'check'"
      class="flex flex-col items-center justify-center gap-3 py-16"
    >
      <LoaderCircle class="text-primary h-8 w-8 animate-spin" />
      <div class="text-muted-foreground text-sm">
        {{ $t('form-manager.importExport.checking') }}
      </div>
    </div>

    <!-- Step 3: 检查结果 (single) -->
    <div
      v-if="step === 'result' && importData"
      v-loading="loading"
      class="space-y-4"
    >
      <ElAlert
        :title="$t('form-manager.importExport.appTip')"
        type="info"
        show-icon
        :closable="false"
      >
        <template #default>
          <div class="text-xs">
            {{ appContextStore.currentApp?.name || $t('common.mainApp') }}
          </div>
        </template>
      </ElAlert>

      <div>
        <div class="mb-2 text-sm font-medium">
          {{ $t('form-manager.importExport.formInfo') }}
        </div>
        <ElDescriptions :column="2" border size="small">
          <ElDescriptionsItem :label="$t('form-manager.importExport.formName')">
            {{ importData.name }}
          </ElDescriptionsItem>
          <ElDescriptionsItem :label="$t('form-manager.importExport.formType')">
            {{
              importData.form_type === 'workflow'
                ? $t('form-manager.typeMap.workflow')
                : $t('form-manager.typeMap.normal')
            }}
          </ElDescriptionsItem>
          <ElDescriptionsItem :label="$t('form-manager.importExport.formCode')">
            {{ importData.code }}
          </ElDescriptionsItem>
          <ElDescriptionsItem :label="$t('form-manager.importExport.exportDbConfig')">
            {{ importData.db_config }}
          </ElDescriptionsItem>
          <ElDescriptionsItem
            v-if="importData.main_table_database"
            :label="$t('form-manager.importExport.exportDatabase')"
          >
            {{ importData.main_table_database }}
          </ElDescriptionsItem>
          <ElDescriptionsItem
            :label="$t('form-manager.importExport.mainTableName')"
          >
            {{ importData.main_table }}
          </ElDescriptionsItem>
          <ElDescriptionsItem
            :label="$t('form-manager.importExport.fieldCount')"
          >
            {{ getFieldCount(importData) }}
          </ElDescriptionsItem>
        </ElDescriptions>
      </div>

      <div>
        <div class="mb-2 text-sm font-medium">
          {{ $t('form-manager.importExport.importTarget') }}
        </div>
        <div class="bg-secondary space-y-3 rounded p-3">
          <div>
            <label class="text-muted-foreground mb-1.5 block text-xs">
              {{ $t('form-manager.importExport.targetConnection') }}
            </label>
            <ElSelect
              v-model="targetDbConfig"
              filterable
              class="w-full"
              :disabled="loading"
              :placeholder="
                $t('form-manager.importExport.targetConnectionPlaceholder')
              "
              @change="handleSingleTargetConnectionChange"
            >
              <ElOption
                v-for="conn in connectionList"
                :key="conn.db_name"
                :label="`${conn.display_name || conn.name} (${conn.db_name})`"
                :value="conn.db_name"
              />
            </ElSelect>
          </div>
          <div>
            <label class="text-muted-foreground mb-1.5 block text-xs">
              {{
                singleTargetIsOracleLike
                  ? $t('form-manager.importExport.targetInstanceName')
                  : $t('form-manager.importExport.targetDatabase')
              }}
            </label>
            <ElInput
              v-if="singleTargetIsOracleLike"
              :model-value="singleTargetInstanceName"
              disabled
            />
            <ElSelect
              v-else-if="singleSupportsDatabaseCatalog"
              v-model="targetDatabase"
              filterable
              clearable
              allow-create
              default-first-option
              class="w-full"
              :disabled="loading"
              :loading="databaseOptionsLoading"
              :placeholder="
                $t('form-manager.importExport.targetDatabasePlaceholder')
              "
              @change="handleSingleTargetDatabaseSelectChange"
            >
              <ElOption
                v-for="db in databaseOptions"
                :key="db.name"
                :label="db.name"
                :value="db.name"
              />
            </ElSelect>
            <ElInput
              v-else
              v-model="targetDatabase"
              :disabled="loading"
              :placeholder="
                $t('form-manager.importExport.targetDatabaseInputPlaceholder')
              "
              @input="handleSingleTargetDatabaseInput"
            />
            <div class="text-muted-foreground mt-1 text-xs">
              {{
                singleTargetIsOracleLike
                  ? singleTargetDbType === 'dameng'
                    ? $t('form-manager.importExport.targetInstanceHintDameng')
                    : $t('form-manager.importExport.targetInstanceHintOracle')
                  : $t('form-manager.importExport.targetDatabaseHint')
              }}
            </div>
          </div>
        </div>
      </div>

      <ElAlert
        v-if="!checkResult && !loading"
        type="error"
        show-icon
        :closable="false"
        :title="$t('form-manager.importExport.checkFailed')"
      />

      <template v-if="checkResult">
      <ElAlert
        v-if="checkResult.code_exists"
        type="warning"
        show-icon
        :closable="false"
      >
        <template #default>
          <div class="mt-2 space-y-2">
            <div class="text-xs">
              {{ $t('form-manager.importExport.codeConflictTip') }}
            </div>
            <ElInput
              v-model="newCode"
              size="small"
              :placeholder="$t('form-manager.importExport.newCodePlaceholder')"
            />
          </div>
        </template>
      </ElAlert>

      <div>
        <div class="mb-2 text-sm font-medium">
          {{ $t('form-manager.importExport.tableStatus') }}
        </div>
        <div class="space-y-2">
          <div class="bg-secondary rounded p-2.5">
            <div class="flex items-center justify-between text-sm">
              <div class="flex items-center gap-2">
                <ElTag size="small" type="primary">
                  {{ $t('form-manager.importExport.mainTable') }}
                </ElTag>
                <span class="font-mono text-xs">
                  <span
                    v-if="checkResult.main_table_check.schema_name"
                    class="text-muted-foreground"
                    >{{ checkResult.main_table_check.schema_name }}.</span
                  >{{ checkResult.main_table_check.table_name }}
                </span>
              </div>
              <div class="flex items-center gap-2">
                <ElTag
                  size="small"
                  :type="
                    checkResult.main_table_check.exists ? 'success' : 'danger'
                  "
                >
                  <span class="flex items-center gap-1">
                    <component
                      :is="
                        checkResult.main_table_check.exists
                          ? CheckCircle
                          : XCircle
                      "
                      class="h-3 w-3"
                    />
                    {{
                      checkResult.main_table_check.exists
                        ? $t('form-manager.importExport.tableExists')
                        : $t('form-manager.importExport.tableNotExists')
                    }}
                  </span>
                </ElTag>
                <ElTag
                  v-if="!checkResult.main_table_check.exists"
                  size="small"
                  :type="
                    tableHasSchema(checkResult.main_table_check)
                      ? 'success'
                      : 'info'
                  "
                >
                  {{
                    tableHasSchema(checkResult.main_table_check)
                      ? $t('form-manager.importExport.hasTableSchema')
                      : $t('form-manager.importExport.noTableSchema')
                  }}
                </ElTag>
              </div>
            </div>
            <div
              v-if="
                checkResult.main_table_check.exists &&
                tableHasSchema(checkResult.main_table_check)
              "
              class="mt-2 border-t border-[var(--el-border-color-lighter)] pt-2"
            >
              <div class="flex items-center justify-between">
                <span class="text-xs">{{
                  $t('form-manager.importExport.tableExistsRename')
                }}</span>
                <ElSwitch v-model="mainTableRename.enabled" size="small" />
              </div>
              <div v-if="mainTableRename.enabled" class="mt-2 space-y-2">
                <div class="flex items-center gap-2">
                  <span class="text-muted-foreground w-14 flex-shrink-0 text-xs"
                    >Schema</span
                  >
                  <ElSelect
                    v-model="mainTableRename.newSchema"
                    size="small"
                    class="flex-1"
                    :placeholder="
                      $t('form-manager.importExport.selectSchemaPlaceholder')
                    "
                    clearable
                  >
                    <ElOption
                      v-for="s in checkResult.available_schemas"
                      :key="s"
                      :label="s"
                      :value="s"
                    />
                  </ElSelect>
                </div>
                <div class="flex items-center gap-2">
                  <span
                    class="text-muted-foreground w-14 flex-shrink-0 text-xs"
                    >{{ $t('form-manager.importExport.newTableName') }}</span
                  >
                  <ElInput
                    v-model="mainTableRename.newName"
                    size="small"
                    class="flex-1"
                    :placeholder="
                      $t('form-manager.importExport.newTableNamePlaceholder')
                    "
                  />
                </div>
              </div>
            </div>
          </div>

          <div
            v-for="sub in checkResult.sub_table_checks"
            :key="sub.table_name"
            class="bg-secondary rounded p-2.5"
          >
            <div class="flex items-center justify-between text-sm">
              <div class="flex items-center gap-2">
                <ElTag size="small">
                  {{ $t('form-manager.importExport.subTable') }}
                </ElTag>
                <span class="font-mono text-xs">
                  <span v-if="sub.schema_name" class="text-muted-foreground"
                    >{{ sub.schema_name }}.</span
                  >{{ sub.table_name }}
                </span>
              </div>
              <div class="flex items-center gap-2">
                <ElTag size="small" :type="sub.exists ? 'success' : 'danger'">
                  <span class="flex items-center gap-1">
                    <component
                      :is="sub.exists ? CheckCircle : XCircle"
                      class="h-3 w-3"
                    />
                    {{
                      sub.exists
                        ? $t('form-manager.importExport.tableExists')
                        : $t('form-manager.importExport.tableNotExists')
                    }}
                  </span>
                </ElTag>
                <ElTag
                  v-if="!sub.exists"
                  size="small"
                  :type="tableHasSchema(sub) ? 'success' : 'info'"
                >
                  {{
                    tableHasSchema(sub)
                      ? $t('form-manager.importExport.hasTableSchema')
                      : $t('form-manager.importExport.noTableSchema')
                  }}
                </ElTag>
              </div>
            </div>
            <div
              v-if="
                sub.exists && tableHasSchema(sub) && subTableRenames[sub.table_name]
              "
              class="mt-2 border-t border-[var(--el-border-color-lighter)] pt-2"
            >
              <div class="flex items-center justify-between">
                <span class="text-xs">{{
                  $t('form-manager.importExport.tableExistsRename')
                }}</span>
                <ElSwitch
                  v-model="subTableRenames[sub.table_name]!.enabled"
                  size="small"
                />
              </div>
              <div
                v-if="subTableRenames[sub.table_name]!.enabled"
                class="mt-2 space-y-2"
              >
                <div class="flex items-center gap-2">
                  <span class="text-muted-foreground w-14 flex-shrink-0 text-xs"
                    >Schema</span
                  >
                  <ElSelect
                    v-model="subTableRenames[sub.table_name]!.newSchema"
                    size="small"
                    class="flex-1"
                    :placeholder="
                      $t('form-manager.importExport.selectSchemaPlaceholder')
                    "
                    clearable
                  >
                    <ElOption
                      v-for="s in checkResult.available_schemas"
                      :key="s"
                      :label="s"
                      :value="s"
                    />
                  </ElSelect>
                </div>
                <div class="flex items-center gap-2">
                  <span
                    class="text-muted-foreground w-14 flex-shrink-0 text-xs"
                    >{{ $t('form-manager.importExport.newTableName') }}</span
                  >
                  <ElInput
                    v-model="subTableRenames[sub.table_name]!.newName"
                    size="small"
                    class="flex-1"
                    :placeholder="
                      $t('form-manager.importExport.newTableNamePlaceholder')
                    "
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div v-if="showCreateSchemaSwitch" class="bg-secondary mb-3 rounded p-3">
        <div class="flex items-center justify-between">
          <div>
            <div class="text-sm font-medium">
              {{ $t('form-manager.importExport.createSchemaIfNotExists') }}
            </div>
            <div class="text-muted-foreground mt-1 text-xs">
              {{ $t('form-manager.importExport.createSchemaIfNotExistsTip') }}
            </div>
          </div>
          <ElSwitch v-model="createSchemaIfNotExists" />
        </div>
      </div>

      <div v-if="needsAutoCreate" class="bg-secondary rounded p-3">
        <div class="flex items-center justify-between">
          <div>
            <div class="text-sm font-medium">
              {{ $t('form-manager.importExport.autoCreateTables') }}
            </div>
            <div class="text-muted-foreground mt-1 text-xs">
              {{ $t('form-manager.importExport.autoCreateTablesTip') }}
            </div>
          </div>
          <ElSwitch
            v-model="autoCreateTables"
            :disabled="missingTablesWithoutSchema"
          />
        </div>
        <ElAlert
          v-if="databaseWarnings.length"
          type="warning"
          :closable="false"
          show-icon
          class="mb-3"
        >
          <template #title>
            <div class="space-y-1">
              <div v-for="(warn, idx) in databaseWarnings" :key="idx">
                {{ warn }}
              </div>
            </div>
          </template>
        </ElAlert>
        <ElAlert
          v-if="crossDialectInfo"
          type="info"
          :closable="false"
          show-icon
          class="mt-3"
          :title="
            $t('form-manager.importExport.crossDialectInfo', {
              source: normalizeDbType(importData?.export_db_type || ''),
              target: normalizeDbType(checkResult?.target_db_type || ''),
            })
          "
        />
        <ElAlert
          v-if="missingTablesWithoutSchema"
          class="mt-2"
          :title="$t('form-manager.importExport.cannotAutoCreate')"
          type="error"
          show-icon
          :closable="false"
        />
      </div>
      </template>
    </div>

    <!-- Step: 批量检查 (左右布局) -->
    <div
      v-if="step === 'batch-check'"
      class="flex gap-4"
      style="min-height: 420px"
    >
      <!-- 左侧文件列表 -->
      <div
        class="w-52 flex-shrink-0 overflow-y-auto border-r border-[var(--el-border-color-lighter)] pr-3"
      >
        <div class="text-muted-foreground mb-2 text-xs font-medium">
          {{
            $t('form-manager.importExport.batchImportCount', {
              count: batchItems.length,
            })
          }}
        </div>
        <div class="space-y-1">
          <div
            v-for="(item, idx) in batchItems"
            :key="item.data.code"
            class="flex cursor-pointer items-center gap-2 rounded px-2.5 py-2 text-sm transition-colors"
            :class="[
              idx === currentBatchIndex
                ? 'bg-primary/10 text-primary font-medium'
                : 'hover:bg-secondary',
              item.status === 'done' ? 'opacity-60' : '',
              item.status === 'skipped' ? 'opacity-40' : '',
            ]"
            @click="selectBatchItem(idx)"
          >
            <span class="flex-1 truncate">{{ item.data.name }}</span>
            <component
              v-if="getBatchItemStatusIcon(item)"
              :is="getBatchItemStatusIcon(item)!.icon"
              class="h-3.5 w-3.5 flex-shrink-0"
              :class="getBatchItemStatusIcon(item)!.class"
            />
            <LoaderCircle
              v-else-if="
                item.status === 'checking' || item.status === 'importing'
              "
              class="text-primary h-3.5 w-3.5 flex-shrink-0 animate-spin"
            />
            <span v-else class="text-muted-foreground text-xs">{{
              idx + 1
            }}</span>
          </div>
        </div>
      </div>

      <!-- 右侧详情 -->
      <div class="min-w-0 flex-1 overflow-y-auto" style="max-height: 500px">
        <template v-if="currentBatchItem">
          <!-- 检查中 / 导入中 / pending -->
          <div
            v-if="batchRightLoading"
            class="flex h-full min-h-[360px] flex-col items-center justify-center gap-3"
          >
            <LoaderCircle class="text-primary h-8 w-8 animate-spin" />
            <div class="text-muted-foreground text-sm">
              {{
                currentBatchItem.status === 'importing'
                  ? $t('form-manager.importExport.batchImporting')
                  : $t('form-manager.importExport.checking')
              }}
            </div>
          </div>

          <!-- 导入失败 -->
          <div
            v-else-if="currentBatchItem.status === 'error'"
            class="flex h-full min-h-[360px] flex-col items-center justify-center gap-3"
          >
            <XCircle class="h-10 w-10 text-[var(--el-color-danger)]" />
            <div class="text-sm text-[var(--el-color-danger)]">
              {{ $t('form-manager.importExport.importFailed') }}
            </div>
            <div class="text-muted-foreground text-xs">
              {{ currentBatchItem.importError }}
            </div>
          </div>

          <!-- 已导入 -->
          <div
            v-else-if="currentBatchItem.status === 'done'"
            class="flex h-full min-h-[360px] flex-col items-center justify-center gap-3"
          >
            <CheckCircle class="h-10 w-10 text-[var(--el-color-success)]" />
            <div class="text-sm">
              {{ $t('form-manager.importExport.importSuccess') }}
            </div>
          </div>

          <!-- 已跳过 -->
          <div
            v-else-if="currentBatchItem.status === 'skipped'"
            class="flex h-full min-h-[360px] flex-col items-center justify-center gap-3"
          >
            <XCircle class="text-muted-foreground h-10 w-10" />
            <div class="text-muted-foreground text-sm">
              {{ $t('form-manager.importExport.batchSkipped') }}
            </div>
          </div>

          <!-- ready: 检查结果 -->
          <div
            v-else-if="
              currentBatchItem.status === 'ready' &&
              currentBatchItem.checkResult
            "
            class="space-y-4"
          >
            <ElAlert
              :title="$t('form-manager.importExport.appTip')"
              type="info"
              show-icon
              :closable="false"
            >
              <template #default>
                <div class="text-xs">
                  {{ appContextStore.currentApp?.name || $t('common.mainApp') }}
                </div>
              </template>
            </ElAlert>

            <div>
              <div class="mb-2 text-sm font-medium">
                {{ $t('form-manager.importExport.formInfo') }}
              </div>
              <ElDescriptions :column="2" border size="small">
                <ElDescriptionsItem
                  :label="$t('form-manager.importExport.formName')"
                >
                  {{ currentBatchItem.data.name }}
                </ElDescriptionsItem>
                <ElDescriptionsItem
                  :label="$t('form-manager.importExport.formType')"
                >
                  {{
                    currentBatchItem.data.form_type === 'workflow'
                      ? $t('form-manager.typeMap.workflow')
                      : $t('form-manager.typeMap.normal')
                  }}
                </ElDescriptionsItem>
                <ElDescriptionsItem
                  :label="$t('form-manager.importExport.formCode')"
                >
                  {{ currentBatchItem.data.code }}
                </ElDescriptionsItem>
                <ElDescriptionsItem
                  :label="$t('form-manager.importExport.exportDbConfig')"
                >
                  {{ currentBatchItem.data.db_config }}
                </ElDescriptionsItem>
                <ElDescriptionsItem
                  v-if="currentBatchItem.data.main_table_database"
                  :label="$t('form-manager.importExport.exportDatabase')"
                >
                  {{ currentBatchItem.data.main_table_database }}
                </ElDescriptionsItem>
                <ElDescriptionsItem
                  :label="$t('form-manager.importExport.mainTableName')"
                >
                  {{ currentBatchItem.data.main_table }}
                </ElDescriptionsItem>
                <ElDescriptionsItem
                  :label="$t('form-manager.importExport.fieldCount')"
                >
                  {{ getFieldCount(currentBatchItem.data) }}
                </ElDescriptionsItem>
              </ElDescriptions>
            </div>

            <div>
              <div class="mb-2 text-sm font-medium">
                {{ $t('form-manager.importExport.importTarget') }}
              </div>
              <div class="bg-secondary space-y-3 rounded p-3">
                <div>
                  <label class="text-muted-foreground mb-1.5 block text-xs">
                    {{ $t('form-manager.importExport.targetConnection') }}
                  </label>
                  <ElSelect
                    v-model="currentBatchItem.targetDbConfig"
                    filterable
                    class="w-full"
                    :disabled="batchRightLoading"
                    :placeholder="
                      $t('form-manager.importExport.targetConnectionPlaceholder')
                    "
                    @change="
                      (value: string) =>
                        handleBatchTargetConnectionChange(
                          currentBatchIndex,
                          value,
                        )
                    "
                  >
                    <ElOption
                      v-for="conn in connectionList"
                      :key="conn.db_name"
                      :label="`${conn.display_name || conn.name} (${conn.db_name})`"
                      :value="conn.db_name"
                    />
                  </ElSelect>
                </div>
                <div>
                  <label class="text-muted-foreground mb-1.5 block text-xs">
                    {{
                      isBatchTargetOracleLike(currentBatchItem)
                        ? $t('form-manager.importExport.targetInstanceName')
                        : $t('form-manager.importExport.targetDatabase')
                    }}
                  </label>
                  <ElInput
                    v-if="isBatchTargetOracleLike(currentBatchItem)"
                    :model-value="getBatchTargetInstanceName(currentBatchItem)"
                    disabled
                  />
                  <ElSelect
                    v-else-if="
                      supportsDatabaseCatalog(
                        getTargetDbType(
                          currentBatchItem.targetDbConfig,
                          currentBatchItem.checkResult?.target_db_type,
                        ),
                      )
                    "
                    v-model="currentBatchItem.targetDatabase"
                    filterable
                    clearable
                    allow-create
                    default-first-option
                    class="w-full"
                    :disabled="batchRightLoading"
                    :loading="databaseOptionsLoading"
                    :placeholder="
                      $t('form-manager.importExport.targetDatabasePlaceholder')
                    "
                    @change="
                      handleBatchTargetDatabaseChange(currentBatchIndex)
                    "
                  >
                    <ElOption
                      v-for="db in databaseOptions"
                      :key="db.name"
                      :label="db.name"
                      :value="db.name"
                    />
                  </ElSelect>
                  <ElInput
                    v-else
                    v-model="currentBatchItem.targetDatabase"
                    :disabled="batchRightLoading"
                    :placeholder="
                      $t(
                        'form-manager.importExport.targetDatabaseInputPlaceholder',
                      )
                    "
                    @input="
                      handleBatchTargetDatabaseInput(currentBatchIndex)
                    "
                  />
                  <div class="text-muted-foreground mt-1 text-xs">
                    {{
                      isBatchTargetOracleLike(currentBatchItem)
                        ? getBatchTargetDbType(currentBatchItem) === 'dameng'
                          ? $t('form-manager.importExport.targetInstanceHintDameng')
                          : $t('form-manager.importExport.targetInstanceHintOracle')
                        : $t('form-manager.importExport.targetDatabaseHint')
                    }}
                  </div>
                </div>
              </div>
            </div>

            <ElAlert
              v-if="currentBatchItem.checkResult.code_exists"
              type="warning"
              show-icon
              :closable="false"
            >
              <template #default>
                <div class="mt-2 space-y-2">
                  <div class="text-xs">
                    {{ $t('form-manager.importExport.codeConflictTip') }}
                  </div>
                  <ElInput
                    v-model="currentBatchItem.newCode"
                    size="small"
                    :placeholder="
                      $t('form-manager.importExport.newCodePlaceholder')
                    "
                  />
                </div>
              </template>
            </ElAlert>

            <div>
              <div class="mb-2 text-sm font-medium">
                {{ $t('form-manager.importExport.tableStatus') }}
              </div>
              <div class="space-y-2">
                <!-- 主表 -->
                <div class="bg-secondary rounded p-2.5">
                  <div class="flex items-center justify-between text-sm">
                    <div class="flex items-center gap-2">
                      <ElTag size="small" type="primary">
                        {{ $t('form-manager.importExport.mainTable') }}
                      </ElTag>
                      <span class="font-mono text-xs">
                        <span
                          v-if="
                            currentBatchItem.checkResult.main_table_check
                              .schema_name
                          "
                          class="text-muted-foreground"
                          >{{
                            currentBatchItem.checkResult.main_table_check
                              .schema_name
                          }}.</span
                        >{{
                          currentBatchItem.checkResult.main_table_check
                            .table_name
                        }}
                      </span>
                    </div>
                    <div class="flex items-center gap-2">
                      <ElTag
                        size="small"
                        :type="
                          currentBatchItem.checkResult.main_table_check.exists
                            ? 'success'
                            : 'danger'
                        "
                      >
                        <span class="flex items-center gap-1">
                          <component
                            :is="
                              currentBatchItem.checkResult.main_table_check
                                .exists
                                ? CheckCircle
                                : XCircle
                            "
                            class="h-3 w-3"
                          />
                          {{
                            currentBatchItem.checkResult.main_table_check.exists
                              ? $t('form-manager.importExport.tableExists')
                              : $t('form-manager.importExport.tableNotExists')
                          }}
                        </span>
                      </ElTag>
                      <ElTag
                        v-if="
                          !currentBatchItem.checkResult.main_table_check.exists
                        "
                        size="small"
                        :type="
                          tableHasSchema(
                            currentBatchItem.checkResult.main_table_check,
                          )
                            ? 'success'
                            : 'info'
                        "
                      >
                        {{
                          tableHasSchema(
                            currentBatchItem.checkResult.main_table_check,
                          )
                            ? $t('form-manager.importExport.hasTableSchema')
                            : $t('form-manager.importExport.noTableSchema')
                        }}
                      </ElTag>
                    </div>
                  </div>
                  <div
                    v-if="
                      currentBatchItem.checkResult.main_table_check.exists &&
                      tableHasSchema(
                        currentBatchItem.checkResult.main_table_check,
                      )
                    "
                    class="mt-2 border-t border-[var(--el-border-color-lighter)] pt-2"
                  >
                    <div class="flex items-center justify-between">
                      <span class="text-xs">{{
                        $t('form-manager.importExport.tableExistsRename')
                      }}</span>
                      <ElSwitch
                        v-model="currentBatchItem.mainTableRename.enabled"
                        size="small"
                      />
                    </div>
                    <div
                      v-if="currentBatchItem.mainTableRename.enabled"
                      class="mt-2 space-y-2"
                    >
                      <div class="flex items-center gap-2">
                        <span
                          class="text-muted-foreground w-14 flex-shrink-0 text-xs"
                          >Schema</span
                        >
                        <ElSelect
                          v-model="currentBatchItem.mainTableRename.newSchema"
                          size="small"
                          class="flex-1"
                          :placeholder="
                            $t(
                              'form-manager.importExport.selectSchemaPlaceholder',
                            )
                          "
                          clearable
                        >
                          <ElOption
                            v-for="s in currentBatchItem.checkResult
                              .available_schemas"
                            :key="s"
                            :label="s"
                            :value="s"
                          />
                        </ElSelect>
                      </div>
                      <div class="flex items-center gap-2">
                        <span
                          class="text-muted-foreground w-14 flex-shrink-0 text-xs"
                          >{{
                            $t('form-manager.importExport.newTableName')
                          }}</span
                        >
                        <ElInput
                          v-model="currentBatchItem.mainTableRename.newName"
                          size="small"
                          class="flex-1"
                          :placeholder="
                            $t(
                              'form-manager.importExport.newTableNamePlaceholder',
                            )
                          "
                        />
                      </div>
                    </div>
                  </div>
                </div>

                <!-- 子表 -->
                <div
                  v-for="sub in currentBatchItem.checkResult.sub_table_checks"
                  :key="sub.table_name"
                  class="bg-secondary rounded p-2.5"
                >
                  <div class="flex items-center justify-between text-sm">
                    <div class="flex items-center gap-2">
                      <ElTag size="small">
                        {{ $t('form-manager.importExport.subTable') }}
                      </ElTag>
                      <span class="font-mono text-xs">
                        <span
                          v-if="sub.schema_name"
                          class="text-muted-foreground"
                          >{{ sub.schema_name }}.</span
                        >{{ sub.table_name }}
                      </span>
                    </div>
                    <div class="flex items-center gap-2">
                      <ElTag
                        size="small"
                        :type="sub.exists ? 'success' : 'danger'"
                      >
                        <span class="flex items-center gap-1">
                          <component
                            :is="sub.exists ? CheckCircle : XCircle"
                            class="h-3 w-3"
                          />
                          {{
                            sub.exists
                              ? $t('form-manager.importExport.tableExists')
                              : $t('form-manager.importExport.tableNotExists')
                          }}
                        </span>
                      </ElTag>
                      <ElTag
                        v-if="!sub.exists"
                        size="small"
                        :type="tableHasSchema(sub) ? 'success' : 'info'"
                      >
                        {{
                          tableHasSchema(sub)
                            ? $t('form-manager.importExport.hasTableSchema')
                            : $t('form-manager.importExport.noTableSchema')
                        }}
                      </ElTag>
                    </div>
                  </div>
                  <div
                    v-if="
                      sub.exists &&
                      tableHasSchema(sub) &&
                      currentBatchItem.subTableRenames[sub.table_name]
                    "
                    class="mt-2 border-t border-[var(--el-border-color-lighter)] pt-2"
                  >
                    <div class="flex items-center justify-between">
                      <span class="text-xs">{{
                        $t('form-manager.importExport.tableExistsRename')
                      }}</span>
                      <ElSwitch
                        v-model="
                          currentBatchItem.subTableRenames[sub.table_name]!
                            .enabled
                        "
                        size="small"
                      />
                    </div>
                    <div
                      v-if="
                        currentBatchItem.subTableRenames[sub.table_name]!
                          .enabled
                      "
                      class="mt-2 space-y-2"
                    >
                      <div class="flex items-center gap-2">
                        <span
                          class="text-muted-foreground w-14 flex-shrink-0 text-xs"
                          >Schema</span
                        >
                        <ElSelect
                          v-model="
                            currentBatchItem.subTableRenames[sub.table_name]!
                              .newSchema
                          "
                          size="small"
                          class="flex-1"
                          :placeholder="
                            $t(
                              'form-manager.importExport.selectSchemaPlaceholder',
                            )
                          "
                          clearable
                        >
                          <ElOption
                            v-for="s in currentBatchItem.checkResult
                              .available_schemas"
                            :key="s"
                            :label="s"
                            :value="s"
                          />
                        </ElSelect>
                      </div>
                      <div class="flex items-center gap-2">
                        <span
                          class="text-muted-foreground w-14 flex-shrink-0 text-xs"
                          >{{
                            $t('form-manager.importExport.newTableName')
                          }}</span
                        >
                        <ElInput
                          v-model="
                            currentBatchItem.subTableRenames[sub.table_name]!
                              .newName
                          "
                          size="small"
                          class="flex-1"
                          :placeholder="
                            $t(
                              'form-manager.importExport.newTableNamePlaceholder',
                            )
                          "
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div
              v-if="batchItemShowCreateSchema(currentBatchItem)"
              class="bg-secondary mb-3 rounded p-3"
            >
              <div class="flex items-center justify-between">
                <div>
                  <div class="text-sm font-medium">
                    {{ $t('form-manager.importExport.createSchemaIfNotExists') }}
                  </div>
                  <div class="text-muted-foreground mt-1 text-xs">
                    {{
                      $t('form-manager.importExport.createSchemaIfNotExistsTip')
                    }}
                  </div>
                </div>
                <ElSwitch v-model="currentBatchItem.createSchemaIfNotExists" />
              </div>
            </div>

            <div
              v-if="batchItemNeedsAutoCreate(currentBatchItem)"
              class="bg-secondary rounded p-3"
            >
              <div class="flex items-center justify-between">
                <div>
                  <div class="text-sm font-medium">
                    {{ $t('form-manager.importExport.autoCreateTables') }}
                  </div>
                  <div class="text-muted-foreground mt-1 text-xs">
                    {{ $t('form-manager.importExport.autoCreateTablesTip') }}
                  </div>
                </div>
                <ElSwitch
                  v-model="currentBatchItem.autoCreateTables"
                  :disabled="batchItemMissingSchema(currentBatchItem)"
                />
              </div>
              <ElAlert
                v-if="batchItemDatabaseWarnings(currentBatchItem).length"
                type="warning"
                :closable="false"
                show-icon
                class="mb-3"
              >
                <template #title>
                  <div class="space-y-1">
                    <div
                      v-for="(warn, idx) in batchItemDatabaseWarnings(
                        currentBatchItem,
                      )"
                      :key="idx"
                    >
                      {{ warn }}
                    </div>
                  </div>
                </template>
              </ElAlert>
              <ElAlert
                v-if="batchItemCrossDialectInfo(currentBatchItem)"
                class="mt-2"
                type="info"
                show-icon
                :closable="false"
                :title="
                  $t('form-manager.importExport.crossDialectInfo', {
                    source: normalizeDbType(
                      currentBatchItem.data.export_db_type || '',
                    ),
                    target: normalizeDbType(
                      currentBatchItem.checkResult?.target_db_type || '',
                    ),
                  })
                "
              />
              <ElAlert
                v-if="batchItemMissingSchema(currentBatchItem)"
                class="mt-2"
                :title="$t('form-manager.importExport.cannotAutoCreate')"
                type="error"
                show-icon
                :closable="false"
              />
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- Step: 批量导入完成结果 -->
    <div v-if="step === 'batch-result'" class="space-y-3">
      <div class="space-y-1">
        <div class="flex items-center justify-between text-sm">
          <span v-if="loading" class="text-muted-foreground">
            {{
              $t('form-manager.importExport.batchImportProgress', {
                current: batchItems.filter(
                  (i) =>
                    i.status === 'done' ||
                    i.status === 'error' ||
                    i.status === 'skipped',
                ).length,
                total: batchItems.length,
              })
            }}
          </span>
          <span v-else>
            {{
              $t('form-manager.importExport.batchImportSuccess', {
                success: batchDoneCount,
                fail: batchErrorCount,
              })
            }}
          </span>
          <span class="text-muted-foreground text-xs">
            {{
              $t('form-manager.importExport.batchImportCount', {
                count: batchItems.length,
              })
            }}
          </span>
        </div>
        <ElProgress
          :percentage="
            batchItems.length > 0
              ? Math.round(
                  ((batchDoneCount + batchErrorCount + batchSkippedCount) /
                    batchItems.length) *
                    100,
                )
              : 0
          "
          :status="
            !loading && batchErrorCount === 0
              ? 'success'
              : !loading && batchErrorCount > 0
                ? 'warning'
                : undefined
          "
          :stroke-width="10"
        />
      </div>
      <div class="max-h-[400px] space-y-2 overflow-y-auto">
        <div
          v-for="(item, idx) in batchItems"
          :key="item.data.code"
          class="bg-secondary flex items-center justify-between rounded p-2.5 text-sm"
        >
          <div class="flex items-center gap-2">
            <span class="text-muted-foreground text-xs">{{ idx + 1 }}.</span>
            <span>{{ item.data.name }}</span>
            <span class="text-muted-foreground font-mono text-xs">{{
              item.data.code
            }}</span>
          </div>
          <div>
            <ElTag v-if="item.status === 'done'" size="small" type="success">
              <span class="flex items-center gap-1">
                <CheckCircle class="h-3 w-3" />
                {{ $t('form-manager.importExport.importSuccess') }}
              </span>
            </ElTag>
            <ElTag
              v-else-if="item.status === 'error'"
              size="small"
              type="danger"
            >
              <span class="flex items-center gap-1">
                <XCircle class="h-3 w-3" />
                {{
                  item.importError ||
                  $t('form-manager.importExport.importFailed')
                }}
              </span>
            </ElTag>
            <ElTag
              v-else-if="item.status === 'skipped'"
              size="small"
              type="info"
            >
              {{ $t('form-manager.importExport.batchSkipped') }}
            </ElTag>
            <span v-else class="text-muted-foreground text-xs">...</span>
          </div>
        </div>
      </div>
    </div>
  </ZqDialog>
</template>
