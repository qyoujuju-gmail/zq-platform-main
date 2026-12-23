<script lang="ts" setup>
import type { MobileSignToken } from '#/api/online-dev/contract';

/**
 * 手机签署二维码弹窗
 */
import { computed, ref, watch } from 'vue';

import { Clock, QrCode, RefreshCw, Smartphone, X } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDialog,
  ElIcon,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
} from 'element-plus';
import QRCode from 'qrcode';

import { createMobileSignTokenApi } from '#/api/online-dev/contract';

const props = defineProps<{
  contractId?: null | string;
  contractTitle?: string;
}>();

const visible = defineModel<boolean>({ default: false });

// 签署令牌数据
const tokenData = ref<MobileSignToken | null>(null);
const loading = ref(false);
const qrcodeDataUrl = ref('');

// 签署方选项
const partyType = ref('party_a');
const signerName = ref('');
const expireMinutes = ref(30);

const partyOptions = [
  { label: $t('contract.categorySales'), value: 'party_a' },
  { label: $t('contract.categoryPurchase'), value: 'party_b' },
  { label: $t('contract.categoryLabor'), value: 'party_c' },
  { label: $t('contract.categoryService'), value: 'witness' },
];

// 过期时间显示
const expiredTimeText = computed(() => {
  if (!tokenData.value) return '';
  const expiredAt = new Date(tokenData.value.expired_at);
  return expiredAt.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
});

// 生成二维码
async function generateQrCode() {
  if (!props.contractId) return;

  loading.value = true;
  try {
    const result = await createMobileSignTokenApi(props.contractId, {
      party_type: partyType.value,
      signer_name: signerName.value,
      expire_minutes: expireMinutes.value,
    });

    // 使用当前页面的 origin 构建完整的签署 URL
    const signUrl = `${window.location.origin}/mobile-sign/${result.token}`;

    tokenData.value = {
      ...result,
      sign_url: signUrl,
      qrcode_data: signUrl,
    };

    // 生成二维码图片
    qrcodeDataUrl.value = await QRCode.toDataURL(signUrl, {
      width: 240,
      margin: 2,
      color: {
        dark: '#000000',
        light: '#ffffff',
      },
    });
  } catch (error: any) {
    console.error('Generate QR code failed:', error);
    ElMessage.error(error.message || $t('contract.saveFailed'));
  } finally {
    loading.value = false;
  }
}

// 刷新二维码
function handleRefresh() {
  generateQrCode();
}

// 关闭弹窗
function handleClose() {
  visible.value = false;
}

// 监听弹窗打开
watch(visible, (val) => {
  if (val && props.contractId) {
    // 重置状态
    tokenData.value = null;
    qrcodeDataUrl.value = '';
    partyType.value = 'party_a';
    signerName.value = '';
    expireMinutes.value = 30;
    // 生成二维码
    generateQrCode();
  }
});
</script>

<template>
  <ElDialog
    v-model="visible"
    :title="$t('contract.mobileSign')"
    width="420px"
    :close-on-click-modal="false"
    destroy-on-close
    class="mobile-sign-dialog"
  >
    <div class="mobile-sign-content">
      <!-- 合同标题 -->
      <div class="mb-4 text-center">
        <div class="text-sm text-[var(--el-text-color-secondary)]">
          {{ $t('contract.contract') }}
        </div>
        <div class="text-base font-medium">{{ contractTitle }}</div>
      </div>

      <!-- 签署方设置 -->
      <div class="mb-4 rounded bg-[var(--el-fill-color-light)] p-3">
        <div class="mb-2 flex items-center gap-2">
          <span class="w-20 text-sm text-[var(--el-text-color-secondary)]">{{
            $t('contract.partyType')
          }}</span>
          <ElSelect
            v-model="partyType"
            size="small"
            class="flex-1"
            @change="generateQrCode"
          >
            <ElOption
              v-for="opt in partyOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </ElSelect>
        </div>
        <div class="flex items-center gap-2">
          <span class="w-20 text-sm text-[var(--el-text-color-secondary)]">{{
            $t('contract.signerName')
          }}</span>
          <ElInput
            v-model="signerName"
            size="small"
            :placeholder="$t('contract.signerNamePlaceholder')"
            class="flex-1"
            @blur="generateQrCode"
          />
        </div>
      </div>

      <!-- 二维码区域 -->
      <div
        v-loading="loading"
        class="qrcode-area mx-auto mb-4 flex h-64 w-64 items-center justify-center rounded border border-[var(--el-border-color)] bg-white"
      >
        <img
          v-if="qrcodeDataUrl"
          :src="qrcodeDataUrl"
          :alt="$t('contract.signQrCode')"
          class="h-60 w-60"
        />
        <div v-else class="text-center text-[var(--el-text-color-placeholder)]">
          <ElIcon :size="48" class="mb-2"><QrCode /></ElIcon>
          <div>{{ $t('contract.generatingQrCode') }}</div>
        </div>
      </div>

      <!-- 提示信息 -->
      <div class="text-center">
        <div
          class="mb-2 flex items-center justify-center gap-1 text-sm text-[var(--el-text-color-secondary)]"
        >
          <ElIcon><Smartphone /></ElIcon>
          <span>{{ $t('contract.scanQrCodeToSign') }}</span>
        </div>
        <div
          v-if="tokenData"
          class="flex items-center justify-center gap-1 text-xs text-[var(--el-text-color-placeholder)]"
        >
          <ElIcon><Clock /></ElIcon>
          <span>{{
            $t('contract.qrCodeExpiredAt', { time: expiredTimeText })
          }}</span>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="flex items-center justify-between">
        <ElButton :icon="RefreshCw" :loading="loading" @click="handleRefresh">
          {{ $t('contract.refreshQrCode') }}
        </ElButton>
        <ElButton @click="handleClose">
          <ElIcon class="mr-1"><X /></ElIcon>
          {{ $t('contract.close') }}
        </ElButton>
      </div>
    </template>
  </ElDialog>
</template>

<style scoped>
.mobile-sign-content {
  padding: 8px 0;
}

.qrcode-area {
  box-shadow: 0 2px 8px rgb(0 0 0 / 8%);
}
</style>
