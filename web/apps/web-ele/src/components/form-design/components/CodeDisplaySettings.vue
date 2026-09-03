<script setup lang="ts">
import type { FormItemSchema } from '../store/formDesignStore';

import { $t } from '@vben/locales';

import { ElFormItem, ElInput, ElOption, ElSelect, ElSwitch } from 'element-plus';

defineProps<{
  activeItem: FormItemSchema;
  availableFields: Array<{ label: string; value: string }>;
  sectionKey?: string;
}>();
</script>

<template>
  <ElFormItem :label="$t('form-design.qrcode.dataSource')">
    <ElSelect v-model="activeItem.props.dataSource">
      <ElOption
        value="static"
        :label="$t('form-design.qrcode.dataSourceStatic')"
      />
      <ElOption
        value="field"
        :label="$t('form-design.qrcode.dataSourceField')"
      />
      <ElOption
        value="formula"
        :label="$t('form-design.qrcode.dataSourceFormula')"
      />
    </ElSelect>
  </ElFormItem>
  <ElFormItem
    v-if="activeItem.props.dataSource === 'static'"
    :label="$t('form-design.qrcode.placeholder')"
  >
    <ElInput
      v-model="activeItem.defaultValue"
      type="textarea"
      :rows="3"
      :placeholder="$t('form-design.qrcode.placeholder')"
    />
  </ElFormItem>
  <ElFormItem
    v-if="activeItem.props.dataSource === 'field'"
    :label="$t('form-design.qrcode.boundField')"
  >
    <ElSelect v-model="activeItem.props.boundField" filterable clearable>
      <ElOption
        v-for="field in availableFields"
        :key="field.value"
        :value="field.value"
        :label="field.label"
      />
    </ElSelect>
  </ElFormItem>
  <ElFormItem
    v-if="activeItem.props.dataSource === 'formula'"
    :label="$t('form-design.qrcode.formula')"
  >
    <ElInput
      v-model="activeItem.props.formula"
      type="textarea"
      :rows="2"
      :placeholder="$t('form-design.qrcode.formulaPlaceholder')"
    />
  </ElFormItem>
  <ElFormItem :label="$t('form-design.qrcode.showContent')">
    <ElSwitch v-model="activeItem.props.showContent" />
  </ElFormItem>
  <ElFormItem :label="$t('form-design.qrcode.enableDownload')">
    <ElSwitch v-model="activeItem.props.enableDownload" />
  </ElFormItem>
  <ElFormItem :label="$t('form-design.qrcode.enableCopy')">
    <ElSwitch v-model="activeItem.props.enableCopy" />
  </ElFormItem>
</template>
