<script setup lang="ts">
import { FolderPlus } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElDropdownItem, ElDropdownMenu } from 'element-plus';

import { CREATE_FILE_TYPES } from '../composables/createFileTypes';

const emit = defineEmits<{
  folder: [];
  file: [typeId: string];
}>();
</script>

<template>
  <ElDropdownMenu>
    <ElDropdownItem @click="emit('folder')">
      <FolderPlus class="mr-2 size-4" />
      {{ $t('file-manager.newFolder') }}
    </ElDropdownItem>
    <ElDropdownItem
      v-for="type in CREATE_FILE_TYPES"
      :key="type.id"
      :divided="type.divided"
      @click="emit('file', type.id)"
    >
      {{ $t(type.labelKey) }}
    </ElDropdownItem>
  </ElDropdownMenu>
</template>
