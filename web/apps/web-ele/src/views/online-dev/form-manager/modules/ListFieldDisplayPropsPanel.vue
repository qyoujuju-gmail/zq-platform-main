<script lang="ts" setup>
import type { FormViewKanbanCardFieldProps } from '#/views/online-dev/form-manager/views/types';

import { $t } from '@vben/locales';

import { ElOption, ElSelect, ElSwitch, ElTag } from 'element-plus';

import {
  isOptionComponent,
  isRelationComponent,
  isUserSelectorComponent,
  supportsPerOptionTagConfig,
  type FormFieldLike,
} from '../utils/list-column-field-props';

const props = defineProps<{
  embedded?: boolean;
  fieldMeta: FormFieldLike | null;
  fieldProps: FormViewKanbanCardFieldProps;
  inline?: boolean;
}>();

const emit = defineEmits<{
  'update:fieldProps': [value: FormViewKanbanCardFieldProps];
}>();

function patchFieldProps(patch: Partial<FormViewKanbanCardFieldProps>) {
  emit('update:fieldProps', {
    ...props.fieldProps,
    ...patch,
  });
}
</script>

<template>
  <div
    v-if="fieldMeta"
    :class="
      inline
        ? 'flex w-full min-w-0 flex-col items-end gap-2'
        : embedded
          ? 'pt-2'
          : 'border-border bg-background rounded-lg border p-3'
    "
  >
    <div
      :class="
        inline
          ? 'flex min-w-0 max-w-full flex-nowrap items-center justify-end gap-x-3 overflow-x-auto'
          : 'flex flex-wrap items-center gap-x-4 gap-y-2'
      "
    >
      <div
        v-if="isRelationComponent(fieldMeta.component)"
        class="flex items-center gap-1"
      >
        <ElSwitch
          :model-value="!!fieldProps.showDisplayName"
          size="small"
          @update:model-value="patchFieldProps({ showDisplayName: !!$event })"
        />
        <span class="text-xs">
          {{ $t('form-manager.listDesign.showDisplayName') }}
        </span>
      </div>

      <div
        v-if="isUserSelectorComponent(fieldMeta.component)"
        class="flex items-center gap-1"
      >
        <ElSwitch
          :model-value="!!fieldProps.showAsAvatar"
          size="small"
          @update:model-value="patchFieldProps({ showAsAvatar: !!$event })"
        />
        <span class="text-xs">
          {{ $t('form-manager.listDesign.showAvatar') }}
        </span>
      </div>

      <div
        v-if="isOptionComponent(fieldMeta.component)"
        class="flex items-center gap-1"
      >
        <ElSwitch
          :model-value="!!fieldProps.showAsTag"
          size="small"
          @update:model-value="patchFieldProps({ showAsTag: !!$event })"
        />
        <span class="text-xs">
          {{ $t('form-manager.listDesign.showAsTag') }}
        </span>
      </div>

      <template v-if="fieldProps.showAsTag">
        <div class="flex items-center gap-1">
          <span class="text-muted-foreground text-xs">
            {{ $t('form-manager.listDesign.tagEffect') }}
          </span>
          <ElSelect
            :model-value="fieldProps.tagEffect || 'light'"
            size="small"
            class="!w-20"
            @update:model-value="
              patchFieldProps({
                tagEffect: ($event || 'light') as 'dark' | 'light' | 'plain',
              })
            "
          >
            <ElOption
              :label="$t('form-manager.listDesign.tagEffectLight')"
              value="light"
            />
            <ElOption
              :label="$t('form-manager.listDesign.tagEffectDark')"
              value="dark"
            />
            <ElOption
              :label="$t('form-manager.listDesign.tagEffectPlain')"
              value="plain"
            />
          </ElSelect>
        </div>
        <div class="flex items-center gap-1">
          <ElSwitch
            :model-value="!!fieldProps.tagRound"
            size="small"
            @update:model-value="patchFieldProps({ tagRound: !!$event })"
          />
          <span class="text-xs">
            {{ $t('form-manager.listDesign.tagRound') }}
          </span>
        </div>
      </template>

      <div class="bg-border mx-1 h-4 w-px" />

      <div class="flex items-center gap-1">
        <span class="text-muted-foreground text-xs">
          {{ $t('form-manager.listDesign.formatter') }}
        </span>
        <ElSelect
          :model-value="fieldProps.formatter || 'none'"
          size="small"
          class="!w-24"
          clearable
          @update:model-value="
            patchFieldProps({ formatter: String($event || 'none') })
          "
        >
          <ElOption :label="$t('form-manager.listDesign.none')" value="none" />
          <ElOption
            :label="$t('form-manager.listDesign.formatDate')"
            value="date"
          />
          <ElOption
            :label="$t('form-manager.listDesign.formatDateTime')"
            value="datetime"
          />
          <ElOption
            :label="$t('form-manager.listDesign.formatMoney')"
            value="money"
          />
          <ElOption
            :label="$t('form-manager.listDesign.formatPercent')"
            value="percent"
          />
          <ElOption
            :label="$t('form-manager.listDesign.formatNumber')"
            value="number"
          />
        </ElSelect>
      </div>

      <div class="flex items-center gap-1">
        <span class="text-muted-foreground text-xs">
          {{ $t('form-manager.listDesign.prefix') }}
        </span>
        <ElSelect
          :model-value="fieldProps.prefix || ''"
          size="small"
          class="!w-16"
          :placeholder="$t('form-manager.listDesign.custom')"
          clearable
          filterable
          allow-create
          default-first-option
          @update:model-value="patchFieldProps({ prefix: String($event || '') })"
        >
          <ElOption label="￥" value="￥" />
          <ElOption label="$" value="$" />
          <ElOption label="€" value="€" />
        </ElSelect>
      </div>

      <div class="flex items-center gap-1">
        <span class="text-muted-foreground text-xs">
          {{ $t('form-manager.listDesign.suffix') }}
        </span>
        <ElSelect
          :model-value="fieldProps.suffix || ''"
          size="small"
          class="!w-16"
          :placeholder="$t('form-manager.listDesign.custom')"
          clearable
          filterable
          allow-create
          default-first-option
          @update:model-value="patchFieldProps({ suffix: String($event || '') })"
        >
          <ElOption label="%" value="%" />
          <ElOption
            :label="$t('form-manager.listDesign.unitYuan')"
            value="元"
          />
          <ElOption
            :label="$t('form-manager.listDesign.unitGe')"
            value="个"
          />
        </ElSelect>
      </div>
    </div>

    <div
      v-if="
        fieldProps.showAsTag &&
        supportsPerOptionTagConfig({
          component: fieldMeta.component,
          dataSourceType: fieldMeta.dataSourceType,
          dictCode: fieldMeta.dictCode,
        }) &&
        fieldProps.options?.length
      "
      :class="
        inline
          ? 'flex w-full flex-wrap items-center justify-end gap-2'
          : 'border-border mt-3 w-full border-t pt-3'
      "
    >
      <div
        :class="
          inline
            ? 'flex flex-wrap items-center justify-end gap-2'
            : 'flex flex-wrap items-center gap-2'
        "
      >
        <span class="text-muted-foreground text-xs">
          {{ $t('form-manager.listDesign.tagType') }}
        </span>
        <div
          v-for="(opt, optIdx) in fieldProps.options"
          :key="optIdx"
          class="flex items-center gap-1"
        >
          <ElTag
            :type="(opt.tagType as any) || undefined"
            :effect="fieldProps.tagEffect || 'light'"
            :round="!!fieldProps.tagRound"
            size="small"
          >
            {{ opt.label }}
          </ElTag>
          <ElSelect
            :model-value="opt.tagType || ''"
            size="small"
            class="!w-20"
            clearable
            @update:model-value="
              (() => {
                const options = [...(fieldProps.options || [])];
                const current = options[optIdx] || { label: '', value: '' };
                options[optIdx] = {
                  label: String(current.label ?? ''),
                  value: current.value,
                  color: current.color,
                  tagType: String($event || ''),
                };
                patchFieldProps({ options });
              })()
            "
          >
            <ElOption
              :label="$t('form-manager.listDesign.tagDefault')"
              value=""
            />
            <ElOption
              :label="$t('form-manager.listDesign.tagSuccess')"
              value="success"
            />
            <ElOption
              :label="$t('form-manager.listDesign.tagWarning')"
              value="warning"
            />
            <ElOption
              :label="$t('form-manager.listDesign.tagInfo')"
              value="info"
            />
            <ElOption
              :label="$t('form-manager.listDesign.tagDanger')"
              value="danger"
            />
          </ElSelect>
        </div>
      </div>
    </div>
  </div>
</template>
