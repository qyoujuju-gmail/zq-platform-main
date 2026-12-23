<script lang="ts" setup>
import type { FormContainerSettings } from '../views/types';

import { $t } from '@vben/locales';

import {
  ElFormItem,
  ElOption,
  ElRadio,
  ElRadioGroup,
  ElSelect,
  ElSwitch,
} from 'element-plus';

import { ZqCollapsePanel } from '@zq/ui';

import { createDefaultFormContainerSettings } from '../views/types';

const props = withDefaults(
  defineProps<{
    /** 看板等无 Layout 条件渲染宿主时，Layout 容器统一走路由页面 */
    layoutRouteOnly?: boolean;
    /** layoutRouteOnly 时的提示文案；为空则回退看板提示 */
    layoutRouteOnlyTip?: string;
  }>(),
  {
    layoutRouteOnly: false,
    layoutRouteOnlyTip: '',
  },
);

const settings = defineModel<FormContainerSettings>({
  required: true,
});

function ensureSettings(): FormContainerSettings {
  return {
    ...createDefaultFormContainerSettings(),
    ...(settings.value || {}),
    dialog: {
      ...createDefaultFormContainerSettings().dialog,
      ...(settings.value?.dialog || {}),
    },
    drawer: {
      ...createDefaultFormContainerSettings().drawer,
      ...(settings.value?.drawer || {}),
    },
    page: {
      ...createDefaultFormContainerSettings().page,
      ...(settings.value?.page || {}),
    },
    layout: {
      ...createDefaultFormContainerSettings().layout,
      ...(settings.value?.layout || {}),
    },
  };
}

function patchSettings(partial: Partial<FormContainerSettings>) {
  const nextPartial = { ...partial };
  if (props.layoutRouteOnly && nextPartial.containerType === 'layout') {
    nextPartial.layout = {
      ...ensureSettings().layout,
      ...(nextPartial.layout || {}),
      renderMode: 'route',
    };
  }
  settings.value = {
    ...ensureSettings(),
    ...nextPartial,
  };
}

function patchDialog(partial: Partial<FormContainerSettings['dialog']>) {
  const current = ensureSettings();
  settings.value = {
    ...current,
    dialog: {
      ...current.dialog,
      ...partial,
    },
  };
}

function patchDrawer(partial: Partial<FormContainerSettings['drawer']>) {
  const current = ensureSettings();
  settings.value = {
    ...current,
    drawer: {
      ...current.drawer,
      ...partial,
    },
  };
}

function patchPage(partial: Partial<FormContainerSettings['page']>) {
  const current = ensureSettings();
  settings.value = {
    ...current,
    page: {
      ...current.page,
      ...partial,
    },
  };
}

function patchLayout(partial: Partial<FormContainerSettings['layout']>) {
  const current = ensureSettings();
  settings.value = {
    ...current,
    layout: {
      ...current.layout,
      ...partial,
    },
  };
}
</script>

<template>
  <div class="flex flex-col gap-3">
    <ZqCollapsePanel
      :title="$t('form-manager.listDesign.containerTypeTitle')"
      :default-expanded="true"
    >
      <ElFormItem :label="$t('form-manager.listDesign.formContainer')">
        <ElRadioGroup
          :model-value="ensureSettings().containerType"
          @update:model-value="patchSettings({ containerType: $event as any })"
        >
          <ElRadio value="drawer">
            {{ $t('form-manager.listDesign.containerTypeDrawer') }}
          </ElRadio>
          <ElRadio value="dialog">
            {{ $t('form-manager.listDesign.containerTypeDialog') }}
          </ElRadio>
          <ElRadio value="page">
            {{ $t('form-manager.listDesign.containerTypePage') }}
          </ElRadio>
          <ElRadio value="layout">
            {{ $t('form-manager.listDesign.containerTypeLayout') }}
          </ElRadio>
        </ElRadioGroup>
        <div class="text-muted-foreground mt-1 text-xs">
          {{ $t('form-manager.listDesign.containerTypeTip') }}
        </div>
      </ElFormItem>
    </ZqCollapsePanel>

    <ZqCollapsePanel
      v-if="ensureSettings().containerType === 'dialog'"
      :title="$t('form-manager.listDesign.dialogProperties')"
      :default-expanded="true"
    >
      <ElFormItem :label="$t('form-manager.listDesign.dialogWidth')">
        <ElSelect
          :model-value="ensureSettings().dialog.width"
          class="w-full"
          filterable
          allow-create
          default-first-option
          :placeholder="$t('form-manager.listDesign.containerSizePlaceholder')"
          @update:model-value="patchDialog({ width: String($event || '800px') })"
        >
          <ElOption
            :label="$t('form-manager.listDesign.widthSmall')"
            value="600px"
          />
          <ElOption
            :label="$t('form-manager.listDesign.widthMedium')"
            value="800px"
          />
          <ElOption
            :label="$t('form-manager.listDesign.widthLarge')"
            value="1000px"
          />
          <ElOption
            :label="$t('form-manager.listDesign.widthExtraLarge')"
            value="1200px"
          />
          <ElOption label="80%" value="80%" />
          <ElOption label="90%" value="90%" />
        </ElSelect>
        <div class="text-muted-foreground mt-1 text-xs">
          {{ $t('form-manager.listDesign.containerSizeTip') }}
        </div>
      </ElFormItem>
      <ElFormItem :label="$t('form-manager.listDesign.fullscreen')">
        <ElSwitch
          :model-value="ensureSettings().dialog.fullscreen"
          @update:model-value="patchDialog({ fullscreen: !!$event })"
        />
      </ElFormItem>
      <ElFormItem :label="$t('form-manager.listDesign.draggable')">
        <ElSwitch
          :model-value="ensureSettings().dialog.draggable"
          @update:model-value="patchDialog({ draggable: !!$event })"
        />
      </ElFormItem>
      <ElFormItem :label="$t('form-manager.listDesign.closeOnClickModal')">
        <ElSwitch
          :model-value="ensureSettings().dialog.closeOnClickModal"
          @update:model-value="patchDialog({ closeOnClickModal: !!$event })"
        />
      </ElFormItem>
      <ElFormItem :label="$t('form-manager.listDesign.closeOnPressEscape')">
        <ElSwitch
          :model-value="ensureSettings().dialog.closeOnPressEscape"
          @update:model-value="patchDialog({ closeOnPressEscape: !!$event })"
        />
      </ElFormItem>
    </ZqCollapsePanel>

    <ZqCollapsePanel
      v-if="ensureSettings().containerType === 'drawer'"
      :title="$t('form-manager.listDesign.drawerProperties')"
      :default-expanded="true"
    >
      <ElFormItem :label="$t('form-manager.listDesign.drawerSize')">
        <ElSelect
          :model-value="ensureSettings().drawer.size"
          class="w-full"
          filterable
          allow-create
          default-first-option
          :placeholder="$t('form-manager.listDesign.containerSizePlaceholder')"
          @update:model-value="patchDrawer({ size: String($event || '800px') })"
        >
          <ElOption label="600px" value="600px" />
          <ElOption label="800px" value="800px" />
          <ElOption label="1000px" value="1000px" />
          <ElOption label="1200px" value="1200px" />
          <ElOption label="50%" value="50%" />
          <ElOption label="60%" value="60%" />
          <ElOption label="70%" value="70%" />
          <ElOption label="80%" value="80%" />
        </ElSelect>
        <div class="text-muted-foreground mt-1 text-xs">
          {{ $t('form-manager.listDesign.containerSizeTip') }}
        </div>
      </ElFormItem>
      <ElFormItem :label="$t('form-manager.listDesign.drawerDirection')">
        <ElRadioGroup
          :model-value="ensureSettings().drawer.direction"
          @update:model-value="patchDrawer({ direction: $event as any })"
        >
          <ElRadio value="rtl">
            {{ $t('form-manager.listDesign.directionRtl') }}
          </ElRadio>
          <ElRadio value="ltr">
            {{ $t('form-manager.listDesign.directionLtr') }}
          </ElRadio>
          <ElRadio value="ttb">
            {{ $t('form-manager.listDesign.directionTtb') }}
          </ElRadio>
          <ElRadio value="btt">
            {{ $t('form-manager.listDesign.directionBtt') }}
          </ElRadio>
        </ElRadioGroup>
      </ElFormItem>
      <ElFormItem :label="$t('form-manager.listDesign.drawerWithHeader')">
        <ElSwitch
          :model-value="ensureSettings().drawer.withHeader"
          @update:model-value="patchDrawer({ withHeader: !!$event })"
        />
      </ElFormItem>
      <ElFormItem :label="$t('form-manager.listDesign.closeOnClickModal')">
        <ElSwitch
          :model-value="ensureSettings().drawer.closeOnClickModal"
          @update:model-value="patchDrawer({ closeOnClickModal: !!$event })"
        />
      </ElFormItem>
      <ElFormItem :label="$t('form-manager.listDesign.closeOnPressEscape')">
        <ElSwitch
          :model-value="ensureSettings().drawer.closeOnPressEscape"
          @update:model-value="patchDrawer({ closeOnPressEscape: !!$event })"
        />
      </ElFormItem>
    </ZqCollapsePanel>

    <ZqCollapsePanel
      v-if="ensureSettings().containerType === 'page'"
      :title="$t('form-manager.listDesign.pageProperties')"
      :default-expanded="true"
    >
      <ElFormItem :label="$t('form-manager.listDesign.showBackButton')">
        <ElSwitch
          :model-value="ensureSettings().page.showBackButton"
          @update:model-value="patchPage({ showBackButton: !!$event })"
        />
        <div class="text-muted-foreground mt-1 text-xs">
          {{ $t('form-manager.listDesign.showBackButtonTip') }}
        </div>
      </ElFormItem>
      <ElFormItem :label="$t('form-manager.listDesign.openInNewTab')">
        <ElSwitch
          :model-value="ensureSettings().page.openInNewTab"
          @update:model-value="patchPage({ openInNewTab: !!$event })"
        />
        <div class="text-muted-foreground mt-1 text-xs">
          {{ $t('form-manager.listDesign.openInNewTabTip') }}
        </div>
      </ElFormItem>
    </ZqCollapsePanel>

    <ZqCollapsePanel
      v-if="ensureSettings().containerType === 'layout'"
      :title="$t('form-manager.listDesign.layoutProperties')"
      :default-expanded="true"
    >
      <ElFormItem :label="$t('form-manager.listDesign.layoutRenderMode')">
        <ElRadioGroup
          :model-value="ensureSettings().layout.renderMode"
          @update:model-value="patchLayout({ renderMode: $event as any })"
        >
          <ElRadio value="condition" :disabled="layoutRouteOnly">
            {{ $t('form-manager.listDesign.conditionRender') }}
          </ElRadio>
          <ElRadio value="route">
            {{ $t('form-manager.listDesign.routeRender') }}
          </ElRadio>
        </ElRadioGroup>
        <div class="text-muted-foreground mt-1 text-xs">
          {{
            layoutRouteOnly
              ? layoutRouteOnlyTip ||
                $t('form-manager.views.kanbanDesigner.layoutRouteOnlyTip')
              : ensureSettings().layout.renderMode === 'condition'
                ? $t('form-manager.listDesign.conditionRenderTip')
                : $t('form-manager.listDesign.routeRenderTip')
          }}
        </div>
      </ElFormItem>
      <ElFormItem :label="$t('form-manager.listDesign.showBackButton')">
        <ElSwitch
          :model-value="ensureSettings().layout.showBackButton"
          @update:model-value="patchLayout({ showBackButton: !!$event })"
        />
        <div class="text-muted-foreground mt-1 text-xs">
          {{ $t('form-manager.listDesign.showBackButtonTip') }}
        </div>
      </ElFormItem>
    </ZqCollapsePanel>

    <slot name="before-form-actions" />

    <ZqCollapsePanel
      :title="$t('form-manager.listDesign.formActionSettings')"
      :default-expanded="false"
    >
      <ElFormItem
        :label="$t('form-manager.listDesign.showConfirmButton')"
        class="!mb-2"
      >
        <ElSwitch
          :model-value="ensureSettings().showConfirmButton"
          @update:model-value="patchSettings({ showConfirmButton: !!$event })"
        />
      </ElFormItem>
      <div class="text-muted-foreground mb-3 text-xs">
        {{ $t('form-manager.listDesign.showConfirmButtonTip') }}
      </div>
      <ElFormItem
        :label="$t('form-manager.listDesign.afterSaveAction')"
        class="!mb-2"
      >
        <ElSelect
          :model-value="ensureSettings().afterSaveAction"
          size="small"
          class="w-full"
          @update:model-value="patchSettings({ afterSaveAction: $event as any })"
        >
          <ElOption
            :label="$t('form-manager.listDesign.afterSaveClose')"
            value="close"
          />
          <ElOption
            :label="$t('form-manager.listDesign.afterSaveEditMode')"
            value="editMode"
          />
          <ElOption
            :label="$t('form-manager.listDesign.afterSaveContinueAdd')"
            value="continueAdd"
          />
        </ElSelect>
      </ElFormItem>
      <div class="text-muted-foreground text-xs">
        {{ $t('form-manager.listDesign.afterSaveActionTip') }}
      </div>
    </ZqCollapsePanel>
  </div>
</template>
