<script setup lang="ts">
import type {
  FormLifecycleActionType,
} from '#/components/form-design/store/formDesignStore';
import type {
  ListButtonEvent,
  ListButtonHook,
  ListButtonKey,
} from '../types/list-button-hook';

import { computed } from 'vue';

import { $t } from '@vben/locales';

import { Delete, Plus, Rank } from '@element-plus/icons-vue';
import {
  ElButton,
  ElCollapse,
  ElCollapseItem,
  ElFormItem,
  ElIcon,
  ElOption,
  ElSelect,
  ElSwitch,
} from 'element-plus';
import draggable from 'vuedraggable';
import { v4 as uuidv4 } from 'uuid';

import ActionHookConfigFields from './ActionHookConfigFields.vue';

const props = defineProps<{
  /** 仅展示指定按钮的钩子（嵌入按钮开关下方时使用） */
  button?: ListButtonKey;
  columns?: any[];
  modelValue: ListButtonHook[];
  queryFields?: any[];
  /** 主表业务主键字段名 */
  pkField?: string;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: ListButtonHook[]): void;
}>();

const buttonHooks = computed({
  get: () => props.modelValue || [],
  set: (val: ListButtonHook[]) => emit('update:modelValue', val),
});

const displayHooks = computed({
  get() {
    const all = buttonHooks.value || [];
    if (props.button) {
      return all
        .filter((hook) => hook.button === props.button)
        .sort((a, b) => (a.sort ?? 0) - (b.sort ?? 0));
    }
    return [...all].sort((a, b) => (a.sort ?? 0) - (b.sort ?? 0));
  },
  set(reordered: ListButtonHook[]) {
    reordered.forEach((hook, index) => {
      hook.sort = index;
    });
    if (props.button) {
      const others = buttonHooks.value.filter(
        (hook) => hook.button !== props.button,
      );
      buttonHooks.value = [...others, ...reordered];
      return;
    }
    buttonHooks.value = reordered;
  },
});

const BUTTON_OPTIONS: { label: string; value: ListButtonKey }[] = [
  { label: $t('form-manager.listDesign.addBtn'), value: 'add' },
  { label: $t('form-manager.listDesign.batchDeleteBtn'), value: 'batchDelete' },
  { label: $t('form-manager.listDesign.exportBtn'), value: 'export' },
  { label: $t('form-manager.listDesign.importBtn'), value: 'import' },
  { label: $t('form-manager.listDesign.viewBtn'), value: 'view' },
  { label: $t('form-manager.listDesign.editBtn'), value: 'edit' },
  { label: $t('form-manager.listDesign.deleteBtn'), value: 'delete' },
];

const EVENT_OPTIONS: { label: string; value: ListButtonEvent }[] = [
  { label: $t('form-manager.listDesign.buttonHooks.event.beforeClick'), value: 'beforeClick' },
  { label: $t('form-manager.listDesign.buttonHooks.event.afterClickSuccess'), value: 'afterClickSuccess' },
  { label: $t('form-manager.listDesign.buttonHooks.event.afterClickFail'), value: 'afterClickFail' },
];

const ACTION_OPTIONS: { label: string; value: FormLifecycleActionType }[] = [
  { label: $t('form-design.formLifecycle.action.script'), value: 'script' },
  { label: $t('form-design.formLifecycle.action.dataSource'), value: 'dataSource' },
  { label: $t('form-design.formLifecycle.action.redirect'), value: 'redirect' },
  { label: $t('form-design.formLifecycle.action.message'), value: 'message' },
  { label: $t('form-design.formLifecycle.action.workflow'), value: 'workflow' },
];

const HOOK_ACTION_TYPES = new Set<FormLifecycleActionType>([
  'script',
  'dataSource',
  'redirect',
  'message',
  'workflow',
]);

function createDefaultHook(sort: number, button: ListButtonKey = 'add'): ListButtonHook {
  return {
    id: uuidv4(),
    enabled: true,
    button: props.button || button,
    event: 'beforeClick',
    actionType: 'message',
    actionConfig: {
      message: '',
      messageType: 'success',
    },
    blockOnError: false,
    sort,
  };
}

function addHook() {
  const targetButton = props.button || 'add';
  const hooksForButton = buttonHooks.value.filter(
    (hook) => hook.button === targetButton,
  );
  const hooks = [...buttonHooks.value];
  hooks.push(createDefaultHook(hooksForButton.length, targetButton));
  buttonHooks.value = hooks;
}

function removeHook(id: string) {
  buttonHooks.value = buttonHooks.value.filter((h) => h.id !== id);
  updateSort();
}

function updateSort() {
  buttonHooks.value.forEach((hook, index) => {
    hook.sort = index;
  });
}

function onDragEnd() {
  if (props.button) {
    displayHooks.value.forEach((hook, index) => {
      hook.sort = index;
    });
    return;
  }
  updateSort();
}

function ensureActionConfig(hook: ListButtonHook) {
  if (!hook.actionConfig) {
    hook.actionConfig = {};
  }
}

function getHookSummary(hook: ListButtonHook) {
  const eventLabel =
    EVENT_OPTIONS.find((o) => o.value === hook.event)?.label || hook.event;
  const actionLabel =
    ACTION_OPTIONS.find((o) => o.value === hook.actionType)?.label ||
    hook.actionType;
  if (props.button) {
    return `${eventLabel} · ${actionLabel}`;
  }
  const buttonLabel =
    BUTTON_OPTIONS.find((o) => o.value === hook.button)?.label || hook.button;
  return `${buttonLabel} · ${eventLabel} · ${actionLabel}`;
}

function isBlockingEvent(event: ListButtonEvent) {
  return event === 'beforeClick';
}

function onActionTypeChange(hook: ListButtonHook, type: FormLifecycleActionType) {
  ensureActionConfig(hook);
  if (type === 'workflow' && hook.actionConfig.async === undefined) {
    hook.actionConfig.async = true;
  }
}
</script>

<template>
  <div class="list-button-hooks" :class="{ 'list-button-hooks--embedded': !!button }">
    <div class="mb-2 flex items-center justify-between gap-2">
      <span
        v-if="button"
        class="text-xs text-[var(--el-text-color-secondary)]"
      >
        {{ $t('form-manager.listDesign.buttonHooks.embeddedTip') }}
      </span>
      <span v-else />
      <ElButton type="primary" link size="small" :icon="Plus" @click="addHook">
        {{ $t('form-manager.listDesign.buttonHooks.addHook') }}
      </ElButton>
    </div>

    <div
      v-if="displayHooks.length === 0"
      class="rounded border border-dashed border-[var(--el-border-color)] p-3 text-center text-xs text-[var(--el-text-color-secondary)]"
    >
      {{ $t('form-manager.listDesign.buttonHooks.empty') }}
    </div>

    <draggable
      v-else
      v-model="displayHooks"
      item-key="id"
      handle=".hook-drag-handle"
      @end="onDragEnd"
    >
      <template #item="{ element: hook }">
        <ElCollapse class="hook-collapse mb-2">
          <ElCollapseItem :name="hook.id">
            <template #title>
              <div class="flex w-full items-center gap-2 pr-2">
                <ElIcon
                  class="hook-drag-handle cursor-move text-[var(--el-text-color-secondary)]"
                >
                  <Rank />
                </ElIcon>
                <ElSwitch v-model="hook.enabled" size="small" @click.stop />
                <span
                  class="flex-1 truncate text-xs text-[var(--el-text-color-regular)]"
                >
                  {{ getHookSummary(hook) }}
                </span>
                <ElButton
                  type="danger"
                  link
                  size="small"
                  :icon="Delete"
                  @click.stop="removeHook(hook.id)"
                />
              </div>
            </template>

            <ElFormItem
              v-if="!button"
              :label="$t('form-manager.listDesign.buttonHooks.buttonLabel')"
            >
              <ElSelect v-model="hook.button" class="w-full">
                <ElOption
                  v-for="opt in BUTTON_OPTIONS"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </ElSelect>
            </ElFormItem>

            <ElFormItem :label="$t('form-manager.listDesign.buttonHooks.eventLabel')">
              <ElSelect v-model="hook.event" class="w-full">
                <ElOption
                  v-for="opt in EVENT_OPTIONS"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </ElSelect>
            </ElFormItem>

            <ElFormItem :label="$t('form-design.formLifecycle.actionTypeLabel')">
              <ElSelect
                v-model="hook.actionType"
                class="w-full"
                @change="(type: FormLifecycleActionType) => onActionTypeChange(hook, type)"
              >
                <ElOption
                  v-for="opt in ACTION_OPTIONS"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </ElSelect>
            </ElFormItem>

            <ElFormItem
              v-if="isBlockingEvent(hook.event)"
              :label="$t('form-design.formLifecycle.blockOnError')"
            >
              <ElSwitch v-model="hook.blockOnError" />
              <div class="mt-1 text-xs text-[var(--el-text-color-secondary)]">
                {{ $t('form-manager.listDesign.buttonHooks.blockOnErrorTip') }}
              </div>
            </ElFormItem>

            <ActionHookConfigFields
              v-if="HOOK_ACTION_TYPES.has(hook.actionType)"
              :action-type="hook.actionType"
              :action-config="hook.actionConfig"
              :button-event="hook.event"
              :columns="columns"
              :query-fields="queryFields"
              :pk-field="pkField || 'id'"
            />
          </ElCollapseItem>
        </ElCollapse>
      </template>
    </draggable>
  </div>
</template>

<style scoped>
.list-button-hooks--embedded {
  padding-top: 2px;
}

.hook-collapse {
  border: none;
}

.hook-collapse :deep(.el-collapse-item__header) {
  min-height: 36px;
  height: auto;
  padding-top: 4px;
  padding-bottom: 4px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--el-text-color-regular);
  background-color: transparent;
  border-bottom: none;
}

.hook-collapse :deep(.el-collapse-item__wrap) {
  border-bottom: none;
}

.hook-collapse :deep(.el-collapse-item__content) {
  padding-bottom: 8px;
  font-size: 12px;
}

.hook-collapse :deep(.el-form-item__label) {
  font-size: 12px;
  color: var(--el-text-color-regular);
}
</style>
