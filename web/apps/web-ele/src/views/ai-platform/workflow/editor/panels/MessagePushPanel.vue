<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import {
  ElDivider,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElOption,
  ElSelect,
} from 'element-plus';

import { DeptSelector } from '#/components/zq-form/dept-selector';
import { RoleSelector } from '#/components/zq-form/role-selector';
import { UserSelector } from '#/components/zq-form/user-selector';

import SmartInput from '../components/SmartInput.vue';

const props = defineProps<{ data: any; nodeId: string }>();
const emit = defineEmits(['update']);

function resolveInitialRecipientType(data: Record<string, any>) {
  if (data.recipientType === 'form_field') {
    return 'variable';
  }
  return data.recipientType || 'user';
}

function resolveInitialRecipientVariable(data: Record<string, any>) {
  if (data.recipientVariable) {
    return data.recipientVariable;
  }
  if (data.recipientType === 'form_field') {
    const fields = data.recipientFields?.length
      ? data.recipientFields
      : data.recipientField
        ? [data.recipientField]
        : [];
    return fields[0] || '';
  }
  return '';
}

function buildFormState(data: Record<string, any> = {}) {
  return {
    ...data,
    label: data.label || $t('ai-platform.workflow.panels.message_push.label'),
    recipientType: resolveInitialRecipientType(data),
    recipients: data.recipients || [],
    recipientLevel: data.recipientLevel ?? 1,
    recipientVariable: resolveInitialRecipientVariable(data),
    channels: data.channels?.length ? data.channels : ['site'],
    title: data.title || '',
    content: data.content || '',
    msg_type: data.msg_type || 'system',
    link_type: data.link_type || '',
    link_id: data.link_id || '',
    output_variable: data.output_variable || 'message_push_result',
  };
}

const form = ref(buildFormState(props.data || {}));

function buildPayload(data: Record<string, any>) {
  const payload = { ...data };
  delete payload.recipientFieldsText;
  if (payload.recipientType === 'variable') {
    delete payload.recipientFields;
    delete payload.recipientField;
    delete payload.recipientFieldMappings;
  }
  return payload;
}

const recipientTypeOptions = computed(() => [
  {
    value: 'user',
    label: $t('workflow-designer.property.assignee.types.user'),
  },
  {
    value: 'role',
    label: $t('workflow-designer.property.assignee.types.role'),
  },
  {
    value: 'department',
    label: $t('workflow-designer.property.assignee.types.department'),
  },
  {
    value: 'superior',
    label: $t('workflow-designer.property.assignee.types.superior'),
  },
  {
    value: 'manager',
    label: $t('workflow-designer.property.assignee.types.manager'),
  },
  {
    value: 'initiator',
    label: $t('workflow-designer.property.assignee.types.initiator'),
  },
  {
    value: 'variable',
    label: $t('ai-platform.workflow.panels.message_push.recipientTypeVariable'),
  },
]);

const channelOptions = computed(() => [
  { value: 'site', label: $t('message.send.channelSite') },
  { value: 'chat', label: $t('workflow-designer.property.notify.channelTypes.chat') },
  { value: 'email', label: $t('message.send.channelEmail') },
  { value: 'sms', label: $t('workflow-designer.property.notify.channelTypes.sms') },
  { value: 'wechat', label: $t('message.send.channelWechat') },
  { value: 'dingtalk', label: $t('message.send.channelDingtalk') },
  { value: 'feishu', label: $t('message.send.channelFeishu') },
  { value: 'dingtalk_todo', label: $t('message.send.channelDingtalkTodo') },
  { value: 'wechat_mp', label: $t('message.send.channelWechatMp') },
]);

const msgTypeOptions = computed(() => [
  {
    value: 'system',
    label: $t('ai-platform.workflow.panels.message_push.msgTypeSystem'),
  },
  {
    value: 'workflow',
    label: $t('ai-platform.workflow.panels.message_push.msgTypeWorkflow'),
  },
  {
    value: 'todo',
    label: $t('ai-platform.workflow.panels.message_push.msgTypeTodo'),
  },
]);

watch(
  form,
  (val) => {
    emit('update', buildPayload(val));
  },
  { deep: true },
);
</script>

<template>
  <ElForm label-position="top" size="small" class="space-y-4">
    <ElFormItem :label="$t('ai-platform.workflow.panels.common.nodeName')">
      <ElInput
        v-model="form.label"
        :placeholder="$t('ai-platform.workflow.panels.message_push.placeholder')"
      />
    </ElFormItem>

    <ElDivider>{{ $t('ai-platform.workflow.panels.message_push.recipientSection') }}</ElDivider>

    <ElFormItem :label="$t('workflow-designer.property.notify.recipientType')">
      <ElSelect v-model="form.recipientType" class="w-full">
        <ElOption
          v-for="opt in recipientTypeOptions"
          :key="opt.value"
          :value="opt.value"
          :label="opt.label"
        />
      </ElSelect>
    </ElFormItem>

    <ElFormItem
      v-if="form.recipientType === 'user'"
      :label="$t('workflow-designer.property.assignee.selectUser')"
    >
      <UserSelector v-model="form.recipients" multiple />
    </ElFormItem>

    <ElFormItem
      v-if="form.recipientType === 'role'"
      :label="$t('workflow-designer.property.assignee.selectRole')"
    >
      <RoleSelector v-model="form.recipients" multiple />
    </ElFormItem>

    <ElFormItem
      v-if="form.recipientType === 'department'"
      :label="$t('workflow-designer.property.assignee.selectDept')"
    >
      <DeptSelector v-model="form.recipients" multiple />
    </ElFormItem>

    <ElFormItem
      v-if="form.recipientType === 'superior' || form.recipientType === 'manager'"
      :label="$t('workflow-designer.property.assignee.superiorLevel')"
    >
      <ElInputNumber v-model="form.recipientLevel" :min="1" :max="10" />
      <div class="text-muted-foreground mt-1 text-xs">
        {{ $t('workflow-designer.property.assignee.superiorLevelHint') }}
      </div>
    </ElFormItem>

    <ElFormItem
      v-if="form.recipientType === 'variable'"
      :label="$t('ai-platform.workflow.panels.message_push.recipientVariable')"
    >
      <SmartInput
        v-model="form.recipientVariable"
        :current-node-id="nodeId"
        :placeholder="$t('ai-platform.workflow.panels.message_push.recipientVariablePlaceholder')"
      />
      <div class="text-muted-foreground mt-1 text-xs">
        {{ $t('ai-platform.workflow.panels.message_push.recipientVariableHint') }}
      </div>
    </ElFormItem>

    <ElDivider>{{ $t('ai-platform.workflow.panels.message_push.contentSection') }}</ElDivider>

    <ElFormItem :label="$t('workflow-designer.property.notify.channels')">
      <ElSelect
        v-model="form.channels"
        class="w-full"
        multiple
        collapse-tags
        collapse-tags-tooltip
        :placeholder="$t('workflow-designer.property.notify.channelPlaceholder')"
      >
        <ElOption
          v-for="opt in channelOptions"
          :key="opt.value"
          :value="opt.value"
          :label="opt.label"
        />
      </ElSelect>
    </ElFormItem>

    <ElFormItem :label="$t('ai-platform.workflow.panels.message_push.msgType')">
      <ElSelect v-model="form.msg_type" class="w-full">
        <ElOption
          v-for="opt in msgTypeOptions"
          :key="opt.value"
          :value="opt.value"
          :label="opt.label"
        />
      </ElSelect>
    </ElFormItem>

    <ElFormItem :label="$t('workflow-designer.property.notify.title')">
      <SmartInput
        v-model="form.title"
        :current-node-id="nodeId"
        :placeholder="$t('ai-platform.workflow.panels.message_push.titlePlaceholder')"
      />
    </ElFormItem>

    <ElFormItem :label="$t('workflow-designer.property.notify.content')">
      <SmartInput
        v-model="form.content"
        :current-node-id="nodeId"
        type="textarea"
        :rows="5"
        :placeholder="$t('ai-platform.workflow.panels.message_push.contentPlaceholder')"
      />
    </ElFormItem>

    <ElDivider>{{ $t('ai-platform.workflow.panels.message_push.linkSection') }}</ElDivider>

    <ElFormItem :label="$t('ai-platform.workflow.panels.message_push.linkType')">
      <SmartInput
        v-model="form.link_type"
        :current-node-id="nodeId"
        :placeholder="$t('ai-platform.workflow.panels.message_push.linkTypePlaceholder')"
      />
    </ElFormItem>

    <ElFormItem :label="$t('ai-platform.workflow.panels.message_push.linkId')">
      <SmartInput
        v-model="form.link_id"
        :current-node-id="nodeId"
        :placeholder="$t('ai-platform.workflow.panels.message_push.linkIdPlaceholder')"
      />
    </ElFormItem>

    <ElFormItem :label="$t('ai-platform.workflow.panels.message_push.outputVariable')">
      <ElInput
        v-model="form.output_variable"
        :placeholder="$t('ai-platform.workflow.panels.message_push.outputVariablePlaceholder')"
      />
    </ElFormItem>
  </ElForm>
</template>
