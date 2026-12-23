<script lang="ts" setup>
import { computed } from 'vue';

import { GripVertical, Search, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElInput,
  ElOption,
  ElSelect,
  ElSwitch,
} from 'element-plus';
import draggable from 'vuedraggable';

import {
  getComponentLabel,
  getDefaultQueryType,
  isDateComponent,
  isSelectorComponent,
  mapQueryComponent,
} from '../utils/list-query-field-design';

const queryFields = defineModel<any[]>('queryFields', { default: () => [] });

const props = withDefaults(
  defineProps<{
    title?: string;
    /** 数据源视图：组件类型可手动选择 */
    editableComponent?: boolean;
    /** 显示数据源入参名 */
    showParamName?: boolean;
    /** 分栏模式：显示筛选位置（侧栏 / 顶部） */
    splitMode?: boolean;
    /** 分栏模式：是否开启右侧顶部查询（控制「顶部查询」选项） */
    showRightSearch?: boolean;
  }>(),
  {
    editableComponent: false,
    showParamName: false,
    splitMode: false,
    showRightSearch: false,
  },
);

const panelTitle = computed(() => {
  if (props.title) return props.title;
  if (props.splitMode) {
    return $t('form-manager.listDesign.splitQueryConfigTitle');
  }
  return $t('form-manager.listDesign.queryConfigTitle');
});

function handleFilterPlacementChange(
  element: Record<string, any>,
  placement: 'sidebar' | 'top',
) {
  if (placement === 'top' && !props.showRightSearch) return;
  element.filterPlacement = placement;
  if (placement === 'sidebar') {
    element.sidebarDisplayStyle = element.sidebarDisplayStyle || 'list';
    element.facetShowSearch = element.facetShowSearch ?? true;
    element.facetShowCheckbox = element.facetShowCheckbox ?? true;
    element.facetMaxHeight = element.facetMaxHeight ?? 160;
  } else {
    element.width = element.width ?? 6;
  }
}

function resolveFilterPlacement(element: Record<string, any>): 'sidebar' | 'top' {
  const placement =
    element.filterPlacement === 'sidebar'
      ? 'sidebar'
      : element.filterPlacement === 'top'
        ? 'top'
        : props.showRightSearch
          ? 'top'
          : 'sidebar';
  if (placement === 'top' && !props.showRightSearch) {
    return 'sidebar';
  }
  return placement;
}

/** 可选手动组件类型（对齐列表视图常用筛选组件） */
const editableComponentOptions = [
  { value: 'input', labelKey: 'form-manager.listDesign.compInput' },
  { value: 'select', labelKey: 'form-manager.listDesign.compSelect' },
  { value: 'date', labelKey: 'form-manager.listDesign.compDate' },
  { value: 'time', labelKey: 'form-manager.listDesign.compTime' },
  { value: 'user-selector', labelKey: 'form-manager.listDesign.compUser-select' },
  { value: 'department-selector', labelKey: 'form-manager.listDesign.compDept-select' },
  { value: 'post-selector', labelKey: 'form-manager.listDesign.compPost-select' },
  { value: 'role-selector', labelKey: 'form-manager.listDesign.compRole-select' },
  { value: 'form-selector', labelKey: 'form-manager.listDesign.compForm-select' },
  { value: 'table-selector', labelKey: 'form-manager.listDesign.compTable-select' },
];

function removeQueryField(index: number) {
  queryFields.value.splice(index, 1);
}

function handleComponentChange(element: any, value: string) {
  const mapped = mapQueryComponent(value);
  element.component = mapped;
  element.originalComponent = value;
  element.type = getDefaultQueryType(value);
  if (isSelectorComponent(value)) {
    element.multiple = true;
  }
  if (!isDateComponent(value)) {
    element.showTime = false;
  }
}
</script>

<template>
  <div class="bg-card min-h-[350px] rounded-lg">
    <div class="border-border border-b px-4 py-3">
      <h3 class="font-medium">
        {{ panelTitle }}
      </h3>
    </div>
    <div class="p-4">
      <div v-if="queryFields.length > 0" class="flex flex-col gap-2">
        <div class="text-muted-foreground flex items-center px-2 text-xs">
          <div class="w-8 text-center">
            {{ $t('form-manager.listDesign.sort') }}
          </div>
          <div class="w-36 px-2">
            {{ $t('form-manager.listDesign.displayName') }}
          </div>
          <div class="w-28 px-2">
            {{ $t('form-manager.listDesign.fieldKey') }}
          </div>
          <div
            v-if="props.showParamName"
            class="w-28 px-2"
          >
            {{ $t('form-manager.views.dataSourceDesigner.paramName') }}
          </div>
          <div class="flex-1"></div>
          <div class="w-28 px-2">
            {{ $t('form-manager.listDesign.queryType') }}
          </div>
          <div
            v-if="props.splitMode"
            class="w-28 px-2"
          >
            {{ $t('form-manager.listDesign.filterPlacement') }}
          </div>
          <div class="w-28 px-2">
            {{ $t('form-manager.listDesign.componentType') }}
          </div>
          <div class="w-24 px-2">
            {{ $t('form-manager.listDesign.width') }}
          </div>
          <div class="w-14 px-1 text-center">
            {{ $t('form-manager.listDesign.hidden') }}
          </div>
          <div class="w-14 px-1 text-center">
            {{ $t('form-manager.listDesign.showTime') }}
          </div>
          <div class="w-14 px-1 text-center">
            {{ $t('form-manager.listDesign.multiple') }}
          </div>
          <div class="w-20 px-1 text-center">
            {{ $t('form-manager.listDesign.caseSensitive') }}
          </div>
          <div class="w-10 text-center">
            {{ $t('form-manager.listDesign.actions') }}
          </div>
        </div>

        <draggable
          v-model="queryFields"
          item-key="field"
          handle=".drag-handle"
          animation="200"
          class="flex flex-col gap-2"
        >
          <template #item="{ element, index }">
            <div
              class="border-border bg-background hover:border-primary group flex items-center rounded-md border p-2 transition-colors hover:shadow-sm"
            >
              <div
                class="drag-handle text-muted-foreground hover:text-foreground flex w-8 cursor-move items-center justify-center"
              >
                <GripVertical class="h-4 w-4" />
              </div>

              <div class="w-36 px-2">
                <ElInput v-model="element.label" size="small" />
              </div>

              <div class="w-28 px-2">
                <span
                  class="text-muted-foreground truncate text-xs"
                  :title="element.field"
                >
                  {{ element.field }}
                </span>
              </div>

              <div v-if="props.showParamName" class="w-28 px-2">
                <ElInput
                  v-model="element.paramName"
                  size="small"
                  :placeholder="element.field"
                />
              </div>

              <div class="flex-1"></div>

              <div class="w-28 px-2">
                <ElSelect
                  v-model="element.type"
                  size="small"
                  class="w-full"
                  :disabled="isSelectorComponent(element.originalComponent)"
                >
                  <ElOption
                    v-if="!isDateComponent(element.originalComponent)"
                    :label="$t('form-manager.listDesign.matchLike')"
                    value="like"
                  />
                  <ElOption
                    :label="$t('form-manager.listDesign.matchEq')"
                    value="eq"
                  />
                  <ElOption
                    :label="$t('form-manager.listDesign.matchRange')"
                    value="range"
                  />
                  <ElOption
                    v-if="isSelectorComponent(element.originalComponent)"
                    :label="$t('form-manager.listDesign.matchIn')"
                    value="in"
                  />
                  <ElOption
                    v-if="
                      !isDateComponent(element.originalComponent) &&
                      !isSelectorComponent(element.originalComponent)
                    "
                    :label="$t('form-manager.listDesign.matchSpaceLikeAnd')"
                    value="space_like_and"
                  />
                  <ElOption
                    v-if="
                      !isDateComponent(element.originalComponent) &&
                      !isSelectorComponent(element.originalComponent)
                    "
                    :label="$t('form-manager.listDesign.matchSpaceLikeOr')"
                    value="space_like_or"
                  />
                  <ElOption
                    v-if="
                      !isDateComponent(element.originalComponent) &&
                      !isSelectorComponent(element.originalComponent)
                    "
                    :label="$t('form-manager.listDesign.matchSpaceEqAnd')"
                    value="space_eq_and"
                  />
                  <ElOption
                    v-if="
                      !isDateComponent(element.originalComponent) &&
                      !isSelectorComponent(element.originalComponent)
                    "
                    :label="$t('form-manager.listDesign.matchSpaceEqOr')"
                    value="space_eq_or"
                  />
                  <ElOption
                    v-if="element.component === 'select'"
                    :label="$t('form-manager.listDesign.matchIn')"
                    value="in"
                  />
                </ElSelect>
              </div>

              <div v-if="props.splitMode" class="w-28 px-2">
                <ElSelect
                  :model-value="resolveFilterPlacement(element)"
                  size="small"
                  class="w-full"
                  @update:model-value="
                    handleFilterPlacementChange(element, $event)
                  "
                >
                  <ElOption
                    :label="
                      $t('form-manager.listDesign.filterPlacementSidebar')
                    "
                    value="sidebar"
                  />
                  <ElOption
                    v-if="props.showRightSearch"
                    :label="$t('form-manager.listDesign.filterPlacementTop')"
                    value="top"
                  />
                </ElSelect>
              </div>

              <div class="w-28 px-2">
                <ElSelect
                  v-if="props.editableComponent"
                  :model-value="element.originalComponent || element.component"
                  size="small"
                  class="w-full"
                  @update:model-value="handleComponentChange(element, $event)"
                >
                  <ElOption
                    v-for="opt in editableComponentOptions"
                    :key="opt.value"
                    :label="$t(opt.labelKey)"
                    :value="opt.value"
                  />
                </ElSelect>
                <span
                  v-else
                  class="text-muted-foreground text-xs"
                  :title="element.originalComponent || element.component"
                >
                  {{ getComponentLabel(element.component) }}
                </span>
              </div>

              <div class="w-24 px-2">
                <ElSelect v-model="element.width" size="small" class="w-full">
                  <ElOption
                    :label="$t('form-manager.listDesign.width18')"
                    :value="3"
                  />
                  <ElOption
                    :label="$t('form-manager.listDesign.width16')"
                    :value="4"
                  />
                  <ElOption
                    :label="$t('form-manager.listDesign.width14')"
                    :value="6"
                  />
                  <ElOption
                    :label="$t('form-manager.listDesign.width13')"
                    :value="8"
                  />
                  <ElOption
                    :label="$t('form-manager.listDesign.width12')"
                    :value="12"
                  />
                  <ElOption
                    :label="$t('form-manager.listDesign.widthFull')"
                    :value="24"
                  />
                </ElSelect>
              </div>

              <div class="flex w-14 items-center justify-center px-1">
                <ElSwitch v-model="element.hidden" size="small" />
              </div>

              <div class="flex w-14 items-center justify-center px-1">
                <ElSwitch
                  v-model="element.showTime"
                  size="small"
                  :disabled="!isDateComponent(element.originalComponent)"
                />
              </div>

              <div class="flex w-14 items-center justify-center px-1">
                <ElSwitch
                  v-model="element.multiple"
                  size="small"
                  :disabled="
                    element.component !== 'select' &&
                    !isSelectorComponent(element.originalComponent)
                  "
                />
              </div>

              <div class="flex w-20 items-center justify-center px-1">
                <ElSwitch v-model="element.caseSensitive" size="small" />
              </div>

              <div class="flex w-10 items-center justify-center">
                <ElButton
                  link
                  type="danger"
                  :icon="Trash2"
                  @click="removeQueryField(index)"
                />
              </div>
            </div>
          </template>
        </draggable>
      </div>

      <div
        v-else
        class="text-muted-foreground flex min-h-[270px] flex-col items-center justify-center py-8"
      >
        <div class="bg-muted mb-2 rounded-full p-4">
          <Search class="h-8 w-8 opacity-50" />
        </div>
        <span class="text-sm">{{
          $t('form-manager.listDesign.noQueryFields')
        }}</span>
        <span class="text-xs opacity-70">{{
          $t('form-manager.listDesign.selectQueryTip')
        }}</span>
      </div>
    </div>
  </div>
</template>
