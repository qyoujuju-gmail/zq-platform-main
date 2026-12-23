export interface LlmModelCaps {
  supports_function_call?: boolean;
  model_name?: string;
  display_name?: string;
  provider_type?: string;
  provider_name?: string;
}

const REASONING_MODEL_MARKERS = [
  'reasoner',
  'thinking',
  'deepseek-r1',
  'deepseek r1',
  '/r1',
  '-r1',
  '_r1',
] as const;

const THINKING_TOGGLE_PROVIDERS = new Set([
  'deepseek',
  'openai',
  'qwen',
  'custom',
  'siliconflow',
]);

export function isReasoningModel(...names: string[]): boolean {
  const combined = names
    .map((name) => String(name || '').toLowerCase())
    .join(' ')
    .trim();
  if (!combined) {
    return false;
  }
  return REASONING_MODEL_MARKERS.some((marker) => combined.includes(marker));
}

export function modelSupportsThinkingToggle(model: {
  provider_type?: string;
  provider_name?: string;
  model_name?: string;
  display_name?: string;
}): boolean {
  const providerType = String(model.provider_type || '').toLowerCase();
  if (THINKING_TOGGLE_PROVIDERS.has(providerType)) {
    return true;
  }

  const providerName = String(model.provider_name || '').toLowerCase();
  if (
    ['deepseek', 'qwen', 'openai', '通义', '百炼', 'silicon'].some((keyword) =>
      providerName.includes(keyword),
    )
  ) {
    return true;
  }

  const modelName = String(
    `${model.model_name || ''} ${model.display_name || ''}`,
  ).toLowerCase();
  return (
    modelName.includes('deepseek') ||
    modelName.includes('qwen') ||
    modelName.includes('thinking') ||
    modelName.includes('reasoner')
  );
}

/** 与后端 should_use_function_calling 保持一致，用于结构化输出 tool_choice 警告。 */
export function shouldUseStructuredFunctionCalling(
  caps: LlmModelCaps,
): boolean {
  if (!caps.supports_function_call) {
    return false;
  }
  if (
    isReasoningModel(caps.model_name || '', caps.display_name || '')
  ) {
    return false;
  }
  const providerType = String(caps.provider_type || '').toLowerCase();
  if (providerType === 'deepseek' || providerType === 'qwen') {
    return false;
  }
  return true;
}
