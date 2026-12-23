<script lang="ts" setup>

import { computed, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { Palette, Settings } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElCard, ElScrollbar, ElTooltip } from 'element-plus';

import { ZqTabs, type ZqTabItem } from '@zq/ui';

import AppSettingsForm from './modules/app-settings-form.vue';
import UIPreferencesForm from './modules/ui-preferences-form.vue';

defineOptions({ name: 'UIConfigManager' });

const selectedMenuId = ref<string>('app');

const uiPreferencesFormRef = ref<InstanceType<typeof UIPreferencesForm>>();
const appSettingsFormRef = ref<InstanceType<typeof AppSettingsForm>>();
const saving = ref(false);

const tabItems = computed<ZqTabItem[]>(() => [
  {
    key: 'app',
    label: $t('ui-config.appConfig'),
    icon: Settings,
  },
  {
    key: 'ui',
    label: $t('ui-config.styleConfig'),
    icon: Palette,
  },
]);

const selectedItem = computed(() =>
  tabItems.value.find((item) => item.key === selectedMenuId.value),
);

function handleTabChange(key: string) {
  selectedMenuId.value = key;
}

function handleReset() {
  switch (selectedMenuId.value) {
    case 'app': {
      appSettingsFormRef.value?.reset();
      break;
    }
    case 'ui': {
      uiPreferencesFormRef.value?.reset();
      break;
    }
  }
}

async function handleSave() {
  saving.value = true;
  try {
    switch (selectedMenuId.value) {
      case 'app': {
        await appSettingsFormRef.value?.save();
        break;
      }
      case 'ui': {
        await uiPreferencesFormRef.value?.save();
        break;
      }
    }
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <Page auto-content-height>
    <div class="flex h-full">
      <!-- 左侧竖向 Tab（与系统配置一致） -->
      <div class="bg-card mr-3 flex-shrink-0 rounded-[8px] p-4">
        <ZqTabs
          v-model="selectedMenuId"
          :items="tabItems"
          vertical
          @change="handleTabChange"
        />
      </div>

      <!-- 右侧内容 -->
      <div class="flex-1 overflow-hidden">
        <ElCard
          shadow="never"
          class="config-card flex h-full flex-col !border-none"
        >
          <template #header>
            <div class="card-header">
              <component
                :is="selectedItem?.icon"
                class="mr-2 size-5 opacity-60"
              />
              <span>{{ selectedItem?.label }}</span>
              <span class="text-muted-foreground ml-3 text-xs font-normal">
                {{ $t('ui-config.livePreviewTip') }}
              </span>
              <div class="ml-auto flex gap-2">
                <ElTooltip
                  :content="$t('preferences.resetTip')"
                  placement="bottom"
                >
                  <ElButton @click="handleReset">
                    {{ $t('preferences.resetTitle') }}
                  </ElButton>
                </ElTooltip>
                <ElButton type="primary" :loading="saving" @click="handleSave">
                  {{ $t('ui-config.save') }}
                </ElButton>
              </div>
            </div>
          </template>

          <ElScrollbar class="flex-1">
            <AppSettingsForm
              v-if="selectedMenuId === 'app'"
              ref="appSettingsFormRef"
            />
            <UIPreferencesForm
              v-else-if="selectedMenuId === 'ui'"
              ref="uiPreferencesFormRef"
            />
          </ElScrollbar>
        </ElCard>
      </div>
    </div>
  </Page>
</template>

<style scoped>
.config-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 0;
}

.card-header {
  display: flex;
  align-items: center;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
</style>
