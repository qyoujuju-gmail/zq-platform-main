<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { computed } from 'vue';

import { $t } from '@vben/locales';

import { ElTag } from 'element-plus';


import { CUSTOM_BLOCK_REGISTERED_MODE_UI_ENABLED } from '../custom-blocks/featureFlags';

const visible = defineModel<boolean>({ default: false });

const sections = computed(() => [
  {
    title: $t('form-design.customBlock.help.overviewTitle'),
    desc: $t('form-design.customBlock.help.overviewDesc'),
    tag: 'info' as const,
  },
  ...(CUSTOM_BLOCK_REGISTERED_MODE_UI_ENABLED
    ? [
        {
          title: $t('form-design.customBlock.help.registeredTitle'),
          desc: $t('form-design.customBlock.help.registeredDesc'),
          tag: 'success' as const,
        },
      ]
    : []),
  {
    title: $t('form-design.customBlock.help.scriptTitle'),
    desc: $t('form-design.customBlock.help.scriptDesc'),
    tag: 'warning' as const,
  },
  ...(CUSTOM_BLOCK_REGISTERED_MODE_UI_ENABLED
    ? [
        {
          title: $t('form-design.customBlock.help.devTitle'),
          desc: $t('form-design.customBlock.help.devDesc'),
          tag: 'info' as const,
        },
      ]
    : []),
  {
    title: $t('form-design.customBlock.help.scriptApiTitle'),
    desc: $t('form-design.customBlock.help.scriptApiDesc'),
    tag: 'info' as const,
  },
  {
    title: $t('form-design.customBlock.help.mobileTitle'),
    desc: $t('form-design.customBlock.help.mobileDesc'),
    tag: 'danger' as const,
  },
]);
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('form-design.customBlock.help.title')"
    width="820px"
    :show-footer="false"
  >
    <div class="space-y-4 text-sm">
      <div
        class="rounded-lg bg-[var(--el-color-primary-light-9)] px-4 py-3 text-[var(--el-color-primary)]"
      >
        {{ $t('form-design.customBlock.help.previewTip') }}
      </div>

      <div
        v-for="item in sections"
        :key="item.title"
        class="flex flex-col gap-3 rounded-lg border border-[var(--el-border-color-lighter)] p-3"
      >
        <div class="flex-shrink-0 pt-0.5">
          <ElTag :type="item.tag" size="small" effect="light">
            {{ item.title }}
          </ElTag>
        </div>
        <div class="whitespace-pre-line leading-relaxed text-[var(--el-text-color-regular)]">
          {{ item.desc }}
        </div>
      </div>
    </div>
  </ZqDialog>
</template>
