<script lang="ts" setup>
import type {
  FormImportCheckResult,
  FormImportInput,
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
  checkImportFormApi,
  importFormConfigApi,
} from '#/api/online-dev/form-manager';
import { ZqDialog } from '#/components/zq-dialog';
import { useAppContextStore } from '#/store/app-context';
import {
  normalizeDbType,
  supportsSchemaOps,
} from '#/views/_core/database-manager/utils/db-type-capabilities';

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

// batch mode
const isBatchMode = ref(false);
const batchItems = ref<BatchItemState[]>([]);
const currentBatchIndex = ref(0);

const pendingFiles = ref<File[]>([]);
let batchTimer: null | ReturnType<typeof setTimeout> = null;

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
  isBatchMode.value = false;
  batchItems.value = [];
  currentBatchIndex.value = 0;
  pendingFiles.value = [];
  if (batchTimer) {
    clearTimeout(batchTimer);
    batchTimer = null;
  }
}

watch(dialogVisible, (val) => {
  if (!val) resetState();
});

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

function isCrossDialectAutoCreate(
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

const crossDialectAutoCreate = computed(() =>
  isCrossDialectAutoCreate(
    importData.value,
    checkResult.value,
    autoCreateTables.value,
  ),
);

const missingTablesWithoutDdl = computed(() => {
  if (!checkResult.value) return false;
  const { main_table_check, sub_table_checks } = checkResult.value;
  if (
    !main_table_check.exists &&
    !main_table_check.has_ddl &&
    !mainTableRename.value.enabled
  )
    return true;
  return sub_table_checks.some((c) => {
    const rename = subTableRenames.value[c.table_name];
    return !c.exists && !c.has_ddl && !rename?.enabled;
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
  const { code_exists } = checkResult.value;
  if (code_exists && !newCode.value.trim()) return false;
  if (mainTableRename.value.enabled && !mainTableRename.value.newName.trim())
    return false;
  for (const [, rename] of Object.entries(subTableRenames.value)) {
    if (rename.enabled && !rename.newName.trim()) return false;
  }
  if (missingTablesWithoutDdl.value) return false;
  if (needsAutoCreate.value && !autoCreateTables.value) return false;
  if (crossDialectAutoCreate.value) return false;
  return true;
});

// ---- computed for batch mode ----
const currentBatchItem = computed(
  () => batchItems.value[currentBatchIndex.value] || null,
);

function batchItemMissingDdl(item: BatchItemState): boolean {
  if (!item.checkResult) return false;
  const { main_table_check, sub_table_checks } = item.checkResult;
  if (
    !main_table_check.exists &&
    !main_table_check.has_ddl &&
    !item.mainTableRename.enabled
  )
    return true;
  return sub_table_checks.some((c) => {
    const rename = item.subTableRenames[c.table_name];
    return !c.exists && !c.has_ddl && !rename?.enabled;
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
  const { code_exists } = item.checkResult;
  if (code_exists && !item.newCode.trim()) return false;
  if (item.mainTableRename.enabled && !item.mainTableRename.newName.trim())
    return false;
  for (const [, rename] of Object.entries(item.subTableRenames)) {
    if (rename.enabled && !rename.newName.trim()) return false;
  }
  if (batchItemMissingDdl(item)) return false;
  if (batchItemNeedsAutoCreate(item) && !item.autoCreateTables) return false;
  if (batchItemCrossDialect(item)) return false;
  return true;
}

function batchItemCrossDialect(item: BatchItemState): boolean {
  return isCrossDialectAutoCreate(
    item.data,
    item.checkResult,
    item.autoCreateTables,
  );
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
      step.value = 'check';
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
      items.push({
        data,
        checkResult: null,
        newCode: data.code,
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
    const result = await checkImportFormApi({
      code: importData.value.code,
      db_config: importData.value.db_config || 'default',
      main_table: importData.value.main_table,
      main_table_schema: importData.value.main_table_schema || '',
      main_table_database: importData.value.main_table_database || '',
      sub_tables: importData.value.sub_tables || [],
      table_ddl: importData.value.table_ddl,
    });
    checkResult.value = result;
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
      const allHaveDdl =
        (result.main_table_check.exists || result.main_table_check.has_ddl) &&
        result.sub_table_checks.every((c) => c.exists || c.has_ddl);
      autoCreateTables.value = allHaveDdl;
    }
    createSchemaIfNotExists.value = applyDefaultCreateSchemaSwitch(
      result,
      importData.value!,
      mainTableRename.value,
      subTableRenames.value,
    );
    step.value = 'result';
  } catch (error: any) {
    ElMessage.error(formatImportError(error?.message));
  } finally {
    loading.value = false;
  }
}

// ---- batch mode check ----
async function runBatchItemCheck(index: number) {
  const item = batchItems.value[index];
  if (!item) return;
  item.status = 'checking';
  try {
    const result = await checkImportFormApi({
      code: item.data.code,
      db_config: item.data.db_config || 'default',
      main_table: item.data.main_table,
      main_table_schema: item.data.main_table_schema || '',
      main_table_database: item.data.main_table_database || '',
      sub_tables: item.data.sub_tables || [],
      table_ddl: item.data.table_ddl,
    });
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
      const allHaveDdl =
        (result.main_table_check.exists || result.main_table_check.has_ddl) &&
        result.sub_table_checks.every((c) => c.exists || c.has_ddl);
      item.autoCreateTables = allHaveDdl;
    }
    item.createSchemaIfNotExists = applyDefaultCreateSchemaSwitch(
      result,
      item.data,
      item.mainTableRename,
      item.subTableRenames,
    );
    item.status = 'ready';
  } catch {
    item.status = 'error';
    item.importError = $t('form-manager.importExport.checkFailed');
  }
}

function selectBatchItem(index: number) {
  currentBatchIndex.value = index;
  const item = batchItems.value[index];
  if (item && item.status === 'pending') {
    runBatchItemCheck(index);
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
  if (!item || !canConfirmBatchItem(item)) return;
  item.status = 'importing';
  try {
    const payload: FormImportInput = {
      ...item.data,
      application_id: appContextStore.currentApp?.id,
      code: item.checkResult?.code_exists
        ? item.newCode.trim()
        : item.data.code,
      auto_create_tables: item.autoCreateTables,
      create_schema_if_not_exists: item.createSchemaIfNotExists,
      table_rename_mappings: buildItemRenameMappings(item),
    };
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

  for (const item of batchItems.value) {
    if (item.status !== 'ready') continue;
    if (!canConfirmBatchItem(item)) {
      item.status = 'skipped';
      continue;
    }
    item.status = 'importing';
    try {
      const payload: FormImportInput = {
        ...item.data,
        application_id: appContextStore.currentApp?.id,
        code: item.checkResult?.code_exists
          ? item.newCode.trim()
          : item.data.code,
        auto_create_tables: item.autoCreateTables,
        create_schema_if_not_exists: item.createSchemaIfNotExists,
        table_rename_mappings: buildItemRenameMappings(item),
      };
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
  if (!importData.value || !canConfirmImport.value) return;
  loading.value = true;
  try {
    const payload: FormImportInput = {
      ...importData.value,
      application_id: appContextStore.currentApp?.id,
      code: checkResult.value?.code_exists
        ? newCode.value.trim()
        : importData.value.code,
      auto_create_tables: autoCreateTables.value,
      create_schema_if_not_exists: createSchemaIfNotExists.value,
      table_rename_mappings: buildRenameMappings(),
    };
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
      v-if="step === 'result' && importData && checkResult"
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
          <ElDescriptionsItem :label="$t('form-manager.importExport.dbConfig')">
            {{ importData.db_config }}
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
                    checkResult.main_table_check.has_ddl ? 'success' : 'info'
                  "
                >
                  {{
                    checkResult.main_table_check.has_ddl
                      ? $t('form-manager.importExport.hasDdl')
                      : $t('form-manager.importExport.noDdl')
                  }}
                </ElTag>
              </div>
            </div>
            <div
              v-if="
                checkResult.main_table_check.exists &&
                checkResult.main_table_check.has_ddl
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
                  :type="sub.has_ddl ? 'success' : 'info'"
                >
                  {{
                    sub.has_ddl
                      ? $t('form-manager.importExport.hasDdl')
                      : $t('form-manager.importExport.noDdl')
                  }}
                </ElTag>
              </div>
            </div>
            <div
              v-if="
                sub.exists && sub.has_ddl && subTableRenames[sub.table_name]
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
            :disabled="missingTablesWithoutDdl"
          />
        </div>
        <ElAlert
          v-if="crossDialectAutoCreate"
          type="warning"
          :closable="false"
          show-icon
          class="mt-3"
          :title="
            $t('form-manager.importExport.crossDialectAutoCreate', {
              source: normalizeDbType(importData?.export_db_type || ''),
              target: normalizeDbType(checkResult?.target_db_type || ''),
            })
          "
        />
        <ElAlert
          v-if="missingTablesWithoutDdl"
          class="mt-2"
          :title="$t('form-manager.importExport.cannotAutoCreate')"
          type="error"
          show-icon
          :closable="false"
        />
      </div>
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
                  :label="$t('form-manager.importExport.dbConfig')"
                >
                  {{ currentBatchItem.data.db_config }}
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
                          currentBatchItem.checkResult.main_table_check.has_ddl
                            ? 'success'
                            : 'info'
                        "
                      >
                        {{
                          currentBatchItem.checkResult.main_table_check.has_ddl
                            ? $t('form-manager.importExport.hasDdl')
                            : $t('form-manager.importExport.noDdl')
                        }}
                      </ElTag>
                    </div>
                  </div>
                  <div
                    v-if="
                      currentBatchItem.checkResult.main_table_check.exists &&
                      currentBatchItem.checkResult.main_table_check.has_ddl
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
                        :type="sub.has_ddl ? 'success' : 'info'"
                      >
                        {{
                          sub.has_ddl
                            ? $t('form-manager.importExport.hasDdl')
                            : $t('form-manager.importExport.noDdl')
                        }}
                      </ElTag>
                    </div>
                  </div>
                  <div
                    v-if="
                      sub.exists &&
                      sub.has_ddl &&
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
                  :disabled="batchItemMissingDdl(currentBatchItem)"
                />
              </div>
              <ElAlert
                v-if="batchItemCrossDialect(currentBatchItem)"
                class="mt-2"
                type="warning"
                show-icon
                :closable="false"
                :title="
                  $t('form-manager.importExport.crossDialectAutoCreate', {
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
                v-if="batchItemMissingDdl(currentBatchItem)"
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
