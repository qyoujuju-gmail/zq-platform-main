<script setup lang="ts">
import { computed, markRaw, ref, watch } from 'vue';

import { $t } from '@vben/locales';
import {
  ArrowDown,
  ArrowRight,
  Avatar,
  Calendar,
  CaretBottom,
  Check,
  CircleCheck,
  Clock,
  Connection,
  Document,
  Edit,
  Files,
  Grid,
  List,
  Location,
  MagicStick,
  Minus,

  Odometer,
  OfficeBuilding,
  Open,
  Operation,
  Paperclip,
  Picture,
  Search,
  Star,
  Suitcase,
  User,
  Warning,
  Watch,
} from '@element-plus/icons-vue';
import { Barcode, BookOpen, CodeOutlined, FileJson, FileSpreadsheet, GripHorizontal, Hash, Heading1, LayoutGrid, Link2, ListOrdered, ListTree, MousePointerClick, PenLine, QrCode, Scan, Sparkles, Table, Table2, ArrowRightLeft } from '@vben/icons';
import {
  ElIcon,
  ElInput,
  ElMessageBox,
  ElScrollbar,
  ElTree,
} from 'element-plus';
import { storeToRefs } from 'pinia';
import draggable from 'vuedraggable';

import { useFormDesignStore } from '../store/formDesignStore';
import {
  useFormDesignActiveId,
  useFormDesignConf,
  useIsolatedFormDesignContext,
} from '../composables/formDesignContext';
import {
  createDefaultDropdownMenuItem,
} from '../composables/buttonActionDefaults';
import { buildAllMaterialPanelComponents } from '../utils/materialPanelFromCatalog';
import FieldPanel from './FieldPanel.vue';

const store = useFormDesignStore();
const formConf = useFormDesignConf();
const activeId = useFormDesignActiveId();
const isIsolatedContext = useIsolatedFormDesignContext();
const { templates } = storeToRefs(store);
// 直接使用 store 中的 cloneComponent 方法
const cloneComponent = store.cloneComponent;

const getTemplateIcon = (iconName: any | string) => {
  if (typeof iconName !== 'string') return iconName;
  const map: any = { User, Edit, Document };
  return map[iconName] || Document;
};

const onDragStart = () => store.setDragging(true);
const onDragEnd = () => store.setDragging(false);

// 点击添加组件到画布
const handleClickAdd = (component: any) => {
  if (isIsolatedContext) {
    const newItem = store.cloneComponent(component);
    formConf.value.items.push(newItem);
    activeId.value = newItem.id;
    return;
  }
  store.addComponent(component);
};

const activeTab = ref('field');
const activeGroups = ref(['basic', 'advanced', 'layout']);
const searchKeyword = ref('');

// 左侧导航配置
const navTabs = [
  { name: 'field', label: $t('form-design.field'), icon: Connection },
  { name: 'library', label: $t('form-design.library'), icon: Grid },
  { name: 'outline', label: $t('form-design.outline'), icon: List },
  { name: 'template', label: $t('form-design.templateLabel'), icon: Files },
];

const getAllComponents = () => [
  ...basicComponents,
  ...advancedComponents,
  ...layoutComponents,
];

const transformToTree = (items: any[]) => {
  return items.map((item) => {
    const compDef = getAllComponents().find((c) => c.type === item.type);
    const node: any = {
      id: item.id,
      label: item.label || (compDef ? compDef.label : item.type),
      icon: compDef ? compDef.icon : null,
      children: [],
    };

    if (item.columns) {
      item.columns.forEach((col: any, index: number) => {
        node.children.push({
          id: `${item.id}_col_${index}`,
          label: `${$t('form-design.attribute.layout.column')} ${index + 1}`,
          children: transformToTree(col.children || []),
          isVirtual: true,
          parentId: item.id,
        });
      });
    } else if (item.items) {
      if (item.type === 'button-dropdown') {
        item.items.forEach((subItem: any, index: number) => {
          node.children.push({
            id: subItem.id || `${item.id}_menu_${index}`,
            label:
              subItem.label ||
              `${$t('form-design.attribute.buttonDropdown.menuItem')} ${index + 1}`,
            children: [],
            isVirtual: true,
            parentId: item.id,
          });
        });
      } else {
        // Collapse / Tabs
        item.items.forEach((subItem: any, index: number) => {
          node.children.push({
            id: `${item.id}_item_${index}`,
            label:
              subItem.title ||
              subItem.label ||
              subItem.name ||
              `${$t('form-design.attribute.layout.addPanel')} ${index + 1}`,
            children: transformToTree(subItem.children || []),
            isVirtual: true,
            parentId: item.id,
          });
        });
      }
    } else if (item.children) {
      // SubTable
      node.children = transformToTree(item.children);
    }

    return node;
  });
};

const outlineData = computed(() => transformToTree(formConf.value.items));

const treeRef = ref<InstanceType<typeof ElTree>>();

watch(searchKeyword, (val) => {
  if (activeTab.value === 'outline') {
    treeRef.value?.filter(val);
  }
});

// 切换 Tab 时清空搜索框
watch(activeTab, () => {
  searchKeyword.value = '';
});

const filterNode = (value: string, data: any) => {
  if (!value) return true;
  return data.label.toLowerCase().includes(value.toLowerCase());
};

const filterComponents = (list: any[]) => {
  if (!searchKeyword.value) return list;
  const keyword = searchKeyword.value.toLowerCase();
  return list.filter(
    (item) =>
      item.label.toLowerCase().includes(keyword) ||
      item.type.toLowerCase().includes(keyword),
  );
};

const filteredBasicComponents = computed(() =>
  filterComponents(basicComponents),
);
const filteredAdvancedComponents = computed(() =>
  filterComponents(advancedComponents),
);
const filteredLayoutComponents = computed(() =>
  filterComponents(layoutComponents),
);

const filteredTemplates = computed(() => {
  if (!searchKeyword.value) return templates.value;
  const keyword = searchKeyword.value.toLowerCase();
  return templates.value.filter((tpl) =>
    tpl.title.toLowerCase().includes(keyword),
  );
});

const handleNodeClick = (data: any) => {
  if (data.isVirtual && data.parentId) {
    if (isIsolatedContext) {
      activeId.value = data.parentId;
    } else {
      store.setActive(data.parentId);
    }
  } else if (!data.isVirtual) {
    if (isIsolatedContext) {
      activeId.value = data.id;
    } else {
      store.setActive(data.id);
    }
  }
};

const toggleGroup = (group: string) => {
  const index = activeGroups.value.indexOf(group);
  if (index === -1) {
    activeGroups.value.push(group);
  } else {
    activeGroups.value.splice(index, 1);
  }
};

const applyTemplate = (tpl: any) => {
  ElMessageBox.confirm($t('form-design.template.applyConfirm'), $t('common.tips'), {
    type: 'warning',
    confirmButtonText: $t('common.ok'),
    cancelButtonText: $t('common.cancel'),
  }).then(() => {
    // 使用 cloneComponent 为模板项生成新的 ID
    const newItems = tpl.items.map((item: any) => store.cloneComponent(item));
    formConf.value.items = newItems;
    if (isIsolatedContext) {
      activeId.value = null;
    } else {
      store.setActive(null);
    }
  });
};

const MATERIAL_ICONS: Record<string, unknown> = {
  input: Edit,
  textarea: Document,
  'rich-text': Edit,
  select: List,
  cascader: Connection,
  'tree-select': ListTree,
  radio: CircleCheck,
  checkbox: Check,
  transfer: ArrowRightLeft,
  date: Calendar,
  'input-number': Odometer,
  time: Clock,
  switch: Open,
  slider: Operation,
  alert: Warning,
  rate: Star,
  color: MagicStick,
  'dept-selector': OfficeBuilding,
  'user-selector': User,
  'role-selector': Avatar,
  'post-selector': Suitcase,
  'cron-selector': Watch,
  'image-selector': Picture,
  'image-compress-upload': Picture,
  'file-selector': Paperclip,
  'sub-table': Table,
  'current-user': User,
  'code-generator': Hash,
  'formula-input': Operation,
  'linked-field': Link2,
  'region-selector': Location,
  'ai-image-ocr': Sparkles,
  'table-selector': Table2,
  'form-selector': FileSpreadsheet,
  'signature-pad': PenLine,
  'qrcode-generator': QrCode,
  'barcode-generator': Barcode,
  'scan-input': Scan,
  'code-editor': CodeOutlined,
  'json-visual-editor': FileJson,
  'zq-mark': BookOpen,
  grid: LayoutGrid,
  divider: Minus,
  collapse: CaretBottom,
  'zq-collapse': CaretBottom,
  tabs: Files,
  'zq-tabs': LayoutGrid,
  title: Heading1,
  spacer: GripHorizontal,
  steps: ListOrdered,
  'button-dropdown': ArrowDown,
  button: MousePointerClick,
  'custom-block': Operation,
};

const materialPanelComponents = buildAllMaterialPanelComponents({
  $t,
  iconMap: Object.fromEntries(
    Object.entries(MATERIAL_ICONS).map(([type, icon]) => [type, markRaw(icon)]),
  ),
  createDropdownMenuItem: createDefaultDropdownMenuItem,
});

const basicComponents = materialPanelComponents.basic;
const advancedComponents = materialPanelComponents.advanced;
const layoutComponents = materialPanelComponents.layout;
</script>

<template>
  <div
    class="material-panel flex h-full rounded border-[var(--el-border-color)] bg-[var(--el-bg-color)]"
  >
    <!-- 左侧竖向导航 -->
    <div
      class="bg-background-deep flex w-12 flex-shrink-0 flex-col border-[var(--el-border-color)] py-2"
    >
      <div
        v-for="tab in navTabs"
        :key="tab.name"
        class="nav-item group relative mx-1.5 mb-1 flex cursor-pointer flex-col items-center justify-center rounded py-2 transition-all"
        :class="
          activeTab === tab.name
            ? 'bg-[var(--el-color-primary)] text-white'
            : 'text-[var(--el-text-color-secondary)] hover:bg-[var(--el-fill-color)] hover:text-[var(--el-color-primary)]'
        "
        :title="tab.label"
        @click="activeTab = tab.name"
      >
        <ElIcon :size="18">
          <component :is="tab.icon" />
        </ElIcon>
        <span class="mt-0.5 text-[10px] leading-tight">{{ tab.label }}</span>
      </div>
    </div>

    <!-- 右侧内容区域 -->
    <div class="flex flex-1 flex-col overflow-hidden">
      <!-- 搜索框 -->
      <div class="flex-shrink-0 p-3">
        <ElInput
          v-model="searchKeyword"
          :placeholder="$t('form-design.search')"
          size="small"
          clearable
          :prefix-icon="Search"
        />
      </div>

      <!-- 数据字段面板 -->
      <div v-show="activeTab === 'field'" class="flex-1 overflow-hidden">
        <FieldPanel :search-keyword="searchKeyword" />
      </div>

      <!-- 组件库面板 -->
      <div v-show="activeTab === 'library'" class="flex-1 overflow-hidden">
        <ElScrollbar class="h-full">
          <div class="px-4 pb-4">
            <div class="component-group mb-4">
              <div
                class="group-title mb-2 flex cursor-pointer select-none items-center justify-between text-xs text-[var(--el-text-color-regular)] hover:text-[var(--el-color-primary)]"
                @click="toggleGroup('basic')"
              >
                <span class="font-bold">{{ $t('form-design.material.basic') }}</span>
                <ElIcon class="h-4 w-4">
                  <ArrowDown v-if="activeGroups.includes('basic')" />
                  <ArrowRight v-else />
                </ElIcon>
              </div>
              <div v-show="activeGroups.includes('basic')">
                <draggable
                  v-model="filteredBasicComponents"
                  :group="{ name: 'form-design', pull: 'clone', put: false }"
                  :sort="false"
                  :clone="cloneComponent"
                  item-key="type"
                  class="grid grid-cols-2 gap-2"
                  @start="onDragStart"
                  @end="onDragEnd"
                >
                  <template #item="{ element }">
                    <div
                      class="component-item flex cursor-move flex-col items-center justify-center rounded border border-[var(--el-border-color)] bg-[var(--el-fill-color-light)] p-2 transition-colors hover:border-[var(--el-color-primary)] hover:text-[var(--el-color-primary)]"
                      @click.stop="handleClickAdd(element)"
                    >
                      <ElIcon class="mb-1 text-lg" :size="18">
                        <component :is="element.icon" />
                      </ElIcon>
                      <span class="text-xs">{{ element.label }}</span>
                    </div>
                  </template>
                </draggable>
              </div>
            </div>

            <div class="component-group mb-4">
              <div
                class="group-title mb-2 flex cursor-pointer select-none items-center justify-between text-xs text-[var(--el-text-color-regular)] hover:text-[var(--el-color-primary)]"
                @click="toggleGroup('advanced')"
              >
                <span class="font-bold">{{ $t('form-design.material.advanced') }}</span>
                <ElIcon class="h-4 w-4">
                  <ArrowDown v-if="activeGroups.includes('advanced')" />
                  <ArrowRight v-else />
                </ElIcon>
              </div>
              <div v-show="activeGroups.includes('advanced')">
                <div
                  v-if="filteredAdvancedComponents.length === 0"
                  class="rounded bg-[var(--el-fill-color-light)] py-2 text-center text-xs text-[var(--el-text-color-placeholder)]"
                >
                  {{ $t('form-design.material.noComponents') }}
                </div>
                <draggable
                  v-else
                  v-model="filteredAdvancedComponents"
                  :group="{ name: 'form-design', pull: 'clone', put: false }"
                  :sort="false"
                  :clone="cloneComponent"
                  item-key="type"
                  class="grid grid-cols-2 gap-2"
                  @start="onDragStart"
                  @end="onDragEnd"
                >
                  <template #item="{ element }">
                    <div
                      class="component-item flex cursor-move flex-col items-center justify-center rounded border border-[var(--el-border-color)] bg-[var(--el-fill-color-light)] p-2 transition-colors hover:border-[var(--el-color-primary)] hover:text-[var(--el-color-primary)]"
                      @click.stop="handleClickAdd(element)"
                    >
                      <ElIcon class="mb-1 text-lg" :size="18">
                        <component :is="element.icon" />
                      </ElIcon>
                      <span class="text-xs">{{ element.label }}</span>
                    </div>
                  </template>
                </draggable>
              </div>
            </div>

            <div class="component-group">
              <div
                class="group-title mb-2 flex cursor-pointer select-none items-center justify-between text-xs text-[var(--el-text-color-regular)] hover:text-[var(--el-color-primary)]"
                @click="toggleGroup('layout')"
              >
                <span class="font-bold">{{ $t('form-design.material.layout') }}</span>
                <ElIcon class="h-4 w-4">
                  <ArrowDown v-if="activeGroups.includes('layout')" />
                  <ArrowRight v-else />
                </ElIcon>
              </div>
              <div v-show="activeGroups.includes('layout')">
                <draggable
                  v-model="filteredLayoutComponents"
                  :group="{ name: 'form-design', pull: 'clone', put: false }"
                  :sort="false"
                  :clone="cloneComponent"
                  item-key="type"
                  class="grid grid-cols-2 gap-2"
                  @start="onDragStart"
                  @end="onDragEnd"
                >
                  <template #item="{ element }">
                    <div
                      class="component-item flex cursor-move flex-col items-center justify-center rounded border border-[var(--el-border-color)] bg-[var(--el-fill-color-light)] p-2 transition-colors hover:border-[var(--el-color-primary)] hover:text-[var(--el-color-primary)]"
                      @click.stop="handleClickAdd(element)"
                    >
                      <ElIcon class="mb-1 text-lg" :size="18">
                        <component :is="element.icon" />
                      </ElIcon>
                      <span class="text-xs">{{ element.label }}</span>
                    </div>
                  </template>
                </draggable>
              </div>
            </div>
          </div>
        </ElScrollbar>
      </div>

      <!-- 大纲面板 -->
      <div v-show="activeTab === 'outline'" class="flex-1 overflow-hidden">
        <ElScrollbar class="h-full">
          <div>
            <ElTree
              ref="treeRef"
              :data="outlineData"
              node-key="id"
              default-expand-all
              highlight-current
              :expand-on-click-node="false"
              :filter-node-method="filterNode"
              @node-click="handleNodeClick"
            >
              <template #default="{ node, data }">
                <div class="flex items-center text-xs">
                  <ElIcon class="mr-1" v-if="data.icon">
                    <component :is="data.icon" />
                  </ElIcon>
                  <span
                    :class="{
                      'text-[var(--el-text-color-placeholder)]': data.isVirtual,
                    }"
                    >{{ node.label }}</span
                  >
                </div>
              </template>
            </ElTree>
          </div>
        </ElScrollbar>
      </div>

      <!-- 模板面板 -->
      <div v-show="activeTab === 'template'" class="flex-1 overflow-hidden">
        <ElScrollbar class="h-full">
          <div class="grid grid-cols-2 gap-4 p-4">
            <div
              v-for="(tpl, index) in filteredTemplates"
              :key="index"
              class="flex cursor-pointer flex-col items-center justify-center rounded border border-[var(--el-border-color)] bg-[var(--el-fill-color-light)] p-4 transition-all hover:border-[var(--el-color-primary)] hover:shadow-sm"
              @click="applyTemplate(tpl)"
            >
              <ElIcon
                :size="24"
                class="mb-2 text-[var(--el-text-color-secondary)]"
              >
                <component :is="getTemplateIcon(tpl.icon)" />
              </ElIcon>
              <span class="text-xs text-[var(--el-text-color-regular)]">{{
                tpl.title
              }}</span>
            </div>
          </div>
        </ElScrollbar>
      </div>
    </div>
  </div>
</template>

<style scoped>
.nav-item {
  min-height: 48px;
}
</style>
