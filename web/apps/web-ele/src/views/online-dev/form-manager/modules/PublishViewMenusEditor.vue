<script lang="ts" setup>
import type { ViewMenuPublishInput } from '#/api/online-dev/form-manager';
import type { FormViewsConfig } from '#/views/online-dev/form-manager/views/types';

import { computed } from 'vue';

import { Copy, IconifyIcon, Upload, XCircle } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElSwitch,
  ElTag,
} from 'element-plus';

import { ZqIconPicker } from '#/components/zq-form/zq-icon-picker';
import { ZqMenuSelector } from '#/components/zq-form/zq-menu-selector';
import type { MenuItem } from '#/components/zq-form/zq-menu-selector/types';
import { useAppContextStore } from '#/store/app-context';
import { copyTextToClipboard } from '#/utils/copy-to-clipboard';
import { FORM_VIEW_REGISTRY } from '#/views/online-dev/form-manager/views/registry';
import type { FormViewType } from '#/views/online-dev/form-manager/views/types';
import {
  formPublicSharePath,
  isShareLinkExpired,
  normalizeFormViewConfig,
} from '#/views/online-dev/form-manager/views/types';
import { formViewMenuPath } from '#/views/online-dev/form-manager/views/views-config';

const props = defineProps<{
  formCode: string;
  formName: string;
  manageMode?: boolean;
  publishLoadingId?: string;
  publishedViewIds?: string[];
  unpublishLoadingId?: string;
  viewsConfig?: FormViewsConfig | Record<string, any> | null;
  viewMenus: ViewMenuPublishInput[];
}>();

const emit = defineEmits<{
  'update:viewMenus': [value: ViewMenuPublishInput[]];
  'publish-view': [viewId: string];
  'unpublish-view': [viewId: string];
}>();

const appContextStore = useAppContextStore();

const publishedSet = computed(() => new Set(props.publishedViewIds || []));

function isViewPublished(viewId: string) {
  return publishedSet.value.has(viewId);
}

const views = computed(() => {
  const raw = props.viewsConfig as FormViewsConfig | null | undefined;
  return Array.isArray(raw?.views) ? raw.views : [];
});

function getViewMeta(viewId: string) {
  const type =
    views.value.find((view) => view.id === viewId)?.type || ('list' as FormViewType);
  return FORM_VIEW_REGISTRY[type as FormViewType] || FORM_VIEW_REGISTRY.list;
}

function getViewName(viewId: string, fallback: string) {
  return views.value.find((view) => view.id === viewId)?.name || fallback;
}

function getPublicShareUrl(viewId: string): string {
  const view = views.value.find((item) => item.id === viewId);
  if (!view || view.type !== 'form') return '';
  const config = normalizeFormViewConfig(view.config);
  if (config.accessMode !== 'public' || !config.shareToken?.trim()) {
    return '';
  }
  if (typeof window === 'undefined') {
    return formPublicSharePath(config.shareToken);
  }
  return `${window.location.origin}${formPublicSharePath(config.shareToken)}`;
}

async function copyPublicShareLink(viewId: string) {
  const url = getPublicShareUrl(viewId);
  if (!url) {
    ElMessage.warning($t('form-manager.views.publish.noPublicShare'));
    return;
  }
  const view = views.value.find((item) => item.id === viewId);
  if (view?.type === 'form') {
    const config = normalizeFormViewConfig(view.config);
    if (isShareLinkExpired(config)) {
      ElMessage.warning($t('form-manager.views.formDesigner.shareLinkExpired'));
      return;
    }
  }
  const copied = await copyTextToClipboard(url);
  if (copied) {
    ElMessage.success($t('form-manager.views.formDesigner.shareLinkCopied'));
    return;
  }
  ElMessage.error($t('form-manager.views.formDesigner.shareLinkCopyFailed'));
}

function updateRow(index: number, patch: Partial<ViewMenuPublishInput>) {
  const row = props.viewMenus[index];
  if (!row) return;
  const next = [...props.viewMenus];
  next[index] = { ...row, ...patch };
  emit('update:viewMenus', next);
}

function handleMenuChange(index: number, menu: MenuItem | MenuItem[] | null) {
  if (menu && !Array.isArray(menu)) {
    updateRow(index, { menu_parent_id: menu.id });
    return;
  }
  updateRow(index, { menu_parent_id: undefined });
}

function cardActive(row: ViewMenuPublishInput) {
  if (props.manageMode) {
    return isViewPublished(row.view_id);
  }
  return row.enabled;
}
</script>

<template>
  <div class="flex flex-col gap-4">
    <p class="text-muted-foreground text-sm leading-relaxed">
      {{
        manageMode
          ? $t('form-manager.views.publish.manageDesc')
          : $t('form-manager.views.publish.desc')
      }}
    </p>

    <div v-if="viewMenus.length === 0" class="text-muted-foreground py-12 text-center text-sm">
      {{ $t('form-manager.views.publish.empty') }}
    </div>

    <article
      v-for="(row, index) in viewMenus"
      :key="row.view_id"
      class="border-border bg-card overflow-hidden rounded-xl border transition-all"
      :class="cardActive(row) ? 'ring-primary/20' : manageMode ? '' : 'opacity-70'"
    >
      <header
        class="flex items-center gap-3 border-b px-4 py-3"
        :class="cardActive(row) ? 'border-border bg-muted/30' : 'border-transparent'"
      >
        <div
          class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg"
          :class="cardActive(row) ? 'bg-primary/10 text-primary' : 'bg-muted text-muted-foreground'"
        >
          <IconifyIcon :icon="getViewMeta(row.view_id).icon" class="size-5" />
        </div>

        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-2">
            <span class="truncate text-sm font-semibold">
              {{ getViewName(row.view_id, row.menu_name) }}
            </span>
            <ElTag size="small" effect="plain" round>
              {{ $t(getViewMeta(row.view_id).labelKey) }}
            </ElTag>
            <ElTag
              v-if="manageMode && isViewPublished(row.view_id)"
              size="small"
              type="success"
              effect="plain"
              round
            >
              {{ $t('form-manager.views.publish.publishedBadge') }}
            </ElTag>
          </div>
          <p class="text-muted-foreground mt-0.5 truncate font-mono text-xs">
            {{ formViewMenuPath(formCode, row.view_id) }}
          </p>
        </div>

        <!-- 管理模式：按发布状态显示操作按钮 -->
        <div v-if="manageMode" class="flex shrink-0 items-center gap-2">
          <ElButton
            v-if="getPublicShareUrl(row.view_id)"
            size="small"
            plain
            :icon="Copy"
            @click="copyPublicShareLink(row.view_id)"
          >
            {{ $t('form-manager.copyPublicShare') }}
          </ElButton>
          <ElButton
            v-if="isViewPublished(row.view_id)"
            size="small"
            type="danger"
            plain
            :icon="XCircle"
            :loading="unpublishLoadingId === row.view_id"
            @click="emit('unpublish-view', row.view_id)"
          >
            {{ $t('form-manager.views.publish.unpublishView') }}
          </ElButton>
        </div>

        <!-- 首次发布：开关 -->
        <div v-else class="flex shrink-0 items-center gap-2">
          <span class="text-muted-foreground hidden text-xs sm:inline">
            {{ $t('form-manager.views.publish.enabled') }}
          </span>
          <ElSwitch
            :model-value="row.enabled"
            @update:model-value="updateRow(index, { enabled: !!$event })"
          />
        </div>
      </header>

      <!-- 管理模式：统一表单，已发布则禁用 -->
      <template v-if="manageMode">
        <div class="grid gap-4 p-4 sm:grid-cols-2">
          <ElFormItem
            :label="$t('form-manager.publishDialog.menuName')"
            class="!mb-0"
            required
          >
            <ElInput
              :model-value="row.menu_name"
              :placeholder="$t('form-manager.placeholder.name')"
              :disabled="isViewPublished(row.view_id)"
              @update:model-value="updateRow(index, { menu_name: $event })"
            />
          </ElFormItem>

          <ElFormItem
            :label="$t('form-manager.publishDialog.parentMenu')"
            class="!mb-0"
          >
            <ZqMenuSelector
              :model-value="row.menu_parent_id || null"
              mode="dialog"
              :placeholder="$t('form-manager.publishDialog.parentMenuPlaceholder')"
              :application-id="appContextStore.currentApp?.id"
              :disabled="isViewPublished(row.view_id)"
              @change="handleMenuChange(index, $event)"
            />
          </ElFormItem>

          <ElFormItem
            :label="$t('form-manager.publishDialog.menuIcon')"
            class="!mb-0"
          >
            <ZqIconPicker
              :model-value="row.menu_icon"
              prefix="lucide"
              :auto-fetch-api="false"
              :disabled="isViewPublished(row.view_id)"
              @update:model-value="updateRow(index, { menu_icon: $event })"
            />
          </ElFormItem>

          <ElFormItem :label="$t('common.sort')" class="!mb-0">
            <ElInputNumber
              :model-value="row.menu_order"
              class="!w-full"
              :min="0"
              :max="999"
              :disabled="isViewPublished(row.view_id)"
              controls-position="right"
              @update:model-value="updateRow(index, { menu_order: $event || 0 })"
            />
          </ElFormItem>
        </div>

        <div
          v-if="!isViewPublished(row.view_id)"
          class="border-border flex justify-end border-t px-4 py-3"
        >
          <ElButton
            type="primary"
            size="small"
            :icon="Upload"
            :loading="publishLoadingId === row.view_id"
            :disabled="!row.menu_name"
            @click="emit('publish-view', row.view_id)"
          >
            {{ $t('form-manager.views.publish.continuePublish') }}
          </ElButton>
        </div>
      </template>

      <!-- 首次发布 + 已启用：配置区 -->
      <div v-else-if="!manageMode && row.enabled" class="grid gap-4 p-4 sm:grid-cols-2">
        <ElFormItem
          :label="$t('form-manager.publishDialog.menuName')"
          class="!mb-0"
          required
        >
          <ElInput
            :model-value="row.menu_name"
            :placeholder="$t('form-manager.placeholder.name')"
            @update:model-value="updateRow(index, { menu_name: $event })"
          />
        </ElFormItem>

        <ElFormItem
          :label="$t('form-manager.publishDialog.parentMenu')"
          class="!mb-0"
        >
          <ZqMenuSelector
            :model-value="row.menu_parent_id || null"
            mode="dialog"
            :placeholder="$t('form-manager.publishDialog.parentMenuPlaceholder')"
            :application-id="appContextStore.currentApp?.id"
            @change="handleMenuChange(index, $event)"
          />
        </ElFormItem>

        <ElFormItem
          :label="$t('form-manager.publishDialog.menuIcon')"
          class="!mb-0"
        >
          <ZqIconPicker
            :model-value="row.menu_icon"
            prefix="lucide"
            :auto-fetch-api="false"
            @update:model-value="updateRow(index, { menu_icon: $event })"
          />
        </ElFormItem>

        <ElFormItem :label="$t('common.sort')" class="!mb-0">
          <ElInputNumber
            :model-value="row.menu_order"
            class="!w-full"
            :min="0"
            :max="999"
            controls-position="right"
            @update:model-value="updateRow(index, { menu_order: $event || 0 })"
          />
        </ElFormItem>
      </div>

      <div
        v-else-if="!manageMode"
        class="text-muted-foreground px-4 pb-4 text-xs"
      >
        {{ $t('form-manager.views.publish.disabledHint') }}
      </div>
    </article>
  </div>
</template>
