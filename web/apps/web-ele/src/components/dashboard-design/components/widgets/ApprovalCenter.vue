<script setup lang="ts">
import type { DashboardWidget } from '#/components/dashboard-design';

import { computed } from 'vue';

import { $t } from '@vben/locales';

defineProps<{
  widget: DashboardWidget;
}>();

const message = computed(() =>
  $t('dashboard-design.widgets.approvalCenter.unavailable', '社区版已移除审批流功能'),
);
</script>

<template>
  <div class="approval-center flex h-full items-center justify-center p-4 text-sm text-gray-500">
    {{ message }}
  </div>
</template>
