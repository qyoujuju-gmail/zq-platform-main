<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import {
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
} from 'element-plus';

import { createDatabaseApi } from '#/api/core/database-manager';
import { ZqDialog } from '#/components/zq-dialog';

const props = defineProps<{
  dbName: string;
  dbType: string;
}>();

const visible = defineModel<boolean>({ default: false });

const emit = defineEmits<{
  success: [databaseName: string];
}>();

const loading = ref(false);

const form = reactive({
  charset: 'utf8mb4',
  collation: 'utf8mb4_unicode_ci',
  encoding: 'UTF8',
  name: '',
});

const isPostgresql = computed(
  () => props.dbType.toLowerCase() === 'postgresql',
);

const isMysql = computed(() => props.dbType.toLowerCase() === 'mysql');

const encodingOptions = ['UTF8', 'LATIN1', 'SQL_ASCII'];
const charsetOptions = ['utf8mb4', 'utf8', 'latin1'];

watch(visible, (val) => {
  if (!val) {
    form.name = '';
    form.encoding = 'UTF8';
    form.charset = 'utf8mb4';
    form.collation = 'utf8mb4_unicode_ci';
  }
});

async function handleConfirm() {
  const name = form.name.trim();
  if (!name) {
    ElMessage.warning($t('database-manager.databaseNameRequired'));
    return;
  }
  if (!/^[a-z_]\w*$/i.test(name)) {
    ElMessage.warning($t('database-manager.databaseNamePattern'));
    return;
  }

  loading.value = true;
  try {
    const result = await createDatabaseApi(props.dbName, {
      charset: form.charset,
      collation: form.collation,
      encoding: form.encoding,
      name,
    });

    if (result.success) {
      ElMessage.success($t('database-manager.databaseCreated', { name }));
      visible.value = false;
      emit('success', name);
    } else {
      ElMessage.error(result.message || $t('database-manager.createDatabaseFailed'));
    }
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('database-manager.createDatabaseFailed'),
    );
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('database-manager.createDatabase')"
    width="480px"
    :confirm-loading="loading"
    @confirm="handleConfirm"
  >
    <ElForm label-width="100px" @submit.prevent="handleConfirm">
      <ElFormItem :label="$t('database-manager.databaseName')" required>
        <ElInput
          v-model="form.name"
          :placeholder="$t('database-manager.enterDatabaseName')"
          clearable
        />
      </ElFormItem>

      <ElFormItem
        v-if="isPostgresql"
        :label="$t('database-manager.encoding')"
      >
        <ElSelect v-model="form.encoding" class="w-full">
          <ElOption
            v-for="item in encodingOptions"
            :key="item"
            :label="item"
            :value="item"
          />
        </ElSelect>
      </ElFormItem>

      <template v-else-if="isMysql">
        <ElFormItem :label="$t('database-manager.charset')">
          <ElSelect v-model="form.charset" class="w-full">
            <ElOption
              v-for="item in charsetOptions"
              :key="item"
              :label="item"
              :value="item"
            />
          </ElSelect>
        </ElFormItem>
        <ElFormItem :label="$t('database-manager.collation')">
          <ElInput v-model="form.collation" clearable />
        </ElFormItem>
      </template>
    </ElForm>
  </ZqDialog>
</template>
