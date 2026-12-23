<script lang="ts" setup>
import type { FormViewKanbanCardFieldProps } from '#/views/online-dev/form-manager/views/types';

import { computed } from 'vue';

import { $t } from '@vben/locales';

import { ElTag } from 'element-plus';

import UserAvatar from '#/components/user-avatar/index.vue';
import { isUserSelectorComponent } from '#/views/online-dev/form-manager/utils/list-column-field-props';
import { buildFormFieldDisplayView } from '#/views/online-dev/form-render/utils/form-field-display-runtime';

const props = defineProps<{
  field: string;
  fieldProps?: FormViewKanbanCardFieldProps;
  metaOptions?: Array<{ label: string; value: any; tagType?: string; color?: string }>;
  row: Record<string, any>;
  component?: string;
}>();

const displayView = computed(() =>
  buildFormFieldDisplayView(props.row, props.field, {
    fieldProps: props.fieldProps,
    metaOptions: props.metaOptions,
    isUserSelector: isUserSelectorComponent(props.component),
    translate: $t,
  }),
);
</script>

<template>
  <div class="flex min-w-0 items-center gap-1.5">
    <UserAvatar
      v-if="displayView.showAvatar && displayView.avatarUserId"
      :user-id="displayView.avatarUserId"
      :size="18"
      :font-size="10"
      :shadow="false"
      :show-popover="false"
      auto-load
      class="flex-shrink-0"
    />
    <ElTag
      v-if="displayView.asTag && displayView.text"
      size="small"
      :effect="displayView.tagEffect"
      :round="displayView.tagRound"
      :type="displayView.tagType || undefined"
      :color="displayView.color || undefined"
      class="max-w-full truncate"
    >
      {{ displayView.text }}
    </ElTag>
    <span
      v-else-if="displayView.text"
      class="text-muted-foreground truncate text-xs"
    >
      {{ displayView.text }}
    </span>
    <span v-else class="text-muted-foreground/60 text-xs">-</span>
  </div>
</template>
