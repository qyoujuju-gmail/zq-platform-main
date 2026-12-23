<script setup lang="ts">
import { computed, inject, type ComputedRef } from 'vue';

import { $t } from '@vben/locales';

import { ElStatistic } from 'element-plus';

import type { CustomBlockContext } from '../types';
import { CUSTOM_BLOCK_CONTEXT_KEY } from '../types';

const props = defineProps<{
  model: Record<string, any>;
  blockProps: Record<string, any>;
  readonly?: boolean;
}>();

const contextRef = inject<ComputedRef<CustomBlockContext>>(
  CUSTOM_BLOCK_CONTEXT_KEY,
);

const amountField = computed(
  () => props.blockProps.amountField || 'amount',
);
const quantityField = computed(
  () => props.blockProps.quantityField || 'quantity',
);
const title = computed(
  () =>
    props.blockProps.title ||
    $t('form-design.customBlock.orderSummary.defaultTitle'),
);

const totalAmount = computed(() => {
  const getter = contextRef?.value?.$getValue || ((f: string) => props.model[f]);
  const amount = Number(getter(amountField.value)) || 0;
  const quantity = Number(getter(quantityField.value)) || 1;
  return amount * quantity;
});

const currencyPrefix = computed(() => props.blockProps.currencyPrefix || '¥');
</script>

<template>
  <div class="order-summary-block rounded-lg bg-[var(--el-fill-color-light)] p-4">
    <div class="mb-3 text-sm font-medium text-[var(--el-text-color-primary)]">
      {{ title }}
    </div>
    <div class="flex flex-wrap gap-6">
      <ElStatistic
        :title="$t('form-design.customBlock.orderSummary.amountLabel')"
        :value="Number(props.model[amountField]) || 0"
        :prefix="currencyPrefix"
        :precision="2"
      />
      <ElStatistic
        :title="$t('form-design.customBlock.orderSummary.quantityLabel')"
        :value="Number(props.model[quantityField]) || 0"
      />
      <ElStatistic
        :title="$t('form-design.customBlock.orderSummary.totalLabel')"
        :value="totalAmount"
        :prefix="currencyPrefix"
        :precision="2"
      />
    </div>
  </div>
</template>
