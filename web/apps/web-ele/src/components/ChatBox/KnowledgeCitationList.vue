<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import type { KnowledgeCitation } from './types';

import { computed, ref } from 'vue';

import { BookOpen, ExternalLink } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElImageViewer, ElMessage } from 'element-plus';

import { IMAGE_PREVIEW_Z_INDEX } from '#/components/zq-form/shared/imagePreviewZIndex';

import {
  getKnowledgeDocumentDetailApi,
  getKnowledgeSegmentApi,
} from '#/api/ai-platform/ai-platform';

import { openKnowledgeFilePreview } from '#/utils/file-preview';

const props = defineProps<{
  citations: KnowledgeCitation[];
  highlightedIndex?: number | null;
  messageScopeId?: string;
}>();

type SourceFileInfo = {
  fileId: string;
  fileName: string;
  fileType?: string;
};

const dialogVisible = ref(false);
const dialogLoading = ref(false);
const activeCitation = ref<KnowledgeCitation | null>(null);
const activeContent = ref('');
const activeSourceFile = ref<SourceFileInfo | null>(null);
const openingFile = ref(false);
const openingCitationKey = ref('');
const imagePreviewVisible = ref(false);
const imagePreviewUrlList = ref<string[]>([]);
const rootRef = ref<HTMLElement | null>(null);

const getCitationDomId = (index: number) =>
  props.messageScopeId
    ? `citation-${props.messageScopeId}-${index}`
    : `citation-${index}`;

const getCitationKey = (citation: KnowledgeCitation) =>
  `${citation.segment_id || citation.index}-${citation.index}`;

const normalizedCitations = computed(() =>
  props.citations.map((item, index) => ({
    ...item,
    index: item.index || index + 1,
  })),
);

const isQaSource = (citation: KnowledgeCitation) =>
  citation.match_source === 'annotation' ||
  citation.document_name === '[Q&A]';

const formatScore = (score?: number) => {
  if (score === undefined || score === null) return '';
  return `${(score * 100).toFixed(1)}%`;
};

const canOpenSourceFile = (citation: KnowledgeCitation) =>
  !isQaSource(citation) &&
  Boolean(
    citation.file_id ||
      (citation.knowledge_base_id && citation.document_id),
  );

async function resolveCitationFile(citation: KnowledgeCitation) {
  if (citation.file_id) {
    return {
      fileId: citation.file_id,
      fileName: citation.document_name || '',
      fileType: citation.file_type,
    };
  }

  if (!citation.knowledge_base_id || !citation.document_id) {
    return null;
  }

  const document = await getKnowledgeDocumentDetailApi(
    citation.knowledge_base_id,
    citation.document_id,
  );
  if (!document.file_id) {
    return null;
  }

  return {
    fileId: document.file_id,
    fileName: document.name || citation.document_name || '',
    fileType: document.file_type || citation.file_type,
  };
}

async function openSegmentDialog(citation: KnowledgeCitation) {
  activeCitation.value = citation;
  activeContent.value = citation.content_preview || '';
  activeSourceFile.value = null;
  dialogVisible.value = true;

  const tasks: Promise<void>[] = [];

  if (citation.knowledge_base_id && citation.segment_id) {
    tasks.push(
      getKnowledgeSegmentApi(citation.knowledge_base_id, citation.segment_id)
        .then((segment) => {
          activeContent.value =
            segment.answer ||
            segment.content ||
            citation.content_preview ||
            '';
        })
        .catch((error) => {
          console.warn('Failed to load segment detail:', error);
          if (!activeContent.value) {
            ElMessage.warning($t('ai-platform.agent.citation.noPreview'));
          }
        }),
    );
  }

  if (canOpenSourceFile(citation)) {
    tasks.push(
      resolveCitationFile(citation)
        .then((file) => {
          if (file?.fileId) {
            activeSourceFile.value = file;
          }
        })
        .catch((error) => {
          console.warn('Failed to resolve citation source file:', error);
        }),
    );
  }

  if (!tasks.length) {
    return;
  }

  dialogLoading.value = true;
  try {
    await Promise.all(tasks);
  } finally {
    dialogLoading.value = false;
  }
}

async function openSourceFile(
  file: SourceFileInfo,
  options?: { loadingKey?: string },
) {
  const loadingKey = options?.loadingKey;
  if (loadingKey) {
    openingCitationKey.value = loadingKey;
  } else {
    openingFile.value = true;
  }

  try {
    await openKnowledgeFilePreview({
      fileId: file.fileId,
      fileName: file.fileName,
      fileType: file.fileType,
      onImagePreview: (url) => {
        imagePreviewUrlList.value = [url];
        imagePreviewVisible.value = true;
      },
    });
  } catch (error) {
    console.warn('Failed to open citation source file:', error);
    ElMessage.warning($t('ai-platform.agent.citation.openFileFailed'));
  } finally {
    if (loadingKey && openingCitationKey.value === loadingKey) {
      openingCitationKey.value = '';
    } else if (!loadingKey) {
      openingFile.value = false;
    }
  }
}

async function openCitationFile(
  citation: KnowledgeCitation,
  event?: MouseEvent,
) {
  event?.stopPropagation();

  const citationKey = getCitationKey(citation);
  openingCitationKey.value = citationKey;
  try {
    const file = await resolveCitationFile(citation);
    if (!file?.fileId) {
      ElMessage.warning($t('ai-platform.agent.citation.openFileFailed'));
      openingCitationKey.value = '';
      return;
    }
    await openSourceFile(file, { loadingKey: citationKey });
  } catch (error) {
    console.warn('Failed to open citation source file:', error);
    ElMessage.warning($t('ai-platform.agent.citation.openFileFailed'));
    if (openingCitationKey.value === citationKey) {
      openingCitationKey.value = '';
    }
  }
}

async function openSourceFileFromDialog() {
  if (!activeSourceFile.value) {
    return;
  }
  await openSourceFile(activeSourceFile.value);
}

defineExpose({
  scrollToCitation(index: number) {
    const element = rootRef.value?.querySelector<HTMLElement>(
      `#${CSS.escape(getCitationDomId(index))}`,
    );
    element?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  },
});
</script>

<template>
  <div v-if="normalizedCitations.length" ref="rootRef" class="knowledge-citations">
    <div class="citations-title">
      <BookOpen class="size-3.5" />
      <span>{{ $t('ai-platform.agent.citation.sourcesTitle') }}</span>
    </div>

    <div class="citations-list">
      <button
        v-for="citation in normalizedCitations"
        :id="getCitationDomId(citation.index)"
        :key="`${citation.segment_id || citation.index}-${citation.index}`"
        type="button"
        class="citation-card"
        :class="{ 'is-highlighted': highlightedIndex === citation.index }"
        :title="$t('ai-platform.agent.citation.viewSource')"
        @click="openSegmentDialog(citation)"
      >
        <span class="citation-index">{{ citation.index }}</span>
        <div class="citation-body">
          <div class="citation-header">
            <span class="citation-doc">
              {{
                isQaSource(citation)
                  ? $t('ai-platform.agent.citation.qaSource')
                  : citation.document_name ||
                    $t('ai-platform.agent.citation.unknownSource')
              }}
            </span>
            <div class="citation-actions">
              <button
                v-if="canOpenSourceFile(citation)"
                type="button"
                class="citation-open-btn"
                :title="$t('ai-platform.agent.citation.openSourceFile')"
                :disabled="openingCitationKey === getCitationKey(citation)"
                @click="openCitationFile(citation, $event)"
              >
                <ExternalLink class="citation-open-icon size-3.5" />
              </button>
              <span v-if="citation.score !== undefined" class="citation-score">
                {{ $t('ai-platform.agent.citation.score') }}
                {{ formatScore(citation.score) }}
              </span>
            </div>
          </div>
          <p class="citation-preview">
            {{
              citation.content_preview ||
              $t('ai-platform.agent.citation.noPreview')
            }}
          </p>
        </div>
      </button>
    </div>

    <ZqDialog
      v-model="dialogVisible"
      :title="
        isQaSource(activeCitation || {})
          ? $t('ai-platform.agent.citation.qaSource')
          : activeCitation?.document_name ||
            $t('ai-platform.agent.citation.viewSource')
      "
      width="640px"
      :show-footer="true"
      :show-confirm-button="false"
      :show-cancel-button="false"
      :loading="dialogLoading"
    >
      <div class="citation-dialog-meta">
        <span v-if="activeCitation?.knowledge_base_name">
          {{ activeCitation.knowledge_base_name }}
        </span>
        <span v-if="activeCitation?.score !== undefined">
          {{ $t('ai-platform.agent.citation.score') }}
          {{ formatScore(activeCitation.score) }}
        </span>
      </div>
      <pre class="citation-dialog-content">{{
        activeContent || $t('ai-platform.agent.citation.noPreview')
      }}</pre>
      <template #footer>
        <div class="citation-dialog-footer">
          <ElButton
            v-if="activeSourceFile"
            type="primary"
            :loading="openingFile"
            @click="openSourceFileFromDialog"
          >
            <span class="inline-flex items-center gap-1.5">
              <ExternalLink class="size-3.5" />
              {{ $t('ai-platform.agent.citation.openSourceFile') }}
            </span>
          </ElButton>
          <ElButton @click="dialogVisible = false">
            {{ $t('common.close') }}
          </ElButton>
        </div>
      </template>
    </ZqDialog>

    <ElImageViewer
      v-if="imagePreviewVisible"
      :url-list="imagePreviewUrlList"
      teleported
      :z-index="IMAGE_PREVIEW_Z_INDEX"
      @close="imagePreviewVisible = false"
    />
  </div>
</template>

<style scoped>
.knowledge-citations {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid hsl(var(--border));
}

.citations-title {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  font-size: 12px;
  font-weight: 600;
  color: hsl(var(--muted-foreground));
}

.citations-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.citation-card {
  display: flex;
  gap: 10px;
  width: 100%;
  padding: 10px 12px;
  text-align: left;
  cursor: pointer;
  background: hsl(var(--muted) / 0.35);
  border: 1px solid hsl(var(--border));
  border-radius: 10px;
  transition:
    border-color 0.2s ease,
    background-color 0.2s ease,
    box-shadow 0.2s ease;
}

.citation-card:hover,
.citation-card.is-highlighted {
  background: hsl(var(--primary) / 0.08);
  border-color: hsl(var(--primary) / 0.35);
  box-shadow: 0 0 0 1px hsl(var(--primary) / 0.12);
}

.citation-index {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  font-size: 12px;
  font-weight: 600;
  color: hsl(var(--primary));
  background: hsl(var(--primary) / 0.12);
  border-radius: 999px;
}

.citation-body {
  min-width: 0;
  flex: 1;
}

.citation-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}

.citation-doc {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  font-weight: 600;
  color: hsl(var(--foreground));
}

.citation-actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 6px;
}

.citation-open-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 2px;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: 4px;
  transition: background-color 0.2s ease;
}

.citation-open-btn:hover:not(:disabled) {
  background: hsl(var(--primary) / 0.12);
}

.citation-open-btn:disabled {
  cursor: wait;
  opacity: 0.6;
}

.citation-open-icon {
  color: hsl(var(--primary));
}

.citation-score {
  font-size: 11px;
  color: hsl(var(--muted-foreground));
}

.citation-preview {
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 1;
  line-clamp: 1;
  margin: 0;
  font-size: 12px;
  line-height: 1.5;
  color: hsl(var(--muted-foreground));
}

.citation-dialog-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 12px;
  font-size: 12px;
  color: hsl(var(--muted-foreground));
}

.citation-dialog-content {
  max-height: 420px;
  margin: 0;
  overflow: auto;
  font-family: inherit;
  font-size: 13px;
  line-height: 1.6;
  color: hsl(var(--foreground));
  white-space: pre-wrap;
  word-break: break-word;
}

.citation-dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
