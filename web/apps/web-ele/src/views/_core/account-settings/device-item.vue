<script setup lang="ts">
import type { Component } from 'vue';

import type { DeviceApi } from '#/api/core/device';

import { computed } from 'vue';

import {
  Clock,
  Globe,
  Laptop,
  LogOut,
  MapPin,
  Monitor,
  Pencil,
  Smartphone,
  Tablet,
} from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElTag } from 'element-plus';

interface Props {
  device: DeviceApi.DeviceInfo;
  isCurrent?: boolean;
}

interface Emits {
  (e: 'rename', device: DeviceApi.DeviceInfo): void;
  (e: 'logout', device: DeviceApi.DeviceInfo): void;
}

const props = defineProps<Props>();
const emit = defineEmits<Emits>();

const deviceDisplayName = computed(() => {
  if (props.device.device_name) {
    return props.device.device_name;
  }
  return `${props.device.browser_type || 'Unknown'} · ${props.device.os_type || 'Unknown'}`;
});

const DeviceIcon = computed<Component>(() => {
  const type = (props.device.device_type || '').toLowerCase();
  if (type === 'mobile' || type === 'phone') return Smartphone;
  if (type === 'tablet') return Tablet;
  if (type === 'laptop') return Laptop;
  return Monitor;
});

function formatTime(timeStr?: string) {
  if (!timeStr) return '-';
  try {
    const date = new Date(timeStr);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    const minutes = Math.floor(diff / 60_000);
    const hours = Math.floor(diff / 3_600_000);
    const days = Math.floor(diff / 86_400_000);

    if (minutes < 1) return $t('apiToken.justNow');
    if (minutes < 60) return $t('apiToken.minutesAgo', [minutes]);
    if (hours < 24) return $t('apiToken.hoursAgo', [hours]);
    if (days < 30) return $t('apiToken.daysAgo', [days]);
    return date.toLocaleDateString();
  } catch {
    return timeStr;
  }
}

function handleRename() {
  emit('rename', props.device);
}

function handleLogout() {
  emit('logout', props.device);
}
</script>

<template>
  <div
    class="device-item rounded-xl border p-4 transition-colors"
    :class="
      isCurrent
        ? 'border-[var(--el-color-primary-light-5)] bg-[var(--el-color-primary-light-9)]'
        : 'border-[var(--el-border-color-lighter)] bg-[var(--el-bg-color)] hover:border-[var(--el-border-color)]'
    "
  >
    <div class="flex items-start justify-between gap-4">
      <div class="flex min-w-0 flex-1 items-start gap-3">
        <div
          class="flex size-11 shrink-0 items-center justify-center rounded-xl"
          :class="
            isCurrent
              ? 'bg-[var(--el-color-primary-light-7)] text-[var(--el-color-primary)]'
              : 'bg-[var(--el-fill-color)] text-[var(--el-text-color-secondary)]'
          "
        >
          <component :is="DeviceIcon" class="size-5" />
        </div>

        <div class="min-w-0 flex-1">
          <div class="mb-1.5 flex flex-wrap items-center gap-2">
            <span
              class="truncate text-base font-semibold text-[var(--el-text-color-primary)]"
            >
              {{ deviceDisplayName }}
            </span>
            <ElTag v-if="isCurrent" type="success" size="small" effect="light">
              {{ $t('apiToken.currentDevice') }}
            </ElTag>
            <ElTag
              v-if="device.is_online"
              type="success"
              size="small"
              effect="plain"
            >
              {{ $t('apiToken.online') }}
            </ElTag>
          </div>

          <div
            class="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-[var(--el-text-color-secondary)]"
          >
            <span class="inline-flex items-center gap-1.5">
              <Globe class="size-3.5 shrink-0 opacity-70" />
              <span class="truncate">
                {{ device.browser_type || '-' }} · {{ device.os_type || '-' }}
              </span>
            </span>
            <span class="inline-flex items-center gap-1.5">
              <MapPin class="size-3.5 shrink-0 opacity-70" />
              IP: {{ device.ip_address || '-' }}
            </span>
            <span
              v-if="device.last_active_time"
              class="inline-flex items-center gap-1.5"
            >
              <Clock class="size-3.5 shrink-0 opacity-70" />
              {{ $t('apiToken.lastActive') }}:
              {{ formatTime(device.last_active_time) }}
            </span>
          </div>
        </div>
      </div>

      <div class="flex shrink-0 flex-wrap items-center justify-end gap-2">
        <ElButton :icon="Pencil" size="small" @click="handleRename">
          {{ $t('apiToken.rename') }}
        </ElButton>
        <ElButton
          v-if="!isCurrent"
          type="danger"
          size="small"
          plain
          :icon="LogOut"
          @click="handleLogout"
        >
          {{ $t('apiToken.forceLogout') }}
        </ElButton>
      </div>
    </div>
  </div>
</template>
