import type {
  AiOcrConfig,
  OcrSchemaField,
} from '#/components/form-design/store/formDesignStore';

export type OcrRecognizeApiResult = {
  error?: null | string;
  extractedData?: null | Record<string, any>;
  extracted_data?: null | Record<string, any>;
  rawText?: null | string;
  raw_text?: null | string;
  success: boolean;
};

export function normalizeOcrRecognizeResult(result: OcrRecognizeApiResult) {
  return {
    success: result.success,
    error: result.error ?? null,
    rawText: result.rawText ?? result.raw_text ?? '',
    extractedData: result.extractedData ?? result.extracted_data ?? null,
  };
}

/** 优先使用 outputSchema；若为空则根据 fieldMapping.source 自动生成 */
export function resolveAiOcrOutputSchema(
  config?: AiOcrConfig,
): OcrSchemaField[] {
  if (config?.outputSchema?.length) {
    return config.outputSchema;
  }
  if (!config?.fieldMapping?.length) {
    return [];
  }

  const seen = new Set<string>();
  const schema: OcrSchemaField[] = [];
  for (const mapping of config.fieldMapping) {
    const name = mapping.source?.trim();
    if (!name || seen.has(name)) continue;
    seen.add(name);
    schema.push({
      name,
      type: 'string',
      description: name,
      required: false,
    });
  }
  return schema;
}

export function parseExtractedDataFromOcrResult(result: {
  extractedData: null | Record<string, any>;
  rawText: string;
}): null | Record<string, any> {
  if (result.extractedData && typeof result.extractedData === 'object') {
    return result.extractedData;
  }

  const raw = result.rawText?.trim();
  if (!raw) return null;

  const candidates = [raw];
  const fencedMatch = raw.match(/```(?:json)?\s*([\s\S]*?)```/i);
  if (fencedMatch?.[1]) {
    candidates.unshift(fencedMatch[1].trim());
  }

  for (const candidate of candidates) {
    if (!candidate.startsWith('{')) continue;
    try {
      const parsed = JSON.parse(candidate);
      if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
        return parsed as Record<string, any>;
      }
    } catch {
      // ignore invalid JSON fragments
    }
  }

  return null;
}

export function buildMappedData(
  extractedData: Record<string, any>,
  config?: AiOcrConfig,
) {
  if (!config?.fieldMapping?.length) {
    return extractedData;
  }

  const mappedData: Record<string, any> = {};
  for (const mapping of config.fieldMapping) {
    const value = extractedData[mapping.source];
    if (value !== undefined && value !== null) {
      mappedData[mapping.target] = value;
    }
  }
  return mappedData;
}

export type FillPreviewItem = {
  key: string;
  label: string;
  value: string;
};

/** 将待填充数据转为可展示的 label/value 列表 */
export function resolveFillPreviewItems(
  data: Record<string, any>,
  config?: AiOcrConfig,
): FillPreviewItem[] {
  const schemaLabelMap = new Map<string, string>();
  for (const field of config?.outputSchema || []) {
    if (field.name) {
      schemaLabelMap.set(field.name, field.description || field.name);
    }
  }

  const targetLabelMap = new Map<string, string>();
  for (const mapping of config?.fieldMapping || []) {
    if (!mapping.target) continue;
    const label =
      schemaLabelMap.get(mapping.source) || mapping.source || mapping.target;
    targetLabelMap.set(mapping.target, label);
  }

  return Object.entries(data).map(([key, value]) => ({
    key,
    label: targetLabelMap.get(key) || key,
    value: value === null || value === undefined ? '' : String(value),
  }));
}
