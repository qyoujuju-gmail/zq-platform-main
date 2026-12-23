<script setup lang="ts">
import { computed } from 'vue';
import { useRouter } from 'vue-router';

import { Fallback, Page } from '@vben/common-ui';
import { Settings } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton } from 'element-plus';

import { useAppContextStore } from '#/store/app-context';

defineOptions({ name: 'ApplicationNoHomeConfigured' });

const appContextStore = useAppContextStore();
const router = useRouter();

const appCode = computed(() => appContextStore.appCode);

function handleGoToDevelop() {
  if (!appCode.value) {
    return;
  }
  void router.push(`/app-dev/${appCode.value}/online-dev/form-manager`);
}
</script>

<template>
  <Page auto-content-height>
    <Fallback
      status="coming-soon"
      :description="$t('application.noHome.description')"
      :show-back="false"
    >
      <template #title>
        <p class="text-foreground text-lg md:text-xl">
          {{ $t('application.noHome.title') }}
        </p>
      </template>
      <template #action>
        <ElButton type="primary" size="large" @click="handleGoToDevelop">
          <Settings class="mr-2 size-4" />
          {{ $t('application.noHome.goToDevelop') }}
        </ElButton>
      </template>
    </Fallback>
  </Page>
</template>
