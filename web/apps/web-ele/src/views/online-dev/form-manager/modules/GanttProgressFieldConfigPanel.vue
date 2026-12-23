<script lang="ts" setup>
import type { FormViewGanttProgressLevel } from '#/views/online-dev/form-manager/views/types';

import { computed } from 'vue';

import { RefreshCw } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElInput,
  ElInputNumber,
  ElOption,
  ElSelect,
  ElSwitch,
} from 'element-plus';

import { ZqColorPicker } from '#/components/zq-color-picker';

import {
  createDefaultGanttProgressLevels,
  mergeProgressLevels,
} from '../utils/gantt-progress-options';
import type { GanttFieldOption } from '../utils/gantt-field-options';

const props = defineProps<{
  availableFields: GanttFieldOption[];
  progressColorByLevel?: boolean;
  progressField?: string;
  progressLevels?: FormViewGanttProgressLevel[];
}>();

const emit = defineEmits<{
  change: [
    value: {
      progressColorByLevel: boolean;
      progressField: string;
      progressLevels: FormViewGanttProgressLevel[];
    },
  ];
}>();

const levelItems = computed(() =>
  mergeProgressLevels(props.progressLevels, $t),
);

function emitChange(partial?: {
  progressColorByLevel?: boolean;
  progressField?: string;
  progressLevels?: FormViewGanttProgressLevel[];
}) {
  emit('change', {
    progressField: partial?.progressField ?? props.progressField ?? '',
    progressColorByLevel:
      partial?.progressColorByLevel ?? props.progressColorByLevel !== false,
    progressLevels: partial?.progressLevels ?? props.progressLevels ?? levelItems.value,
  });
}

function handleProgressFieldChange(value: unknown) {
  const progressField = String(value || '');
  if (!progressField) {
    emitChange({
      progressField: '',
      progressLevels: [],
      progressColorByLevel: true,
    });
    return;
  }
  emitChange({
    progressField,
    progressColorByLevel: true,
    progressLevels: mergeProgressLevels(props.progressLevels, $t),
  });
}

function patchLevel(index: number, partial: Partial<FormViewGanttProgressLevel>) {
  const next = [...levelItems.value];
  const current = next[index];
  if (!current) return;
  next[index] = { ...current, ...partial };
  emitChange({ progressLevels: next });
}

function resetLevels() {
  emitChange({
    progressLevels: createDefaultGanttProgressLevels($t),
    progressColorByLevel: true,
  });
}
</script>

<template>
  <div class="border-border flex h-full min-h-0 min-w-0 flex-col rounded-lg border px-3 py-2.5">
    <div class="space-y-2">
      <div>
        <p class="text-sm font-medium">
          {{ $t('form-manager.views.ganttDesigner.progressField') }}
        </p>
        <p class="text-muted-foreground mt-0.5 text-xs leading-relaxed">
          {{ $t('form-manager.views.ganttDesigner.progressFieldHint') }}
        </p>
      </div>
      <ElSelect
        :model-value="progressField || ''"
        class="w-full max-w-[168px]"
        size="small"
        filterable
        clearable
        :placeholder="$t('form-manager.views.ganttDesigner.optionalPlaceholder')"
        @update:model-value="handleProgressFieldChange($event)"
      >
        <ElOption
          v-for="item in availableFields"
          :key="item.field"
          :label="item.label"
          :value="item.field"
        />
      </ElSelect>
    </div>

    <template v-if="progressField">
      <div
        class="border-border mt-3 flex flex-col gap-2 border-t pt-3 sm:flex-row sm:items-center sm:justify-between sm:gap-3"
      >
        <div class="min-w-0">
          <p class="text-sm">
            {{ $t('form-manager.views.ganttDesigner.progressColorByLevel') }}
          </p>
          <p class="text-muted-foreground mt-0.5 text-xs leading-relaxed">
            {{ $t('form-manager.views.ganttDesigner.progressColorByLevelHint') }}
          </p>
        </div>
        <ElSwitch
          :model-value="progressColorByLevel !== false"
          @update:model-value="emitChange({ progressColorByLevel: !!$event })"
        />
      </div>

      <div
        v-if="progressColorByLevel !== false"
        class="border-border mt-3 border-t pt-3"
      >
        <div class="mb-2 flex flex-wrap items-center justify-between gap-2">
          <span class="text-muted-foreground text-xs">
            {{ $t('form-manager.views.ganttDesigner.progressLevelColors') }}
          </span>
          <ElButton size="small" :icon="RefreshCw" @click="resetLevels">
            {{ $t('form-manager.views.ganttDesigner.resetProgressLevels') }}
          </ElButton>
        </div>

        <div class="text-muted-foreground mb-2 hidden px-1 text-xs sm:grid sm:grid-cols-[1fr_4.5rem_4.5rem_8rem] sm:gap-2">
          <span>{{ $t('form-manager.listDesign.displayName') }}</span>
          <span class="text-center">{{ $t('form-manager.views.ganttDesigner.progressLevelMin') }}</span>
          <span class="text-center">{{ $t('form-manager.views.ganttDesigner.progressLevelMax') }}</span>
          <span>{{ $t('form-manager.views.ganttDesigner.progressLevelColor') }}</span>
        </div>

        <div class="flex max-h-56 flex-col gap-2 overflow-y-auto pr-1">
          <div
            v-for="(level, index) in levelItems"
            :key="level.id || `${level.min}-${level.max}-${index}`"
            class="border-border bg-background grid grid-cols-1 gap-2 rounded-md border px-2 py-2 sm:grid-cols-[1fr_4.5rem_4.5rem_8rem] sm:items-center"
          >
            <ElInput
              :model-value="level.label"
              size="small"
              :placeholder="$t('form-manager.listDesign.displayName')"
              @update:model-value="patchLevel(index, { label: String($event || '') })"
            />
            <ElInputNumber
              :model-value="level.min"
              size="small"
              class="!w-full"
              :min="0"
              :max="100"
              controls-position="right"
              @update:model-value="patchLevel(index, { min: Number($event ?? 0) })"
            />
            <ElInputNumber
              :model-value="level.max"
              size="small"
              class="!w-full"
              :min="0"
              :max="100"
              controls-position="right"
              @update:model-value="patchLevel(index, { max: Number($event ?? 100) })"
            />
            <div class="flex items-center gap-2">
              <ZqColorPicker
                :model-value="level.color || ''"
                show-alpha
                class="shrink-0"
                @update:model-value="
                  patchLevel(index, { color: String($event || '') })
                "
              />
              <span class="text-muted-foreground truncate text-xs">
                {{ level.min }}-{{ level.max }}%
              </span>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
