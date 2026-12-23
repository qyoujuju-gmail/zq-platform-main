<script lang="ts" setup>
import { ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElButton, ElDialog, ElMessage } from 'element-plus';

import CaptchaField from './captcha-field.vue';

defineOptions({ name: 'CaptchaDialog' });

const visible = defineModel<boolean>('visible', { default: false });

const props = defineProps<{
  image?: string;
  loading?: boolean;
  onRefresh?: () => void;
}>();

const emit = defineEmits<{
  confirm: [code: string];
}>();

const captchaCode = ref('');

watch(visible, (val) => {
  if (val) {
    captchaCode.value = '';
  }
});

function handleConfirm() {
  const code = captchaCode.value.trim();
  if (!code) {
    ElMessage.warning($t('authentication.captchaTip'));
    return;
  }
  emit('confirm', code);
}
</script>

<template>
  <ElDialog
    v-model="visible"
    :title="$t('authentication.captchaDialogTitle')"
    width="400px"
    :close-on-click-modal="false"
    append-to-body
  >
    <p class="text-muted-foreground mb-4 text-sm">
      {{ $t('authentication.captchaDialogDesc') }}
    </p>
    <CaptchaField
      v-model="captchaCode"
      :image="props.image"
      :loading="props.loading"
      :on-refresh="props.onRefresh"
    />
    <template #footer>
      <ElButton @click="visible = false">
        {{ $t('common.cancel') }}
      </ElButton>
      <ElButton type="primary" @click="handleConfirm">
        {{ $t('common.confirm') }}
      </ElButton>
    </template>
  </ElDialog>
</template>
