import { computed, nextTick, ref, watch, type Ref } from 'vue';

/** 针对任意 formConf ref 的撤销/重做历史（AI 预览等隔离场景） */
export function useFormConfHistory(formConf: Ref<Record<string, any>>) {
  const history = ref<string[]>([]);
  const historyIndex = ref(-1);
  const isTimeTravel = ref(false);

  function recordSnapshot() {
    if (isTimeTravel.value) return;

    if (historyIndex.value < history.value.length - 1) {
      history.value.splice(historyIndex.value + 1);
    }

    history.value.push(JSON.stringify(formConf.value));
    historyIndex.value = history.value.length - 1;

    if (history.value.length > 20) {
      history.value.shift();
      historyIndex.value--;
    }
  }

  watch(formConf, recordSnapshot, { deep: true });

  const canUndo = computed(() => historyIndex.value > 0);
  const canRedo = computed(() => historyIndex.value < history.value.length - 1);

  function undo() {
    if (!canUndo.value) return;

    isTimeTravel.value = true;
    historyIndex.value--;
    const snapshot = history.value[historyIndex.value];
    if (snapshot) {
      formConf.value = JSON.parse(snapshot);
    }
    nextTick(() => {
      isTimeTravel.value = false;
    });
  }

  function redo() {
    if (!canRedo.value) return;

    isTimeTravel.value = true;
    historyIndex.value++;
    const snapshot = history.value[historyIndex.value];
    if (snapshot) {
      formConf.value = JSON.parse(snapshot);
    }
    nextTick(() => {
      isTimeTravel.value = false;
    });
  }

  function resetHistory() {
    history.value = [];
    historyIndex.value = -1;
    recordSnapshot();
  }

  return {
    canUndo,
    canRedo,
    undo,
    redo,
    resetHistory,
  };
}
