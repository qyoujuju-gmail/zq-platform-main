<script setup lang="ts">
import type { ListConfig } from '#/api/core/data-source';

import { $t } from '@vben/locales';

import {
  ElCol,
  ElDivider,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElOption,
  ElRow,
  ElSelect,
} from 'element-plus';

const config = defineModel<ListConfig>({ required: true });
</script>

<template>
  <div>
    <ElDivider content-position="left">
      {{ $t('data-source.listProcessConfig') }}
    </ElDivider>
    <ElRow :gutter="16">
      <ElCol :span="8">
        <ElFormItem :label="$t('data-source.listSortField')">
          <ElInput
            v-model="config.sort_field"
            placeholder="rank"
          />
        </ElFormItem>
      </ElCol>
      <ElCol :span="8">
        <ElFormItem :label="$t('data-source.listSortOrder')">
          <ElSelect v-model="config.sort_order" class="w-full">
            <ElOption
              :label="$t('data-source.listSortAsc')"
              value="asc"
            />
            <ElOption
              :label="$t('data-source.listSortDesc')"
              value="desc"
            />
          </ElSelect>
        </ElFormItem>
      </ElCol>
      <ElCol :span="8">
        <ElFormItem :label="$t('data-source.listLimit')">
          <ElInputNumber
            v-model="config.limit"
            :min="0"
            :max="1000"
            controls-position="right"
            class="w-full"
          />
        </ElFormItem>
      </ElCol>
    </ElRow>
    <p class="text-muted-foreground mb-4 text-xs">
      {{ $t('data-source.listProcessTip') }}
    </p>
  </div>
</template>
