<script setup lang="ts">
import { computed, onMounted, onUnmounted, provide, reactive, ref, watch } from 'vue';
import { useRoute } from 'vue-router';

import { Check } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElEmpty, ElForm, ElMessage } from 'element-plus';

import PreviewItem from '#/components/form-design/components/PreviewItem.vue';
import { ensureSubmitCodeGenerators } from '#/components/form-design/utils/ensureSubmitCodeGenerators';
import {
  getFormDesignPreviewStorageKey,
  readFormDesignPreviewPayload,
  subscribeFormDesignPreview,
  type FormDesignPreviewPayload,
} from '#/components/form-design/utils/formDesignPreviewSync';
import { useFormData } from '#/views/online-dev/form-manager/composables/useFormData';
import { resolveFormContainerStyle } from '#/utils/form-container-style';

defineOptions({ name: 'FormDesignPreview' });

const route = useRoute();

const sessionId = computed(() => String(route.query.sid || ''));
const conf = ref<Record<string, unknown> | null>(null);
const formCode = ref('');
const formName = ref('');
const formData = reactive<Record<string, unknown>>({});
const formRef = ref();
const ready = ref(false);
const loadFailed = ref(false);
const submitting = ref(false);
const renderVersion = ref(0);

let unsubscribePreview: (() => void) | null = null;

const { initFormData, resetFormData } = useFormData(formData);

const formConf = computed(() => {
  return (
    conf.value || {
      items: [],
      labelWidth: 100,
      labelPosition: 'right',
      size: 'default',
    }
  );
});

const formItems = computed(() => {
  const items = formConf.value?.items;
  return Array.isArray(items) ? items : [];
});

const formContainerStyle = computed(() =>
  resolveFormContainerStyle(formConf.value as Record<string, any>, {
    defaultPadding: 48,
    defaultMaxWidth: '1200px',
    borderRadius: 12,
    noBorderRadius: 12,
  }),
);

const pageTitle = computed(() => {
  const name = formName.value?.trim();
  return name
    ? `${$t('form-design.preview.title')} - ${name}`
    : $t('form-design.preview.title');
});

provide(
  'codeGeneratorFormItems',
  computed(() => formItems.value),
);
provide(
  'formDesignTableConfigs',
  computed(() => formConf.value?.tableConfigs || []),
);

function applyPayload(payload: FormDesignPreviewPayload) {
  conf.value = JSON.parse(JSON.stringify(payload.formConf));
  formCode.value = payload.formCode || '';
  formName.value = payload.formName || '';
  renderVersion.value += 1;
  ready.value = true;
  loadFailed.value = false;
}

function reinitFormData() {
  resetFormData();
  if (formConf.value?.items) {
    initFormData(formConf.value.items as any[], formConf.value.tableConfigs);
  }
}

watch(
  () => conf.value,
  () => {
    reinitFormData();
  },
);

async function handleConfirm() {
  if (!formRef.value) {
    return;
  }

  submitting.value = true;
  try {
    await formRef.value.validate();
    if (formCode.value && formConf.value?.items) {
      await ensureSubmitCodeGenerators(
        formConf.value.items as any[],
        formData,
        formCode.value,
      );
    }
    ElMessage.success($t('form-design.message.validateSuccess'));
    console.log($t('form-design.preview.submitData'), formData);
  } catch {
    ElMessage.error($t('form-design.message.validateError'));
  } finally {
    submitting.value = false;
  }
}

onMounted(() => {
  const sid = sessionId.value;
  if (!sid) {
    loadFailed.value = true;
    return;
  }

  const initial = readFormDesignPreviewPayload(sid);
  if (initial?.formConf) {
    applyPayload(initial);
  } else {
    loadFailed.value = true;
  }

  const unsubscribeChannel = subscribeFormDesignPreview(sid, applyPayload);
  const storageKey = getFormDesignPreviewStorageKey(sid);
  const handleStorage = (event: StorageEvent) => {
    if (event.key !== storageKey || !event.newValue) {
      return;
    }
    try {
      applyPayload(JSON.parse(event.newValue) as FormDesignPreviewPayload);
    } catch {
      // ignore malformed payload
    }
  };
  window.addEventListener('storage', handleStorage);

  unsubscribePreview = () => {
    unsubscribeChannel();
    window.removeEventListener('storage', handleStorage);
  };
});

onUnmounted(() => {
  unsubscribePreview?.();
});
</script>

<template>
  <div class="form-page-container">
    <div class="form-page-header">
      <div class="header-content">
        <div class="header-back">
          <h1 class="header-title">{{ pageTitle }}</h1>
          <p v-if="ready" class="header-description">
            {{ $t('form-design.preview.realtimeHint') }}
          </p>
        </div>
        <div class="header-center" />
        <div class="header-actions">
          <ElButton
            v-if="ready"
            type="primary"
            :icon="Check"
            :loading="submitting"
            @click="handleConfirm"
          >
            {{ $t('form-design.preview.submit') }}
          </ElButton>
        </div>
      </div>
    </div>

    <div class="form-page-content">
      <ElEmpty
        v-if="loadFailed"
        :description="$t('form-design.preview.loadFailed')"
      />
      <ElEmpty
        v-else-if="!ready"
        :description="$t('form-design.preview.waitingForData')"
      />
      <div
        v-else
        class="form-container"
        :style="formContainerStyle"
      >
        <ElForm
          ref="formRef"
          :model="formData"
          :label-width="`${formConf.labelWidth || 100}px`"
          :label-position="(formConf.labelPosition as 'left' | 'right' | 'top') || 'right'"
          :size="(formConf.size as 'default' | 'large' | 'small') || 'default'"
          :disabled="Boolean(formConf.disabled)"
          :style="{
            '--el-form-item-margin-bottom': `${formConf.itemSpacing || 18}px`,
          }"
        >
          <PreviewItem
            v-for="item in formItems"
            :key="`${renderVersion}-${String(item.id)}`"
            :item="item"
            :model-value="formData"
            :form-code="formCode"
            preview-mode
          />
        </ElForm>
      </div>
    </div>
  </div>
</template>

<style scoped>
.form-page-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
}

.form-page-header {
  flex-shrink: 0;
  padding: 16px 24px;
  background-color: var(--el-bg-color);
  border-bottom: 2px solid var(--el-bg-color-page);
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.header-back {
  flex: 1;
  min-width: 0;
}

.header-center {
  flex-shrink: 0;
}

.header-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  line-height: 1.5;
}

.header-description {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
}

.header-actions {
  flex-shrink: 0;
}

.form-page-content {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  background-color: var(--el-bg-color-page);
}

.form-container {
  margin: 0 auto;
}

.form-page-content {
  scrollbar-width: thin;
  scrollbar-color: var(--el-border-color) transparent;
}

.form-page-content::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

.form-page-content::-webkit-scrollbar-thumb {
  background-color: var(--el-border-color);
  border-radius: 3px;
}

.form-page-content::-webkit-scrollbar-thumb:hover {
  background-color: var(--el-border-color-dark);
}

.form-page-content::-webkit-scrollbar-track {
  background-color: transparent;
}
</style>
