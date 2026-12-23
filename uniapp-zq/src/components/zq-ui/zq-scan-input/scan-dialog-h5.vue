<template>
  <zq-popup
    :show="show"
    position="center"
    round
    closeable
    :title="t('scanInput.scanDialogTitle')"
    :custom-style="popupStyle"
    @update:show="handleShowChange"
  >
    <view class="scan-dialog-h5">
      <view :id="readerId" class="scan-dialog-h5__reader" />
      <view v-if="loading" class="scan-dialog-h5__loading">
        <text>{{ t('scanInput.cameraStarting') }}</text>
      </view>
      <text v-if="errorMessage" class="scan-dialog-h5__error">{{ errorMessage }}</text>
      <view class="scan-dialog-h5__fallback">
        <text class="scan-dialog-h5__fallback-label">{{ t('scanInput.uploadImage') }}</text>
        <view class="scan-dialog-h5__upload-btn" @click="handlePickImage">
          {{ t('scanInput.pickImage') }}
        </view>
      </view>
    </view>
  </zq-popup>
</template>

<script setup>
import { nextTick, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Html5Qrcode, Html5QrcodeSupportedFormats } from 'html5-qrcode'

const { t } = useI18n()

const props = defineProps({
  show: { type: Boolean, default: false },
  scanMode: { type: String, default: 'all' },
})

const emit = defineEmits(['update:show', 'scan'])

const readerId = `h5-scan-${Math.random().toString(36).slice(2, 10)}`
const popupStyle = {
  width: '90vw',
  maxWidth: '480px',
  padding: '24rpx',
  boxSizing: 'border-box',
}

const loading = ref(false)
const errorMessage = ref('')

let html5QrCode = null
let scannerRunning = false
let lastScanAt = 0

function getScanFormats(scanMode) {
  const barcodeFormats = [
    Html5QrcodeSupportedFormats.CODE_128,
    Html5QrcodeSupportedFormats.CODE_39,
    Html5QrcodeSupportedFormats.EAN_13,
    Html5QrcodeSupportedFormats.EAN_8,
    Html5QrcodeSupportedFormats.UPC_A,
    Html5QrcodeSupportedFormats.UPC_E,
  ]

  switch (scanMode) {
    case 'qr':
      return [Html5QrcodeSupportedFormats.QR_CODE]
    case 'barcode':
      return barcodeFormats
    default:
      return [Html5QrcodeSupportedFormats.QR_CODE, ...barcodeFormats]
  }
}

function handleShowChange(value) {
  emit('update:show', value)
}

async function stopScanner() {
  if (!html5QrCode || !scannerRunning) return
  try {
    await html5QrCode.stop()
    html5QrCode.clear()
  } catch {
    // ignore stop errors
  } finally {
    scannerRunning = false
    html5QrCode = null
  }
}

async function startScanner() {
  loading.value = true
  errorMessage.value = ''
  try {
    await nextTick()
    await stopScanner()
    html5QrCode = new Html5Qrcode(readerId)
    await html5QrCode.start(
      { facingMode: 'environment' },
      {
        fps: 10,
        qrbox: { width: 250, height: 250 },
        formatsToSupport: getScanFormats(props.scanMode),
      },
      (decodedText) => {
        const now = Date.now()
        if (now - lastScanAt < 800) return
        lastScanAt = now
        emit('scan', decodedText)
        handleShowChange(false)
      },
      () => {},
    )
    scannerRunning = true
  } catch (err) {
    errorMessage.value = err?.message || t('scanInput.scanFailed')
  } finally {
    loading.value = false
  }
}

async function handlePickImage() {
  const input = document.createElement('input')
  input.type = 'file'
  input.accept = 'image/*'
  input.onchange = async (event) => {
    const file = event.target.files?.[0]
    if (!file) return

    loading.value = true
    errorMessage.value = ''
    try {
      await stopScanner()
      const scanner = new Html5Qrcode(readerId)
      const result = await scanner.scanFile(file, false)
      scanner.clear()
      emit('scan', result)
      handleShowChange(false)
    } catch {
      uni.showToast({ title: t('scanInput.scanFailed'), icon: 'none' })
      if (props.show) {
        await startScanner()
      }
    } finally {
      loading.value = false
    }
  }
  input.click()
}

watch(
  () => props.show,
  (visible) => {
    if (visible) {
      startScanner()
    } else {
      stopScanner()
    }
  },
)

onUnmounted(() => {
  stopScanner()
})
</script>

<style scoped lang="scss">
.scan-dialog-h5 {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.scan-dialog-h5__reader {
  width: 100%;
  min-height: 320px;
  overflow: hidden;
  border-radius: 12rpx;
  border: 1rpx solid var(--color-divider);
  background-color: var(--color-bg-page);
}

.scan-dialog-h5__loading {
  text-align: center;
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.scan-dialog-h5__error {
  font-size: 24rpx;
  color: var(--color-error);
  word-break: break-all;
}

.scan-dialog-h5__fallback {
  display: flex;
  flex-direction: column;
  gap: 12rpx;
  padding-top: 12rpx;
  border-top: 1rpx solid var(--color-divider);
}

.scan-dialog-h5__fallback-label {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.scan-dialog-h5__upload-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 72rpx;
  border: 1rpx solid var(--color-primary);
  border-radius: 8rpx;
  font-size: 28rpx;
  color: var(--color-primary);
  background-color: var(--color-bg-card);
}
</style>
