<script setup lang="ts">
import type { UploadFile } from 'element-plus';

import { computed, ref, watch } from 'vue';

import { Check, Pencil, Upload, X } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDialog,
  ElIcon,
  ElMessage,
  ElTabPane,
  ElTabs,
  ElUpload,
} from 'element-plus';

import SignaturePad from './SignaturePad.vue';

const props = defineProps<{
  height?: number;
  partyLabel?: string;
  title?: string;
  visible: boolean;
  width?: number;
}>();

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void;
  (e: 'confirm', signatureData: string): void;
  (e: 'cancel'): void;
}>();

const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit('update:visible', val),
});

// 当前选中的 Tab
const activeTab = ref('draw');

// 签名板引用
const signaturePadRef = ref<InstanceType<typeof SignaturePad> | null>(null);

// 手写签名数据
const drawSignature = ref('');

// 上传的签名图片
const uploadedSignature = ref('');

// 重置状态
const resetState = () => {
  activeTab.value = 'draw';
  drawSignature.value = '';
  uploadedSignature.value = '';
};

// 监听弹窗打开
watch(dialogVisible, (val) => {
  if (val) {
    resetState();
  }
});

// 处理图片上传
const handleUploadChange = (file: UploadFile) => {
  if (!file.raw) return;

  // 检查文件类型
  const isImage = file.raw.type.startsWith('image/');
  if (!isImage) {
    ElMessage.error($t('contract-design.uploadImageFileOnly'));
    return;
  }

  // 检查文件大小（最大 2MB）
  const isLt2M = file.raw.size / 1024 / 1024 < 2;
  if (!isLt2M) {
    ElMessage.error($t('contract-design.imageSizeExceeded'));
    return;
  }

  // 读取图片为 base64
  const reader = new FileReader();
  reader.addEventListener('load', (e) => {
    uploadedSignature.value = e.target?.result as string;
  });
  reader.readAsDataURL(file.raw);
};

// 确认签名
const handleConfirm = () => {
  let signatureData = '';

  if (activeTab.value === 'draw') {
    // 手写签名
    if (signaturePadRef.value?.isEmpty()) {
      ElMessage.warning($t('contract-design.pleaseSignFirst'));
      return;
    }
    signatureData = signaturePadRef.value?.getSignatureData() || '';
  } else {
    // 上传签名
    if (!uploadedSignature.value) {
      ElMessage.warning($t('contract-design.pleaseUploadSignatureImage'));
      return;
    }
    signatureData = uploadedSignature.value;
  }

  emit('confirm', signatureData);
  dialogVisible.value = false;
};

// 取消
const handleCancel = () => {
  emit('cancel');
  dialogVisible.value = false;
};

// 清空手写签名
const clearDrawSignature = () => {
  signaturePadRef.value?.clear();
  drawSignature.value = '';
};

// 清空上传签名
const clearUploadSignature = () => {
  uploadedSignature.value = '';
};
</script>

<template>
  <ElDialog
    v-model="dialogVisible"
    :title="title || $t('contract-design.signature')"
    width="500px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <template #header>
      <div class="flex items-center gap-2">
        <ElIcon :size="18" class="text-[var(--el-color-primary)]">
          <Pencil />
        </ElIcon>
        <span>{{
          partyLabel
            ? `${partyLabel} - ${$t('contract-design.signature')}`
            : $t('contract-design.signature')
        }}</span>
      </div>
    </template>

    <ElTabs v-model="activeTab" class="signature-tabs">
      <!-- 手写签名 -->
      <ElTabPane name="draw">
        <template #label>
          <div class="flex items-center gap-1">
            <ElIcon :size="14"><Pencil /></ElIcon>
            <span>{{ $t('contract-design.drawSignature') }}</span>
          </div>
        </template>

        <div class="flex flex-col items-center">
          <SignaturePad
            ref="signaturePadRef"
            v-model="drawSignature"
            :width="props.width || 400"
            :height="props.height || 150"
          />
        </div>
      </ElTabPane>

      <!-- 上传签名 -->
      <ElTabPane name="upload">
        <template #label>
          <div class="flex items-center gap-1">
            <ElIcon :size="14"><Upload /></ElIcon>
            <span>{{ $t('contract-design.uploadSignature') }}</span>
          </div>
        </template>

        <div class="flex flex-col items-center">
          <div v-if="uploadedSignature" class="uploaded-preview relative mb-4">
            <img
              :src="uploadedSignature"
              :alt="$t('contract-design.signaturePreview')"
              class="max-h-[150px] max-w-[400px] rounded border border-[var(--el-border-color)]"
            />
            <ElButton
              type="danger"
              size="small"
              circle
              class="absolute -right-2 -top-2"
              @click="clearUploadSignature"
            >
              <ElIcon><X /></ElIcon>
            </ElButton>
          </div>

          <ElUpload
            v-else
            class="signature-uploader"
            :show-file-list="false"
            :auto-upload="false"
            accept="image/*"
            @change="handleUploadChange"
          >
            <div
              class="upload-area flex h-[150px] w-[400px] flex-col items-center justify-center rounded border-2 border-dashed border-[var(--el-border-color)] bg-[var(--el-fill-color-light)] transition-colors hover:border-[var(--el-color-primary)]"
            >
              <ElIcon
                :size="32"
                class="mb-2 text-[var(--el-text-color-placeholder)]"
              >
                <Upload />
              </ElIcon>
              <span class="text-sm text-[var(--el-text-color-secondary)]">
                {{ $t('contract-design.clickOrDragToUpload') }}
              </span>
              <span
                class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
              >
                {{ $t('contract-design.supportedFormatsAndSize') }}
              </span>
            </div>
          </ElUpload>
        </div>
      </ElTabPane>
    </ElTabs>

    <template #footer>
      <ElButton @click="handleCancel">
        <ElIcon class="mr-1"><X /></ElIcon>
        {{ $t('contract-design.cancel') }}
      </ElButton>
      <ElButton type="primary" @click="handleConfirm">
        <ElIcon class="mr-1"><Check /></ElIcon>
        {{ $t('contract-design.confirmSignature') }}
      </ElButton>
    </template>
  </ElDialog>
</template>

<style scoped>
.signature-tabs {
  margin-top: -10px;
}

:deep(.el-tabs__content) {
  padding-top: 16px;
}
</style>
