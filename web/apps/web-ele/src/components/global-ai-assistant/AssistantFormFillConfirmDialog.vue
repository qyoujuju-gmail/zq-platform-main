<script lang="ts" setup>
import { nextTick, onMounted, ref } from 'vue';

import { $t } from '@vben/locales';

import { ZqDialog } from '#/components/zq-dialog';

import AssistantFormFillPreview from './AssistantFormFillPreview.vue';
import type { AssistantFormFillPreviewItem } from './composables/confirmAssistantFormFill';

const props = defineProps<{
  items: AssistantFormFillPreviewItem[];
}>();

const emit = defineEmits<{
  confirm: [];
  cancel: [];
  closed: [];
}>();

const visible = ref(false);
let settled = false;

onMounted(() => {
  void nextTick(() => {
    visible.value = true;
  });
});

function settle(result: 'confirm' | 'cancel') {
  if (settled) return;
  settled = true;
  if (result === 'confirm') {
    emit('confirm');
  } else {
    emit('cancel');
  }
  visible.value = false;
}

function handleConfirm() {
  settle('confirm');
}

function handleCancel() {
  settle('cancel');
}

function handleClosed() {
  if (!settled) {
    settled = true;
    emit('cancel');
  }
  emit('closed');
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('global-ai-assistant.formFillTitle')"
    width="520px"
    :max-height="'min(420px, 55vh)'"
    :show-fullscreen-button="false"
    :confirm-text="$t('global-ai-assistant.formFillApply')"
    :cancel-text="$t('common.cancel')"
    append-to-body
    destroy-on-close
    :close-on-click-modal="false"
    :z-index="3200"
    @confirm="handleConfirm"
    @cancel="handleCancel"
    @closed="handleClosed"
  >
    <AssistantFormFillPreview
      :hint="$t('global-ai-assistant.formFillConfirmHint')"
      :items="props.items"
    />
  </ZqDialog>
</template>
