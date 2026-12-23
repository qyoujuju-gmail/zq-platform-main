<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import type { ApplicationListItem } from '#/api/core/application';

import { computed, ref, watch } from 'vue';

import { TriangleAlert } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElInput } from 'element-plus';


const props = withDefaults(
  defineProps<{
    application: ApplicationListItem | null;
    confirmLoading?: boolean;
  }>(),
  {
    confirmLoading: false,
  },
);

const visible = defineModel<boolean>({ default: false });

const emit = defineEmits<{
  confirm: [];
}>();

const confirmInput = ref('');

const appName = computed(() => props.application?.name ?? '');

const canConfirm = computed(
  () =>
    appName.value.length > 0 &&
    confirmInput.value.trim() === appName.value.trim(),
);

const cascadeGroups = computed(() => [
  {
    titleKey: 'application.deleteCascadeOnlineDev',
    itemKeys: [
      'application.cascadeItemForms',
      'application.cascadeItemWorkflows',
      'application.cascadeItemDocuments',
      'application.cascadeItemPrints',
      'application.cascadeItemPages',
      'application.cascadeItemScreens',
      'application.cascadeItemReports',
    ],
  },
  {
    titleKey: 'application.deleteCascadeCore',
    itemKeys: [
      'application.cascadeItemMenus',
      'application.cascadeItemDicts',
      'application.cascadeItemDataSources',
      'application.cascadeItemDatabaseConnections',
      'application.cascadeItemUiConfig',
      'application.cascadeItemSchedulerJobs',
    ],
  },
  {
    titleKey: 'application.deleteCascadeAi',
    itemKeys: [
      'application.cascadeItemAiWorkflows',
      'application.cascadeItemAiAgents',
      'application.cascadeItemKnowledgeBases',
    ],
  },
]);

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
    :title="$t('application.deleteApp')"
    width="520px"
    destroy-on-close
    :show-fullscreen-button="false"
    :show-confirm-button="false"
    :show-cancel-button="false"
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
              $t('application.deleteCascadeWarning', {
                name: application?.name,
              })
            }}
          </p>
          <p class="text-muted-foreground">
            {{ $t('application.deleteCascadeDesc') }}
          </p>
        </div>
      </div>

      <div class="bg-secondary/60 space-y-3 rounded-lg p-3">
        <div
          v-for="group in cascadeGroups"
          :key="group.titleKey"
          class="space-y-1"
        >
          <p class="text-foreground text-sm font-medium">
            {{ $t(group.titleKey) }}
          </p>
          <ul class="text-muted-foreground list-disc space-y-0.5 pl-5 text-xs">
            <li v-for="itemKey in group.itemKeys" :key="itemKey">
              {{ $t(itemKey) }}
            </li>
          </ul>
        </div>
      </div>

      <div class="space-y-2">
        <p class="text-muted-foreground text-sm">
          {{ $t('application.enterAppNameToConfirm') }}
        </p>
        <div class="text-muted-foreground text-sm">
          {{ $t('application.appName') }}:
          <span class="text-foreground font-medium">{{ appName }}</span>
        </div>
        <ElInput
          v-model="confirmInput"
          :placeholder="
            $t('application.typeAppNamePlaceholder', { name: appName })
          "
          clearable
          @keyup.enter="handleConfirm"
        />
        <p
          v-if="confirmInput && !canConfirm"
          class="text-destructive text-xs"
        >
          {{ $t('application.nameMismatch') }}
        </p>
      </div>
    </div>

    <template #footer>
      <ElButton @click="handleCancel">
        {{ $t('application.cancel') }}
      </ElButton>
      <ElButton
        type="danger"
        :disabled="!canConfirm"
        :loading="confirmLoading"
        @click="handleConfirm"
      >
        {{ $t('application.confirmDelete') }}
      </ElButton>
    </template>
  </ZqDialog>
</template>
