<script lang="ts" setup>
/**
 * 数据源视图表格列（支持多级表头递归）
 */
import { Copy } from '@vben/icons';

import { $t } from '@vben/locales';

import { ElButton, ElTableColumn, ElTag, ElTooltip } from 'element-plus';

import { isListColumnGroup } from '#/views/online-dev/form-manager/types/list-column';

import ListCellDataSourcePopover from './ListCellDataSourcePopover.vue';

defineOptions({ name: 'DataSourceTableColumns' });

defineProps<{
  columns: any[];
  formatCellValue: (
    value: any,
    formatter?: string,
    prefix?: string,
    suffix?: string,
  ) => string;
  onCopy: (text: string) => void;
}>();

function hasCellPopover(col: any) {
  return !!(col?.cellPopover?.enabled && col?.cellPopover?.dataSourceCode);
}
</script>

<template>
  <template v-for="col in columns" :key="col.id || col.field || col.label">
    <ElTableColumn
      v-if="isListColumnGroup(col)"
      :label="col.label"
      :align="col.align || col.headerAlign || 'center'"
    >
      <DataSourceTableColumns
        :columns="col.children || []"
        :format-cell-value="formatCellValue"
        :on-copy="onCopy"
      />
    </ElTableColumn>

    <ElTableColumn
      v-else
      :prop="col.field"
      :label="col.label"
      :width="col.width || undefined"
      :min-width="col.minWidth || undefined"
      :align="col.align || 'left'"
      :fixed="col.fixed || false"
      :sortable="col.sortable ? 'custom' : false"
      :show-overflow-tooltip="col.showOverflowTooltip !== false"
    >
      <template #default="{ row }">
        <div
          class="group/copy-cell flex min-w-0 items-center gap-1"
          :class="{ 'min-w-0': col.copyable }"
        >
          <div class="min-w-0 flex-1">
            <ListCellDataSourcePopover
              v-if="hasCellPopover(col)"
              :row-data="row || {}"
              :config="col.cellPopover"
            >
              <ElTag
                v-if="col.showAsTag"
                size="small"
                :effect="col.tagEffect || 'light'"
                :round="!!col.tagRound"
              >
                {{
                  formatCellValue(
                    row?.[col.field],
                    col.formatter,
                    col.prefix,
                    col.suffix,
                  )
                }}
              </ElTag>
              <span v-else :class="col.ellipsis ? 'truncate' : ''">
                {{
                  formatCellValue(
                    row?.[col.field],
                    col.formatter,
                    col.prefix,
                    col.suffix,
                  )
                }}
              </span>
            </ListCellDataSourcePopover>
            <template v-else>
              <ElTag
                v-if="col.showAsTag"
                size="small"
                :effect="col.tagEffect || 'light'"
                :round="!!col.tagRound"
              >
                {{
                  formatCellValue(
                    row?.[col.field],
                    col.formatter,
                    col.prefix,
                    col.suffix,
                  )
                }}
              </ElTag>
              <span v-else :class="col.ellipsis ? 'truncate' : ''">
                {{
                  formatCellValue(
                    row?.[col.field],
                    col.formatter,
                    col.prefix,
                    col.suffix,
                  )
                }}
              </span>
            </template>
          </div>
          <ElTooltip
            v-if="col.copyable"
            :content="$t('common.copy')"
            placement="top"
          >
            <ElButton
              link
              size="small"
              class="copy-cell-action shrink-0 opacity-70 transition-opacity hover:opacity-100 md:opacity-0 md:group-hover/copy-cell:opacity-100"
              @click.stop="
                onCopy(
                  formatCellValue(
                    row?.[col.field],
                    col.formatter,
                    col.prefix,
                    col.suffix,
                  ),
                )
              "
            >
              <Copy class="size-3.5" />
            </ElButton>
          </ElTooltip>
        </div>
      </template>
    </ElTableColumn>
  </template>
</template>
