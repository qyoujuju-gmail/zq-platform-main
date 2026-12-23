<script setup lang="ts">

import type { CustomPageConfig } from './types';



import {

  computed,

  nextTick,

  onMounted,

  onUnmounted,

  ref,

  watch,

} from 'vue';



import { $t } from '@vben/locales';

import { useDebounceFn } from '@vueuse/core';



import { ElAlert } from 'element-plus';



import {

  applyCustomBlockHostTheme,

  getAppColorScheme,

  subscribeAppThemeChange,

  type CustomBlockColorScheme,

} from '#/components/form-design/utils/customBlockTheme';

import { renderBlockTemplate } from '#/components/form-design/utils/renderBlockTemplate';

import {

  interpolateScriptTemplateNodes,

  parseScriptTemplateStructure,

} from '#/components/form-design/utils/parseScriptTemplate';

import { extractBlockTemplateDeps } from '#/components/form-design/utils/renderBlockTemplate';



import {

  hasCustomPageTemplateTags,

  normalizeCustomPageConfig,

} from './customPageConfig';

import CustomPageTemplateRenderer from './CustomPageTemplateRenderer.vue';

import {

  buildCustomPageContext,

  executeCustomPageScript,

} from './page-script-executor';



const props = withDefaults(

  defineProps<{

    config: CustomPageConfig | string | Record<string, any>;

    pageCode?: string;

    previewMode?: boolean;

  }>(),

  {

    previewMode: false,

  },

);



const containerRef = ref<HTMLElement | null>(null);
const staticHtmlRef = ref<HTMLElement | null>(null);

const hostRootRef = ref<HTMLElement | null>(null);

const pageState = ref<Record<string, any>>({});

const scriptRunning = ref(false);

const scriptInitialized = ref(false);

const widgetRefreshKeys = ref<Record<string, number>>({});
const pageStateVersion = ref(0);

const colorScheme = ref<CustomBlockColorScheme>(getAppColorScheme());

let initScriptPromise: Promise<void> | null = null;

let pageStyleEl: HTMLStyleElement | null = null;

let unsubscribeTheme: (() => void) | null = null;



const pageConfig = computed(() => {

  if (typeof props.config === 'string') {

    try {

      return normalizeCustomPageConfig(JSON.parse(props.config));

    } catch {

      return normalizeCustomPageConfig({});

    }

  }

  return normalizeCustomPageConfig(props.config);

});



const isDesignPreview = computed(() => !!props.previewMode);



const usesTemplateRenderer = computed(() =>

  hasCustomPageTemplateTags(pageConfig.value.templateHtml || ''),

);



const templateStructure = computed(() => {

  if (!usesTemplateRenderer.value) {

    return { nodes: [], errors: [] as string[] };

  }

  return parseScriptTemplateStructure(pageConfig.value.templateHtml || '');

});



const renderedNodes = computed(() =>

  interpolateScriptTemplateNodes(

    templateStructure.value.nodes,

    pageState.value,

    pageState.value,

  ),

);



const hostClass = computed(() => [

  'custom-page-host',

  {

    'custom-page-host--dark': colorScheme.value === 'dark',

    'custom-page-host--light': colorScheme.value === 'light',

  },

]);



function refreshWidget(widgetId: string) {

  if (!widgetId?.trim()) return;

  widgetRefreshKeys.value = {

    ...widgetRefreshKeys.value,

    [widgetId]: (widgetRefreshKeys.value[widgetId] || 0) + 1,

  };

}



function syncHostTheme(scheme: CustomBlockColorScheme = getAppColorScheme()) {

  colorScheme.value = scheme;

  applyCustomBlockHostTheme(hostRootRef.value, scheme);

  applyCustomBlockHostTheme(containerRef.value, scheme);

}



async function handleThemeChange(scheme: CustomBlockColorScheme) {

  syncHostTheme(scheme);

  if (!scriptInitialized.value) return;

  if (pageConfig.value.updatedScript?.trim()) {

    await runUpdatedScript();

  }

}



function removePageStyle() {

  pageStyleEl?.remove();

  pageStyleEl = null;

}



function applyPageStyle() {

  const mountEl = containerRef.value || hostRootRef.value;

  if (!mountEl) {

    return;

  }

  const css = pageConfig.value.styleCss?.trim();

  if (!css) {

    removePageStyle();

    return;

  }

  if (!pageStyleEl) {

    pageStyleEl = document.createElement('style');

    pageStyleEl.setAttribute('data-custom-page-style', '');

    mountEl.prepend(pageStyleEl);

  } else if (pageStyleEl.parentElement !== mountEl) {

    mountEl.prepend(pageStyleEl);

  }

  if (pageStyleEl.textContent !== css) {

    pageStyleEl.textContent = css;

  }

}



function applyTemplateHtml() {
  if (usesTemplateRenderer.value) return;

  const mountEl = staticHtmlRef.value;
  if (!mountEl) return;

  const html = pageConfig.value.templateHtml?.trim();
  if (!html) {
    mountEl.innerHTML = '';
    applyPageStyle();
    return;
  }

  mountEl.innerHTML = renderBlockTemplate(
    html,
    pageState.value,
    pageState.value,
  );

  applyPageStyle();
}



function buildScriptContext() {

  return buildCustomPageContext({

    model: pageState.value,

    rootModel: pageState.value,

    pageState: pageState.value,

    pageCode: props.pageCode,

    previewMode: isDesignPreview.value,

    $container: containerRef.value,

    $refreshWidget: refreshWidget,

  });

}



async function runScript(script?: string, options?: { force?: boolean }) {

  if (!script?.trim()) return;

  if (scriptRunning.value && !options?.force) return;

  scriptRunning.value = true;

  try {

    await executeCustomPageScript(script, buildScriptContext());

  } catch (error) {

    console.warn('Custom page script error:', error);

  } finally {

    scriptRunning.value = false;

  }

}



const runUpdatedScript = useDebounceFn(async () => {

  if (!usesTemplateRenderer.value) {

    applyTemplateHtml();

  } else {

    applyPageStyle();

  }

  await runScript(pageConfig.value.updatedScript);

}, 256);



async function initScriptMode() {

  if (scriptInitialized.value) return;

  if (initScriptPromise) {

    await initScriptPromise;

    return;

  }

  initScriptPromise = (async () => {

    await nextTick();

    if (!usesTemplateRenderer.value) {

      applyTemplateHtml();

    } else {

      applyPageStyle();

    }

    await runScript(pageConfig.value.mountedScript);

    scriptInitialized.value = true;

  })();

  try {

    await initScriptPromise;

  } finally {

    initScriptPromise = null;

  }

}



watch(

  () => pageConfig.value,

  async () => {

    const unmounted = pageConfig.value.unmountedScript;

    if (scriptInitialized.value && unmounted?.trim()) {

      await runScript(unmounted, { force: true });

    }

    pageState.value = {};

    scriptInitialized.value = false;

    initScriptPromise = null;

    await initScriptMode();

  },

  { deep: true, immediate: true },

);



watch(

  pageState,

  () => {

    pageStateVersion.value += 1;

  },

  { deep: true },

);



watch(

  () => pageConfig.value.styleCss,

  () => {

    applyPageStyle();

  },

);



watch(

  () => {

    if (!scriptInitialized.value) return undefined;

    const hasUpdated = !!pageConfig.value.updatedScript?.trim();

    if (hasUpdated) {

      return pageStateVersion.value;

    }

    const templateDeps = extractBlockTemplateDeps(

      pageConfig.value.templateHtml || '',

    );

    const scriptDeps = pageConfig.value.scriptDeps || [];

    const allDeps = [...new Set([...templateDeps, ...scriptDeps])];

    if (!allDeps.length) return undefined;

    return allDeps.map((dep) => pageState.value?.[dep]);

  },

  async () => {

    if (!scriptInitialized.value) return;

    if (pageConfig.value.updatedScript?.trim()) {

      runUpdatedScript();

    } else if (!usesTemplateRenderer.value) {

      applyTemplateHtml();

    }

  },

  { deep: true, immediate: true },

);



onMounted(() => {

  syncHostTheme();

  unsubscribeTheme = subscribeAppThemeChange((scheme) => {

    void handleThemeChange(scheme);

  });

  nextTick(() => applyPageStyle());

});



onUnmounted(async () => {

  unsubscribeTheme?.();

  await runScript(pageConfig.value.unmountedScript, { force: true });

  removePageStyle();

});

</script>



<template>

  <div

    ref="hostRootRef"

    class="custom-page-host-root h-full min-h-[240px] w-full"

    :class="hostClass"

    :data-color-scheme="colorScheme"

  >

    <div ref="containerRef" class="custom-page-host__container h-full w-full">

      <CustomPageTemplateRenderer

        v-if="usesTemplateRenderer"

        :nodes="renderedNodes"

        :parse-errors="templateStructure.errors"

        :model-value="pageState"

        :root-model="pageState"

        :form-code="pageCode"

        :preview-mode="previewMode"

        :widgets="pageConfig.widgets"

        :is-design-mode="isDesignPreview"

        :widget-refresh-keys="widgetRefreshKeys"

        :global-params="pageState"

        :global-params-version="pageStateVersion"

      />

      <div

        v-else-if="pageConfig.templateHtml?.trim()"

        ref="staticHtmlRef"

        class="custom-page-host__static-html h-full w-full"

      />

      <ElAlert

        v-if="!pageConfig.templateHtml?.trim()"

        type="info"

        :closable="false"

        show-icon

        :title="$t('page-manager.customPage.emptyTemplate')"

      />

    </div>

  </div>

</template>



<style scoped>

.custom-page-host-root {

  color: var(--el-text-color-primary);

  background: var(--el-bg-color-page);

}

</style>

