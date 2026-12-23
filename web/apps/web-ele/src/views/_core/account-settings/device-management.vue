<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import type { DeviceApi } from '#/api/core/device';

import { computed, onMounted, reactive, ref } from 'vue';

import { Pencil, RefreshCw } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElEmpty,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElSkeleton,
} from 'element-plus';

import {
  getDeviceListApi,
  logoutDeviceApi,
  logoutOtherDevicesApi,
  renameDeviceApi,
} from '#/api/core/device';

import DeviceItem from './device-item.vue';

const loading = ref(false);
const renameLoading = ref(false);
const deviceList = reactive<DeviceApi.DeviceListResponse>({
  current_device: undefined,
  online_devices: [],
  total_count: 0,
});

const renameDialogVisible = ref(false);
const renameForm = reactive({
  device_id: '',
  device_name: '',
});

const otherDevices = computed(() => deviceList.online_devices || []);
const hasOtherDevices = computed(() => otherDevices.value.length > 0);

async function loadDevices() {
  loading.value = true;
  try {
    const res = await getDeviceListApi();
    Object.assign(deviceList, res);
  } catch {
    ElMessage.error($t('apiToken.deviceLoadError'));
  } finally {
    loading.value = false;
  }
}

function handleRename(device: DeviceApi.DeviceInfo) {
  renameForm.device_id = device.device_id;
  renameForm.device_name = device.device_name || '';
  renameDialogVisible.value = true;
}

async function handleRenameConfirm() {
  if (!renameForm.device_name.trim()) {
    ElMessage.warning($t('apiToken.deviceNameRequired'));
    return;
  }

  renameLoading.value = true;
  try {
    await renameDeviceApi(renameForm.device_id, {
      device_name: renameForm.device_name.trim(),
    });
    ElMessage.success($t('apiToken.deviceRenameSuccess'));
    renameDialogVisible.value = false;
    await loadDevices();
  } catch {
    ElMessage.error($t('apiToken.deviceRenameError'));
  } finally {
    renameLoading.value = false;
  }
}

async function handleLogoutDevice(device: DeviceApi.DeviceInfo) {
  try {
    await ElMessageBox.confirm(
      $t('apiToken.deviceLogoutConfirm'),
      $t('apiToken.deviceConfirmTitle'),
      {
        confirmButtonText: $t('common.confirm'),
        cancelButtonText: $t('common.cancel'),
        type: 'warning',
      },
    );

    await logoutDeviceApi(device.device_id);
    ElMessage.success($t('apiToken.deviceLogoutSuccess'));
    await loadDevices();
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') {
      ElMessage.error($t('apiToken.deviceOperationError'));
    }
  }
}

async function handleLogoutAllDevices() {
  try {
    await ElMessageBox.confirm(
      $t('apiToken.deviceLogoutOthersConfirm'),
      $t('apiToken.deviceConfirmTitle'),
      {
        confirmButtonText: $t('common.confirm'),
        cancelButtonText: $t('common.cancel'),
        type: 'warning',
      },
    );

    await logoutOtherDevicesApi();
    ElMessage.success($t('apiToken.deviceLogoutOthersSuccess'));
    await loadDevices();
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') {
      ElMessage.error($t('apiToken.deviceOperationError'));
    }
  }
}

onMounted(() => {
  loadDevices();
});
</script>

<template>
  <div v-loading="loading" class="device-management">
    <!-- 顶部概览 -->
    <div
      class="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-lg bg-[var(--el-fill-color-light)] px-4 py-3"
    >
      <div class="text-sm text-[var(--el-text-color-secondary)]">
        <span>{{ $t('apiToken.deviceOnlineCount') }}</span>
        <span class="text-primary mx-1 text-lg font-semibold">
          {{ deviceList.total_count }}
        </span>
        <span>{{ $t('apiToken.deviceUnit') }}</span>
      </div>
      <div class="flex items-center gap-2">
        <ElButton :icon="RefreshCw" @click="loadDevices">
          {{ $t('common.refresh') }}
        </ElButton>
        <ElButton
          v-if="hasOtherDevices"
          type="danger"
          plain
          @click="handleLogoutAllDevices"
        >
          {{ $t('apiToken.logoutOtherDevices') }}
        </ElButton>
      </div>
    </div>

    <ElSkeleton :loading="loading && !deviceList.current_device" animated>
      <template #default>
        <!-- 当前设备 -->
        <section v-if="deviceList.current_device" class="mb-5">
          <div
            class="mb-2 text-sm font-medium text-[var(--el-text-color-secondary)]"
          >
            {{ $t('apiToken.currentDeviceSection') }}
          </div>
          <DeviceItem
            :device="deviceList.current_device"
            :is-current="true"
            @rename="handleRename"
          />
        </section>

        <!-- 其他设备 -->
        <section>
          <div
            class="mb-2 text-sm font-medium text-[var(--el-text-color-secondary)]"
          >
            {{ $t('apiToken.otherDevicesSection') }}
          </div>

          <div v-if="hasOtherDevices" class="space-y-3">
            <DeviceItem
              v-for="device in otherDevices"
              :key="device.device_id"
              :device="device"
              @rename="handleRename"
              @logout="handleLogoutDevice"
            />
          </div>

          <div
            v-else
            class="rounded-lg border border-dashed border-[var(--el-border-color)] py-8"
          >
            <ElEmpty :description="$t('apiToken.noOtherDevices')" :image-size="72" />
          </div>
        </section>
      </template>
    </ElSkeleton>

    <!-- 重命名 -->
    <ZqDialog
      v-model="renameDialogVisible"
      :title="$t('apiToken.renameDevice')"
      width="420px"
      :confirm-loading="renameLoading"
      :confirm-text="$t('common.confirm')"
      :cancel-text="$t('common.cancel')"
      :show-fullscreen-button="false"
      @confirm="handleRenameConfirm"
    >
      <ElForm :model="renameForm" label-position="top" @submit.prevent>
        <ElFormItem :label="$t('apiToken.deviceName')">
          <ElInput
            v-model="renameForm.device_name"
            :prefix-icon="Pencil"
            :placeholder="$t('apiToken.deviceNamePlaceholder')"
            maxlength="50"
            show-word-limit
            clearable
          />
        </ElFormItem>
      </ElForm>
    </ZqDialog>
  </div>
</template>
