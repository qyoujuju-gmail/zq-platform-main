<script lang="ts" setup>
import type { FieldPermissions } from '#/api/online-dev/form-data-api';
import type { FormMeta } from '#/api/online-dev/form-manager';

import { computed, provide } from 'vue';

import { Page } from '@vben/common-ui';
import { ArrowLeft, Save } from '@vben/icons';

import { ElButton, ElForm } from 'element-plus';

import PreviewItem from '#/components/form-design/components/PreviewItem.vue';
import type { FormLayoutCrudMode } from '#/views/online-dev/form-render/composables/useFormLayoutCrud';

const props = defineProps<{
  formCode: string;
  formMeta: FormMeta | null;
  layoutMode: FormLayoutCrudMode;
  layoutEditId: string | null;
  layoutLoading: boolean;
  layoutSaving: boolean;
  layoutFormData: Record<string, any>;
  layoutFieldPermissions: FieldPermissions;
  layoutFormContainerStyle: Record<string, any>;
  layoutPageTitle: string;
  layoutIsFormReadonly: boolean;
  layoutIsReadonly: boolean;
  formConf: Record<string, any>;
  showBackButton?: boolean;
}>();

const emit = defineEmits<{
  back: [];
  save: [];
}>();

const layoutFormRef = defineModel<any>('layoutFormRef');

provide(
  'codeGeneratorFormItems',
  computed(() => props.formConf?.items || []),
);
provide(
  'formDesignTableConfigs',
  computed(() => props.formConf?.tableConfigs || []),
);
provide('formRenderRef', layoutFormRef);
</script>

<template>
  <Page
    :title="layoutPageTitle"
    :height-offset="36"
    auto-content-height
  >
    <template #title>
      <div class="header-back flex items-center gap-2">
        <ElButton
          v-if="showBackButton"
          :icon="ArrowLeft"
          text
          @click="emit('back')"
        >
          返回
        </ElButton>
        <h1 class="header-title">{{ layoutPageTitle }}</h1>
      </div>
    </template>
    <template #extra>
      <div class="flex items-center gap-2">
        <ElButton
          v-if="!layoutIsReadonly"
          type="primary"
          :icon="Save"
          :loading="layoutSaving"
          @click="emit('save')"
        >
          保存
        </ElButton>
      </div>
    </template>

    <div v-loading="layoutLoading" class="h-full">
      <div
        v-if="!layoutLoading && formMeta"
        class="form-container"
        :style="layoutFormContainerStyle"
      >
        <ElForm
          ref="layoutFormRef"
          :model="layoutFormData"
          :label-width="`${formConf.labelWidth || 100}px`"
          :label-position="formConf.labelPosition || 'right'"
          :size="formConf.size || 'default'"
          :style="{
            '--el-form-item-margin-bottom': `${formConf.itemSpacing || 18}px`,
          }"
        >
          <PreviewItem
            v-for="item in formConf.items"
            :key="item.id"
            :item="item"
            :model-value="layoutFormData"
            :is-edit="layoutMode !== 'add'"
            :form-readonly="layoutIsFormReadonly"
            :field-permissions="layoutFieldPermissions"
            :form-code="formCode"
            :edit-id="layoutEditId ?? undefined"
          />
        </ElForm>
      </div>

      <div v-else-if="!layoutLoading && !formMeta" class="empty-state">
        <p class="text-muted-foreground">表单配置不存在</p>
      </div>
    </div>
  </Page>
</template>

<style scoped>
.header-back {
  flex-shrink: 0;
}

.empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 400px;
}
</style>
