<script setup lang="ts">
import {
  computed,
  defineAsyncComponent,
  inject,
  nextTick,
  onMounted,
  onUnmounted,
  provide,
  ref,
  type Ref,
  unref,
  watch,
} from 'vue';

import { $t } from '@vben/locales';
import { useDebounceFn } from '@vueuse/core';

import { ElAlert, ElTag } from 'element-plus';

import type { CustomBlockProps } from './types';
import { CUSTOM_BLOCK_CONTEXT_KEY } from './types';
import { getCustomBlockDefinition } from './registry';
import {
  buildCustomBlockContext,
  executeFormScript,
} from '../utils/form-script-executor';
import { renderBlockTemplate, extractBlockTemplateDeps, extractScriptModelDeps } from '../utils/renderBlockTemplate';
import { hasScriptTemplateTags } from '../utils/fdFieldTypes';
import {
  interpolateScriptTemplateNodes,
  parseScriptTemplateStructure,
} from '../utils/parseScriptTemplate';
import {
  applyCustomBlockHostTheme,
  getAppColorScheme,
  subscribeAppThemeChange,
  type CustomBlockColorScheme,
} from '../utils/customBlockTheme';
import ScriptTemplateRenderer from '../components/ScriptTemplateRenderer.vue';
import { useIsolatedFormDesignContext } from '../composables/formDesignContext';

const isIsolatedFormDesignContext = useIsolatedFormDesignContext();

const injectedFormItems = inject<Ref<any[]> | any[] | null>(
  'codeGeneratorFormItems',
  null,
);

function resolveFormItemsList(): any[] {
  const raw = injectedFormItems;
  if (!raw) return [];
  return unref(raw) || [];
}

const props = defineProps<{
  item: { label?: string; props?: CustomBlockProps };
  modelValue: Record<string, any>;
  rootModel?: Record<string, any>;
  formCode?: string;
  editId?: string;
  formReadonly?: boolean;
  previewMode?: boolean | 'mobile' | 'pc';
  fieldPermissions?: Record<string, any>;
  isEdit?: boolean;
}>();

const blockProps = computed(() => props.item.props || ({} as CustomBlockProps));
const containerRef = ref<HTMLElement | null>(null);
const hostRootRef = ref<HTMLElement | null>(null);
const loadError = ref('');
const scriptRunning = ref(false);
const scriptInitialized = ref(false);
const colorScheme = ref<CustomBlockColorScheme>(getAppColorScheme());
let initScriptPromise: Promise<void> | null = null;
let blockStyleEl: HTMLStyleElement | null = null;
let unsubscribeTheme: (() => void) | null = null;

const rootData = computed(() => props.rootModel || props.modelValue);
const readonly = computed(() => !!props.formReadonly);
const isDesignPreview = computed(
  () =>
    isIsolatedFormDesignContext ||
    props.previewMode === true ||
    props.previewMode === 'pc' ||
    props.previewMode === 'mobile',
);

const blockContext = computed(() =>
  buildCustomBlockContext({
    model: props.modelValue,
    rootModel: rootData.value,
    formCode: props.formCode,
    editId: props.editId,
    formItems: resolveFormItemsList(),
    blockProps: blockProps.value.componentProps || {},
    readonly: readonly.value,
    previewMode: isDesignPreview.value,
    $container: containerRef.value,
  }),
);

provide(CUSTOM_BLOCK_CONTEXT_KEY, blockContext);

const hostStyle = computed(() => ({
  minHeight: `${blockProps.value.minHeight ?? 80}px`,
}));

const registeredDefinition = computed(() =>
  getCustomBlockDefinition(blockProps.value.componentKey),
);

const registeredComponentCache = new Map<
  string,
  ReturnType<typeof defineAsyncComponent>
>();

const RegisteredComponent = computed(() => {
  const def = registeredDefinition.value;
  const key = blockProps.value.componentKey;
  if (!def || !key) return null;
  if (!registeredComponentCache.has(key)) {
    registeredComponentCache.set(
      key,
      defineAsyncComponent({
        loader: def.component,
        onError: (_err, _retry, fail) => {
          loadError.value = $t('form-design.customBlock.loadFailed');
          fail();
        },
      }),
    );
  }
  return registeredComponentCache.get(key)!;
});

const mergedBlockProps = computed(() => ({
  ...(registeredDefinition.value?.defaultProps || {}),
  ...(blockProps.value.componentProps || {}),
}));

const isRegisteredMode = computed(
  () => blockProps.value.renderMode === 'registered',
);
const isScriptMode = computed(() => blockProps.value.renderMode === 'script');

const usesScriptTemplateRenderer = computed(
  () =>
    isScriptMode.value &&
    hasScriptTemplateTags(blockProps.value.templateHtml || ''),
);

const templateStructure = computed(() => {
  if (!usesScriptTemplateRenderer.value) {
    return { nodes: [], errors: [] as string[] };
  }
  return parseScriptTemplateStructure(blockProps.value.templateHtml || '');
});

const renderedFdFieldNodes = computed(() =>
  interpolateScriptTemplateNodes(
    templateStructure.value.nodes,
    props.modelValue,
    rootData.value,
  ),
);

const showPlaceholder = computed(() => {
  if (isRegisteredMode.value) {
    return !blockProps.value.componentKey;
  }
  if (isScriptMode.value) {
    return (
      !blockProps.value.mountedScript?.trim() &&
      !blockProps.value.templateHtml?.trim()
    );
  }
  return true;
});

const scriptOnlyWithoutTemplate = computed(
  () =>
    isScriptMode.value &&
    !blockProps.value.templateHtml?.trim() &&
    !!(
      blockProps.value.mountedScript?.trim() ||
      blockProps.value.updatedScript?.trim()
    ),
);

const showScriptOnlyPreviewHint = computed(
  () => isDesignPreview.value && scriptOnlyWithoutTemplate.value,
);

const hostClass = computed(() => [
  'custom-block-host',
  blockProps.value.blockClass,
  {
    'custom-block-host--border': blockProps.value.showBorder !== false,
    'custom-block-host--design-preview':
      isDesignPreview.value && !showPlaceholder.value && isScriptMode.value,
    'custom-block-host--dark': colorScheme.value === 'dark',
    'custom-block-host--light': colorScheme.value === 'light',
  },
]);

function syncHostTheme(scheme: CustomBlockColorScheme = getAppColorScheme()) {
  colorScheme.value = scheme;
  applyCustomBlockHostTheme(hostRootRef.value, scheme);
  applyCustomBlockHostTheme(containerRef.value, scheme);
}

async function handleThemeChange(scheme: CustomBlockColorScheme) {
  syncHostTheme(scheme);
  if (isDesignPreview.value || !isScriptMode.value || !scriptInitialized.value) {
    return;
  }
  if (blockProps.value.updatedScript?.trim()) {
    await runUpdatedScript();
  }
}

watch(
  () => blockProps.value.componentKey,
  () => {
    loadError.value = '';
  },
);

watch(
  () => blockProps.value.renderMode,
  async (mode, oldMode) => {
    if (oldMode === 'script' && mode !== 'script') {
      await runScript(blockProps.value.unmountedScript, { force: true });
    }
    scriptInitialized.value = false;
    initScriptPromise = null;
  },
);

watch(showPlaceholder, (isPlaceholder) => {
  if (isPlaceholder) {
    scriptInitialized.value = false;
    initScriptPromise = null;
  }
});

function removeBlockStyle() {
  blockStyleEl?.remove();
  blockStyleEl = null;
}

function applyBlockStyle() {
  if (!isScriptMode.value || !containerRef.value) {
    removeBlockStyle();
    return;
  }
  const css = blockProps.value.styleCss?.trim();
  if (!css) {
    removeBlockStyle();
    return;
  }
  if (!blockStyleEl) {
    blockStyleEl = document.createElement('style');
    blockStyleEl.setAttribute('data-custom-block-style', '');
    containerRef.value.prepend(blockStyleEl);
  } else if (blockStyleEl.parentElement !== containerRef.value) {
    containerRef.value.prepend(blockStyleEl);
  }
  if (blockStyleEl.textContent !== css) {
    blockStyleEl.textContent = css;
  }
}

function applyTemplateHtml() {
  if (!containerRef.value || !isScriptMode.value || usesScriptTemplateRenderer.value) {
    return;
  }
  const html = blockProps.value.templateHtml?.trim();
  if (!html) {
    containerRef.value.innerHTML = '';
    applyBlockStyle();
    return;
  }
  containerRef.value.innerHTML = renderBlockTemplate(
    html,
    props.modelValue,
    rootData.value,
  );
  applyBlockStyle();
}

async function runScript(
  script?: string,
  options?: { force?: boolean; allowDesignPreview?: boolean },
) {
  if (!script?.trim()) return;
  if (
    isDesignPreview.value &&
    !options?.force &&
    !options?.allowDesignPreview
  ) {
    return;
  }
  if (scriptRunning.value && !options?.force) return;
  scriptRunning.value = true;
  try {
    await executeFormScript(script, {
      model: props.modelValue,
      rootModel: rootData.value,
      formCode: props.formCode,
      editId: props.editId,
      formItems: resolveFormItemsList(),
      $container: containerRef.value,
    });
  } catch (error) {
    console.warn('Custom block script error:', error);
  } finally {
    scriptRunning.value = false;
  }
}

const runUpdatedScript = useDebounceFn(async () => {
  if (!usesScriptTemplateRenderer.value) {
    applyTemplateHtml();
  } else {
    applyBlockStyle();
  }
  await runScript(blockProps.value.updatedScript, {
    allowDesignPreview: true,
  });
}, 256);

async function initScriptMode() {
  if (!isScriptMode.value || showPlaceholder.value) return;
  if (scriptInitialized.value) return;
  if (initScriptPromise) {
    await initScriptPromise;
    return;
  }
  initScriptPromise = (async () => {
    await nextTick();
    if (isDesignPreview.value) {
      if (usesScriptTemplateRenderer.value) {
        applyBlockStyle();
      } else {
        applyTemplateHtml();
      }
      scriptInitialized.value = true;
      if (blockProps.value.updatedScript?.trim()) {
        await runUpdatedScript();
      }
      return;
    }
    if (!usesScriptTemplateRenderer.value) {
      applyTemplateHtml();
    } else {
      applyBlockStyle();
    }
    await runScript(blockProps.value.mountedScript);
    scriptInitialized.value = true;
    if (blockProps.value.updatedScript?.trim()) {
      await runUpdatedScript();
    }
  })();
  try {
    await initScriptPromise;
  } finally {
    initScriptPromise = null;
  }
}

onMounted(() => {
  syncHostTheme();
  unsubscribeTheme = subscribeAppThemeChange((scheme) => {
    void handleThemeChange(scheme);
  });
  initScriptMode();
});

onUnmounted(async () => {
  unsubscribeTheme?.();
  unsubscribeTheme = null;
  if (!isScriptMode.value || isDesignPreview.value) return;
  removeBlockStyle();
  await runScript(blockProps.value.unmountedScript, { force: true });
});

watch(containerRef, (el) => {
  if (el) {
    applyCustomBlockHostTheme(el, colorScheme.value);
  }
});

watch(
  () => blockProps.value.templateHtml,
  () => {
    if (isScriptMode.value && !usesScriptTemplateRenderer.value) {
      applyTemplateHtml();
    }
  },
);

watch(
  () => blockProps.value.styleCss,
  () => {
    if (isScriptMode.value) {
      applyBlockStyle();
    }
  },
);

watch(
  () => blockProps.value.mountedScript,
  async (script, oldScript) => {
    if (
      isDesignPreview.value ||
      !isScriptMode.value ||
      showPlaceholder.value ||
      !scriptInitialized.value
    ) {
      return;
    }
    if (!script?.trim() || script === oldScript) return;
    await nextTick();
    if (!usesScriptTemplateRenderer.value) {
      applyTemplateHtml();
    }
    await runScript(script);
  },
);

watch(
  () => [
    isScriptMode.value,
    showPlaceholder.value,
    blockProps.value.mountedScript,
  ],
  () => {
    if (isDesignPreview.value) return;
    initScriptMode();
  },
);

watch(
  () => blockProps.value.updatedScript,
  async (script, oldScript) => {
    if (
      !isScriptMode.value ||
      showPlaceholder.value ||
      !scriptInitialized.value
    ) {
      return;
    }
    if (!script?.trim() || script === oldScript) return;
    await runUpdatedScript();
  },
);

watch(
  () => {
    if (!isScriptMode.value) return undefined;
    const templateDeps = extractBlockTemplateDeps(
      blockProps.value.templateHtml || '',
    );
    const scriptDeps = blockProps.value.scriptDeps || [];
    const updatedDeps = extractScriptModelDeps(
      blockProps.value.updatedScript || '',
    );
    const allDeps = [...new Set([...templateDeps, ...scriptDeps, ...updatedDeps])];
    if (!allDeps.length) return undefined;
    return allDeps.map((dep) => props.modelValue?.[dep]);
  },
  async () => {
    if (!isScriptMode.value || !scriptInitialized.value) return;
    if (blockProps.value.updatedScript?.trim()) {
      runUpdatedScript();
    } else if (!usesScriptTemplateRenderer.value) {
      applyTemplateHtml();
    }
  },
  { deep: true },
);
</script>

<template>
  <div
    ref="hostRootRef"
    :class="hostClass"
    :style="hostStyle"
    :data-color-scheme="colorScheme"
  >
    <div
      v-if="isDesignPreview && !showPlaceholder"
      class="custom-block-host__preview-tag mb-2"
    >
      <ElTag size="small" type="info">
        {{ $t('form-design.customBlock.designPreview') }}
      </ElTag>
    </div>

    <ElAlert
      v-if="showScriptOnlyPreviewHint"
      class="mb-2"
      type="warning"
      :closable="false"
      show-icon
      :title="$t('form-design.customBlock.scriptOnlyPreviewHint')"
    />

    <div
      v-if="showPlaceholder"
      class="custom-block-host__placeholder flex h-full min-h-[inherit] items-center justify-center rounded border border-dashed border-[var(--el-border-color)] p-4 text-sm text-[var(--el-text-color-secondary)]"
    >
      {{ $t('form-design.customBlock.configurePlaceholder') }}
    </div>

    <template v-else-if="isRegisteredMode">
      <ElAlert
        v-if="!registeredDefinition"
        type="warning"
        :closable="false"
        show-icon
        :title="$t('form-design.customBlock.unknownComponent')"
      />
      <ElAlert
        v-else-if="loadError"
        type="error"
        :closable="false"
        show-icon
        :title="loadError"
      />
      <component
        :is="RegisteredComponent"
        v-else-if="RegisteredComponent"
        :model="modelValue"
        :block-props="mergedBlockProps"
        :readonly="readonly"
        :preview-mode="isDesignPreview"
        :form-code="formCode"
        :edit-id="editId"
      />
    </template>

    <div
      v-else-if="isScriptMode && usesScriptTemplateRenderer"
      ref="containerRef"
      class="custom-block-host__script-container custom-block-host__script-container--fd-field"
    >
      <ScriptTemplateRenderer
        :nodes="renderedFdFieldNodes"
        :parse-errors="templateStructure.errors"
        :model-value="modelValue"
        :root-model="rootData"
        :form-code="formCode"
        :edit-id="editId"
        :form-readonly="formReadonly"
        :preview-mode="isDesignPreview"
        :field-permissions="fieldPermissions"
        :is-edit="isEdit"
      />
    </div>

    <div
      v-else-if="isScriptMode"
      ref="containerRef"
      class="custom-block-host__script-container"
    />
  </div>
</template>

<style scoped>
.custom-block-host--border {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  padding: 12px;
}

.custom-block-host {
  color: var(--el-text-color-primary);
  background-color: transparent;
  color-scheme: light;
}

.custom-block-host--dark {
  color-scheme: dark;
}

.custom-block-host--light {
  color-scheme: light;
}

/* 设计预览不执行 mounted：抵消 AI 常见的 opacity:0 + JS 入场 class 写法 */
.custom-block-host--design-preview
  .custom-block-host__script-container
  :deep(*),
.custom-block-host--design-preview
  .custom-block-host__script-container--fd-field
  :deep(*) {
  opacity: 1 !important;
  visibility: visible !important;
}

.custom-block-host__script-container:empty {
  min-height: 48px;
}

.custom-block-host__script-container--fd-field:empty {
  min-height: auto;
}
</style>
