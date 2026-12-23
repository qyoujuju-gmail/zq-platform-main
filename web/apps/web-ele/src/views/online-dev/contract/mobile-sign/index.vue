<script lang="ts" setup>
import type { MobileContractInfo } from '#/api/online-dev/contract';

/**
 * 移动端合同签署页面
 */
import { computed, onMounted, ref } from 'vue';
import { useRoute } from 'vue-router';

import { Check, FileText, Pen, X } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDialog,
  ElIcon,
  ElMessage,
  ElResult,
  ElScrollbar,
} from 'element-plus';

import { getMobileContractApi, mobileSignApi } from '#/api/online-dev/contract';
import SignaturePad from '#/components/contract-design/components/SignaturePad.vue';
import { ContractRenderer } from '#/components/contract-design/index';

defineOptions({ name: 'MobileSignPage' });

const route = useRoute();

// 签署令牌
const token = computed(() => route.params.token as string);

// 页面状态
const loading = ref(true);
const error = ref('');
const contract = ref<MobileContractInfo | null>(null);
const signSuccess = ref(false);

// 签名弹窗
const showSignDialog = ref(false);
const currentElementId = ref('');
const signing = ref(false);
const signaturePadRef = ref<InstanceType<typeof SignaturePad> | null>(null);

// 模板配置
const templateConfig = computed(() => {
  if (!contract.value) return null;
  return contract.value.contract_config;
});

// 签名数据映射
const signatureMap = computed(() => {
  return contract.value?.signature_data || {};
});

// 变量数据映射
const variableMap = computed(() => {
  return contract.value?.variable_data || {};
});

// 获取所有签署区域元素
const allSignElements = computed(() => {
  if (!templateConfig.value) return [];
  const elements = templateConfig.value.elements || [];
  return elements.filter((el: any) => {
    return el.type === 'signature-zone' || el.type === 'seal-zone';
  });
});

// 获取需要签署的元素列表（当前签署方）
const signElements = computed(() => {
  if (!contract.value?.party_type) {
    // 如果没有指定签署方，显示所有未签署的区域
    return allSignElements.value;
  }
  return allSignElements.value.filter((el: any) => {
    const signature = el.signature || {};
    return signature.partyType === contract.value?.party_type;
  });
});

// 是否可签署
const canSign = computed(() => {
  return (
    contract.value?.status === 'pending' || contract.value?.status === 'signing'
  );
});

// 签名板宽度
const signPadWidth = ref(Math.min(window.innerWidth - 64, 400));

// 更新签名板宽度
function updateSignPadWidth() {
  signPadWidth.value = Math.min(window.innerWidth - 64, 400);
}

// 加载合同数据
async function loadContract() {
  if (!token.value) {
    error.value = $t('contract.invalidSignUrl');
    loading.value = false;
    return;
  }

  loading.value = true;
  error.value = '';

  try {
    contract.value = await getMobileContractApi(token.value);
  } catch (error_: any) {
    console.error('Load contract failed:', error_);
    error.value = error_.message || $t('contract.loadContractFailed');
  } finally {
    loading.value = false;
  }
}

// 打开签名弹窗
function handleOpenSign(elementId: string) {
  currentElementId.value = elementId;
  updateSignPadWidth();
  showSignDialog.value = true;
}

// 确认签署
async function handleConfirmSign() {
  if (!signaturePadRef.value) return;

  const signatureData = signaturePadRef.value.getSignatureData();
  if (!signatureData || signaturePadRef.value.isEmpty()) {
    ElMessage.warning($t('contract.pleaseSign'));
    return;
  }

  if (!token.value || !currentElementId.value) return;

  signing.value = true;
  try {
    await mobileSignApi(token.value, {
      element_id: currentElementId.value,
      signature_image: signatureData,
      signer_name: contract.value?.signer_name || '',
    });

    ElMessage.success($t('contract.submitSuccess'));
    showSignDialog.value = false;
    signSuccess.value = true;

    // 签署成功后，令牌已失效，不再重新加载合同
    // 直接显示成功页面
  } catch (error_: any) {
    console.error('Sign failed:', error_);
    ElMessage.error(error_.message || $t('contract.saveFailed'));
  } finally {
    signing.value = false;
  }
}

// 取消签名
function handleCancelSign() {
  showSignDialog.value = false;
}

onMounted(() => {
  loadContract();
});
</script>

<template>
  <div class="mobile-sign-page">
    <!-- 加载中 -->
    <div v-if="loading" class="loading-container">
      <div class="loading-spinner"></div>
      <div class="loading-text">{{ $t('contract.loading') }}</div>
    </div>

    <!-- 错误状态 -->
    <ElResult
      v-else-if="error"
      icon="error"
      :title="error"
      class="error-result"
    >
      <template #sub-title>
        <p>{{ $t('contract.checkSignUrl') }}</p>
      </template>
    </ElResult>

    <!-- 签署成功 -->
    <ElResult
      v-else-if="signSuccess"
      icon="success"
      :title="$t('contract.signComplete')"
      class="success-result"
    >
      <template #sub-title>
        <p>{{ $t('contract.signCompleteMsg') }}</p>
      </template>
    </ElResult>

    <!-- 合同内容 -->
    <div v-else-if="contract" class="contract-container">
      <!-- 头部信息 -->
      <div class="contract-header">
        <div class="contract-title">
          <ElIcon class="mr-1"><FileText /></ElIcon>
          {{ contract.title }}
        </div>
        <div class="contract-info">
          <span
            >{{ $t('contract.contractNoLabel')
            }}{{ contract.contract_no }}</span
          >
          <span v-if="contract.signer_name"
            >{{ $t('contract.signerName') }}{{ contract.signer_name }}</span
          >
        </div>
      </div>

      <!-- 合同预览 -->
      <ElScrollbar class="contract-scroll">
        <div class="contract-preview">
          <div class="contract-scale-wrapper">
            <ContractRenderer
              v-if="templateConfig"
              :config="templateConfig"
              :variables="variableMap"
              :signatures="signatureMap"
              :signable="false"
            />
          </div>
        </div>
      </ElScrollbar>

      <!-- 签署区域 -->
      <div v-if="canSign" class="sign-area">
        <div v-if="signElements.length > 0">
          <div class="sign-title">{{ $t('contract.pleaseSignArea') }}</div>
          <div class="sign-buttons">
            <ElButton
              v-for="el in signElements"
              :key="el.id"
              type="primary"
              size="large"
              :disabled="!!signatureMap[el.id]"
              class="sign-btn"
              @click="handleOpenSign(el.id)"
            >
              <ElIcon class="mr-1">
                <Check v-if="signatureMap[el.id]" />
                <Pen v-else />
              </ElIcon>
              {{
                signatureMap[el.id]
                  ? $t('contract.signed')
                  : el.signature?.partyLabel || $t('contract.sign')
              }}
            </ElButton>
          </div>
        </div>
        <div v-else class="sign-title">{{ $t('contract.noSignArea') }}</div>
      </div>

      <!-- 已完成提示 -->
      <div v-else-if="!canSign" class="completed-tip">
        <ElIcon class="mr-1"><Check /></ElIcon>
        {{ $t('contract.contractCompleted') }}
      </div>
    </div>

    <!-- 签名弹窗 -->
    <ElDialog
      v-model="showSignDialog"
      :title="$t('contract.handwriteSign')"
      width="100%"
      fullscreen
      :close-on-click-modal="false"
      class="sign-dialog"
    >
      <div class="sign-dialog-content">
        <div class="sign-tip">{{ $t('contract.signInArea') }}</div>
        <SignaturePad
          ref="signaturePadRef"
          :width="signPadWidth"
          :height="200"
        />
        <div class="sign-actions">
          <ElButton size="large" @click="handleCancelSign">
            <ElIcon class="mr-1"><X /></ElIcon>
            {{ $t('contract.cancel') }}
          </ElButton>
          <ElButton
            type="primary"
            size="large"
            :loading="signing"
            @click="handleConfirmSign"
          >
            <ElIcon class="mr-1"><Check /></ElIcon>
            {{ $t('contract.confirmSign') }}
          </ElButton>
        </div>
      </div>
    </ElDialog>
  </div>
</template>

<style scoped>
.mobile-sign-page {
  min-height: 100vh;
  background-color: var(--el-fill-color-light);
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
}

.loading-spinner {
  width: 40px;
  height: 40px;
  border: 3px solid var(--el-border-color);
  border-top-color: var(--el-color-primary);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.loading-text {
  margin-top: 16px;
  color: var(--el-text-color-secondary);
}

.error-result,
.success-result {
  padding-top: 80px;
}

.contract-container {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  background-color: var(--el-bg-color);
}

.contract-header {
  position: sticky;
  top: 0;
  z-index: 10;
  padding: 12px 16px;
  background-color: var(--el-bg-color);
  border-bottom: 1px solid var(--el-border-color);
}

.contract-title {
  display: flex;
  align-items: center;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.contract-info {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.contract-scroll {
  flex: 1;
  height: 0;
}

.contract-preview {
  padding: 8px;
  overflow-x: auto;
}

.contract-scale-wrapper {
  width: 200%; /* 补偿缩放后的宽度 */
  transform: scale(0.5);
  transform-origin: top left;
}

.sign-area {
  position: sticky;
  bottom: 0;
  padding: 16px;
  background-color: var(--el-bg-color);
  border-top: 1px solid var(--el-border-color);
  box-shadow: 0 -2px 8px rgb(0 0 0 / 8%);
}

.sign-title {
  margin-bottom: 12px;
  font-size: 14px;
  color: var(--el-text-color-secondary);
  text-align: center;
}

.sign-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  justify-content: center;
}

.sign-btn {
  min-width: 120px;
}

.completed-tip {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  font-size: 14px;
  color: var(--el-color-success);
  background-color: var(--el-color-success-light-9);
}

.sign-dialog-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-height: calc(100vh - 60px);
  padding: 24px 16px;
}

.sign-tip {
  margin-bottom: 16px;
  font-size: 14px;
  color: var(--el-text-color-secondary);
}

.sign-actions {
  display: flex;
  gap: 16px;
  width: 100%;
  max-width: 400px;
  margin-top: 24px;
}

.sign-actions .el-button {
  flex: 1;
}

:deep(.sign-dialog .el-dialog__body) {
  padding: 0;
}

:deep(.sign-dialog .el-dialog__header) {
  padding: 16px;
  border-bottom: 1px solid var(--el-border-color);
}
</style>
