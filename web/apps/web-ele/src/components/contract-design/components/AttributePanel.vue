<script setup lang="ts">
import type { PartyType } from '../store/contractDesignStore';

import { ref, watch } from 'vue';

import { Settings } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElColorPicker,
  ElDivider,
  ElForm,
  ElFormItem,
  ElIcon,
  ElInput,
  ElInputNumber,
  ElOption,
  ElRadioButton,
  ElRadioGroup,
  ElScrollbar,
  ElSelect,
  ElSwitch,
  ElTabPane,
  ElTabs,
} from 'element-plus';
import { storeToRefs } from 'pinia';

import {
  predefinedVariables,
  useContractDesignStore,
} from '../store/contractDesignStore';

const store = useContractDesignStore();
const { activeElement, templateConfig } = storeToRefs(store);

const activeTab = ref('element');

// 当前元素的本地副本
const localProps = ref<Record<string, any>>({});
const localSignature = ref<any>({});
const localTableColumns = ref<any[]>([]);

// 监听选中元素变化
watch(
  activeElement,
  (element) => {
    if (element) {
      localProps.value = { ...element.props };
      localSignature.value = element.signature ? { ...element.signature } : {};
      localTableColumns.value = element.tableColumns
        ? [...element.tableColumns]
        : [];
    } else {
      localProps.value = {};
      localSignature.value = {};
      localTableColumns.value = [];
    }
  },
  { immediate: true, deep: true },
);

// 更新属性
const updateProps = (key: string, value: any) => {
  if (activeElement.value) {
    localProps.value[key] = value;
    store.updateElementProps(activeElement.value.id, { [key]: value });
  }
};

// 更新签名配置
const updateSignature = (key: string, value: any) => {
  if (activeElement.value) {
    localSignature.value[key] = value;
    store.updateElement(activeElement.value.id, {
      signature: { ...localSignature.value },
    });
  }
};

// 更新表格列
const updateTableColumns = () => {
  if (activeElement.value) {
    store.updateElement(activeElement.value.id, {
      tableColumns: [...localTableColumns.value],
    });
  }
};

// 添加表格列
const addTableColumn = () => {
  const key = `col${localTableColumns.value.length + 1}`;
  localTableColumns.value.push({
    key,
    title: `列${localTableColumns.value.length + 1}`,
    width: 100,
    align: 'center',
  });
  updateTableColumns();
};

// 删除表格列
const removeTableColumn = (index: number) => {
  localTableColumns.value.splice(index, 1);
  updateTableColumns();
};

// 添加表格行
const addTableRow = () => {
  if (activeElement.value && activeElement.value.tableData) {
    const newRow: Record<string, any> = {};
    localTableColumns.value.forEach((col) => {
      newRow[col.key] = '';
    });
    activeElement.value.tableData.push(newRow);
    store.recordSnapshot();
  }
};

// 签署方选项
const partyOptions: { label: string; value: PartyType }[] = [
  { label: $t('contract-design.partyA'), value: 'party_a' },
  { label: $t('contract-design.partyB'), value: 'party_b' },
  { label: $t('contract-design.partyC'), value: 'party_c' },
  { label: $t('contract-design.witness'), value: 'witness' },
];

// 元素类型标签
const typeLabels: Record<string, string> = {
  title: $t('contract-design.typeTitle'),
  paragraph: $t('contract-design.typeParagraph'),
  'rich-text': $t('contract-design.typeRichText'),
  variable: $t('contract-design.typeVariable'),
  table: $t('contract-design.typeTable'),
  'signature-zone': $t('contract-design.typeSignatureZone'),
  'seal-zone': $t('contract-design.typeSealZone'),
  'date-zone': $t('contract-design.typeDateZone'),
  divider: $t('contract-design.typeDivider'),
  'page-break': $t('contract-design.typePageBreak'),
  image: $t('contract-design.typeImage'),
};

// 更新模板配置
const updateTemplateField = (field: string, value: any) => {
  store.updateTemplateConfig({ [field]: value });
};

// 获取变量信息
const getVariableInfo = (code: string) => {
  return predefinedVariables.find((v) => v.code === code);
};

// 变量类型标签
const variableTypeLabels: Record<string, string> = {
  text: $t('contract-design.text'),
  number: $t('contract-design.number'),
  date: $t('contract-design.date'),
  money: $t('contract-design.money'),
  select: $t('contract-design.select'),
};

// 检查变量是否已使用
const isVariableUsed = (code: string) => {
  return templateConfig.value.variables.some((v) => v.code === code);
};

// 添加变量到模板
const addVariableToTemplate = (variable: (typeof predefinedVariables)[0]) => {
  if (!isVariableUsed(variable.code)) {
    store.addVariable({ ...variable });
  }
};

// 更新页边距
const updateMargin = (side: string, value: number) => {
  const margin = { ...templateConfig.value.pageMargin, [side]: value };
  store.updateTemplateConfig({ pageMargin: margin });
};
</script>

<template>
  <div
    class="attribute-panel flex h-full w-80 flex-col rounded border border-[var(--el-border-color)] bg-[var(--el-bg-color)]"
  >
    <!-- 标题 -->
    <div
      class="flex flex-shrink-0 items-center gap-2 border-b border-[var(--el-border-color)] px-4 py-3"
    >
      <ElIcon :size="16" class="text-[var(--el-color-primary)]">
        <Settings />
      </ElIcon>
      <span class="text-sm font-bold">{{
        $t('contract-design.attributePanel')
      }}</span>
    </div>

    <!-- 标签页 -->
    <ElTabs v-model="activeTab" class="flex-1 overflow-hidden">
      <!-- 元素属性 -->
      <ElTabPane
        :label="$t('contract-design.elementPanel')"
        name="element"
        class="h-full"
      >
        <ElScrollbar class="h-full">
          <div class="p-4">
            <!-- 无选中元素 -->
            <div
              v-if="!activeElement"
              class="flex h-40 items-center justify-center text-sm text-[var(--el-text-color-placeholder)]"
            >
              {{ $t('contract-design.selectElement') }}
            </div>

            <!-- 元素属性表单 -->
            <ElForm v-else label-position="top" label-width="auto" size="small">
              <!-- 元素类型 -->
              <div
                class="mb-4 rounded bg-[var(--el-fill-color-light)] p-2 text-center text-sm"
              >
                {{ typeLabels[activeElement.type] || activeElement.type }}
              </div>

              <!-- 标题属性 -->
              <template v-if="activeElement.type === 'title'">
                <ElFormItem :label="$t('contract-design.titleContent')">
                  <ElInput
                    v-model="localProps.content"
                    @change="updateProps('content', localProps.content)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.titleLevel')">
                  <ElRadioGroup
                    v-model="localProps.level"
                    @change="updateProps('level', localProps.level)"
                  >
                    <ElRadioButton :value="1">H1</ElRadioButton>
                    <ElRadioButton :value="2">H2</ElRadioButton>
                    <ElRadioButton :value="3">H3</ElRadioButton>
                  </ElRadioGroup>
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.alignment')">
                  <ElRadioGroup
                    v-model="localProps.align"
                    @change="updateProps('align', localProps.align)"
                  >
                    <ElRadioButton value="left">
                      {{ $t('contract-design.left') }}
                    </ElRadioButton>
                    <ElRadioButton value="center">
                      {{ $t('contract-design.center') }}
                    </ElRadioButton>
                    <ElRadioButton value="right">
                      {{ $t('contract-design.right') }}
                    </ElRadioButton>
                  </ElRadioGroup>
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.fontSize')">
                  <ElInputNumber
                    v-model="localProps.fontSize"
                    :min="12"
                    :max="48"
                    @change="updateProps('fontSize', localProps.fontSize)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.fontWeight')">
                  <ElSelect
                    v-model="localProps.fontWeight"
                    @change="updateProps('fontWeight', localProps.fontWeight)"
                  >
                    <ElOption
                      :label="$t('contract-design.normal')"
                      value="normal"
                    />
                    <ElOption
                      :label="$t('contract-design.bold')"
                      value="bold"
                    />
                  </ElSelect>
                </ElFormItem>
              </template>

              <!-- 段落属性 -->
              <template v-else-if="activeElement.type === 'paragraph'">
                <ElFormItem :label="$t('contract-design.paragraphContent')">
                  <ElInput
                    v-model="localProps.content"
                    type="textarea"
                    :rows="4"
                    @change="updateProps('content', localProps.content)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.alignment')">
                  <ElRadioGroup
                    v-model="localProps.align"
                    @change="updateProps('align', localProps.align)"
                  >
                    <ElRadioButton value="left">
                      {{ $t('contract-design.left') }}
                    </ElRadioButton>
                    <ElRadioButton value="center">
                      {{ $t('contract-design.center') }}
                    </ElRadioButton>
                    <ElRadioButton value="right">
                      {{ $t('contract-design.right') }}
                    </ElRadioButton>
                    <ElRadioButton value="justify">
                      {{ $t('contract-design.justify') }}
                    </ElRadioButton>
                  </ElRadioGroup>
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.fontSize')">
                  <ElInputNumber
                    v-model="localProps.fontSize"
                    :min="12"
                    :max="24"
                    @change="updateProps('fontSize', localProps.fontSize)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.lineHeight')">
                  <ElInputNumber
                    v-model="localProps.lineHeight"
                    :min="1"
                    :max="3"
                    :step="0.1"
                    :precision="1"
                    @change="updateProps('lineHeight', localProps.lineHeight)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.indent')">
                  <ElInputNumber
                    v-model="localProps.indent"
                    :min="0"
                    :max="8"
                    @change="updateProps('indent', localProps.indent)"
                  />
                </ElFormItem>
              </template>

              <!-- 变量属性 -->
              <template v-else-if="activeElement.type === 'variable'">
                <ElFormItem :label="$t('contract-design.selectVariable')">
                  <ElSelect
                    v-model="localProps.variableCode"
                    filterable
                    :placeholder="$t('contract-design.placeholderVariable')"
                    @change="
                      updateProps('variableCode', localProps.variableCode)
                    "
                  >
                    <ElOption
                      v-for="v in predefinedVariables"
                      :key="v.code"
                      :label="`${v.name} (${v.code})`"
                      :value="v.code"
                    />
                  </ElSelect>
                </ElFormItem>
                <!-- 显示选中变量的信息 -->
                <div
                  v-if="localProps.variableCode"
                  class="mb-4 rounded bg-[var(--el-fill-color-light)] p-3"
                >
                  <div
                    class="mb-1 text-xs font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ getVariableInfo(localProps.variableCode)?.name }}
                  </div>
                  <div class="flex flex-wrap gap-2 text-xs">
                    <span
                      class="rounded bg-[var(--el-color-primary-light-9)] px-1.5 py-0.5 text-[var(--el-color-primary)]"
                    >
                      {{ getVariableInfo(localProps.variableCode)?.type }}
                    </span>
                    <span
                      v-if="getVariableInfo(localProps.variableCode)?.required"
                      class="rounded bg-[var(--el-color-danger-light-9)] px-1.5 py-0.5 text-[var(--el-color-danger)]"
                    >
                      {{ $t('contract-design.required') }}
                    </span>
                    <span
                      v-else
                      class="rounded bg-[var(--el-fill-color)] px-1.5 py-0.5 text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('contract-design.optional') }}
                    </span>
                  </div>
                  <div
                    class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                  >
                    {{ $t('contract-design.codeLabel') }}:
                    {{ localProps.variableCode }}
                  </div>
                </div>
                <ElFormItem :label="$t('contract-design.placeholderText')">
                  <ElInput
                    v-model="localProps.placeholder"
                    :placeholder="$t('contract-design.notFilledText')"
                    @change="updateProps('placeholder', localProps.placeholder)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.minWidth')">
                  <ElInputNumber
                    v-model="localProps.minWidth"
                    :min="50"
                    :max="500"
                    @change="updateProps('minWidth', localProps.minWidth)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.showUnderline')">
                  <ElSwitch
                    v-model="localProps.underline"
                    @change="updateProps('underline', localProps.underline)"
                  />
                </ElFormItem>
                <ElDivider />
                <div
                  class="rounded bg-[var(--el-color-info-light-9)] p-3 text-xs text-[var(--el-text-color-secondary)]"
                >
                  <div class="mb-1 font-bold">
                    {{ $t('contract-design.usageInstructions') }}
                  </div>
                  <div>
                    {{ $t('contract-design.variableUsageDesc') }}
                  </div>
                </div>
              </template>

              <!-- 表格属性 -->
              <template v-else-if="activeElement.type === 'table'">
                <ElFormItem :label="$t('contract-design.showBorder')">
                  <ElSwitch
                    v-model="localProps.bordered"
                    @change="updateProps('bordered', localProps.bordered)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.headerBgColor')">
                  <ElColorPicker
                    v-model="localProps.headerBgColor"
                    @change="
                      updateProps('headerBgColor', localProps.headerBgColor)
                    "
                  />
                </ElFormItem>
                <ElDivider>{{ $t('contract-design.tableColumns') }}</ElDivider>
                <div
                  v-for="(col, index) in localTableColumns"
                  :key="index"
                  class="mb-2 rounded border border-[var(--el-border-color)] p-2"
                >
                  <div class="mb-2 flex items-center justify-between">
                    <span class="text-xs font-bold"
                      >{{ $t('contract-design.column') }} {{ index + 1 }}</span
                    >
                    <ElButton
                      type="danger"
                      text
                      size="small"
                      @click="removeTableColumn(index)"
                    >
                      {{ $t('contract-design.delete') }}
                    </ElButton>
                  </div>
                  <ElInput
                    v-model="col.title"
                    :placeholder="$t('contract-design.columnTitle')"
                    size="small"
                    class="mb-2"
                    @change="updateTableColumns"
                  />
                  <div class="flex gap-2">
                    <ElInputNumber
                      v-model="col.width"
                      :min="50"
                      :max="500"
                      size="small"
                      :placeholder="$t('contract-design.width')"
                      @change="updateTableColumns"
                    />
                    <ElSelect
                      v-model="col.align"
                      size="small"
                      @change="updateTableColumns"
                    >
                      <ElOption
                        :label="$t('contract-design.left')"
                        value="left"
                      />
                      <ElOption
                        :label="$t('contract-design.center')"
                        value="center"
                      />
                      <ElOption
                        :label="$t('contract-design.right')"
                        value="right"
                      />
                    </ElSelect>
                  </div>
                </div>
                <ElButton size="small" @click="addTableColumn">
                  {{ $t('contract-design.addColumn') }}
                </ElButton>
                <ElButton size="small" class="ml-2" @click="addTableRow">
                  {{ $t('contract-design.addRow') }}
                </ElButton>
              </template>

              <!-- 签名区属性 -->
              <template
                v-else-if="
                  activeElement.type === 'signature-zone' ||
                  activeElement.type === 'seal-zone'
                "
              >
                <ElFormItem :label="$t('contract-design.signatory')">
                  <ElSelect
                    v-model="localSignature.partyType"
                    @change="
                      updateSignature('partyType', localSignature.partyType)
                    "
                  >
                    <ElOption
                      v-for="opt in partyOptions"
                      :key="opt.value"
                      :label="opt.label"
                      :value="opt.value"
                    />
                  </ElSelect>
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.labelText')">
                  <ElInput
                    v-model="localSignature.partyLabel"
                    @change="
                      updateSignature('partyLabel', localSignature.partyLabel)
                    "
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.alignment')">
                  <ElRadioGroup
                    v-model="localProps.align"
                    @change="updateProps('align', localProps.align)"
                  >
                    <ElRadioButton value="left">
                      {{ $t('contract-design.alignLeft') }}
                    </ElRadioButton>
                    <ElRadioButton value="center">
                      {{ $t('contract-design.alignCenter') }}
                    </ElRadioButton>
                    <ElRadioButton value="right">
                      {{ $t('contract-design.alignRight') }}
                    </ElRadioButton>
                  </ElRadioGroup>
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.width')">
                  <ElInputNumber
                    v-model="localProps.width"
                    :min="100"
                    :max="400"
                    @change="updateProps('width', localProps.width)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.height')">
                  <ElInputNumber
                    v-model="localProps.height"
                    :min="60"
                    :max="200"
                    @change="updateProps('height', localProps.height)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.showBorder')">
                  <ElSwitch
                    v-model="localProps.showBorder"
                    @change="updateProps('showBorder', localProps.showBorder)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.showLabel')">
                  <ElSwitch
                    v-model="localProps.showLabel"
                    @change="updateProps('showLabel', localProps.showLabel)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.showDate')">
                  <ElSwitch
                    v-model="localSignature.showDate"
                    @change="
                      updateSignature('showDate', localSignature.showDate)
                    "
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.mustSign')">
                  <ElSwitch
                    v-model="localSignature.required"
                    @change="
                      updateSignature('required', localSignature.required)
                    "
                  />
                </ElFormItem>
              </template>

              <!-- 日期区属性 -->
              <template v-else-if="activeElement.type === 'date-zone'">
                <ElFormItem :label="$t('contract-design.label')">
                  <ElInput
                    v-model="localProps.label"
                    @change="updateProps('label', localProps.label)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.alignment')">
                  <ElRadioGroup
                    v-model="localProps.align"
                    @change="updateProps('align', localProps.align)"
                  >
                    <ElRadioButton value="left">
                      {{ $t('contract-design.alignLeft') }}
                    </ElRadioButton>
                    <ElRadioButton value="center">
                      {{ $t('contract-design.alignCenter') }}
                    </ElRadioButton>
                    <ElRadioButton value="right">
                      {{ $t('contract-design.alignRight') }}
                    </ElRadioButton>
                  </ElRadioGroup>
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.dateFormat')">
                  <ElSelect
                    v-model="localProps.format"
                    @change="updateProps('format', localProps.format)"
                  >
                    <ElOption label="YYYY年MM月DD日" value="YYYY年MM月DD日" />
                    <ElOption label="YYYY-MM-DD" value="YYYY-MM-DD" />
                    <ElOption label="YYYY/MM/DD" value="YYYY/MM/DD" />
                  </ElSelect>
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.showUnderline')">
                  <ElSwitch
                    v-model="localProps.showUnderline"
                    @change="
                      updateProps('showUnderline', localProps.showUnderline)
                    "
                  />
                </ElFormItem>
              </template>

              <!-- 分割线属性 -->
              <template v-else-if="activeElement.type === 'divider'">
                <ElFormItem :label="$t('contract-design.lineStyle')">
                  <ElSelect
                    v-model="localProps.style"
                    @change="updateProps('style', localProps.style)"
                  >
                    <ElOption
                      :label="$t('contract-design.solid')"
                      value="solid"
                    />
                    <ElOption
                      :label="$t('contract-design.dashed')"
                      value="dashed"
                    />
                    <ElOption
                      :label="$t('contract-design.dotted')"
                      value="dotted"
                    />
                  </ElSelect>
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.lineColor')">
                  <ElColorPicker
                    v-model="localProps.color"
                    @change="updateProps('color', localProps.color)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.marginVertical')">
                  <ElInputNumber
                    v-model="localProps.margin"
                    :min="0"
                    :max="100"
                    @change="updateProps('margin', localProps.margin)"
                  />
                </ElFormItem>
              </template>

              <!-- 图片属性 -->
              <template v-else-if="activeElement.type === 'image'">
                <ElFormItem :label="$t('contract-design.imageUrl')">
                  <ElInput
                    v-model="localProps.src"
                    :placeholder="$t('contract-design.enterImageUrl')"
                    @change="updateProps('src', localProps.src)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.width')">
                  <ElInputNumber
                    v-model="localProps.width"
                    :min="50"
                    :max="700"
                    @change="updateProps('width', localProps.width)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.alignment')">
                  <ElRadioGroup
                    v-model="localProps.align"
                    @change="updateProps('align', localProps.align)"
                  >
                    <ElRadioButton value="left">
                      {{ $t('contract-design.left') }}
                    </ElRadioButton>
                    <ElRadioButton value="center">
                      {{ $t('contract-design.center') }}
                    </ElRadioButton>
                    <ElRadioButton value="right">
                      {{ $t('contract-design.right') }}
                    </ElRadioButton>
                  </ElRadioGroup>
                </ElFormItem>
              </template>

              <!-- 富文本属性 -->
              <template v-else-if="activeElement.type === 'rich-text'">
                <ElFormItem :label="$t('contract-design.minHeight')">
                  <ElInputNumber
                    v-model="localProps.minHeight"
                    :min="50"
                    :max="800"
                    @change="updateProps('minHeight', localProps.minHeight)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.padding')">
                  <ElInputNumber
                    v-model="localProps.padding"
                    :min="0"
                    :max="50"
                    @change="updateProps('padding', localProps.padding)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.showBorder')">
                  <ElSwitch
                    v-model="localProps.showBorder"
                    @change="updateProps('showBorder', localProps.showBorder)"
                  />
                </ElFormItem>
                <ElFormItem
                  v-if="localProps.showBorder"
                  :label="$t('contract-design.borderColor')"
                >
                  <ElColorPicker
                    v-model="localProps.borderColor"
                    @change="updateProps('borderColor', localProps.borderColor)"
                  />
                </ElFormItem>
                <ElFormItem :label="$t('contract-design.backgroundColor')">
                  <ElColorPicker
                    v-model="localProps.backgroundColor"
                    @change="
                      updateProps('backgroundColor', localProps.backgroundColor)
                    "
                  />
                </ElFormItem>
                <ElDivider />
                <div
                  class="rounded bg-[var(--el-color-primary-light-9)] p-3 text-xs text-[var(--el-color-primary)]"
                >
                  <div class="mb-1 font-bold">
                    {{ $t('contract-design.editTip') }}
                  </div>
                  <div>{{ $t('contract-design.richTextEditDesc') }}</div>
                  <ul class="mt-1 list-inside list-disc">
                    <li>{{ $t('contract-design.boldItalicUnderline') }}</li>
                    <li>{{ $t('contract-design.headingListQuote') }}</li>
                    <li>{{ $t('contract-design.insertContent') }}</li>
                  </ul>
                </div>
              </template>
            </ElForm>
          </div>
        </ElScrollbar>
      </ElTabPane>

      <!-- 模板设置 -->
      <ElTabPane
        :label="$t('contract-design.templatePanel')"
        name="template"
        class="h-full"
      >
        <ElScrollbar class="h-full">
          <div class="p-4">
            <ElForm label-position="top" size="small">
              <ElFormItem :label="$t('contract-design.templateName')">
                <ElInput
                  :model-value="templateConfig.name"
                  @change="(val: string) => updateTemplateField('name', val)"
                />
              </ElFormItem>
              <ElFormItem :label="$t('contract-design.templateCode')">
                <ElInput
                  :model-value="templateConfig.code"
                  @change="(val: string) => updateTemplateField('code', val)"
                />
              </ElFormItem>
              <ElFormItem :label="$t('contract-design.templateCategory')">
                <ElInput
                  :model-value="templateConfig.category"
                  @change="
                    (val: string) => updateTemplateField('category', val)
                  "
                />
              </ElFormItem>
              <ElFormItem :label="$t('contract-design.templateDescription')">
                <ElInput
                  :model-value="templateConfig.description"
                  type="textarea"
                  :rows="3"
                  @change="
                    (val: string) => updateTemplateField('description', val)
                  "
                />
              </ElFormItem>

              <ElDivider>{{ $t('contract-design.pageSettings') }}</ElDivider>

              <ElFormItem :label="$t('contract-design.pageSize')">
                <ElSelect
                  :model-value="templateConfig.pageSize"
                  @change="
                    (val: 'A4' | 'A5' | 'Letter') =>
                      updateTemplateField('pageSize', val)
                  "
                >
                  <ElOption label="A4" value="A4" />
                  <ElOption label="A5" value="A5" />
                  <ElOption label="Letter" value="Letter" />
                </ElSelect>
              </ElFormItem>

              <ElFormItem :label="$t('contract-design.pageMargin')">
                <div class="grid grid-cols-2 gap-2">
                  <ElInputNumber
                    :model-value="templateConfig.pageMargin.top"
                    :min="0"
                    :max="200"
                    :placeholder="$t('contract-design.top')"
                    @change="(val: number) => updateMargin('top', val)"
                  />
                  <ElInputNumber
                    :model-value="templateConfig.pageMargin.right"
                    :min="0"
                    :max="200"
                    :placeholder="$t('contract-design.rightLabel')"
                    @change="(val: number) => updateMargin('right', val)"
                  />
                  <ElInputNumber
                    :model-value="templateConfig.pageMargin.bottom"
                    :min="0"
                    :max="200"
                    :placeholder="$t('contract-design.bottom')"
                    @change="(val: number) => updateMargin('bottom', val)"
                  />
                  <ElInputNumber
                    :model-value="templateConfig.pageMargin.left"
                    :min="0"
                    :max="200"
                    :placeholder="$t('contract-design.leftLabel')"
                    @change="(val: number) => updateMargin('left', val)"
                  />
                </div>
              </ElFormItem>
            </ElForm>
          </div>
        </ElScrollbar>
      </ElTabPane>

      <!-- 变量管理 -->
      <ElTabPane
        :label="$t('contract-design.variablePanel')"
        name="variables"
        class="h-full"
      >
        <ElScrollbar class="h-full">
          <div class="p-4">
            <div
              class="mb-4 rounded bg-[var(--el-color-info-light-9)] p-3 text-xs text-[var(--el-text-color-secondary)]"
            >
              <div class="mb-1 font-bold">
                {{ $t('contract-design.variableDescription') }}
              </div>
              <div>
                {{ $t('contract-design.variableDescText') }}
              </div>
            </div>

            <!-- 已使用的变量 -->
            <div v-if="templateConfig.variables.length > 0" class="mb-4">
              <div
                class="mb-2 text-xs font-bold text-[var(--el-text-color-primary)]"
              >
                {{ $t('contract-design.usedVariables') }} ({{
                  templateConfig.variables.length
                }})
              </div>
              <div
                v-for="variable in templateConfig.variables"
                :key="variable.code"
                class="mb-2 rounded border border-[var(--el-border-color)] p-2"
              >
                <div class="flex items-center justify-between">
                  <div class="text-sm font-medium">{{ variable.name }}</div>
                  <ElButton
                    type="danger"
                    text
                    size="small"
                    @click="store.removeVariable(variable.code)"
                  >
                    {{ $t('contract-design.remove') }}
                  </ElButton>
                </div>
                <div class="mt-1 flex items-center gap-2">
                  <span class="text-xs text-[var(--el-text-color-placeholder)]">
                    {{ variable.code }}
                  </span>
                  <span
                    class="rounded px-1.5 py-0.5 text-xs"
                    :class="{
                      'bg-[var(--el-color-danger-light-9)] text-[var(--el-color-danger)]':
                        variable.required,
                      'bg-[var(--el-fill-color)] text-[var(--el-text-color-secondary)]':
                        !variable.required,
                    }"
                  >
                    {{ variable.required ? '必填' : '选填' }}
                  </span>
                  <span
                    class="rounded bg-[var(--el-fill-color)] px-1.5 py-0.5 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    {{ variableTypeLabels[variable.type] || variable.type }}
                  </span>
                </div>
              </div>
            </div>
            <div
              v-else
              class="mb-4 py-8 text-center text-sm text-[var(--el-text-color-placeholder)]"
            >
              {{ $t('contract-design.noVariablesText') }}
            </div>

            <!-- 可用变量列表 -->
            <ElDivider>
              {{ $t('contract-design.availableVariables') }}
            </ElDivider>
            <div class="grid grid-cols-2 gap-2">
              <div
                v-for="v in predefinedVariables"
                :key="v.code"
                class="cursor-pointer rounded border border-[var(--el-border-color)] p-2 text-xs transition-colors hover:border-[var(--el-color-primary)] hover:bg-[var(--el-color-primary-light-9)]"
                :class="{
                  'border-[var(--el-color-success)] bg-[var(--el-color-success-light-9)]':
                    isVariableUsed(v.code),
                }"
                @click="addVariableToTemplate(v)"
              >
                <div class="font-medium">{{ v.name }}</div>
                <div class="mt-0.5 text-[var(--el-text-color-placeholder)]">
                  {{ v.code }}
                </div>
              </div>
            </div>
          </div>
        </ElScrollbar>
      </ElTabPane>
    </ElTabs>
  </div>
</template>

<style scoped>
:deep(.el-tabs__content) {
  height: calc(100% - 40px);
  overflow: hidden;
}

:deep(.el-tab-pane) {
  height: 100%;
}
</style>
