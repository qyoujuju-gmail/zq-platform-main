import { ref } from 'vue';

import {
  getActiveModelsApi,
  type ModelListItem,
} from '#/api/ai-platform/ai-platform';

/** 仅保留 LLM 对话模型（排除 embedding / rerank 等） */
export function filterChatModels(
  models: ModelListItem[] | null | undefined,
): ModelListItem[] {
  return (models || []).filter((m) => m.model_type === 'chat');
}

export function useChatModelOptions() {
  const modelId = ref('');
  const modelOptions = ref<Array<{ id: string; name: string }>>([]);
  const loadingModels = ref(false);

  async function loadModels() {
    loadingModels.value = true;
    try {
      const models = filterChatModels(await getActiveModelsApi());
      modelOptions.value = models.map((m) => ({
        id: m.id,
        name: m.display_name || m.model_name || m.id,
      }));
      if (!modelId.value && modelOptions.value.length > 0) {
        modelId.value = modelOptions.value[0]!.id;
      }
    } finally {
      loadingModels.value = false;
    }
  }

  return {
    modelId,
    modelOptions,
    loadingModels,
    loadModels,
  };
}
