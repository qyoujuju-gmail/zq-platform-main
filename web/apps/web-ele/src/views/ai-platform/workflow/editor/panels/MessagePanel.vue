<script setup lang="ts">
import { ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElForm, ElFormItem, ElInput, ElOption, ElSelect } from 'element-plus';

import SmartInput from '../components/SmartInput.vue';

const props = defineProps<{ data: any; nodeId: string }>();
const emit = defineEmits(['update']);

const form = ref({
  label: $t('ai-platform.workflow.panels.message.label'),
  content: '',
  message_role: props.data.message_role || 'intermediate',
  ...props.data,
});

watch(
  form,
  (val) => {
    emit('update', { ...props.data, ...val });
  },
  { deep: true },
);
</script>

<template>
  <ElForm label-position="top" size="small" class="space-y-4">
    <ElFormItem :label="$t('ai-platform.workflow.panels.common.nodeName')">
      <ElInput
        v-model="form.label"
        :placeholder="$t('ai-platform.workflow.panels.message.placeholder')"
      />
    </ElFormItem>

    <ElFormItem :label="$t('ai-platform.workflow.panels.message.messageRole')">
      <ElSelect v-model="form.message_role" class="w-full">
        <ElOption
          :label="$t('ai-platform.workflow.panels.message.roleIntermediate')"
          value="intermediate"
        />
        <ElOption
          :label="$t('ai-platform.workflow.panels.message.roleFinal')"
          value="final"
        />
      </ElSelect>
      <div class="text-muted-foreground mt-1 text-xs">
        {{ $t('ai-platform.workflow.panels.message.messageRoleHint') }}
      </div>
    </ElFormItem>

    <ElFormItem>
      <template #label>
        <span>{{ $t('ai-platform.workflow.panels.message.content') }}</span>
        <span class="text-destructive ml-1">*</span>
      </template>
      <SmartInput
        v-model="form.content"
        :current-node-id="nodeId"
        type="textarea"
        :rows="6"
        :placeholder="
          $t('ai-platform.workflow.panels.message.contentPlaceholder')
        "
      />
      <div class="text-muted-foreground mt-1 text-xs">
        {{ $t('ai-platform.workflow.panels.message.contentHint') }}
      </div>
    </ElFormItem>
  </ElForm>
</template>
