<script lang="ts" setup>
import type {
  FormViewAccessMode,
  FormViewFormConfig,
  FormViewShareExpireMode,
} from './types';

import { computed, ref } from 'vue';

import { Copy, RefreshCw } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElDatePicker,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElOption,
  ElRadio,
  ElRadioGroup,
  ElScrollbar,
  ElSelect,
  ElSwitch,
} from 'element-plus';

import { copyTextToClipboard, selectInputText } from '#/utils/copy-to-clipboard';

import {
  createDefaultShareExpiresAt,
  createFormShareToken,
  formatShareExpiresAt,
  formPublicSharePath,
  isShareLinkExpired,
  normalizeFormViewConfig,
} from './types';

const props = defineProps<{
  modelValue: FormViewFormConfig;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: FormViewFormConfig];
}>();

const config = computed({
  get: () => normalizeFormViewConfig(props.modelValue),
  set: (value: FormViewFormConfig) => emit('update:modelValue', value),
});

const isPublicAccess = computed(() => config.value.accessMode === 'public');

const shareUrl = computed(() => {
  const token = config.value.shareToken?.trim();
  if (!token || typeof window === 'undefined') return '';
  return `${window.location.origin}${formPublicSharePath(token)}`;
});

const isFixedExpire = computed(
  () => config.value.shareExpireMode === 'fixed',
);

const shareExpired = computed(() => isShareLinkExpired(config.value));

const shareExpiresAtDate = computed({
  get: () => {
    const raw = config.value.shareExpiresAt?.trim();
    if (!raw) return null;
    const date = new Date(raw);
    return Number.isNaN(date.getTime()) ? null : date;
  },
  set: (value: Date | null) => {
    patchConfig({
      shareExpiresAt: value ? value.toISOString() : '',
    });
  },
});

const shareExpiresAtLabel = computed(() =>
  formatShareExpiresAt(config.value.shareExpiresAt),
);

const shareUrlInputRef = ref<InstanceType<typeof ElInput>>();

function patchConfig(partial: Partial<FormViewFormConfig>) {
  config.value = {
    ...config.value,
    ...partial,
  };
}

function handleAccessModeChange(mode: FormViewAccessMode) {
  const next: Partial<FormViewFormConfig> = { accessMode: mode };
  if (mode === 'public' && !config.value.shareToken?.trim()) {
    next.shareToken = createFormShareToken();
  }
  if (mode === 'login') {
    next.shareExpireMode = 'never';
    next.shareExpiresAt = '';
  }
  patchConfig(next);
}

function handleShareExpireModeChange(mode: FormViewShareExpireMode) {
  if (mode === 'never') {
    patchConfig({ shareExpireMode: 'never', shareExpiresAt: '' });
    return;
  }
  patchConfig({
    shareExpireMode: 'fixed',
    shareExpiresAt:
      config.value.shareExpiresAt?.trim() || createDefaultShareExpiresAt(7),
  });
}

function setShareExpireDays(days: number) {
  patchConfig({
    shareExpireMode: 'fixed',
    shareExpiresAt: createDefaultShareExpiresAt(days),
  });
}

function regenerateShareToken() {
  patchConfig({ shareToken: createFormShareToken() });
  ElMessage.success($t('form-manager.views.formDesigner.shareTokenRegenerated'));
}

async function copyShareUrl() {
  if (!shareUrl.value) return;
  if (shareExpired.value) {
    ElMessage.warning($t('form-manager.views.formDesigner.shareLinkExpired'));
    return;
  }
  const copied = await copyTextToClipboard(shareUrl.value);
  if (copied) {
    ElMessage.success($t('form-manager.views.formDesigner.shareLinkCopied'));
    return;
  }
  const inputEl = shareUrlInputRef.value?.input as HTMLInputElement | undefined;
  if (inputEl) {
    selectInputText(inputEl);
  }
  ElMessage.error($t('form-manager.views.formDesigner.shareLinkCopyFailed'));
}
</script>

<template>
  <div class="flex h-full min-h-0 flex-col overflow-hidden">
    <div class="border-border shrink-0 border-b px-4 py-3">
      <h3 class="text-sm font-medium">
        {{ $t('form-manager.views.formDesigner.configTitle') }}
      </h3>
      <p class="text-muted-foreground mt-1 text-xs leading-relaxed">
        {{ $t('form-manager.views.formDesigner.tipDesc') }}
      </p>
    </div>

    <ElScrollbar class="min-h-0 flex-1">
      <div class="p-4">
        <ElForm
          label-position="top"
          size="default"
          class="form-view-designer-form mx-auto max-w-4xl"
        >
          <!-- 访问与分享 -->
          <section class="bg-muted/30 border-border mb-4 rounded-xl border p-4">
            <div class="mb-4">
              <h4 class="text-sm font-semibold">
                {{ $t('form-manager.views.formDesigner.accessSectionTitle') }}
              </h4>
              <p class="text-muted-foreground mt-1 text-xs">
                {{ $t('form-manager.views.formDesigner.accessSectionDesc') }}
              </p>
            </div>

            <div class="flex flex-col gap-3">
              <div
                class="border-border flex flex-col gap-3 rounded-lg border px-3 py-3 sm:flex-row sm:items-center sm:justify-between"
              >
                <div class="min-w-0">
                  <p class="text-sm font-medium">
                    {{ $t('form-manager.views.formDesigner.accessMode') }}
                  </p>
                </div>
                <ElRadioGroup
                  :model-value="config.accessMode"
                  @update:model-value="
                    handleAccessModeChange($event as FormViewAccessMode)
                  "
                >
                  <ElRadio value="login">
                    {{ $t('form-manager.views.formDesigner.accessModeLogin') }}
                  </ElRadio>
                  <ElRadio value="public">
                    {{ $t('form-manager.views.formDesigner.accessModePublic') }}
                  </ElRadio>
                </ElRadioGroup>
              </div>

              <template v-if="isPublicAccess">
                <div
                  class="border-border flex flex-col gap-3 rounded-lg border px-3 py-3"
                >
                  <div
                    class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <p class="text-sm font-medium">
                      {{ $t('form-manager.views.formDesigner.shareExpire') }}
                    </p>
                    <ElRadioGroup
                      :model-value="config.shareExpireMode || 'never'"
                      @update:model-value="
                        handleShareExpireModeChange(
                          $event as FormViewShareExpireMode,
                        )
                      "
                    >
                      <ElRadio value="never">
                        {{
                          $t('form-manager.views.formDesigner.shareExpireNever')
                        }}
                      </ElRadio>
                      <ElRadio value="fixed">
                        {{
                          $t('form-manager.views.formDesigner.shareExpireFixed')
                        }}
                      </ElRadio>
                    </ElRadioGroup>
                  </div>

                  <template v-if="isFixedExpire">
                    <div class="flex flex-wrap gap-2">
                      <ElButton size="small" @click="setShareExpireDays(7)">
                        {{
                          $t('form-manager.views.formDesigner.shareExpireDays7')
                        }}
                      </ElButton>
                      <ElButton size="small" @click="setShareExpireDays(30)">
                        {{
                          $t('form-manager.views.formDesigner.shareExpireDays30')
                        }}
                      </ElButton>
                      <ElButton size="small" @click="setShareExpireDays(90)">
                        {{
                          $t('form-manager.views.formDesigner.shareExpireDays90')
                        }}
                      </ElButton>
                    </div>
                    <ElDatePicker
                      v-model="shareExpiresAtDate"
                      type="datetime"
                      class="!w-full max-w-md"
                      :placeholder="
                        $t(
                          'form-manager.views.formDesigner.shareExpireAtPlaceholder',
                        )
                      "
                    />
                    <p
                      v-if="shareExpiresAtLabel"
                      class="text-muted-foreground text-xs"
                    >
                      {{
                        $t('form-manager.views.formDesigner.shareExpireAtHint', [
                          shareExpiresAtLabel,
                        ])
                      }}
                    </p>
                  </template>

                  <ElAlert
                    v-if="shareExpired"
                    type="warning"
                    :closable="false"
                    :title="
                      $t('form-manager.views.formDesigner.shareLinkExpired')
                    "
                    :description="
                      $t('form-manager.views.formDesigner.shareLinkExpiredHint')
                    "
                  />
                </div>

                <div
                  class="border-border flex flex-col gap-2 rounded-lg border px-3 py-3"
                >
                  <p class="text-sm font-medium">
                    {{ $t('form-manager.views.formDesigner.shareLink') }}
                  </p>
                  <div class="flex flex-col gap-2 sm:flex-row">
                    <ElInput
                      ref="shareUrlInputRef"
                      :model-value="shareUrl"
                      readonly
                      class="min-w-0 flex-1"
                    />
                    <div class="flex shrink-0 gap-2">
                      <ElButton :icon="Copy" @click="copyShareUrl">
                        {{
                          $t('form-manager.views.formDesigner.copyShareLink')
                        }}
                      </ElButton>
                      <ElButton :icon="RefreshCw" @click="regenerateShareToken">
                        {{
                          $t('form-manager.views.formDesigner.regenerateToken')
                        }}
                      </ElButton>
                    </div>
                  </div>
                  <p class="text-muted-foreground text-xs leading-relaxed">
                    {{ $t('form-manager.views.formDesigner.shareLinkHint') }}
                  </p>
                </div>
              </template>
            </div>
          </section>

          <!-- 提交策略 -->
          <section class="bg-muted/30 border-border mb-4 rounded-xl border p-4">
            <div class="mb-4">
              <h4 class="text-sm font-semibold">
                {{ $t('form-manager.views.formDesigner.submitSectionTitle') }}
              </h4>
              <p class="text-muted-foreground mt-1 text-xs">
                {{ $t('form-manager.views.formDesigner.submitSectionDesc') }}
              </p>
            </div>

            <div
              class="border-border flex flex-col gap-3 rounded-lg border px-3 py-3 sm:flex-row sm:items-center sm:justify-between"
            >
              <div class="min-w-0">
                <p class="text-sm font-medium">
                  {{ $t('form-manager.views.formDesigner.submitPolicy') }}
                </p>
                <p
                  v-if="isPublicAccess && config.submitPolicy === 'once_per_user'"
                  class="text-muted-foreground mt-0.5 text-xs"
                >
                  {{
                    $t(
                      'form-manager.views.formDesigner.submitPolicyOncePublicHint',
                    )
                  }}
                </p>
              </div>
              <ElSelect
                :model-value="config.submitPolicy"
                class="w-full sm:w-[220px]"
                @update:model-value="
                  patchConfig({
                    submitPolicy: $event as FormViewFormConfig['submitPolicy'],
                  })
                "
              >
                <ElOption
                  value="unlimited"
                  :label="
                    $t('form-manager.views.formDesigner.submitPolicyUnlimited')
                  "
                />
                <ElOption
                  value="once_per_user"
                  :label="
                    $t('form-manager.views.formDesigner.submitPolicyOnce')
                  "
                />
                <ElOption
                  value="once_per_browser"
                  :label="
                    $t(
                      'form-manager.views.formDesigner.submitPolicyOnceBrowser',
                    )
                  "
                />
              </ElSelect>
            </div>
          </section>

          <!-- 成功页与提交后行为 -->
          <section class="bg-muted/30 border-border rounded-xl border p-4">
            <div class="mb-4">
              <h4 class="text-sm font-semibold">
                {{ $t('form-manager.views.formDesigner.successSectionTitle') }}
              </h4>
              <p class="text-muted-foreground mt-1 text-xs">
                {{ $t('form-manager.views.formDesigner.successSectionDesc') }}
              </p>
            </div>

            <div class="flex flex-col gap-3">
              <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <ElFormItem
                  :label="$t('form-manager.views.formDesigner.successTitle')"
                  class="!mb-0"
                >
                  <ElInput
                    :model-value="config.successTitle"
                    :placeholder="
                      $t(
                        'form-manager.views.formDesigner.successTitlePlaceholder',
                      )
                    "
                    @update:model-value="patchConfig({ successTitle: $event })"
                  />
                </ElFormItem>

                <ElFormItem
                  :label="$t('form-manager.views.formDesigner.successMessage')"
                  class="!mb-0"
                >
                  <ElInput
                    :model-value="config.successMessage"
                    type="textarea"
                    :rows="2"
                    :placeholder="
                      $t(
                        'form-manager.views.formDesigner.successMessagePlaceholder',
                      )
                    "
                    @update:model-value="
                      patchConfig({ successMessage: $event })
                    "
                  />
                </ElFormItem>
              </div>

              <div
                class="border-border flex items-center justify-between gap-4 rounded-lg border px-3 py-2.5"
              >
                <div class="min-w-0">
                  <p class="text-sm font-medium">
                    {{ $t('form-manager.views.formDesigner.hideBackButton') }}
                  </p>
                  <p class="text-muted-foreground mt-0.5 text-xs">
                    {{
                      $t('form-manager.views.formDesigner.hideBackButtonHint')
                    }}
                  </p>
                </div>
                <ElSwitch
                  :model-value="config.hideBackButton"
                  @update:model-value="
                    patchConfig({ hideBackButton: $event })
                  "
                />
              </div>

              <div
                class="border-border flex flex-col gap-3 rounded-lg border px-3 py-3 sm:flex-row sm:items-center sm:justify-between"
              >
                <p class="text-sm font-medium">
                  {{ $t('form-manager.views.formDesigner.afterSubmitAction') }}
                </p>
                <ElRadioGroup
                  :model-value="config.afterSubmitAction"
                  @update:model-value="
                    patchConfig({
                      afterSubmitAction:
                        $event as FormViewFormConfig['afterSubmitAction'],
                    })
                  "
                >
                  <ElRadio value="success">
                    {{
                      $t('form-manager.views.formDesigner.afterSubmitSuccess')
                    }}
                  </ElRadio>
                  <ElRadio value="continueAdd">
                    {{
                      $t('form-manager.views.formDesigner.afterSubmitContinue')
                    }}
                  </ElRadio>
                </ElRadioGroup>
              </div>
            </div>
          </section>
        </ElForm>
      </div>
    </ElScrollbar>
  </div>
</template>
