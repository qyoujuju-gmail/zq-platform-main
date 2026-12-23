<script lang="ts" setup>
import { computed, onMounted, onUnmounted, watch } from 'vue';
import {
  isNavigationFailure,
  NavigationFailureType,
  useRoute,
  useRouter,
} from 'vue-router';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import { useAppContextStore } from '#/store/app-context';

import AssistantDrawer from './AssistantDrawer.vue';
import AssistantFab from './AssistantFab.vue';
import {
  subscribeAssistantClientActions,
  type NavigateAction,
} from './composables/assistantClientActions';
import { stopActiveAssistantStream } from './composables/useAssistantChat';
import { useGlobalAssistant } from './composables/useGlobalAssistant';

defineOptions({ name: 'GlobalAiAssistantHost' });

const route = useRoute();
const router = useRouter();
const appContextStore = useAppContextStore();
const {
  open,
  enabled,
  agent,
  canOpen,
  bootstrapLoaded,
  loadBootstrap,
  setPageBlocked,
  openDrawer,
  closeDrawer,
  toggleDrawer,
} = useGlobalAssistant();

/** 全屏智能体对话页避让（兼容 /agent-chat、/agent-chat/:code、子应用前缀） */
const isAgentChatPage = computed(() =>
  /(?:^|\/)agent-chat(?:\/|$)/.test(route.path || ''),
);

const showFab = computed(
  () => bootstrapLoaded.value && canOpen.value && !open.value,
);

watch(enabled, (isEnabled, wasEnabled) => {
  if (wasEnabled && !isEnabled) {
    stopActiveAssistantStream({ finalize: true });
    open.value = false;
  }
});

watch(
  isAgentChatPage,
  (onAgentChat) => {
    setPageBlocked(onAgentChat);
  },
  { immediate: true },
);

function fullyDecode(path: string): string {
  let raw = path || '';
  for (let i = 0; i < 8; i += 1) {
    try {
      const next = decodeURIComponent(raw);
      if (next === raw) return raw;
      raw = next;
    } catch {
      return '';
    }
  }
  return raw;
}

function normalizePath(path: string): string {
  let raw = fullyDecode((path || '').trim());
  if (!raw) return '';
  if (/[\u0000\n\r]/.test(raw)) return '';
  raw = raw.split('#')[0]?.split('?')[0] || '';
  if (!raw) return '';
  let next = raw.startsWith('/') ? raw : `/${raw}`;
  while (next.includes('//')) next = next.replaceAll('//', '/');
  if (next.length > 1) next = next.replace(/\/+$/, '');
  for (const seg of next.split('/')) {
    if (!seg) continue;
    if (seg === '.' || seg === '..' || seg.includes('..') || seg.includes('%')) {
      return '';
    }
  }
  return next || '/';
}

function isSafeInternalPath(path: string): boolean {
  if (!path.startsWith('/') || path.startsWith('//')) return false;
  if (path.includes('\\') || path.split('/').includes('..')) return false;
  if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(path)) return false;
  if (/[?#\u0000]/.test(path)) return false;
  return true;
}

/**
 * 解析助手跳转路径。
 * 子应用菜单应由后端返回 /app/{code}/...；已带此前缀时原样使用。
 * 当前已在子应用内时，未带前缀的字面量 path 补上当前 /app|/app-dev 前缀。
 */
function resolveNavigatePath(path: string): string {
  const normalized = normalizePath(path);
  if (!normalized) return '';
  if (/^\/app(-dev)?\//.test(normalized)) return normalized;
  return normalizePath(appContextStore.getContextPath(normalized));
}

function isSamePage(current: string, target: string): boolean {
  if (!current || !target) return false;
  if (current === target) return true;
  const prefix = appContextStore.appCode
    ? `/${appContextStore.isDevMode ? 'app-dev' : 'app'}/${appContextStore.appCode}`
    : '';
  if (!prefix) return false;
  if (!target.startsWith('/app/') && !target.startsWith('/app-dev/')) {
    return `${prefix}${target}` === current;
  }
  if (!current.startsWith('/app/') && !current.startsWith('/app-dev/')) {
    return `${prefix}${current}` === target;
  }
  return false;
}

function handleNavigateAction(action: NavigateAction): boolean {
  const resolved = resolveNavigatePath(action.path || '');
  if (!isSafeInternalPath(resolved)) {
    ElMessage.warning($t('global-ai-assistant.navigateInvalid'));
    return true;
  }
  const current = normalizePath(route.path || '');
  if (isSamePage(current, resolved)) {
    ElMessage.info(
      action.summary || $t('global-ai-assistant.navigateAlreadyThere'),
    );
    return true;
  }
  void router.push(resolved).then(
    () => {
      ElMessage.success(
        action.summary ||
          (action.title
            ? $t('global-ai-assistant.navigateDoneNamed', {
                title: action.title,
              })
            : $t('global-ai-assistant.navigateDone')),
      );
    },
    (error) => {
      if (
        isNavigationFailure(error, NavigationFailureType.duplicated) ||
        isNavigationFailure(error, NavigationFailureType.cancelled)
      ) {
        return;
      }
      console.warn('[GlobalAiAssistantHost] navigate failed', error);
      ElMessage.error($t('global-ai-assistant.navigateFailed'));
    },
  );
  return true;
}

const unsubscribeClientActions = subscribeAssistantClientActions((action) => {
  if (action.client_action !== 'navigate') return false;
  return handleNavigateAction(action);
});

function handleKeydown(event: KeyboardEvent) {
  if (!enabled.value || isAgentChatPage.value) return;

  if (event.key === 'Escape' && open.value) {
    // 有更高层弹层（确认框/历史 Dialog/表单 Drawer）时不抢关助手
    const topOverlay = document.querySelector(
      '.el-message-box__wrapper, .el-overlay.is-message-box, .zq-dialog .el-overlay, .el-dialog__wrapper, .el-drawer__wrapper, .el-overlay-dialog',
    );
    if (topOverlay) {
      return;
    }
    event.preventDefault();
    closeDrawer();
    return;
  }

  const key = event.key.toLowerCase();
  if (key !== 'j') return;

  if (!(event.ctrlKey || event.metaKey) || !event.shiftKey || event.altKey) {
    return;
  }

  event.preventDefault();
  event.stopPropagation();
  toggleDrawer();
}

onMounted(() => {
  void loadBootstrap();
  window.addEventListener('keydown', handleKeydown, true);
});

onUnmounted(() => {
  unsubscribeClientActions();
  stopActiveAssistantStream({ finalize: true });
  window.removeEventListener('keydown', handleKeydown, true);
  document.documentElement.classList.remove(
    'global-ai-assistant-docked',
    'global-ai-assistant-resizing',
  );
  document.documentElement.style.setProperty(
    '--global-ai-assistant-dock-width',
    '0px',
  );
});
</script>

<template>
  <Teleport to="body">
    <AssistantFab v-if="showFab" @click="openDrawer" />
    <AssistantDrawer
      v-if="enabled"
      v-model="open"
      :agent="agent"
      :disabled="isAgentChatPage"
    />
  </Teleport>
</template>
