import type { CustomBlockDefinition } from './types';

export const CUSTOM_BLOCK_REGISTRY: CustomBlockDefinition[] = [
  {
    key: 'order-summary',
    label: 'form-design.customBlock.orderSummary.label',
    description: 'form-design.customBlock.orderSummary.description',
    component: () => import('./blocks/OrderSummaryBlock.vue'),
    defaultProps: {
      title: '',
      amountField: 'amount',
      quantityField: 'quantity',
      currencyPrefix: '¥',
    },
    propsSchema: [
      {
        key: 'title',
        label: 'form-design.customBlock.orderSummary.propTitle',
        description: 'form-design.customBlock.orderSummary.propTitleHelp',
        type: 'string',
        defaultValue: '',
      },
      {
        key: 'amountField',
        label: 'form-design.customBlock.orderSummary.propAmountField',
        description: 'form-design.customBlock.orderSummary.propAmountFieldHelp',
        type: 'string',
        defaultValue: 'amount',
      },
      {
        key: 'quantityField',
        label: 'form-design.customBlock.orderSummary.propQuantityField',
        description: 'form-design.customBlock.orderSummary.propQuantityFieldHelp',
        type: 'string',
        defaultValue: 'quantity',
      },
      {
        key: 'currencyPrefix',
        label: 'form-design.customBlock.orderSummary.propCurrencyPrefix',
        description: 'form-design.customBlock.orderSummary.propCurrencyPrefixHelp',
        type: 'string',
        defaultValue: '¥',
      },
    ],
  },
];

const registryMap = new Map(
  CUSTOM_BLOCK_REGISTRY.map((item) => [item.key, item]),
);

export function getCustomBlockDefinition(key?: string) {
  if (!key) return undefined;
  return registryMap.get(key);
}

export function listCustomBlockOptions() {
  return CUSTOM_BLOCK_REGISTRY.map((item) => ({
    key: item.key,
    labelKey: item.label,
    descriptionKey: item.description,
  }));
}

export function isRegisteredCustomBlock(key?: string) {
  return !!key && registryMap.has(key);
}
