<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import {
  ElButton,
  ElCollapse,
  ElCollapseItem,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElSelect,
} from 'element-plus';

import { wordGeneratePreviewApi } from '#/api/ai-platform/ai-platform';
import FileSelector from '#/components/zq-form/file-selector/file-selector.vue';

import SmartInput from '../components/SmartInput.vue';

const props = defineProps<{ data: any; nodeId: string }>();
const emit = defineEmits(['update']);

function buildFormState(data: Record<string, any> = {}) {
  return {
    ...data,
    label: data.label || $t('ai-platform.workflow.panels.word_generate.label'),
    generate_mode: data.generate_mode || 'markdown',
    filename: data.filename || 'document.docx',
    output_variable: data.output_variable || 'word_generate_result',
    timeout: data.timeout ?? 60,
    // template_fill
    template_file_id: data.template_file_id || '',
    context_source: data.context_source || 'variable',
    context_variable: data.context_variable || '',
    inline_context: data.inline_context || '',
    // markdown
    content_source: data.content_source || 'variable',
    content_variable: data.content_variable || '',
    content_template: data.content_template || '',
    title: data.title || '',
    font_name: data.font_name || 'Microsoft YaHei',
    font_size: data.font_size ?? 11,
  };
}

const form = ref(buildFormState(props.data || {}));
const advancedCollapse = ref<string[]>([]);
const previewLoading = ref(false);
const previewResult = ref<any>(null);

watch(
  form,
  (val) => {
    emit('update', { ...val });
  },
  { deep: true },
);

const modeOptions = computed(() => [
  {
    value: 'markdown',
    label: $t('ai-platform.workflow.panels.word_generate.generateModes.markdown'),
  },
  {
    value: 'template_fill',
    label: $t(
      'ai-platform.workflow.panels.word_generate.generateModes.template_fill',
    ),
  },
]);

const contextSourceOptions = computed(() => [
  {
    value: 'variable',
    label: $t('ai-platform.workflow.panels.word_generate.contextSourceVariable'),
  },
  {
    value: 'inline_json',
    label: $t('ai-platform.workflow.panels.word_generate.contextSourceInline'),
  },
]);

const contentSourceOptions = computed(() => [
  {
    value: 'variable',
    label: $t('ai-platform.workflow.panels.word_generate.contentSourceVariable'),
  },
  {
    value: 'template_string',
    label: $t(
      'ai-platform.workflow.panels.word_generate.contentSourceTemplate',
    ),
  },
]);

/** FileSelector 仅展示真实 file_id；变量表达式时显示为空，但清除时不覆盖变量 */
const templateFileSelectorValue = computed(() => {
  const v = form.value.template_file_id;
  if (!v) return '';
  if (Array.isArray(v)) return v[0] || '';
  if (String(v).includes('{{')) return '';
  return String(v);
});

function onTemplateFileSelect(val: string | string[] | undefined) {
  const id = Array.isArray(val) ? val[0] || '' : val || '';
  const current = String(form.value.template_file_id || '');
  // 当前是变量表达式时，忽略 FileSelector 因空值触发的 clear，避免冲掉 SmartInput
  if (!id && current.includes('{{')) {
    return;
  }
  form.value.template_file_id = id;
}

function unwrapPreviewResult(res: any) {
  // requestClient responseReturn=body → { message, data }；兼容已解包结构
  if (res && typeof res === 'object' && res.data && res.success === undefined) {
    return res.data;
  }
  return res;
}

async function handlePreview() {
  previewLoading.value = true;
  previewResult.value = null;
  try {
    const payload: Record<string, any> = {
      generate_mode: form.value.generate_mode,
      filename: form.value.filename,
      title: form.value.title,
      font_name: form.value.font_name,
      font_size: form.value.font_size,
      content_source: form.value.content_source,
      content_variable: form.value.content_variable,
      content_template: form.value.content_template,
      template_file_id: form.value.template_file_id,
      context_source: form.value.context_source,
      context_variable: form.value.context_variable,
      inline_context: form.value.inline_context,
      mock_variables: {},
    };

    if (form.value.generate_mode === 'markdown') {
      if (
        form.value.content_source === 'variable' &&
        !form.value.content_variable?.trim() &&
        !form.value.content_template?.trim()
      ) {
        ElMessage.warning(
          $t('ai-platform.workflow.panels.word_generate.previewNeedContent'),
        );
        return;
      }
      if (form.value.content_source === 'template_string') {
        if (!form.value.content_template?.trim()) {
          ElMessage.warning(
            $t('ai-platform.workflow.panels.word_generate.previewNeedContent'),
          );
          return;
        }
      }
      // 变量模式下预览用占位 Markdown（运行时才有真实变量值）
      if (
        form.value.content_source === 'variable' &&
        form.value.content_variable?.trim()
      ) {
        payload.content_source = 'template_string';
        payload.content_template =
          form.value.content_template ||
          '# Preview\n\nSample markdown for Word generate preview.';
      }
    } else {
      const tplId = String(form.value.template_file_id || '').trim();
      if (!tplId || tplId.includes('{{')) {
        ElMessage.warning(
          $t('ai-platform.workflow.panels.word_generate.previewNeedTemplate'),
        );
        return;
      }
      if (
        form.value.context_source === 'variable' &&
        form.value.context_variable?.includes('{{')
      ) {
        payload.context_source = 'inline_json';
        payload.inline_context =
          form.value.inline_context || '{"sample":"value"}';
      }
    }

    const res = unwrapPreviewResult(await wordGeneratePreviewApi(payload));
    previewResult.value = res;
    if (!res?.success) {
      ElMessage.error(
        res?.error_message ||
          $t('ai-platform.workflow.panels.word_generate.previewFailed'),
      );
    } else {
      ElMessage.success(
        $t('ai-platform.workflow.panels.word_generate.previewSuccess'),
      );
    }
  } catch (error: any) {
    ElMessage.error(
      error?.message ||
        error?.response?.data?.detail ||
        $t('ai-platform.workflow.panels.word_generate.previewFailed'),
    );
  } finally {
    previewLoading.value = false;
  }
}
</script>

<template>
  <ElForm label-position="top" size="small" class="space-y-4">
    <ElFormItem :label="$t('ai-platform.workflow.panels.common.nodeName')">
      <ElInput
        v-model="form.label"
        :placeholder="$t('ai-platform.workflow.panels.word_generate.label')"
      />
    </ElFormItem>

    <ElFormItem
      :label="$t('ai-platform.workflow.panels.word_generate.generateMode')"
    >
      <ElSelect v-model="form.generate_mode" class="w-full">
        <ElOption
          v-for="opt in modeOptions"
          :key="opt.value"
          :label="opt.label"
          :value="opt.value"
        />
      </ElSelect>
    </ElFormItem>

    <!-- Markdown 输入 -->
    <div
      v-if="form.generate_mode === 'markdown'"
      class="border-border bg-muted/40 space-y-3 rounded-lg border p-3"
    >
      <div class="text-foreground text-sm font-medium">
        {{ $t('ai-platform.workflow.panels.word_generate.inputSection') }}
      </div>

      <ElFormItem
        :label="$t('ai-platform.workflow.panels.word_generate.contentSource')"
        class="!mb-0"
      >
        <ElSelect v-model="form.content_source" class="w-full">
          <ElOption
            v-for="opt in contentSourceOptions"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </ElSelect>
      </ElFormItem>

      <ElFormItem
        v-if="form.content_source === 'variable'"
        :label="$t('ai-platform.workflow.panels.word_generate.contentVariable')"
        class="!mb-0"
      >
        <SmartInput
          v-model="form.content_variable"
          :current-node-id="nodeId"
          :placeholder="
            $t(
              'ai-platform.workflow.panels.word_generate.contentVariablePlaceholder',
            )
          "
        />
      </ElFormItem>

      <ElFormItem
        v-if="form.content_source === 'template_string'"
        :label="$t('ai-platform.workflow.panels.word_generate.contentTemplate')"
        class="!mb-0"
      >
        <ElInput
          v-model="form.content_template"
          type="textarea"
          :rows="6"
          :placeholder="
            $t(
              'ai-platform.workflow.panels.word_generate.contentTemplatePlaceholder',
            )
          "
        />
      </ElFormItem>

      <ElFormItem
        :label="$t('ai-platform.workflow.panels.word_generate.title')"
        class="!mb-0"
      >
        <SmartInput
          v-model="form.title"
          :current-node-id="nodeId"
          :placeholder="
            $t('ai-platform.workflow.panels.word_generate.titlePlaceholder')
          "
        />
      </ElFormItem>
    </div>

    <!-- 模板填充输入 -->
    <div
      v-else
      class="border-border bg-muted/40 space-y-3 rounded-lg border p-3"
    >
      <div class="text-foreground text-sm font-medium">
        {{ $t('ai-platform.workflow.panels.word_generate.inputSection') }}
      </div>

      <ElFormItem
        :label="$t('ai-platform.workflow.panels.word_generate.templateFile')"
        class="!mb-0"
      >
        <FileSelector
          :model-value="templateFileSelectorValue"
          :limit="1"
          :accept="['.docx']"
          source="ai_platform"
          @update:model-value="onTemplateFileSelect"
        />
        <div class="text-muted-foreground mt-1.5 text-xs leading-relaxed">
          {{ $t('ai-platform.workflow.panels.word_generate.templateFileHint') }}
        </div>
      </ElFormItem>

      <ElFormItem
        :label="
          $t('ai-platform.workflow.panels.word_generate.templateFileIdExpr')
        "
        class="!mb-0"
      >
        <SmartInput
          v-model="form.template_file_id"
          :current-node-id="nodeId"
          :placeholder="
            $t(
              'ai-platform.workflow.panels.word_generate.templateFileIdPlaceholder',
            )
          "
        />
      </ElFormItem>

      <ElFormItem
        :label="$t('ai-platform.workflow.panels.word_generate.contextSource')"
        class="!mb-0"
      >
        <ElSelect v-model="form.context_source" class="w-full">
          <ElOption
            v-for="opt in contextSourceOptions"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </ElSelect>
      </ElFormItem>

      <ElFormItem
        v-if="form.context_source === 'variable'"
        :label="$t('ai-platform.workflow.panels.word_generate.contextVariable')"
        class="!mb-0"
      >
        <SmartInput
          v-model="form.context_variable"
          :current-node-id="nodeId"
          :placeholder="
            $t(
              'ai-platform.workflow.panels.word_generate.contextVariablePlaceholder',
            )
          "
        />
        <div class="text-muted-foreground mt-1.5 text-xs leading-relaxed">
          {{
            $t(
              'ai-platform.workflow.panels.word_generate.contextVariableHint',
            )
          }}
        </div>
      </ElFormItem>

      <ElFormItem
        v-if="form.context_source === 'inline_json'"
        :label="$t('ai-platform.workflow.panels.word_generate.inlineContext')"
        class="!mb-0"
      >
        <ElInput
          v-model="form.inline_context"
          type="textarea"
          :rows="5"
          :placeholder="
            $t(
              'ai-platform.workflow.panels.word_generate.inlineContextPlaceholder',
            )
          "
        />
      </ElFormItem>
    </div>

    <!-- 输出 -->
    <div class="border-border bg-muted/40 space-y-3 rounded-lg border p-3">
      <div class="text-foreground text-sm font-medium">
        {{ $t('ai-platform.workflow.panels.word_generate.outputSection') }}
      </div>

      <ElFormItem
        :label="$t('ai-platform.workflow.panels.word_generate.filename')"
        class="!mb-0"
      >
        <SmartInput
          v-model="form.filename"
          :current-node-id="nodeId"
          :placeholder="
            $t('ai-platform.workflow.panels.word_generate.filenamePlaceholder')
          "
        />
      </ElFormItem>

      <ElFormItem
        :label="$t('ai-platform.workflow.panels.word_generate.outputVariable')"
        class="!mb-0"
      >
        <ElInput
          v-model="form.output_variable"
          :placeholder="'word_generate_result'"
        />
      </ElFormItem>
    </div>

    <!-- 高级 -->
    <ElCollapse v-model="advancedCollapse">
      <ElCollapseItem
        :title="$t('ai-platform.workflow.panels.word_generate.advanced')"
        name="advanced"
      >
        <div class="space-y-3 pt-1">
          <ElFormItem
            :label="$t('ai-platform.workflow.panels.word_generate.timeout')"
            class="!mb-0"
          >
            <ElInputNumber
              v-model="form.timeout"
              :min="5"
              :max="300"
              class="w-full"
            />
          </ElFormItem>
          <template v-if="form.generate_mode === 'markdown'">
            <ElFormItem
              :label="$t('ai-platform.workflow.panels.word_generate.fontName')"
              class="!mb-0"
            >
              <ElInput v-model="form.font_name" />
            </ElFormItem>
            <ElFormItem
              :label="$t('ai-platform.workflow.panels.word_generate.fontSize')"
              class="!mb-0"
            >
              <ElInputNumber
                v-model="form.font_size"
                :min="8"
                :max="36"
                class="w-full"
              />
            </ElFormItem>
          </template>
        </div>
      </ElCollapseItem>
    </ElCollapse>

    <ElButton
      type="primary"
      plain
      class="w-full"
      :loading="previewLoading"
      @click="handlePreview"
    >
      {{ $t('ai-platform.workflow.panels.word_generate.preview') }}
    </ElButton>

    <div
      v-if="previewResult"
      class="border-border bg-card space-y-2 rounded-lg border p-3 text-xs"
    >
      <div class="text-foreground font-medium">
        {{ $t('ai-platform.workflow.panels.word_generate.previewResult') }}
      </div>
      <div v-if="previewResult.success" class="text-muted-foreground space-y-1">
        <div>
          {{ $t('ai-platform.workflow.panels.word_generate.filename') }}:
          {{ previewResult.file_name }}
        </div>
        <div>
          {{ $t('ai-platform.workflow.panels.word_generate.fileSize') }}:
          {{ previewResult.file_size }} B
        </div>
        <pre
          class="bg-muted max-h-40 overflow-auto whitespace-pre-wrap rounded p-2"
          >{{ previewResult.text_preview }}</pre
        >
      </div>
      <div v-else class="text-destructive">
        {{ previewResult.error_message }}
      </div>
    </div>
  </ElForm>
</template>
