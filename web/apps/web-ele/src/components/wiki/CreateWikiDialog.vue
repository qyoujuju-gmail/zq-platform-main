<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useI18n } from '@vben/locales'
import {
  ElForm, ElFormItem, ElInput, ElSelect, ElOption, ElMessage,
} from 'element-plus'
import { ZqDialog } from '#/components/zq-dialog'
import { useWikiStore } from '#/store/wiki'
import ImageSelector from '#/components/zq-form/image-selector/image-selector.vue'

const props = defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  created: [spaceId: string]
}>()

const { t } = useI18n()
const wikiStore = useWikiStore()

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const saving = ref(false)
const form = ref({
  name: '',
  description: '',
  category: 'default',
  visibility: 'private',
  avatar: undefined as string | undefined,
})

const categories = computed(() => [
  { value: 'default', label: t('wiki.categoryDefault') },
  { value: 'tech', label: t('wiki.categoryTech') },
  { value: 'product', label: t('wiki.categoryProduct') },
  { value: 'design', label: t('wiki.categoryDesign') },
  { value: 'business', label: t('wiki.categoryBusiness') },
  { value: 'other', label: t('wiki.categoryOther') },
])

const visibilityOptions = computed(() => [
  { value: 'private', label: t('wiki.private') },
  { value: 'team', label: t('wiki.team') },
  { value: 'public', label: t('wiki.public') },
])

watch(() => props.modelValue, (v) => {
  if (v) {
    form.value = { name: '', description: '', category: 'default', visibility: 'private', avatar: undefined }
  }
})

async function handleCreate() {
  const name = form.value.name.trim()
  if (!name) {
    ElMessage.warning(t('wiki.spaceNamePlaceholder'))
    return
  }
  saving.value = true
  try {
    const id = await wikiStore.createSpace({
      name,
      description: form.value.description.trim() || undefined,
      category: form.value.category,
      visibility: form.value.visibility,
      avatar: form.value.avatar || undefined,
    })
    if (id) {
      visible.value = false
      emit('created', id)
    }
  } catch {
    ElMessage.error('Failed')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="t('wiki.createSpace')"
    width="480px"
    :confirm-loading="saving"
    @confirm="handleCreate"
  >
    <ElForm label-position="top">
      <ElFormItem :label="t('wiki.avatar')">
        <ImageSelector
          v-model="form.avatar"
          :size="72"
          enable-crop
          :crop-aspect-ratio="1"
          crop-shape="circle"
          source="wiki"
        />
      </ElFormItem>
      <ElFormItem :label="t('wiki.spaceName')" required>
        <ElInput
          v-model="form.name"
          :placeholder="t('wiki.spaceNamePlaceholder')"
          maxlength="200"
          show-word-limit
          @keyup.enter="handleCreate"
        />
      </ElFormItem>
      <ElFormItem :label="t('wiki.spaceDescription')">
        <ElInput
          v-model="form.description"
          type="textarea"
          :rows="3"
          :placeholder="t('wiki.spaceDescriptionPlaceholder')"
          maxlength="500"
        />
      </ElFormItem>
      <ElFormItem :label="t('wiki.category')">
        <ElSelect v-model="form.category" class="w-full">
          <ElOption
            v-for="c in categories"
            :key="c.value"
            :label="c.label"
            :value="c.value"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem :label="t('wiki.visibility')">
        <ElSelect v-model="form.visibility" class="w-full">
          <ElOption
            v-for="v in visibilityOptions"
            :key="v.value"
            :label="v.label"
            :value="v.value"
          />
        </ElSelect>
      </ElFormItem>
    </ElForm>
  </ZqDialog>
</template>
