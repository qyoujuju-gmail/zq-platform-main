<script lang="ts" setup>
import { computed, inject } from 'vue';

import { ListFilter } from '@vben/icons';
import { $t } from '@vben/locales';

import { Filter, Search } from '@element-plus/icons-vue';
import {
  ElButton,
  ElCascader,
  ElCheckbox,
  ElDatePicker,
  ElIcon,
  ElInput,
  ElPopover,
  ElScrollbar,
  ElSkeletonItem,
  ElTableColumn,
} from 'element-plus';

import { DeptSelector } from '../zq-form/dept-selector';
import { FormSelector } from '../zq-form/form-selector';
import { PostSelector } from '../zq-form/post-selector';
import { TableSelector } from '../zq-form/table-selector';
import { UserSelector } from '../zq-form/user-selector';
import { isZqColumnGroup } from '#/utils/list-column-tree';

import { ZQ_TABLE_COLUMN_CTX } from './zq-table-column-ctx';

defineOptions({ name: 'ZqTableColumn' });

const props = defineProps<{
  col: any;
}>();

const ctx = inject(ZQ_TABLE_COLUMN_CTX)!;

const isGroup = computed(() => isZqColumnGroup(props.col));

const leafProp = computed(
  () => props.col.prop || props.col.key || props.col.dataKey,
);

const leafBind = computed(() => {
  const { col } = props;
  const {
    cellRenderer: _cellRenderer,
    slotName: _slotName,
    children: _children,
    title: _title,
    key: _key,
    dataKey: _dataKey,
    ...rest
  } = col;
  return rest;
});
</script>

<template>
  <!-- 分组列：递归子列 -->
  <ElTableColumn
    v-if="isGroup"
    :label="col.label || col.title"
    :align="col.headerAlign || col.align || 'center'"
    :header-align="col.headerAlign || col.align || 'center'"
  >
    <ZqTableColumn
      v-for="child in col.children"
      :key="child.prop || child.key || child.dataKey || child.label"
      :col="child"
    />
  </ElTableColumn>

  <!-- 叶子列 -->
  <ElTableColumn v-else v-bind="leafBind">
    <template v-if="!col.type && col.filterable" #header>
      <div class="zq-table-header-cell" @click.stop>
        <span class="zq-table-header-label">{{ col.label }}</span>
        <ElIcon
          :ref="(el: any) => ctx.setFilterIconRef(leafProp, el)"
          class="zq-filter-icon"
          :class="{ 'text-primary': ctx.hasActiveFilter(leafProp) }"
          @click.stop="ctx.handleFilterIconClick(leafProp, col)"
        >
          <ListFilter v-if="ctx.hasActiveFilter(leafProp)" />
          <Filter v-else />
        </ElIcon>
        <ElPopover
          :visible="ctx.filterPopoverVisible[leafProp]"
          placement="bottom"
          :width="280"
          trigger="click"
          virtual-triggering
          :virtual-ref="ctx.filterIconRefs[leafProp]"
          :teleported="true"
          popper-class="zq-filter-popover-wrapper"
        >
          <div class="zq-filter-popover">
            <template
              v-if="
                ctx.activeFilterComponentType &&
                ctx.isDialogFilterComponent(ctx.activeFilterComponentType)
              "
            >
              <div class="mb-2">
                <UserSelector
                  v-if="
                    ctx.activeFilterComponentType === 'user-select' ||
                    ctx.activeFilterComponentType === 'user-selector'
                  "
                  :model-value="ctx.tempFilterValues"
                  multiple
                  :placeholder="$t('common.select')"
                  @change="ctx.handleSelectorFilterChange"
                />
                <DeptSelector
                  v-else-if="
                    ctx.activeFilterComponentType === 'dept-select' ||
                    ctx.activeFilterComponentType === 'dept-selector' ||
                    ctx.activeFilterComponentType === 'department-selector'
                  "
                  :model-value="ctx.tempFilterValues"
                  multiple
                  :placeholder="$t('common.select')"
                  @change="ctx.handleSelectorFilterChange"
                />
                <PostSelector
                  v-else-if="
                    ctx.activeFilterComponentType === 'post-select' ||
                    ctx.activeFilterComponentType === 'post-selector' ||
                    ctx.activeFilterComponentType === 'position-selector'
                  "
                  :model-value="ctx.tempFilterValues"
                  multiple
                  :placeholder="$t('common.select')"
                  @change="ctx.handleSelectorFilterChange"
                />
                <FormSelector
                  v-else-if="ctx.activeFilterComponentType === 'form-selector'"
                  :model-value="ctx.tempFilterValues"
                  :form-code="col.formCode"
                  :value-field="col.formSelectorValueField || 'id'"
                  :label-field="col.formSelectorLabelField || 'name'"
                  :label-fields="col.formSelectorLabelFields"
                  :label-separator="col.formSelectorLabelSeparator || '-'"
                  multiple
                  :placeholder="$t('common.select')"
                  @change="ctx.handleSelectorFilterChange"
                />
                <TableSelector
                  v-else-if="ctx.activeFilterComponentType === 'table-selector'"
                  :model-value="ctx.tempFilterValues"
                  :data-source-type="col.tableSelectorDataSourceType"
                  :form-code="col.formCode"
                  :dict-code="col.tableSelectorDictCode"
                  :data-source-code="col.tableSelectorDataSourceCode"
                  :value-field="col.formSelectorValueField || 'id'"
                  :label-field="col.formSelectorLabelField || 'name'"
                  :label-fields="col.formSelectorLabelFields"
                  :label-separator="col.formSelectorLabelSeparator || '-'"
                  :columns="col.tableSelectorColumns"
                  :search-fields="col.tableSelectorSearchFields"
                  multiple
                  :placeholder="$t('common.select')"
                  @change="ctx.handleSelectorFilterChange"
                />
              </div>
              <div class="mt-2 flex justify-end gap-2">
                <ElButton size="small" @click="ctx.clearColumnFilter(leafProp)">
                  {{ $t('common.reset') }}
                </ElButton>
                <ElButton size="small" @click="ctx.closeFilterPopover">
                  {{ $t('common.cancel') }}
                </ElButton>
                <ElButton type="primary" size="small" @click="ctx.confirmFilter">
                  {{ $t('common.confirm') }}
                </ElButton>
              </div>
            </template>

            <template
              v-else-if="
                ctx.activeFilterComponentType &&
                ctx.isDateTimeComponent(ctx.activeFilterComponentType)
              "
            >
              <div class="mb-2">
                <template v-if="ctx.activeFilterQueryType === 'range'">
                  <ElDatePicker
                    v-model="ctx.tempDateRangeFilter"
                    :type="ctx.activeFilterShowTime ? 'datetimerange' : 'daterange'"
                    :start-placeholder="$t('common.startDate')"
                    :end-placeholder="$t('common.endDate')"
                    :format="
                      ctx.activeFilterShowTime
                        ? 'YYYY-MM-DD HH:mm:ss'
                        : 'YYYY-MM-DD'
                    "
                    :value-format="
                      ctx.activeFilterShowTime
                        ? 'YYYY-MM-DD HH:mm:ss'
                        : 'YYYY-MM-DD'
                    "
                    size="small"
                    style="width: 100%"
                    :shortcuts="ctx.dateShortcuts"
                  />
                </template>
                <template v-else>
                  <ElDatePicker
                    v-model="ctx.tempDateFilter"
                    :type="ctx.activeFilterShowTime ? 'datetime' : 'date'"
                    :placeholder="$t('common.selectDate')"
                    :format="
                      ctx.activeFilterShowTime
                        ? 'YYYY-MM-DD HH:mm:ss'
                        : 'YYYY-MM-DD'
                    "
                    :value-format="
                      ctx.activeFilterShowTime
                        ? 'YYYY-MM-DD HH:mm:ss'
                        : 'YYYY-MM-DD'
                    "
                    size="small"
                    style="width: 100%"
                  />
                </template>
              </div>
              <div class="mt-2 flex justify-end gap-2">
                <ElButton size="small" @click="ctx.clearColumnFilter(leafProp)">
                  {{ $t('common.reset') }}
                </ElButton>
                <ElButton size="small" @click="ctx.closeFilterPopover">
                  {{ $t('common.cancel') }}
                </ElButton>
                <ElButton type="primary" size="small" @click="ctx.confirmDateFilter">
                  {{ $t('common.confirm') }}
                </ElButton>
              </div>
            </template>

            <template
              v-else-if="
                ctx.activeFilterComponentType &&
                ctx.isCascaderComponent(ctx.activeFilterComponentType)
              "
            >
              <div class="mb-2">
                <ElCascader
                  v-model="ctx.tempCascaderFilter"
                  :options="col.options || []"
                  :props="{
                    expandTrigger: 'hover',
                    checkStrictly: col.cascaderProps?.checkStrictly ?? true,
                    emitPath: col.cascaderProps?.emitPath ?? false,
                    multiple: col.cascaderProps?.multiple ?? false,
                    value: 'value',
                    label: 'label',
                    children: 'children',
                  }"
                  filterable
                  clearable
                  :placeholder="$t('common.select')"
                  size="small"
                  style="width: 100%"
                  :collapse-tags="col.cascaderProps?.multiple"
                  :collapse-tags-tooltip="col.cascaderProps?.multiple"
                />
              </div>
              <div class="mt-2 flex justify-end gap-2">
                <ElButton size="small" @click="ctx.clearColumnFilter(leafProp)">
                  {{ $t('common.reset') }}
                </ElButton>
                <ElButton size="small" @click="ctx.closeFilterPopover">
                  {{ $t('common.cancel') }}
                </ElButton>
                <ElButton
                  type="primary"
                  size="small"
                  @click="ctx.confirmCascaderFilter"
                >
                  {{ $t('common.confirm') }}
                </ElButton>
              </div>
            </template>

            <template v-else>
              <div class="mb-2">
                <ElInput
                  v-model="ctx.filterSearch"
                  :placeholder="$t('common.search')"
                  size="small"
                  clearable
                  :prefix-icon="Search"
                  @input="ctx.onFilterSearchInput"
                />
              </div>
              <div class="mb-2 flex items-center justify-between">
                <ElCheckbox
                  :model-value="
                    ctx.tempFilterValues.length === ctx.filterOptions.length &&
                    ctx.tempFilterValues.length > 0
                  "
                  :indeterminate="
                    ctx.tempFilterValues.length > 0 &&
                    ctx.tempFilterValues.length < ctx.filterOptions.length
                  "
                  :disabled="ctx.filterLoading"
                  @change="ctx.toggleSelectAll(leafProp)"
                >
                  {{ $t('common.selectAll') }}
                </ElCheckbox>
                <ElButton
                  link
                  type="primary"
                  size="small"
                  @click="ctx.clearColumnFilter(leafProp)"
                >
                  {{ $t('common.reset') }}
                </ElButton>
              </div>
              <ElScrollbar height="200px">
                <div class="min-h-[200px]">
                  <template
                    v-if="ctx.filterLoading && ctx.filterOptions.length === 0"
                  >
                    <div
                      v-for="i in 5"
                      :key="i"
                      class="flex items-center py-1"
                    >
                      <ElSkeletonItem
                        variant="text"
                        style="width: 16px; height: 16px; margin-right: 8px"
                      />
                      <ElSkeletonItem variant="text" style="width: 80%" />
                    </div>
                  </template>
                  <template v-else>
                    <div
                      v-for="item in ctx.filterOptions"
                      :key="item.value"
                      class="flex items-center py-0.5"
                    >
                      <ElCheckbox
                        :model-value="ctx.tempFilterValues.includes(item.value)"
                        @change="ctx.toggleFilterValue(item.value)"
                      >
                        <span class="truncate">{{ item.label }}</span>
                        <span
                          v-if="item.count"
                          class="text-muted-foreground ml-1 text-xs"
                        >
                          ({{ item.count }})
                        </span>
                      </ElCheckbox>
                    </div>
                    <div v-if="ctx.filterHasMore" class="py-2 text-center">
                      <ElButton
                        v-if="!ctx.filterLoading"
                        link
                        type="primary"
                        size="small"
                        @click="ctx.loadMoreFilterOptions"
                      >
                        {{ $t('common.loadMore') }}
                      </ElButton>
                      <span v-else class="text-muted-foreground text-xs">
                        {{ $t('common.loading') }}...
                      </span>
                    </div>
                    <div
                      v-if="!ctx.filterLoading && ctx.filterOptions.length === 0"
                      class="text-muted-foreground py-4 text-center text-sm"
                    >
                      {{ $t('common.noData') }}
                    </div>
                  </template>
                </div>
              </ElScrollbar>
              <div class="mt-2 flex justify-end gap-2">
                <ElButton size="small" @click="ctx.closeFilterPopover">
                  {{ $t('common.cancel') }}
                </ElButton>
                <ElButton type="primary" size="small" @click="ctx.confirmFilter">
                  {{ $t('common.confirm') }}
                </ElButton>
              </div>
            </template>
          </div>
        </ElPopover>
      </div>
    </template>

    <template v-if="!col.type" #default="scope">
      <template v-if="col.slotName && ctx.slots[col.slotName]">
        <component
          :is="
            () =>
              ctx.renderCellSlot(col.slotName, {
                row: scope.row,
                $index: scope.$index,
              })
          "
        />
      </template>
      <component
        :is="ctx.VNodeRenderer"
        v-else-if="col.cellRenderer"
        :renderer="col.cellRenderer"
        :params="{
          cellData: scope.row[col.prop],
          rowData: scope.row,
          rowIndex: scope.$index,
          column: col,
        }"
      />
      <span v-else>{{ scope.row[col.prop] }}</span>
    </template>
  </ElTableColumn>
</template>
