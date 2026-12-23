<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { computed, ref, watch } from 'vue';

import { TriangleAlert } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElInput } from 'element-plus';


export type DangerousObjectType = 'database' | 'schema' | 'table';

const props = withDefaults(
  defineProps<{
    confirmButtonType?: 'danger' | 'primary' | 'warning';
    confirmLoading?: boolean;
    objectName: string;
    objectType: DangerousObjectType;
    warningMessage?: string;
  }>(),
  {
    confirmButtonType: 'danger',
    confirmLoading: false,
    warningMessage: '',
  },
);

const visible = defineModel<boolean>({ default: false });

const emit = defineEmits<{
  confirm: [];
}>();

const confirmInput = ref('');

const dialogTitle = computed(() => {
  const map: Record<DangerousObjectType, string> = {
    database: 'database-manager.dropDatabase',
    schema: 'database-manager.dropSchema',
    table: 'database-manager.deleteTable',
  };
  return $t(map[props.objectType]);
});

const objectTypeLabel = computed(() => {
  const map: Record<DangerousObjectType, string> = {
    database: 'database-manager.objectTypeDatabase',
    schema: 'database-manager.objectTypeSchema',
    table: 'database-manager.objectTypeTable',
  };
  return $t(map[props.objectType]);
});

const canConfirm = computed(() => confirmInput.value === props.objectName);

watch(visible, (val) => {
  if (!val) {
    confirmInput.value = '';
  }
});

function handleConfirm() {
  if (!canConfirm.value) {
    return;
  }
  emit('confirm');
}

function handleCancel() {
  visible.value = false;
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="dialogTitle"
    width="480px"
    destroy-on-close
  >
    <div class="space-y-4">
      <div
        class="border-destructive/30 bg-destructive/5 flex items-start gap-3 rounded-lg border p-3"
      >
        <TriangleAlert
          :size="20"
          class="text-destructive mt-0.5 shrink-0"
        />
        <div class="space-y-1 text-sm">
          <p class="text-foreground font-medium">
            {{
              warningMessage ||
              $t('database-manager.dangerousActionDefaultWarning', {
                objectType: objectTypeLabel,
                objectName,
              })
            }}
          </p>
          <p class="text-muted-foreground">
            {{ $t('database-manager.enterNameToConfirm') }}
          </p>
        </div>
      </div>

      <div class="space-y-2">
        <div class="text-muted-foreground text-sm">
          {{ objectTypeLabel }}:
          <span class="text-foreground font-mono font-medium">{{
            objectName
          }}</span>
        </div>
        <ElInput
          v-model="confirmInput"
          :placeholder="
            $t('database-manager.typeObjectNamePlaceholder', { objectName })
          "
          clearable
          @keyup.enter="handleConfirm"
        />
        <p
          v-if="confirmInput && !canConfirm"
          class="text-destructive text-xs"
        >
          {{ $t('database-manager.nameMismatch') }}
        </p>
      </div>
    </div>

    <template #footer>
      <ElButton @click="handleCancel">
        {{ $t('database-manager.cancel') }}
      </ElButton>
      <ElButton
        :type="confirmButtonType"
        :disabled="!canConfirm"
        :loading="confirmLoading"
        @click="handleConfirm"
      >
        {{ $t('database-manager.confirm') }}
      </ElButton>
    </template>
  </ZqDialog>
</template>
