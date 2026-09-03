<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useI18n } from '@vben/locales'
import { ElDialog, ElForm, ElFormItem, ElInput, ElButton, ElMessage } from 'element-plus'
import { createTemplateFromDocumentApi } from '#/api/smart-table'

const props = defineProps<{
  modelValue: boolean
  documentId: string
  documentName: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  saved: []
}>()

const { t } = useI18n()

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const saving = ref(false)
const form = ref({
  name: '',
  description: '',
  category: 'custom',
})

watch(() => props.modelValue, (v) => {
  if (v) {
    form.value = {
      name: props.documentName ? `${props.documentName} - ${t('template.templateSuffix')}` : '',
      description: '',
      category: 'custom',
    }
  }
})

async function handleSave() {
  if (!form.value.name.trim()) {
    ElMessage.warning(t('template.nameRequired'))
    return
  }
  saving.value = true
  try {
    await createTemplateFromDocumentApi(props.documentId, {
      name: form.value.name.trim(),
      description: form.value.description.trim() || undefined,
      category: form.value.category,
      content: {},
    })
    ElMessage.success(t('template.saveSuccess'))
    dialogVisible.value = false
    emit('saved')
  } catch (e) {
    ElMessage.error(t('template.saveFailed'))
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <ElDialog
    v-model="dialogVisible"
    :title="t('template.saveAsTemplate')"
    width="480px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <ElForm label-position="top">
      <ElFormItem :label="t('template.name')" required>
        <ElInput
          v-model="form.name"
          :placeholder="t('template.namePlaceholder')"
          maxlength="200"
          show-word-limit
        />
      </ElFormItem>
      <ElFormItem :label="t('template.description')">
        <ElInput
          v-model="form.description"
          type="textarea"
          :rows="3"
          :placeholder="t('template.descriptionPlaceholder')"
        />
      </ElFormItem>
      <ElFormItem :label="t('template.categoryLabel')">
        <ElInput
          v-model="form.category"
          :placeholder="t('template.categoryPlaceholder')"
        />
      </ElFormItem>
    </ElForm>
    <template #footer>
      <ElButton @click="dialogVisible = false">{{ t('common.cancel') }}</ElButton>
      <ElButton type="primary" :loading="saving" @click="handleSave">
        {{ t('template.save') }}
      </ElButton>
    </template>
  </ElDialog>
</template>
