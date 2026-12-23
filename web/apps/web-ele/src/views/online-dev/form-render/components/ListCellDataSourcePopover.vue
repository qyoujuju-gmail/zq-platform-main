<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
/**
 * 列表单元格数据源 Popover / Dialog（懒加载）
 * 按数据源返回类型（list / paged / chart-table / object / value / tree）统一解析后渲染
 */
import { computed, ref, watch } from 'vue';

import { ChevronDown, ChevronRight } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElEmpty,
  ElPopover,
  ElScrollbar,
  ElSkeleton,
  ElTable,
  ElTableColumn,
} from 'element-plus';

import { executeDataSourceGetApi } from '#/api/core/data-source';
import { buildRuntimeDataSourceParams } from '#/components/form-design/utils/table-selector-field-probe';
import { ZqDesc, ZqDescItem } from '#/components/zq-desc';

import type { ListCellPopoverConfig } from '#/views/online-dev/form-manager/types/list-column';
import { normalizeListCellPopoverConfig } from '#/views/online-dev/form-manager/types/list-column';
import {
  arePopoverFieldDepsReady,
  inferPopoverDisplayMode,
  parsePopoverExecuteResult,
  type PopoverFieldOption,
  type PopoverParsedResult,
  type PopoverResultKind,
} from '#/views/online-dev/form-manager/utils/list-cell-popover';

const props = defineProps<{
  rowData: Record<string, any>;
  config: ListCellPopoverConfig | Record<string, any>;
}>();

const MAX_TABLE_ROWS = 20;

const loading = ref(false);
const errorMessage = ref('');
const rows = ref<Record<string, any>[]>([]);
const parsedFields = ref<PopoverFieldOption[]>([]);
const resultKind = ref<PopoverResultKind>('unknown');
const scalarValue = ref<string | number | boolean | null | undefined>(
  undefined,
);
const resultTotal = ref<number | undefined>(undefined);
const cacheKey = ref('');
const depsNotReady = ref(false);
const loadSeq = ref(0);
const overlayVisible = ref(false);

const normalized = computed(() =>
  normalizeListCellPopoverConfig(props.config as ListCellPopoverConfig),
);

const isDialogMode = computed(
  () => normalized.value.overlayMode === 'dialog',
);

const trigger = computed(() => {
  // 对话框模式仅支持点击打开
  if (isDialogMode.value) return 'click';
  return normalized.value.trigger === 'hover' ? 'hover' : 'click';
});

const showArrow = computed(() => normalized.value.showArrow !== false);

const overlayWidth = computed(() => {
  const configured = normalized.value.width || 360;
  if (isDialogMode.value) {
    // 对话框默认更宽一些，至少 480
    const dialogWidth = Math.max(configured, 480);
    if (typeof window === 'undefined') return dialogWidth;
    const maxByViewport = Math.max(320, window.innerWidth - 48);
    return Math.min(dialogWidth, maxByViewport);
  }
  if (typeof window === 'undefined') return configured;
  const maxByViewport = Math.max(280, window.innerWidth - 48);
  return Math.min(configured, maxByViewport);
});

const contentMinHeight = computed(() => {
  const minH = normalized.value.minHeight || 80;
  const maxH = normalized.value.maxHeight || 420;
  return `${Math.min(minH, maxH)}px`;
});

const contentMaxHeight = computed(() => {
  const maxH = normalized.value.maxHeight || 420;
  if (typeof window === 'undefined') return `${maxH}px`;
  const ratio = isDialogMode.value ? 0.7 : 0.6;
  const viewportCap = Math.max(120, Math.floor(window.innerHeight * ratio));
  return `${Math.min(maxH, viewportCap)}px`;
});

const contentMaxHeightNumber = computed(() => {
  const parsed = Number.parseInt(contentMaxHeight.value, 10);
  return Number.isFinite(parsed) ? parsed : 420;
});

const descColumns = computed(() => {
  const n = Number(normalized.value.descColumns);
  if (!Number.isFinite(n)) return 1;
  return Math.min(3, Math.max(1, Math.floor(n)));
});

const placement = computed(
  () => (normalized.value.placement as any) || 'bottom-start',
);

const dialogTitle = computed(
  () =>
    titleText.value ||
    $t('form-manager.listDesign.cellPopoverDialogTitle'),
);

/** 仅跟踪会影响请求结果的签名，避免表格行对象引用变化导致误清空缓存 */
const requestSignature = computed(() => {
  const params = normalized.value.dataSourceParams || [];
  const fieldParts = params
    .filter((p) => p.valueSource === 'field' && p.sourceField)
    .map(
      (p) =>
        `${p.name}:${String(props.rowData?.[p.sourceField!] ?? '')}`,
    );
  const fixedParts = params
    .filter((p) => p.valueSource === 'fixed')
    .map((p) => `${p.name}:${String(p.fixedValue ?? p.default ?? '')}`);
  return [
    normalized.value.dataSourceCode || '',
    fieldParts.join('|'),
    fixedParts.join('|'),
  ].join('::');
});

function formatCellText(value: unknown): string {
  if (value === null || value === undefined || value === '') return '-';
  if (typeof value === 'object') {
    try {
      return JSON.stringify(value);
    } catch {
      return String(value);
    }
  }
  return String(value);
}

function applyParsed(parsed: PopoverParsedResult) {
  rows.value = parsed.rows;
  parsedFields.value = parsed.fields;
  resultKind.value = parsed.kind;
  scalarValue.value = parsed.scalar;
  resultTotal.value = parsed.total;
}

function resolveDisplayFields(sampleRow?: Record<string, any>) {
  const configured = normalized.value.displayFields || [];
  if (configured.length > 0) {
    const labelMap = new Map(
      parsedFields.value.map((f) => [f.field, f.label]),
    );
    return configured.map((f) => ({
      field: f.field,
      label: f.label || labelMap.get(f.field) || f.field,
    }));
  }

  if (parsedFields.value.length > 0) {
    return parsedFields.value;
  }

  if (!sampleRow) return [];
  const scalarFields = Object.keys(sampleRow).filter((key) => {
    const val = sampleRow[key];
    return (
      val === null || ['string', 'number', 'boolean'].includes(typeof val)
    );
  });
  const keys = scalarFields.length > 0 ? scalarFields : Object.keys(sampleRow);
  return keys.map((field) => ({ field, label: field }));
}

const resolvedMode = computed(() =>
  inferPopoverDisplayMode(
    {
      kind: resultKind.value,
      rows: rows.value,
      fields: parsedFields.value,
      scalar: scalarValue.value,
      total: resultTotal.value,
    },
    normalized.value.displayMode || 'auto',
  ),
);

const titleText = computed(() => {
  const field = normalized.value.titleField;
  if (!field) return '';
  const row = rows.value[0];
  if (!row) return '';
  return formatCellText(row[field]);
});

const descriptionFields = computed(() =>
  resolveDisplayFields(rows.value[0]),
);

const tableFields = computed(() =>
  resolveDisplayFields(rows.value[0] || rows.value.find(Boolean)),
);

const tableRows = computed(() => rows.value.slice(0, MAX_TABLE_ROWS));

const hasContent = computed(() => {
  if (resolvedMode.value === 'value') {
    // null / '' / 0 / false 均视为有结果，由 formatCellText 展示
    return scalarValue.value !== undefined;
  }
  return rows.value.length > 0;
});

/** 分页总数提示，或 list/chart-table 等截断提示 */
const showRowLimitHint = computed(() => {
  if (resultKind.value === 'paged') {
    const total = resultTotal.value;
    return typeof total === 'number' && total > tableRows.value.length;
  }
  return rows.value.length > tableRows.value.length;
});

const rowLimitHintText = computed(() => {
  if (resultKind.value === 'paged' && typeof resultTotal.value === 'number') {
    return $t('form-manager.listDesign.cellPopoverTotalHint', [
      resultTotal.value,
      tableRows.value.length,
    ]);
  }
  return $t('form-manager.listDesign.cellPopoverTruncatedHint', [
    rows.value.length,
    tableRows.value.length,
  ]);
});

function buildCacheKey(params: Record<string, any>) {
  return `${normalized.value.dataSourceCode}::${JSON.stringify(params)}`;
}

function resetLoadState() {
  loadSeq.value += 1;
  cacheKey.value = '';
  rows.value = [];
  parsedFields.value = [];
  resultKind.value = 'unknown';
  scalarValue.value = undefined;
  resultTotal.value = undefined;
  errorMessage.value = '';
  depsNotReady.value = false;
  loading.value = false;
}

async function loadData() {
  const code = String(normalized.value.dataSourceCode || '').trim();
  if (!code) {
    rows.value = [];
    errorMessage.value = $t('form-manager.listDesign.cellPopoverLoadFailed');
    return;
  }

  const ready = arePopoverFieldDepsReady(
    normalized.value.dataSourceParams,
    props.rowData || {},
  );
  depsNotReady.value = !ready;
  if (!ready) {
    rows.value = [];
    parsedFields.value = [];
    resultKind.value = 'unknown';
    scalarValue.value = undefined;
    resultTotal.value = undefined;
    errorMessage.value = '';
    return;
  }

  const params = buildRuntimeDataSourceParams(
    normalized.value.dataSourceParams,
    props.rowData || {},
  );
  const key = buildCacheKey(params);
  if (cacheKey.value === key) {
    return;
  }

  const seq = ++loadSeq.value;
  loading.value = true;
  errorMessage.value = '';
  try {
    const raw = await executeDataSourceGetApi(code, params);
    if (seq !== loadSeq.value) return;
    applyParsed(
      parsePopoverExecuteResult(raw, {
        preferredKind: normalized.value.resultType || undefined,
      }),
    );
    cacheKey.value = key;
  } catch (error: any) {
    if (seq !== loadSeq.value) return;
    console.error(error);
    rows.value = [];
    parsedFields.value = [];
    resultKind.value = 'unknown';
    scalarValue.value = undefined;
    resultTotal.value = undefined;
    errorMessage.value =
      error?.message || $t('form-manager.listDesign.cellPopoverLoadFailed');
    // 失败不写缓存，下次打开可重试
    cacheKey.value = '';
  } finally {
    if (seq === loadSeq.value) {
      loading.value = false;
    }
  }
}

function handleOverlayShow() {
  overlayVisible.value = true;
  void loadData();
}

function handleOverlayHide() {
  overlayVisible.value = false;
}

function openDialog() {
  overlayVisible.value = true;
  void loadData();
}

watch(requestSignature, (next, prev) => {
  if (next === prev) return;
  overlayVisible.value = false;
  resetLoadState();
});
</script>

<template>
  <!-- Dialog 模式：ZqDialog -->
  <template v-if="isDialogMode">
    <span
      class="list-cell-ds-popover-trigger inline-flex max-w-full cursor-pointer items-center gap-0.5"
      @click.stop="openDialog"
    >
      <span class="min-w-0 max-w-full overflow-hidden">
        <slot />
      </span>
      <component
        :is="overlayVisible ? ChevronDown : ChevronRight"
        v-if="showArrow"
        class="list-cell-ds-popover-arrow shrink-0 text-[var(--el-text-color-secondary)]"
      />
    </span>

    <ZqDialog
      v-model="overlayVisible"
      :title="dialogTitle"
      :width="overlayWidth"
      :max-height="contentMaxHeightNumber"
      :loading="loading"
      :show-confirm-button="false"
      :show-cancel-button="true"
      :cancel-text="$t('common.close')"
      destroy-on-close
      @open="handleOverlayShow"
      @close="handleOverlayHide"
    >
      <div
        class="list-cell-ds-popover-body"
        :style="{ minHeight: contentMinHeight }"
      >
        <div
          v-if="depsNotReady"
          class="text-muted-foreground py-4 text-center text-xs"
        >
          {{ $t('form-manager.listDesign.cellPopoverDepsNotReady') }}
        </div>

        <div
          v-else-if="errorMessage"
          class="py-4 text-center text-xs text-[var(--el-color-danger)]"
        >
          {{ errorMessage }}
        </div>

        <ElEmpty
          v-else-if="!loading && !hasContent"
          :description="$t('form-manager.listDesign.cellPopoverEmpty')"
          :image-size="48"
        />

        <template v-else-if="!loading">
          <div
            v-if="titleText && titleText !== dialogTitle"
            class="list-cell-ds-popover-title mb-2 truncate text-sm font-medium text-[var(--el-text-color-primary)]"
            :title="titleText"
          >
            {{ titleText }}
          </div>

          <div
            v-if="resolvedMode === 'value'"
            class="list-cell-ds-popover-value list-cell-ds-popover-scalar px-1 py-2 text-sm"
          >
            {{ formatCellText(scalarValue) }}
          </div>

          <template
            v-else-if="
              resolvedMode === 'descriptions' && descriptionFields.length > 0
            "
          >
            <ZqDesc :column="descColumns" class="list-cell-ds-popover-desc">
              <ZqDescItem
                v-for="field in descriptionFields"
                :key="field.field"
                :label="field.label"
                :span="1"
              >
                <span class="list-cell-ds-popover-value">{{
                  formatCellText(rows[0]?.[field.field])
                }}</span>
              </ZqDescItem>
            </ZqDesc>
          </template>

          <template v-else-if="resolvedMode === 'table' && tableFields.length > 0">
            <div class="list-cell-ds-popover-table-wrap">
              <ElTable
                :data="tableRows"
                size="small"
                border
                stripe
                class="w-full"
              >
                <ElTableColumn
                  v-for="field in tableFields"
                  :key="field.field"
                  :prop="field.field"
                  :label="field.label"
                  min-width="90"
                  show-overflow-tooltip
                >
                  <template #default="{ row }">
                    <span class="list-cell-ds-popover-value">{{
                      formatCellText(row?.[field.field])
                    }}</span>
                  </template>
                </ElTableColumn>
              </ElTable>
            </div>
            <div
              v-if="showRowLimitHint"
              class="text-muted-foreground mt-1.5 px-0.5 text-[11px]"
            >
              {{ rowLimitHintText }}
            </div>
          </template>

          <ElEmpty
            v-else
            :description="$t('form-manager.listDesign.cellPopoverEmpty')"
            :image-size="48"
          />
        </template>
      </div>
    </ZqDialog>
  </template>

  <!-- Popover 模式（默认） -->
  <ElPopover
    v-else
    :placement="placement"
    :width="overlayWidth"
    :trigger="trigger"
    :show-after="trigger === 'hover' ? 200 : 0"
    teleported
    popper-class="list-cell-ds-popover-popper"
    @show="handleOverlayShow"
    @hide="handleOverlayHide"
  >
    <template #reference>
      <span
        class="list-cell-ds-popover-trigger inline-flex max-w-full cursor-pointer items-center gap-0.5"
      >
        <span class="min-w-0 max-w-full overflow-hidden">
          <slot />
        </span>
        <component
          :is="overlayVisible ? ChevronDown : ChevronRight"
          v-if="showArrow"
          class="list-cell-ds-popover-arrow shrink-0 text-[var(--el-text-color-secondary)]"
        />
      </span>
    </template>

    <div
      class="list-cell-ds-popover-body"
      :style="{ minHeight: contentMinHeight }"
    >
      <ElSkeleton v-if="loading" animated :rows="4" />

      <div
        v-else-if="depsNotReady"
        class="text-muted-foreground py-4 text-center text-xs"
      >
        {{ $t('form-manager.listDesign.cellPopoverDepsNotReady') }}
      </div>

      <div
        v-else-if="errorMessage"
        class="py-4 text-center text-xs text-[var(--el-color-danger)]"
      >
        {{ errorMessage }}
      </div>

      <ElEmpty
        v-else-if="!hasContent"
        :description="$t('form-manager.listDesign.cellPopoverEmpty')"
        :image-size="48"
      />

      <template v-else>
        <div
          v-if="titleText"
          class="list-cell-ds-popover-title mb-2 truncate text-sm font-medium text-[var(--el-text-color-primary)]"
          :title="titleText"
        >
          {{ titleText }}
        </div>

        <div
          v-if="resolvedMode === 'value'"
          class="list-cell-ds-popover-value list-cell-ds-popover-scalar px-1 py-2 text-sm"
        >
          {{ formatCellText(scalarValue) }}
        </div>

        <ElScrollbar
          v-else-if="resolvedMode === 'descriptions' && descriptionFields.length > 0"
          class="list-cell-ds-popover-scroll"
          :max-height="contentMaxHeight"
        >
          <ZqDesc :column="descColumns" class="list-cell-ds-popover-desc">
            <ZqDescItem
              v-for="field in descriptionFields"
              :key="field.field"
              :label="field.label"
              :span="1"
            >
              <span class="list-cell-ds-popover-value">{{
                formatCellText(rows[0]?.[field.field])
              }}</span>
            </ZqDescItem>
          </ZqDesc>
        </ElScrollbar>

        <ElScrollbar
          v-else-if="resolvedMode === 'table' && tableFields.length > 0"
          class="list-cell-ds-popover-scroll"
          :max-height="contentMaxHeight"
        >
          <div class="list-cell-ds-popover-table-wrap">
            <ElTable
              :data="tableRows"
              size="small"
              border
              stripe
              class="w-full"
            >
              <ElTableColumn
                v-for="field in tableFields"
                :key="field.field"
                :prop="field.field"
                :label="field.label"
                min-width="90"
                show-overflow-tooltip
              >
                <template #default="{ row }">
                  <span class="list-cell-ds-popover-value">{{
                    formatCellText(row?.[field.field])
                  }}</span>
                </template>
              </ElTableColumn>
            </ElTable>
          </div>
          <div
            v-if="showRowLimitHint"
            class="text-muted-foreground mt-1.5 px-0.5 text-[11px]"
          >
            {{ rowLimitHintText }}
          </div>
        </ElScrollbar>

        <ElEmpty
          v-else
          :description="$t('form-manager.listDesign.cellPopoverEmpty')"
          :image-size="48"
        />
      </template>
    </div>
  </ElPopover>
</template>

<style scoped>
.list-cell-ds-popover-body {
  box-sizing: border-box;
  width: 100%;
  max-width: 100%;
  overflow: hidden;
}

.list-cell-ds-popover-scroll {
  width: 100%;
  max-width: 100%;
}

.list-cell-ds-popover-table-wrap {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
}

.list-cell-ds-popover-value {
  display: inline-block;
  max-width: 100%;
  word-break: break-word;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.list-cell-ds-popover-scalar {
  display: block;
  line-height: 1.5;
}

.list-cell-ds-popover-arrow {
  width: 12px;
  height: 12px;
  font-size: 12px;
  line-height: 1;
}

.list-cell-ds-popover-desc :deep(.zq-desc__label) {
  width: 96px;
  padding: 8px 10px;
  font-size: 12px;
}

.list-cell-ds-popover-desc :deep(.zq-desc__content) {
  padding: 8px 10px;
  font-size: 12px;
  word-break: break-word;
  overflow-wrap: anywhere;
}
</style>

<style>
/* popper 挂载到 body，需非 scoped */
.list-cell-ds-popover-popper.el-popover {
  box-sizing: border-box;
  max-width: min(90vw, 720px);
  padding: 10px;
  overflow: hidden;
}

.list-cell-ds-popover-popper .el-popover__title {
  margin: 0;
}
</style>
