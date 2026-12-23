/** 社区版桩：打印按钮参数 schema 已移除 */

import { ref } from 'vue';

import {
  fetchMergedPrintParamSchema,
  warnPrintParamSchemaAllFailed,
  warnPrintParamSchemaPartialFailure,
  type PrintParamField,
} from '#/utils/print-param-schema';

export {
  fetchMergedPrintParamSchema,
  warnPrintParamSchemaAllFailed,
  warnPrintParamSchemaPartialFailure,
};
export type { PrintParamField };

export function usePrintButtonParamSchema() {
  const schema = ref<{ fields: PrintParamField[] }>({ fields: [] });
  const loading = ref(false);
  const loadFailed = ref(false);

  async function load(_templateIds: string[]) {
    loading.value = true;
    loadFailed.value = false;
    try {
      const result = await fetchMergedPrintParamSchema(_templateIds);
      schema.value = { fields: result.fields };
      loadFailed.value = (result.failedIds?.length ?? 0) > 0;
    } catch {
      loadFailed.value = true;
      schema.value = { fields: [] };
    } finally {
      loading.value = false;
    }
  }

  return {
    schema,
    loading,
    loadFailed,
    load,
  };
}
