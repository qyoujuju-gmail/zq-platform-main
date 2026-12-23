<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { ref } from 'vue';

import { CircleHelp } from '@vben/icons';

import { ElButton, ElTooltip } from 'element-plus';


import { $t } from '#/locales';

export type KnowledgeModuleKey =
  | 'annotations'
  | 'documents'
  | 'hitStats'
  | 'retrieval'
  | 'retrievalLogs'
  | 'segments'
  | 'settings'
  | 'terms';

const props = defineProps<{
  module: KnowledgeModuleKey;
}>();

const visible = ref(false);

function openHelp() {
  visible.value = true;
}

function closeHelp() {
  visible.value = false;
}
</script>

<template>
  <ElTooltip
    :content="$t('ai-platform.knowledge.moduleHelp.button')"
    placement="top"
  >
    <ElButton text circle size="small" @click="openHelp">
      <CircleHelp class="text-muted-foreground h-4 w-4" />
    </ElButton>
  </ElTooltip>

  <ZqDialog
    v-model="visible"
    :title="$t(`ai-platform.knowledge.moduleHelp.${props.module}.title`)"
    width="560px"
    :show-confirm-button="false"
    :show-fullscreen-button="false"
    :cancel-text="$t('ai-platform.knowledge.moduleHelp.gotIt')"
    @cancel="closeHelp"
  >
    <div class="text-foreground space-y-4 text-sm leading-relaxed">
      <p>{{ $t(`ai-platform.knowledge.moduleHelp.${props.module}.intro`) }}</p>
      <div>
        <h4 class="text-foreground mb-2 font-medium">
          {{ $t('ai-platform.knowledge.moduleHelp.usageTitle') }}
        </h4>
        <p
          class="text-muted-foreground whitespace-pre-line"
        >
          {{ $t(`ai-platform.knowledge.moduleHelp.${props.module}.usage`) }}
        </p>
      </div>
    </div>
  </ZqDialog>
</template>
