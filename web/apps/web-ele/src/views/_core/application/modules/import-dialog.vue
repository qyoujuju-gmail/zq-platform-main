<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import type {
  ApplicationImportPreview,
  ApplicationImportResult,
  ImportLogEntry,
  ImportTaskStatus,
} from '#/api/core/application-import-export';
import type { DatabaseConnectionSimple } from '#/api/core/database-connection';
import type { DatabaseConfig, DatabaseInfo, SchemaInfo } from '#/api/core/database-manager';

import { computed, nextTick, ref, watch } from 'vue';
import { useRouter } from 'vue-router';

import { CheckCircle, FileArchive, LoaderCircle, Upload, XCircle } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElInput,
  ElMessage,
  ElOption,
  ElProgress,
  ElSelect,
  ElSwitch,
  ElTable,
  ElTableColumn,
  ElTag,
  ElUpload,
} from 'element-plus';

import {
  getApplicationImportStatusApi,
  importApplicationApi,
  previewApplicationImportApi,
  rollbackApplicationImportApi,
} from '#/api/core/application-import-export';
import {
  checkApplicationUniqueApi,
} from '#/api/core/application';
import { getAllDatabaseConnectionApi } from '#/api/core/database-connection';
import {
  getDatabaseConfigsApi,
  getDatabasesApi,
  getSchemasApi,
} from '#/api/core/database-manager';

import {
  hasSchemaLayer,
  normalizeDbType,
} from '#/views/_core/database-manager/utils/db-type-capabilities';
import {
  canLoadImportSchemas,
  isOracleLikeImportTarget,
  resolveCreateNewImportTargetDefaults,
  resolveVirtualInstanceName,
  supportsDatabaseCatalog,
} from '#/utils/import-target-selection';

interface Props {
  modelValue: boolean;
}

defineProps<Props>();
const emit = defineEmits<{
  'update:modelValue': [value: boolean];
  success: [];
}>();
const router = useRouter();

type Step = 'upload' | 'preview' | 'resolve' | 'importing' | 'result';

const step = ref<Step>('upload');
const preview = ref<ApplicationImportPreview | null>(null);
const importResult = ref<ApplicationImportResult | null>(null);
const fileLoading = ref(false);
const nextLoading = ref(false);
const importLoading = ref(false);
const rollbackLoading = ref(false);
const uploadFile = ref<File | null>(null);

const targetCode = ref('');
const targetName = ref('');
const targetCodeError = ref('');
const targetNameError = ref('');
const IMPORT_MODE = 'create_new' as const;
/** 包内连接选择「新建」时的哨兵值，避免与同名已有连接 value 冲突 */
const CREATE_CONNECTION_VALUE = '__create_new__';

const autoCreateTables = ref(true);
const createSchemaIfNotExists = ref(true);
const publishAfterImport = ref(false);
const connectionPasswords = ref<Record<string, string>>({});
const connectionMap = ref<Record<string, string>>({});
const existingConnections = ref<DatabaseConnectionSimple[]>([]);
const formDbConfigs = ref<DatabaseConfig[]>([]);
const formTargetDbConfig = ref('');
const formTargetDatabase = ref('');
const formTargetSchema = ref('');
const databaseOptions = ref<DatabaseInfo[]>([]);
const schemaOptions = ref<SchemaInfo[]>([]);
const databaseOptionsLoading = ref(false);
const schemaOptionsLoading = ref(false);
const importLogRef = ref<HTMLElement | null>(null);
const importLive = ref<{
  status: ImportTaskStatus['status'];
  progress: number;
  total: number;
  currentRef: string;
  logs: ImportLogEntry[];
  successCount: number;
  skippedCount: number;
  failedCount: number;
} | null>(null);

const APP_CODE_PATTERN = /^[a-zA-Z][a-zA-Z0-9_-]*$/;

function isValidTargetCode(code: string): boolean {
  return APP_CODE_PATTERN.test(code.trim());
}

function isCreateConnectionChoice(pkgCode: string): boolean {
  return connectionMap.value[pkgCode] === CREATE_CONNECTION_VALUE;
}

function isReusingConnection(pkgCode: string): boolean {
  const mapped = (connectionMap.value[pkgCode] || '').trim();
  if (!mapped || mapped === CREATE_CONNECTION_VALUE) {
    return false;
  }
  // 映射到目标环境已有连接（含与包内同编码）→ 复用，无需密码
  return existingConnections.value.some((c) => c.code === mapped);
}

function isHardImportFailure(result: ApplicationImportResult | null | undefined): boolean {
  if (!result || result.success) {
    return false;
  }
  if (result.rolled_back) {
    return true;
  }
  // 无成功项且无导入应用 ID：整单失败（含同步异常合成结果）
  const successCount = result.success_count ?? 0;
  return successCount === 0 && !result.imported_application_id;
}

function openDevMode(code: string) {
  void router.push(`/app-dev/${code}/online-dev/form-manager`);
}

const dialogTitle = computed(() => {
  const map: Record<Step, string> = {
    upload: 'importTitle',
    preview: 'previewTitle',
    resolve: 'resolveTitle',
    importing: 'importingTitle',
    result: 'resultTitle',
  };
  return $t(`application.importExport.${map[step.value]}`);
});

const codePrefixPreview = computed(() => {
  const code = targetCode.value.trim();
  return code ? `${code}_` : '';
});

const formTargetDbType = computed(() => {
  const conn = formDbConfigs.value.find((c) => c.db_name === formTargetDbConfig.value);
  return normalizeDbType(conn?.db_type || '');
});

const importProgressPercent = computed(() => {
  const live = importLive.value;
  if (importFinished.value) {
    return 100;
  }
  if (!live?.total) {
    return live?.progress ? 100 : 0;
  }
  return Math.min(100, Math.round((live.progress / live.total) * 100));
});

const isImportRunning = computed(() => {
  const status = importLive.value?.status;
  return status === 'pending' || status === 'running';
});

const importFinished = computed(() => {
  const status = importLive.value?.status;
  return status === 'completed' || status === 'failed';
});

const importingStatusText = computed(() => {
  const live = importLive.value;
  if (!live) {
    return $t('application.importExport.importingStarting');
  }
  if (importFinished.value && importResult.value?.success) {
    return $t('application.importExport.importSuccess', {
      code: importResult.value.imported_application_code || targetCode.value.trim(),
    });
  }
  if (importFinished.value && importResult.value?.rolled_back) {
    return (
      importResult.value.rollback_message
      || $t('application.importExport.importFailedRolledBack')
    );
  }
  if (importFinished.value && importResult.value && !importResult.value.success) {
    return isHardImportFailure(importResult.value)
      ? $t('application.importExport.importFailed')
      : $t('application.importExport.importPartial');
  }
  if (importFinished.value) {
    return $t('application.importExport.importFailed');
  }
  // 资源已全部处理完，后端还在收尾（发布恢复/回填等）
  if (
    live.total > 0
    && live.progress >= live.total
    && (live.status === 'pending' || live.status === 'running')
  ) {
    return $t('application.importExport.importingFinalizing');
  }
  if (live.currentRef) {
    return $t('application.importExport.importingCurrent', { ref: live.currentRef });
  }
  if (live.status === 'pending') {
    return $t('application.importExport.importingWaiting');
  }
  return $t('application.importExport.importingHint');
});

/** 同一 ref 只保留最新一条，避免历史 running+success 双行 */
const displayImportLogs = computed(() => {
  const logs = importLive.value?.logs || [];
  const latestByRef = new Map<string, ImportLogEntry>();
  const order: string[] = [];
  for (const log of logs) {
    const key = log.ref || '';
    if (!latestByRef.has(key)) {
      order.push(key);
    }
    latestByRef.set(key, log);
  }
  return order.map((key) => latestByRef.get(key)!);
});

function logStatusLabel(status: string): string {
  const map: Record<string, string> = {
    running: $t('application.importExport.logStatusRunning'),
    success: $t('application.importExport.logStatusSuccess'),
    failed: $t('application.importExport.logStatusFailed'),
    skipped: $t('application.importExport.logStatusSkipped'),
  };
  return map[status] || status;
}

const formTargetSupportsDatabaseCatalog = computed(() =>
  supportsDatabaseCatalog(formTargetDbType.value),
);

const formTargetRequiresSchema = computed(() => hasSchemaLayer(formTargetDbType.value));

const formTargetIsOracleLike = computed(() =>
  isOracleLikeImportTarget(formTargetDbType.value),
);

const formTargetConnection = computed(() =>
  formDbConfigs.value.find((c) => c.db_name === formTargetDbConfig.value),
);

const formTargetInstanceName = computed(() =>
  resolveVirtualInstanceName(
    formTargetDbType.value,
    formTargetConnection.value?.database,
  ),
);

function getFormTargetDefaults(code: string) {
  return resolveCreateNewImportTargetDefaults(
    code,
    formTargetConnection.value,
  );
}

async function loadFormTargetDatabaseOptions() {
  if (!formTargetDbConfig.value || !formTargetSupportsDatabaseCatalog.value) {
    databaseOptions.value = [];
    return;
  }
  databaseOptionsLoading.value = true;
  try {
    databaseOptions.value = await getDatabasesApi(formTargetDbConfig.value);
  } catch {
    databaseOptions.value = [];
  } finally {
    databaseOptionsLoading.value = false;
  }
}

async function loadFormTargetSchemaOptions() {
  if (
    !formTargetDbConfig.value
    || !formTargetRequiresSchema.value
    || !canLoadImportSchemas(
      formTargetDbType.value,
      formTargetDatabase.value,
    )
  ) {
    schemaOptions.value = [];
    return;
  }
  schemaOptionsLoading.value = true;
  try {
    schemaOptions.value = await getSchemasApi(
      formTargetDbConfig.value,
      formTargetIsOracleLike.value
        ? formTargetInstanceName.value
        : formTargetDatabase.value.trim(),
    );
  } catch {
    schemaOptions.value = [];
  } finally {
    schemaOptionsLoading.value = false;
  }
}

async function handleFormTargetConnectionChange() {
  const code = targetCode.value.trim();
  const defaults = getFormTargetDefaults(code);
  formTargetDatabase.value = defaults.database;
  formTargetSchema.value = defaults.schema;
  await loadFormTargetDatabaseOptions();
  await loadFormTargetSchemaOptions();
}

async function handleFormTargetDatabaseChange() {
  const code = targetCode.value.trim();
  if (formTargetRequiresSchema.value && !formTargetSchema.value.trim()) {
    formTargetSchema.value = code;
  }
  await loadFormTargetSchemaOptions();
}

async function initFormTableTarget() {
  try {
    formDbConfigs.value = await getDatabaseConfigsApi();
  } catch {
    formDbConfigs.value = [];
  }

  autoCreateTables.value = true;
  createSchemaIfNotExists.value = true;

  const pkgConns = preview.value?.database_connections || [];
  const firstPkgCode = pkgConns[0]?.code;
  const mappedCode = firstPkgCode
    ? (connectionMap.value[firstPkgCode] || firstPkgCode)
    : '';

  const matchedConfig = formDbConfigs.value.find((c) => c.db_name === mappedCode);
  formTargetDbConfig.value =
    matchedConfig?.db_name || formDbConfigs.value[0]?.db_name || 'default';

  const code = targetCode.value.trim();
  const defaults = getFormTargetDefaults(code);
  formTargetDatabase.value = defaults.database;
  formTargetSchema.value = defaults.schema;

  await loadFormTargetDatabaseOptions();
  await loadFormTargetSchemaOptions();
}

function validateFormTableTarget(): boolean {
  if (!formTargetDbConfig.value.trim()) {
    ElMessage.error($t('application.importExport.formTargetRequired'));
    return false;
  }
  if (!formTargetIsOracleLike.value && !formTargetDatabase.value.trim()) {
    ElMessage.error($t('application.importExport.formDatabaseRequired'));
    return false;
  }
  if (formTargetRequiresSchema.value && !formTargetSchema.value.trim()) {
    ElMessage.error($t('application.importExport.formSchemaRequired'));
    return false;
  }
  return true;
}

function buildFormDefaults() {
  const database = formTargetIsOracleLike.value
    ? formTargetInstanceName.value
    : formTargetDatabase.value.trim();
  return {
    auto_create_tables: true,
    create_schema_if_not_exists: true,
    default_db_config: formTargetDbConfig.value.trim(),
    default_database: database,
    default_schema: formTargetSchema.value.trim(),
    table_if_exists: 'replace' as const,
  };
}

const canGoNext = computed(() => {
  if (step.value === 'upload') {
    const code = targetCode.value.trim();
    const name = targetName.value.trim();
    return !!uploadFile.value && !!code && isValidTargetCode(code) && !!name;
  }
  if (step.value === 'preview') return preview.value?.can_import === true;
  if (step.value === 'resolve') {
    const hasConnection = !!formTargetDbConfig.value.trim();
    const hasDatabase =
      formTargetIsOracleLike.value || !!formTargetDatabase.value.trim();
    const hasSchema =
      !formTargetRequiresSchema.value || !!formTargetSchema.value.trim();
    return hasConnection && hasDatabase && hasSchema;
  }
  return true;
});

const targetCodeExists = computed(
  () => step.value !== 'upload' && preview.value?.application_check?.code_exists === true,
);
const targetNameExists = computed(
  () => step.value !== 'upload' && preview.value?.application_check?.name_exists === true,
);

watch(targetCode, () => {
  targetCodeError.value = '';
});
watch(targetName, () => {
  targetNameError.value = '';
});

async function validateTargetApplication(): Promise<boolean> {
  targetCodeError.value = '';
  targetNameError.value = '';

  if (!uploadFile.value) {
    ElMessage.error($t('application.importExport.uploadRequired'));
    return false;
  }

  const code = targetCode.value.trim();
  const name = targetName.value.trim();

  if (!code) {
    targetCodeError.value = $t('application.validation.codeRequired');
    return false;
  }
  if (!isValidTargetCode(code)) {
    targetCodeError.value = $t('application.validation.codePattern');
    return false;
  }
  if (!name) {
    targetNameError.value = $t('application.validation.nameRequired');
    return false;
  }

  try {
    const codeRes = await checkApplicationUniqueApi('code', code);
    if (codeRes.data?.unique === false) {
      targetCodeError.value = $t('application.importExport.targetCodeExistsWarning');
      return false;
    }

    const nameRes = await checkApplicationUniqueApi('name', name);
    if (nameRes.data?.unique === false) {
      targetNameError.value = $t('application.importExport.targetNameExistsWarning');
      return false;
    }
  } catch {
    ElMessage.error($t('application.validation.codeCheckFailed'));
    return false;
  }

  return true;
}

async function refreshPreviewWithTarget() {
  if (!uploadFile.value) return;
  preview.value = await previewApplicationImportApi(uploadFile.value, {
    targetCode: targetCode.value.trim(),
    targetName: targetName.value.trim(),
    mode: IMPORT_MODE,
  });
}

function resetState() {
  step.value = 'upload';
  preview.value = null;
  importResult.value = null;
  uploadFile.value = null;
  targetCode.value = '';
  targetName.value = '';
  targetCodeError.value = '';
  targetNameError.value = '';
  autoCreateTables.value = true;
  createSchemaIfNotExists.value = true;
  publishAfterImport.value = false;
  connectionPasswords.value = {};
  connectionMap.value = {};
  existingConnections.value = [];
  formDbConfigs.value = [];
  formTargetDbConfig.value = '';
  formTargetDatabase.value = '';
  formTargetSchema.value = '';
  databaseOptions.value = [];
  schemaOptions.value = [];
  importLive.value = null;
}

function handleClose() {
  handleVisibleChange(false);
}

function handleBeforeClose(done: () => void) {
  if (step.value === 'importing' && isImportRunning.value) {
    ElMessage.warning($t('application.importExport.importingCloseBlocked'));
    return;
  }
  done();
}

function handleVisibleChange(visible: boolean) {
  if (!visible && step.value === 'importing' && isImportRunning.value) {
    ElMessage.warning($t('application.importExport.importingCloseBlocked'));
    emit('update:modelValue', true);
    return;
  }
  emit('update:modelValue', visible);
  if (!visible) {
    resetState();
  }
}

function applyPreviewDefaults(result: ApplicationImportPreview) {
  if (!targetCode.value.trim()) {
    targetCode.value = result.application_check.suggest_code
      || result.source_application.code
      || '';
  }
  if (!targetName.value.trim()) {
    targetName.value = result.application_check.name_exists
      && result.source_application.name
      ? `${result.source_application.name}_import`
      : (result.source_application.name || '');
  }
}

async function handleFileChange(file: File) {
  uploadFile.value = file;
  targetCodeError.value = '';
  targetNameError.value = '';
  fileLoading.value = true;
  try {
    const result = await previewApplicationImportApi(file);
    preview.value = result;
    applyPreviewDefaults(result);
  } catch {
    ElMessage.error($t('application.importExport.previewFailed'));
    uploadFile.value = null;
    preview.value = null;
  } finally {
    fileLoading.value = false;
  }
}

function clearUploadFile() {
  uploadFile.value = null;
  preview.value = null;
  targetCodeError.value = '';
  targetNameError.value = '';
}

async function loadExistingConnections() {
  try {
    existingConnections.value = await getAllDatabaseConnectionApi();
  } catch {
    existingConnections.value = [];
  }
  for (const conn of preview.value?.database_connections || []) {
    if (!connectionMap.value[conn.code]) {
      const sameCode = existingConnections.value.find((c) => c.code === conn.code);
      if (!conn.in_package) {
        // 包外引用只能映射已有连接
        connectionMap.value[conn.code] =
          sameCode?.code || existingConnections.value[0]?.code || '';
      } else {
        // 有同名已有连接时默认复用；否则新建（需填密码）
        connectionMap.value[conn.code] = sameCode
          ? sameCode.code
          : CREATE_CONNECTION_VALUE;
      }
    }
  }
  await initFormTableTarget();
}

async function scrollImportLogToBottom() {
  await nextTick();
  const el = importLogRef.value;
  if (el) {
    el.scrollTop = el.scrollHeight;
  }
}

function applyTaskStatus(status: ImportTaskStatus) {
  importLive.value = {
    status: status.status,
    progress: status.progress,
    total: status.total,
    currentRef: status.current_ref,
    logs: status.logs || [],
    successCount: status.success_count ?? 0,
    skippedCount: status.skipped_count ?? 0,
    failedCount: status.failed_count ?? 0,
  };
  void scrollImportLogToBottom();
}

async function pollImportTask(taskId: string): Promise<ApplicationImportResult> {
  const maxAttempts = 7200;
  for (let i = 0; i < maxAttempts; i++) {
    await new Promise((r) => setTimeout(r, 800));
    const status = await getApplicationImportStatusApi(taskId);
    applyTaskStatus(status);
    // 循环跑完（含部分失败）会带 result；硬错误才只有 error
    if (status.result && (status.status === 'completed' || status.status === 'failed')) {
      return status.result;
    }
    if (status.status === 'failed') {
      throw new Error(status.error || $t('application.importExport.importFailed'));
    }
  }
  throw new Error($t('application.importExport.importTimeout'));
}

async function handleRollback() {
  const appId = importResult.value?.imported_application_id;
  if (!appId) {
    return;
  }
  rollbackLoading.value = true;
  try {
    await rollbackApplicationImportApi(appId);
    ElMessage.success($t('application.importExport.rollbackSuccess'));
    emit('success');
    handleClose();
  } catch {
    ElMessage.error($t('application.importExport.rollbackFailed'));
  } finally {
    rollbackLoading.value = false;
  }
}

async function handleImport() {
  if (!preview.value) return;
  const code = targetCode.value.trim();
  if (!isValidTargetCode(code)) {
    ElMessage.error($t('application.validation.codePattern'));
    return;
  }

  for (const conn of preview.value.database_connections || []) {
    const mapped = (connectionMap.value[conn.code] || '').trim();
    if (!conn.in_package) {
      if (!mapped || !existingConnections.value.some((c) => c.code === mapped)) {
        ElMessage.error(
          $t('application.importExport.connectionMustMapExisting', {
            code: conn.code,
          }),
        );
        return;
      }
    } else if (isCreateConnectionChoice(conn.code)) {
      const pwd = (connectionPasswords.value[conn.code] || '').trim();
      if (!pwd) {
        ElMessage.error(
          $t('application.importExport.connectionPasswordRequired', {
            code: conn.code,
          }),
        );
        return;
      }
    } else if (!isReusingConnection(conn.code)) {
      ElMessage.error(
        $t('application.importExport.connectionMustMapExisting', {
          code: conn.code,
        }),
      );
      return;
    }
  }

  importLoading.value = true;
  step.value = 'importing';
  importLive.value = {
    status: 'pending',
    progress: 0,
    total: preview.value.import_order?.length || 0,
    currentRef: '',
    logs: [],
    successCount: 0,
    skippedCount: 0,
    failedCount: 0,
  };
  try {
    const resolvedConnectionMap: Record<string, string> = {};
    for (const [pkgCode, mappedCode] of Object.entries(connectionMap.value)) {
      const mapped = (mappedCode || '').trim();
      // 新建连接不写 map；复用已有连接（含同编码）写入 map 供后端跳过建连
      if (mapped && mapped !== CREATE_CONNECTION_VALUE) {
        resolvedConnectionMap[pkgCode] = mapped;
      }
    }

    let result = await importApplicationApi({
      package_token: preview.value.package_token,
      mode: IMPORT_MODE,
      target_code: code,
      target_name: targetName.value.trim() || undefined,
      connection_map: resolvedConnectionMap,
      connection_passwords: connectionPasswords.value,
      form_defaults: buildFormDefaults(),
      publish_after_import: publishAfterImport.value,
    });

    if (result.async_mode && result.task_id) {
      result = await pollImportTask(result.task_id);
    } else if (result.items?.length) {
      importLive.value = {
        status: 'completed',
        progress: result.items.length,
        total: result.items.length,
        currentRef: '',
        logs: result.items.map((item) => ({
          ref: item.ref,
          status: item.status,
          message: item.message,
        })),
        successCount: result.success_count,
        skippedCount: result.skipped_count,
        failedCount: result.failed_count,
      };
    }

    importResult.value = result;
    importLive.value = {
      status: result.success ? 'completed' : 'failed',
      progress: result.items?.length || importLive.value?.total || 0,
      total: importLive.value?.total || result.items?.length || 0,
      currentRef: '',
      logs:
        importLive.value?.logs?.length
          ? importLive.value.logs
          : (result.items || []).map((item) => ({
              ref: item.ref,
              status: item.status,
              message: item.message,
            })),
      successCount: result.success_count ?? 0,
      skippedCount: result.skipped_count ?? 0,
      failedCount: result.failed_count ?? 0,
    };
    if (result.success) {
      emit('success');
    }
  } catch (error: any) {
    const message = error?.message || $t('application.importExport.importFailed');
    importLive.value = {
      status: 'failed',
      progress: importLive.value?.progress || 0,
      total: importLive.value?.total || 0,
      currentRef: '',
      logs: [
        ...(importLive.value?.logs || []),
        { ref: 'application', status: 'failed', message },
      ],
      successCount: importLive.value?.successCount || 0,
      skippedCount: importLive.value?.skippedCount || 0,
      failedCount: (importLive.value?.failedCount || 0) + 1,
    };
    importResult.value = {
      success: false,
      success_count: importLive.value.successCount,
      skipped_count: importLive.value.skippedCount,
      failed_count: importLive.value.failedCount,
      items: importLive.value.logs.map((log) => ({
        ref: log.ref,
        status: log.status === 'success' ? 'success' : log.status === 'failed' ? 'failed' : 'skipped',
        message: log.message || '',
      })),
    };
  } finally {
    importLoading.value = false;
  }
}

function handleBack() {
  if (step.value === 'preview') step.value = 'upload';
  else if (step.value === 'resolve') step.value = 'preview';
}

async function handleNext() {
  if (step.value === 'upload') {
    nextLoading.value = true;
    try {
      const valid = await validateTargetApplication();
      if (!valid) return;

      await refreshPreviewWithTarget();
      if (!preview.value?.can_import) {
        ElMessage.error($t('application.importExport.cannotImportMissingDeps'));
        return;
      }
      step.value = 'preview';
    } catch {
      ElMessage.error($t('application.importExport.previewFailed'));
    } finally {
      nextLoading.value = false;
    }
    return;
  }
  if (step.value === 'preview') {
    step.value = 'resolve';
    void loadExistingConnections();
    return;
  }
  if (step.value === 'resolve') {
    if (!validateFormTableTarget()) {
      return;
    }
    await handleImport();
  }
}
</script>

<template>
  <ZqDialog
    :model-value="modelValue"
    :title="dialogTitle"
    width="720px"
    :show-footer="step !== 'importing' || importFinished"
    :confirm-loading="nextLoading || importLoading"
    :confirm-text="
      step === 'resolve'
        ? $t('application.importExport.startImport')
        : $t('application.importExport.next')
    "
    :show-confirm-button="false"
    :close-on-press-escape="step !== 'importing' || importFinished"
    :before-close="handleBeforeClose"
    @update:model-value="handleVisibleChange"
    @cancel="handleClose"
  >
    <div class="mx-4" :class="step === 'importing' ? 'min-h-[420px]' : 'min-h-[280px]'">
      <!-- Upload + basic config -->
      <div v-if="step === 'upload'" class="space-y-4">
        <div v-loading="fileLoading" class="import-upload-wrap">
          <ElUpload
            v-if="!uploadFile"
            drag
            class="import-upload"
            :auto-upload="false"
            :show-file-list="false"
            accept=".zqapp,.zip"
            :on-change="(f: any) => f?.raw && handleFileChange(f.raw)"
          >
            <Upload class="text-muted-foreground mb-2 h-10 w-10" />
            <div class="text-sm">{{ $t('application.importExport.uploadHint') }}</div>
          </ElUpload>
          <div
            v-else
            class="border-border bg-secondary flex min-h-[118px] items-center justify-between rounded-lg border px-4 py-6"
          >
            <div class="flex min-w-0 items-center gap-2">
              <FileArchive class="text-primary h-5 w-5 shrink-0" />
              <span class="truncate text-sm font-medium">{{ uploadFile.name }}</span>
            </div>
            <ElButton text type="primary" @click="clearUploadFile">
              {{ $t('application.importExport.changeFile') }}
            </ElButton>
          </div>
        </div>

        <div class="grid grid-cols-2 gap-4">
          <div>
            <label class="mb-1 block text-sm">{{ $t('application.appCode') }}</label>
            <ElInput
              v-model="targetCode"
              :placeholder="$t('application.validation.codePattern')"
              :class="{ 'is-error': !!targetCodeError }"
            />
            <p v-if="targetCodeError" class="text-destructive mt-1 text-xs">
              {{ targetCodeError }}
            </p>
          </div>
          <div>
            <label class="mb-1 block text-sm">{{ $t('application.appName') }}</label>
            <ElInput
              v-model="targetName"
              :class="{ 'is-error': !!targetNameError }"
            />
            <p v-if="targetNameError" class="text-destructive mt-1 text-xs">
              {{ targetNameError }}
            </p>
          </div>
        </div>

        <ElAlert
          v-if="codePrefixPreview"
          :title="$t('application.importExport.createNewPrefixHint', { prefix: codePrefixPreview })"
          type="info"
          :closable="false"
        />
      </div>

      <!-- Preview -->
      <div v-else-if="step === 'preview' && preview" class="space-y-4">
        <ElAlert
          :title="$t('application.importExport.packageSummary', {
            name: preview.source_application.name,
            code: preview.source_application.code,
          })"
          type="info"
          :closable="false"
        />
        <ElAlert
          v-if="codePrefixPreview"
          :title="$t('application.importExport.createNewPrefixHint', { prefix: codePrefixPreview })"
          type="info"
          :closable="false"
        />
        <div class="grid grid-cols-3 gap-2 text-sm">
          <div
            v-for="(count, type) in preview.stats"
            :key="type"
            class="bg-secondary rounded px-3 py-2"
          >
            <span class="text-muted-foreground">{{ type }}: </span>
            <span class="font-medium">{{ count }}</span>
          </div>
        </div>
        <ElAlert
          v-if="targetCodeExists"
          :title="$t('application.importExport.targetCodeExistsWarning')"
          type="error"
          :closable="false"
          class="mb-2"
        />
        <ElAlert
          v-if="targetNameExists"
          :title="$t('application.importExport.targetNameExistsWarning')"
          type="error"
          :closable="false"
          class="mb-2"
        />
        <ElAlert
          v-if="!preview.can_import"
          :title="$t('application.importExport.cannotImportMissingDeps')"
          type="error"
          :closable="false"
          class="mb-2"
        />
        <div v-if="preview.missing_dependencies?.length">
          <div class="mb-2 text-sm font-medium">
            {{ $t('application.importExport.missingDependencies') }}
          </div>
          <ul class="text-muted-foreground list-disc space-y-1 pl-5 text-xs">
            <li v-for="(d, i) in preview.missing_dependencies" :key="i">
              {{ d.from || d.from_ref }} → {{ d.to || d.to_ref }}
            </li>
          </ul>
        </div>
        <div v-if="preview.conflicts.length">
          <div class="mb-2 text-sm font-medium">
            {{ $t('application.importExport.conflicts') }}
          </div>
          <p class="text-muted-foreground mb-2 text-xs">
            {{ $t('application.importExport.conflictsAfterPrefixHint') }}
          </p>
          <ElTable :data="preview.conflicts" size="small" max-height="160">
            <ElTableColumn prop="ref" :label="$t('application.importExport.colRef')" />
            <ElTableColumn prop="code" :label="$t('application.importExport.colCode')" />
          </ElTable>
        </div>
        <div v-if="preview.warnings.length">
          <div class="mb-2 text-sm font-medium">
            {{ $t('application.importExport.warnings') }}
          </div>
          <ul class="text-muted-foreground list-disc space-y-1 pl-5 text-xs">
            <li v-for="(w, i) in preview.warnings" :key="i">{{ w.message }}</li>
          </ul>
        </div>
      </div>

      <!-- Resolve -->
      <div v-else-if="step === 'resolve'" class="space-y-4">
        <ElAlert
          :title="$t('application.importExport.resolveSummary', {
            code: targetCode,
            name: targetName,
            mode: $t('application.importExport.modeCreateNew'),
          })"
          type="info"
          :closable="false"
        />
        <div class="space-y-3">
          <div>
            <div class="text-sm font-medium">
              {{ $t('application.importExport.formTableTarget') }}
            </div>
            <p class="text-muted-foreground mt-1 text-xs">
              {{
                formTargetIsOracleLike
                  ? $t('application.importExport.formTableTargetHintOracleLike')
                  : $t('application.importExport.formTableTargetHint')
              }}
            </p>
          </div>
          <div class="bg-secondary space-y-3 rounded-lg p-3">
            <div>
              <label class="text-muted-foreground mb-1.5 block text-xs">
                {{ $t('application.importExport.targetConnection') }}
              </label>
              <ElSelect
                v-model="formTargetDbConfig"
                filterable
                class="w-full"
                :placeholder="$t('application.importExport.targetConnectionPlaceholder')"
                @change="handleFormTargetConnectionChange"
              >
                <ElOption
                  v-for="conn in formDbConfigs"
                  :key="conn.db_name"
                  :label="`${conn.display_name || conn.name} (${conn.db_name})`"
                  :value="conn.db_name"
                />
              </ElSelect>
            </div>
            <div>
              <label class="text-muted-foreground mb-1.5 block text-xs">
                {{
                  formTargetIsOracleLike
                    ? $t('application.importExport.targetInstanceName')
                    : $t('application.importExport.targetDatabase')
                }}
              </label>
              <ElInput
                v-if="formTargetIsOracleLike"
                :model-value="formTargetInstanceName"
                disabled
              />
              <ElSelect
                v-else-if="formTargetSupportsDatabaseCatalog"
                v-model="formTargetDatabase"
                filterable
                clearable
                allow-create
                default-first-option
                class="w-full"
                :loading="databaseOptionsLoading"
                :placeholder="$t('application.importExport.targetDatabasePlaceholder')"
                @change="handleFormTargetDatabaseChange"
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
                v-model="formTargetDatabase"
                :placeholder="$t('application.importExport.targetDatabaseInputPlaceholder')"
              />
              <div class="text-muted-foreground mt-1 text-xs">
                {{
                  formTargetIsOracleLike
                    ? formTargetDbType === 'dameng'
                      ? $t('application.importExport.targetInstanceHintDameng')
                      : $t('application.importExport.targetInstanceHintOracle')
                    : formTargetSupportsDatabaseCatalog
                      ? $t('application.importExport.targetDatabaseHintCatalog')
                      : $t('application.importExport.targetDatabaseHint')
                }}
              </div>
            </div>
            <div v-if="formTargetRequiresSchema">
              <label class="text-muted-foreground mb-1.5 block text-xs">
                {{ $t('application.importExport.targetSchema') }}
              </label>
              <ElSelect
                v-model="formTargetSchema"
                filterable
                clearable
                allow-create
                default-first-option
                class="w-full"
                :loading="schemaOptionsLoading"
                :placeholder="$t('application.importExport.targetSchemaPlaceholder')"
              >
                <ElOption
                  v-for="schema in schemaOptions"
                  :key="schema.name"
                  :label="schema.name"
                  :value="schema.name"
                />
              </ElSelect>
              <div class="text-muted-foreground mt-1 text-xs">
                {{ $t('application.importExport.targetSchemaHintCreateNew') }}
              </div>
            </div>
          </div>
        </div>
        <div
          v-if="preview?.database_connections?.length"
          class="space-y-3"
        >
          <div>
            <div class="text-sm font-medium">
              {{ $t('application.importExport.connectionMap') }}
            </div>
            <p class="text-muted-foreground mt-1 text-xs">
              {{ $t('application.importExport.connectionMapHint') }}
            </p>
          </div>
          <div
            v-for="conn in preview.database_connections"
            :key="conn.code"
            class="flex flex-col gap-2 sm:flex-row sm:items-center"
          >
            <div class="flex w-full shrink-0 flex-col gap-0.5 sm:w-36">
              <span class="truncate text-sm" :title="conn.code">{{ conn.code }}</span>
              <span class="text-muted-foreground text-xs">
                {{
                  conn.in_package
                    ? $t('application.importExport.connectionFromPackage')
                    : $t('application.importExport.connectionReferenced')
                }}
              </span>
            </div>
            <div class="min-w-0 w-full flex-1">
              <ElSelect
                v-model="connectionMap[conn.code]"
                class="w-full"
                filterable
                :placeholder="
                  conn.in_package
                    ? undefined
                    : $t('application.importExport.connectionMapExistingPlaceholder')
                "
              >
                <ElOption
                  v-if="conn.in_package"
                  :value="CREATE_CONNECTION_VALUE"
                  :label="$t('application.importExport.createNewConnection')"
                />
                <ElOption
                  v-for="existing in existingConnections"
                  :key="existing.code"
                  :value="existing.code"
                  :label="`${existing.name} (${existing.code})`"
                />
              </ElSelect>
            </div>
            <ElInput
              v-if="isCreateConnectionChoice(conn.code)"
              v-model="connectionPasswords[conn.code]"
              type="password"
              show-password
              :placeholder="$t('application.importExport.passwordPlaceholder')"
              class="w-full shrink-0 sm:w-44"
            />
          </div>
        </div>
        <div class="flex flex-wrap gap-6">
          <div class="flex items-center gap-2">
            <ElSwitch v-model="publishAfterImport" />
            <span class="text-sm">{{ $t('application.importExport.publishAfterImport') }}</span>
          </div>
        </div>
      </div>

      <!-- Importing -->
      <div v-else-if="step === 'importing'" class="space-y-4 py-2">
        <ElAlert
          v-if="importFinished && importResult?.success"
          type="success"
          :title="
            $t('application.importExport.importSuccess', {
              code: importResult.imported_application_code || targetCode.trim(),
            })
          "
          :closable="false"
          show-icon
        />
        <ElAlert
          v-else-if="importFinished && importResult?.rolled_back"
          type="error"
          :title="
            importResult.rollback_message
              || $t('application.importExport.importFailedRolledBack')
          "
          :closable="false"
          show-icon
        />
        <ElAlert
          v-else-if="importFinished && importResult && isHardImportFailure(importResult)"
          type="error"
          :title="$t('application.importExport.importFailed')"
          :closable="false"
          show-icon
        />
        <ElAlert
          v-else-if="importFinished && importResult"
          type="warning"
          :title="$t('application.importExport.importPartial')"
          :closable="false"
          show-icon
        />
        <ElAlert
          v-else-if="importFinished"
          type="error"
          :title="$t('application.importExport.importFailed')"
          :closable="false"
          show-icon
        />

        <div class="space-y-3">
          <div class="flex items-center gap-2">
            <LoaderCircle
              v-if="isImportRunning"
              class="text-primary h-5 w-5 shrink-0 animate-spin"
            />
            <CheckCircle
              v-else-if="importResult?.success"
              class="h-5 w-5 shrink-0 text-green-500"
            />
            <XCircle
              v-else-if="importFinished"
              class="text-destructive h-5 w-5 shrink-0"
            />
            <p class="text-sm font-medium">{{ importingStatusText }}</p>
          </div>
          <ElProgress
            :percentage="importProgressPercent"
            :stroke-width="14"
            :status="
              importFinished
                ? importResult?.success
                  ? 'success'
                  : 'exception'
                : undefined
            "
            striped
            striped-flow
            :duration="isImportRunning ? 10 : 0"
          />
          <div
            v-if="importLive && importLive.total > 0"
            class="text-muted-foreground flex flex-wrap items-center gap-3 text-xs"
          >
            <span>{{
              $t('application.importExport.importingProgress', {
                current: importLive.progress,
                total: importLive.total,
              })
            }}</span>
            <ElTag size="small" type="success">
              {{ $t('application.importExport.successCount', { n: importLive.successCount }) }}
            </ElTag>
            <ElTag size="small" type="info">
              {{ $t('application.importExport.skippedCount', { n: importLive.skippedCount }) }}
            </ElTag>
            <ElTag size="small" type="danger">
              {{ $t('application.importExport.failedCount', { n: importLive.failedCount }) }}
            </ElTag>
          </div>
        </div>

        <div>
          <div class="mb-2 text-sm font-medium">
            {{ $t('application.importExport.importingLogTitle') }}
          </div>
          <div
            ref="importLogRef"
            class="border-border bg-secondary max-h-64 space-y-1 overflow-y-auto rounded-lg border p-3"
          >
            <div
              v-if="!displayImportLogs.length"
              class="text-muted-foreground py-6 text-center text-xs"
            >
              {{ $t('application.importExport.importingWaiting') }}
            </div>
            <div
              v-for="(log, index) in displayImportLogs"
              :key="`${log.ref}-${log.status}-${log.ts || index}`"
              class="flex items-start gap-2 rounded px-2 py-1.5 text-xs"
              :class="{
                'bg-primary/5': log.status === 'running',
                'bg-destructive/5': log.status === 'failed',
              }"
            >
              <LoaderCircle
                v-if="log.status === 'running'"
                class="text-primary mt-0.5 h-3.5 w-3.5 shrink-0 animate-spin"
              />
              <CheckCircle
                v-else-if="log.status === 'success'"
                class="mt-0.5 h-3.5 w-3.5 shrink-0 text-green-500"
              />
              <XCircle
                v-else-if="log.status === 'failed'"
                class="text-destructive mt-0.5 h-3.5 w-3.5 shrink-0"
              />
              <span
                v-else
                class="bg-muted-foreground mt-1 h-2 w-2 shrink-0 rounded-full"
              />
              <div class="min-w-0 flex-1">
                <div class="flex flex-wrap items-center gap-x-2 gap-y-0.5">
                  <span class="font-mono font-medium">{{ log.ref }}</span>
                  <ElTag
                    size="small"
                    :type="
                      log.status === 'success'
                        ? 'success'
                        : log.status === 'failed'
                          ? 'danger'
                          : log.status === 'skipped'
                            ? 'info'
                            : 'primary'
                    "
                  >
                    {{ logStatusLabel(log.status) }}
                  </ElTag>
                </div>
                <p v-if="log.message" class="text-muted-foreground mt-0.5 break-all">
                  {{ log.message }}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <template v-if="importFinished" #footer>
      <div class="flex w-full justify-end gap-2">
        <ElButton
          v-if="
            importResult?.imported_application_id
              && !importResult.success
              && !importResult.rolled_back
          "
          type="danger"
          plain
          :loading="rollbackLoading"
          @click="handleRollback"
        >
          {{ $t('application.importExport.rollbackImport') }}
        </ElButton>
        <ElButton
          v-if="importResult?.imported_application_code && !importResult.rolled_back"
          type="primary"
          @click="openDevMode(importResult.imported_application_code)"
        >
          {{ $t('application.importExport.openDevMode') }}
        </ElButton>
        <ElButton @click="handleClose">
          {{ $t('application.importExport.importDone') }}
        </ElButton>
      </div>
    </template>

    <template
      v-else-if="step === 'upload' || step === 'preview' || step === 'resolve'"
      #footer
    >
      <div class="flex w-full justify-between">
        <ElButton v-if="step !== 'upload'" @click="handleBack">
          {{ $t('application.importExport.back') }}
        </ElButton>
        <span v-else />

        <div class="flex gap-2">
          <ElButton @click="handleClose">{{ $t('application.cancel') }}</ElButton>
          <ElButton
            type="primary"
            :loading="nextLoading || importLoading"
            :disabled="!canGoNext || nextLoading"
            @click="handleNext"
          >
            {{
              step === 'resolve'
                ? $t('application.importExport.startImport')
                : $t('application.importExport.next')
            }}
          </ElButton>
        </div>
      </div>
    </template>
  </ZqDialog>
</template>

<style scoped>
.import-upload-wrap :deep(.el-upload) {
  display: block;
  width: 100%;
}

.import-upload-wrap :deep(.el-upload-dragger) {
  display: flex;
  min-height: 118px;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px 16px;
}
</style>
