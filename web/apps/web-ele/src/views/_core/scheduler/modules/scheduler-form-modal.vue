<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { SchedulerJob } from '#/api/core/scheduler';

import { computed, ref, watch } from 'vue';

import { useVbenForm } from '@vben/common-ui';
import { $t } from '@vben/locales';

import { ElButton } from 'element-plus';

import {
  createSchedulerJobApi,
  updateSchedulerJobApi,
} from '#/api/core/scheduler';

import { useAppContextStore } from '#/store/app-context';

import { useJobFormSchema } from '../data';

const WORKFLOW_TASK_FUNC = 'scheduler.workflow_task.execute_workflow_task';

const emit = defineEmits(['success']);

const appContextStore = useAppContextStore();

const formData = ref<SchedulerJob>();
const triggerType = ref<'cron' | 'date' | 'interval'>('cron');
const visible = ref(false);
const confirmLoading = ref(false);

const getTitle = computed(() => {
  return formData.value?.id
    ? $t('scheduler.editJob')
    : $t('scheduler.createJob');
});

const formSchema = computed(() => useJobFormSchema() as any);

const [Form, formApi] = useVbenForm({
  layout: 'vertical',
  schema: formSchema as any,
  showDefaultActions: false,
});

function resetForm() {
  formApi.resetForm();
  formApi.setValues(formData.value || {});
}

function handleTriggerTypeChange(value: string) {
  triggerType.value = value as 'cron' | 'date' | 'interval';
}

async function onSubmit() {
  const { valid } = await formApi.validate();
  if (valid) {
    confirmLoading.value = true;
    const data = await formApi.getValues();
    try {
      if (data.task_mode === 'workflow' && data.task_kwargs_workflow_code) {
        data.task_func = WORKFLOW_TASK_FUNC;
        let kwargs: Record<string, any> = {};
        if (data.task_kwargs) {
          try {
            kwargs = JSON.parse(data.task_kwargs);
          } catch {
            kwargs = {};
          }
        }
        kwargs.workflow_code = data.task_kwargs_workflow_code;
        data.task_kwargs = JSON.stringify(kwargs);
      }
      delete data.task_kwargs_workflow_code;
      delete data.task_mode;

      if (!formData.value?.id) {
        data.application_id = appContextStore.currentApp?.id;
      }
      await (formData.value?.id
        ? updateSchedulerJobApi(formData.value.id, data as any)
        : createSchedulerJobApi(data as any));
      visible.value = false;
      emit('success');
    } finally {
      confirmLoading.value = false;
    }
  }
}

function open(data?: SchedulerJob) {
  visible.value = true;
  if (data) {
    formData.value = data;
    triggerType.value = data.trigger_type;

    const values: any = { ...data, task_mode: 'function' };
    if (
      data.task_func === WORKFLOW_TASK_FUNC &&
      data.task_kwargs
    ) {
      try {
        const kwargs = JSON.parse(data.task_kwargs);
        if (kwargs.workflow_code) {
          values.task_kwargs_workflow_code = kwargs.workflow_code;
          values.task_mode = 'workflow';
        }
      } catch {
        // ignore parse error
      }
    }
    formApi.setValues(values);
  } else {
    formData.value = undefined;
    triggerType.value = 'cron';
    formApi.resetForm();
  }
}

defineExpose({
  open,
});

watch(
  () => triggerType.value,
  () => {
    // 触发表单重新渲染
  },
);
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="getTitle"
    :confirm-loading="confirmLoading"
    width="800px"
    @confirm="onSubmit"
  >
    <Form class="mx-4" @trigger-type-change="handleTriggerTypeChange" />
    <template #footer-left>
      <ElButton @click="resetForm">
        {{ $t('common.reset') || '重置' }}
      </ElButton>
    </template>
  </ZqDialog>
</template>
