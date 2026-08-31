<script lang="ts" setup>
import type {
  DocumentTemplateListItem,
  GeneratedDocument,
} from '#/api/online-dev/document-generator';

import { computed, ref, watch } from 'vue';

import { Download, RefreshCw } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElEmpty, ElMessage } from 'element-plus';

import {
  generateDocumentApi,
  getDocumentListApi,
  getTemplatesByFormCodeApi,
} from '#/api/online-dev/document-generator';
import { ZqDialog } from '#/components/zq-dialog';
import { ZqTabs } from '#/components/zq-tabs/index';
import { getFileUrl } from '#/composables/useFileUrl';

const props = withDefaults(
  defineProps<{
    formCode: string;
    formDataId: string;
    modelValue: boolean;
    /** 指定要生成的模板 ID；为空则使用该表单下全部已发布模板 */
    templateIds?: string[];
    /** 打开时是否自动按最新数据重新生成（默认开启） */
    autoRefresh?: boolean;
  }>(),
  {
    autoRefresh: true,
  },
);

const emit = defineEmits<{
  generated: [doc: GeneratedDocument];
  'update:modelValue': [value: boolean];
}>();

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

// 模板相关
const templates = ref<DocumentTemplateListItem[]>([]);
const loading = ref(false);
const generating = ref(false);

// 已生成单据相关
const documentsList = ref<GeneratedDocument[]>([]);
const activeDocId = ref('');
const previewUrls = ref<Record<string, string>>({});
const previewLoading = ref(false);

// 当前预览的单据
const currentPreviewDoc = computed(
  () =>
    documentsList.value.find((doc) => doc.id === activeDocId.value) ||
    documentsList.value[0] ||
    null,
);

// 是否有已生成的单据
const hasDocuments = computed(() => documentsList.value.length > 0);

/** 本次操作实际要处理的模板（按钮绑定了 templateIds 时仅包含所选） */
const activeTemplates = computed(() => {
  const ids = props.templateIds?.filter(Boolean);
  if (!ids?.length) {
    return templates.value;
  }
  const idSet = new Set(ids);
  return templates.value.filter((t) => idSet.has(t.id));
});

function filterDocumentsByTemplateIds(items: GeneratedDocument[]) {
  const ids = props.templateIds?.filter(Boolean);
  if (!ids?.length) {
    return items;
  }
  const idSet = new Set(ids);
  return items.filter((d) => idSet.has(d.template_id));
}

// 加载模板列表
async function loadTemplates() {
  if (!props.formCode) {
    console.warn('GenerateDocumentDialog: formCode is empty');
    return;
  }
  try {
    templates.value = await getTemplatesByFormCodeApi(props.formCode);
  } catch (error) {
    console.error('Failed to load templates:', error);
  }
}

// 加载已生成的单据
async function loadGeneratedDocuments() {
  if (!props.formDataId) return;
  try {
    const result = await getDocumentListApi({ formDataId: props.formDataId });
    documentsList.value = filterDocumentsByTemplateIds(result.items || []);
  } catch (error) {
    console.error('Failed to load generated documents:', error);
  }
}

// 为所有模板生成单据
async function generateAllDocuments() {
  if (activeTemplates.value.length === 0) return;

  generating.value = true;
  try {
    // 为每个模板生成单据
    for (const template of activeTemplates.value) {
      try {
        const result = await generateDocumentApi({
          template_id: template.id,
          form_data_id: props.formDataId,
        });
        documentsList.value.push(result);
      } catch (error: any) {
        console.error(
          `Failed to generate document for template ${template.name}:`,
          error,
        );
      }
    }

    // 加载第一个单据的预览
    if (documentsList.value.length > 0) {
      activeDocId.value = documentsList.value[0]!.id;
      await loadPreviewUrl(documentsList.value[0]!);
    }
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('form-manager.generateDocument.generateFailed'),
    );
  } finally {
    generating.value = false;
  }
}

// 加载单据预览 URL
async function loadPreviewUrl(doc: GeneratedDocument) {
  if (previewUrls.value[doc.id]) return; // 已缓存

  previewLoading.value = true;
  try {
    const url = await getFileUrl(doc.file_id);
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`加载失败: ${response.status}`);
    }
    const blob = await response.blob();
    previewUrls.value[doc.id] = URL.createObjectURL(blob);
  } catch (error: any) {
    console.error('Failed to load preview:', error);
  } finally {
    previewLoading.value = false;
  }
}

// 切换 Tab
async function handleTabChange(docId: string) {
  activeDocId.value = docId;
  const doc = documentsList.value.find((d) => d.id === docId);
  if (doc) {
    await loadPreviewUrl(doc);
  }
}

// 重新生成所有单据
async function handleRegenerateAll() {
  generating.value = true;
  // 清空所有缓存的 blob URL
  Object.values(previewUrls.value).forEach((url) => URL.revokeObjectURL(url));
  previewUrls.value = {};
  documentsList.value = [];

  try {
    // 重新为所有模板生成单据
    await generateAllDocuments();
    ElMessage.success($t('form-manager.generateDocument.generateSuccess'));
  } catch (error: any) {
    ElMessage.error(
      error.message || $t('form-manager.generateDocument.generateFailed'),
    );
  } finally {
    generating.value = false;
  }
}

// 下载单据
async function handleDownload(doc: GeneratedDocument) {
  try {
    const cachedUrl = previewUrls.value[doc.id];
    let downloadUrl: string;
    let needRevoke = false;

    if (cachedUrl) {
      downloadUrl = cachedUrl;
    } else {
      const url = await getFileUrl(doc.file_id);
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`下载失败: ${response.status}`);
      }
      const blob = await response.blob();
      downloadUrl = window.URL.createObjectURL(blob);
      needRevoke = true;
    }

    const link = document.createElement('a');
    link.href = downloadUrl;
    link.download = `${doc.document_name}.pdf`;
    document.body.append(link);
    link.click();
    link.remove();
    if (needRevoke) {
      window.URL.revokeObjectURL(downloadUrl);
    }
  } catch (error: any) {
    ElMessage.error(error?.message || $t('common.downloadFailed'));
  }
}

// 格式化文件大小
function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

// 关闭弹窗时重置
function handleDialogClosed() {
  activeDocId.value = '';
  // 释放 blob URL
  Object.values(previewUrls.value).forEach((url) => URL.revokeObjectURL(url));
  previewUrls.value = {};
}

// 监听弹窗打开
watch(
  () => props.modelValue,
  async (val) => {
    if (val) {
      loading.value = true;
      documentsList.value = [];
      activeDocId.value = '';
      // 释放旧的 blob URL
      Object.values(previewUrls.value).forEach((url) =>
        URL.revokeObjectURL(url),
      );
      previewUrls.value = {};

      try {
        await loadTemplates();

        if (props.autoRefresh && activeTemplates.value.length > 0) {
          // 自动刷新：每次打开都按最新表单数据重新生成
          await generateAllDocuments();
        } else {
          await loadGeneratedDocuments();

          // 无已生成单据时，首次自动生成
          if (
            documentsList.value.length === 0 &&
            activeTemplates.value.length > 0
          ) {
            await generateAllDocuments();
          } else if (documentsList.value.length > 0) {
            activeDocId.value = documentsList.value[0]!.id;
            await loadPreviewUrl(documentsList.value[0]!);
          }
        }
      } finally {
        loading.value = false;
      }
    }
  },
);
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('form-manager.generateDocument.title')"
    width="1000px"
    :show-footer="false"
    @closed="handleDialogClosed"
  >
    <div v-loading="loading || generating" class="min-h-[600px]">
      <!-- 无模板 -->
      <template v-if="!loading && !generating && activeTemplates.length === 0">
        <ElEmpty
          :description="$t('form-manager.generateDocument.noTemplates')"
        />
      </template>

      <!-- 无单据（正在生成中会显示 loading） -->
      <template v-else-if="!loading && !generating && !hasDocuments">
        <ElEmpty
          :description="$t('form-manager.generateDocument.noDocuments')"
        />
      </template>

      <!-- 有已生成的单据：显示预览 -->
      <template v-else-if="hasDocuments">
        <!-- 多个单据：用 Tabs 切换 -->
        <template v-if="documentsList.length > 1">
          <ZqTabs
            :items="
              documentsList.map((doc) => ({
                key: doc.id,
                label: doc.document_name,
              }))
            "
            :model-value="activeDocId"
            @update:model-value="handleTabChange"
          />
        </template>

        <!-- 当前单据信息 + 操作按钮 -->
        <div
          v-if="currentPreviewDoc"
          class="mb-3 flex items-center justify-between"
        >
          <div class="text-muted-foreground text-sm">
            {{ currentPreviewDoc.template_name }} ·
            {{ formatFileSize(currentPreviewDoc.file_size) }} ·
            {{ currentPreviewDoc.page_count }} {{ $t('workflow.pages') }}
          </div>
          <div class="flex gap-2">
            <ElButton
              size="small"
              :loading="generating"
              @click="handleRegenerateAll"
            >
              <RefreshCw class="mr-1 h-4 w-4" />
              {{ $t('workflow.regenerateDocuments') }}
            </ElButton>
            <ElButton
              type="primary"
              size="small"
              @click="handleDownload(currentPreviewDoc)"
            >
              <Download class="mr-1 h-4 w-4" />
              {{ $t('common.download') }}
            </ElButton>
          </div>
        </div>

        <!-- PDF 预览 -->
        <div v-loading="previewLoading" class="h-[calc(100vh-280px)]">
          <iframe
            v-if="currentPreviewDoc && previewUrls[currentPreviewDoc.id]"
            :src="previewUrls[currentPreviewDoc.id]"
            class="h-full w-full border-none"
          ></iframe>
        </div>
      </template>
    </div>
  </ZqDialog>
</template>
