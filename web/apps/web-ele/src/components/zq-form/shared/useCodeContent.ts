import type { UseCodeContentOptions } from './types';

import { computed, type ComputedRef } from 'vue';

import {
  formatCodeContent,
  resolveRawContent,
} from './formatCodeContent';

export function useCodeContent(
  options: ComputedRef<UseCodeContentOptions> | UseCodeContentOptions,
): ComputedRef<string> {
  return computed(() => {
    const opts = 'value' in options ? options.value : options;
    const raw = resolveRawContent({
      dataSource: opts.dataSource,
      modelValue: opts.modelValue,
      boundField: opts.boundField,
      formula: opts.formula,
      formData: opts.formData,
    });

    return formatCodeContent(opts.contentType ?? 'text', raw, {
      vcardInfo: opts.vcardInfo,
      wifiInfo: opts.wifiInfo,
    });
  });
}
