<script lang="ts" setup>
/**
 * 表单公开分享填写页（免登录）
 */
import { computed } from 'vue';
import { useRoute } from 'vue-router';

import { $t } from '@vben/locales';

import FormPage from './form-page.vue';

defineOptions({ name: 'FormPublicSharePage' });

const route = useRoute();

const token = computed(() => {
  const value = route.params.token;
  if (Array.isArray(value)) {
    return value[0] ?? '';
  }
  return typeof value === 'string' ? value : '';
});
</script>

<template>
  <div class="form-public-share-page bg-background-deep flex h-screen min-h-screen w-full flex-col">
    <FormPage
      v-if="token"
      class="min-h-0 flex-1"
      :public-token="token"
      standalone
    />
    <div
      v-else
      class="text-muted-foreground flex min-h-screen items-center justify-center text-sm"
    >
      {{ $t('form-manager.views.formDesigner.publicInvalidLink') }}
    </div>
  </div>
</template>

<style scoped>
.form-public-share-page {
  color: var(--el-text-color-primary);
}
</style>
