/** 社区版桩：打印参数已移除 */

export interface PrintParamField {
  name: string;
  label?: string;
  type?: string;
}

export async function fetchMergedPrintParamSchema(_ids: string[]) {
  return { fields: [] as PrintParamField[], failedIds: [] as string[] };
}

export function warnPrintParamSchemaAllFailed() {}

export function warnPrintParamSchemaPartialFailure(_count: number) {}

export function syncPrintPresetMappings(
  fields: PrintParamField[],
  params: Record<string, unknown>,
) {
  return params;
}

export function resolvePrintPresetParams(params: Record<string, unknown>) {
  return params;
}
