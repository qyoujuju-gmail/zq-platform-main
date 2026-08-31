<script lang="ts" setup>
import type {
  DatabaseConnectionType,
  DatabaseConnectionInput,
} from '#/api/core/database-connection';

import { computed, reactive, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import {
  ElButton,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
} from 'element-plus';

import {
  checkDatabaseConnectionCodeApi,
  createDatabaseConnectionApi,
  getDatabaseConnectionDetailApi,
  testDatabaseConnectionApi,
  updateDatabaseConnectionApi,
} from '#/api/core/database-connection';
import { ZqDialog } from '#/components/zq-dialog';

import {
  resolveConnectionTestError,
  showConnectionTestError,
  showConnectionTestSuccess,
} from '../utils';

const props = defineProps<{
  connectionId?: null | string;
}>();

const emit = defineEmits<{
  success: [];
}>();

const visible = defineModel<boolean>({ default: false });

const formLoading = ref(false);
const submitLoading = ref(false);
const testing = ref(false);
const codeAvailable = ref<boolean | null>(null);

const formData = reactive<DatabaseConnectionInput>({
  code: '',
  name: '',
  dbType: 'postgresql',
  host: '',
  port: 5432,
  user: '',
  password: '',
  defaultDatabase: '',
  description: '',
  status: true,
});

const isEdit = computed(() => !!props.connectionId);

const dialogTitle = computed(() =>
  isEdit.value
    ? $t('database-connection.editConnection')
    : $t('database-connection.createConnection'),
);

function resetForm() {
  formData.code = '';
  formData.name = '';
  formData.dbType = 'postgresql';
  formData.host = '';
  formData.port = 5432;
  formData.user = '';
  formData.password = '';
  formData.defaultDatabase = '';
  formData.description = '';
  formData.status = true;
  codeAvailable.value = null;
}

const DB_TYPE_PORTS: Record<DatabaseConnectionType, number> = {
  postgresql: 5432,
  mysql: 3306,
  sqlserver: 1433,
  oracle: 1521,
};

watch(
  () => formData.dbType,
  (type) => {
    if (!isEdit.value) {
      formData.port = DB_TYPE_PORTS[type] ?? 5432;
    }
  },
);

watch(visible, async (val) => {
  if (!val) {
    resetForm();
    return;
  }
  if (props.connectionId) {
    formLoading.value = true;
    try {
      const detail = await getDatabaseConnectionDetailApi(props.connectionId);
      formData.code = detail.code;
      formData.name = detail.name;
      formData.dbType = detail.db_type as DatabaseConnectionType;
      formData.host = detail.host;
      formData.port = detail.port;
      formData.user = detail.user;
      formData.password = '';
      formData.defaultDatabase = detail.default_database;
      formData.description = detail.description;
      formData.status = detail.status;
    } finally {
      formLoading.value = false;
    }
  } else {
    resetForm();
  }
});

async function handleCheckCode() {
  if (!formData.code || isEdit.value) return;
  try {
    const res = await checkDatabaseConnectionCodeApi(formData.code);
    codeAvailable.value = res.available;
  } catch {
    codeAvailable.value = null;
  }
}

async function handleTest() {
  testing.value = true;
  try {
    const res = await testDatabaseConnectionApi({
      dbType: formData.dbType,
      host: formData.host,
      port: formData.port,
      user: formData.user,
      password: formData.password,
      defaultDatabase: formData.defaultDatabase,
    });
    if (res.success) {
      showConnectionTestSuccess(res.message);
    } else {
      showConnectionTestError(res.message);
    }
  } catch (error: unknown) {
    showConnectionTestError(resolveConnectionTestError(error));
  } finally {
    testing.value = false;
  }
}

async function handleSubmit() {
  if (!formData.code || !formData.name || !formData.host) {
    ElMessage.warning($t('database-connection.requiredFields'));
    return;
  }
  submitLoading.value = true;
  try {
    if (isEdit.value && props.connectionId) {
      await updateDatabaseConnectionApi(props.connectionId, {
        name: formData.name,
        dbType: formData.dbType,
        host: formData.host,
        port: formData.port,
        user: formData.user,
        password: formData.password || undefined,
        defaultDatabase: formData.defaultDatabase,
        description: formData.description,
        status: formData.status,
      });
      ElMessage.success($t('database-connection.updateSuccess'));
    } else {
      await createDatabaseConnectionApi(formData);
      ElMessage.success($t('database-connection.createSuccess'));
    }
    visible.value = false;
    emit('success');
  } catch (error: any) {
    ElMessage.error(error?.message || 'Error');
  } finally {
    submitLoading.value = false;
  }
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="dialogTitle"
    :loading="formLoading"
    :confirm-loading="submitLoading"
    width="560px"
    :cancel-text="$t('common.cancel')"
    :confirm-text="$t('common.confirm')"
  >
    <ElForm label-position="top" size="default">
      <ElFormItem :label="$t('database-connection.name')" required>
        <ElInput
          v-model="formData.name"
          :placeholder="$t('database-connection.namePlaceholder')"
        />
      </ElFormItem>

      <ElFormItem :label="$t('database-connection.code')" required>
        <ElInput
          v-model="formData.code"
          :disabled="isEdit"
          :placeholder="$t('database-connection.codePlaceholder')"
          @blur="handleCheckCode"
        />
        <div class="text-muted-foreground mt-1 text-xs">
          {{ $t('database-connection.codeTip') }}
        </div>
        <div
          v-if="codeAvailable === true"
          class="mt-1 text-xs text-[var(--el-color-success)]"
        >
          {{ $t('database-connection.codeAvailable') }}
        </div>
        <div
          v-if="codeAvailable === false"
          class="mt-1 text-xs text-[var(--el-color-danger)]"
        >
          {{ $t('database-connection.codeExists') }}
        </div>
      </ElFormItem>

      <ElFormItem :label="$t('database-connection.dbType')" required>
        <ElSelect v-model="formData.dbType" class="w-full">
          <ElOption
            :label="$t('database-connection.dbTypePostgresql')"
            value="postgresql"
          />
          <ElOption
            :label="$t('database-connection.dbTypeMysql')"
            value="mysql"
          />
          <ElOption
            :label="$t('database-connection.dbTypeSqlserver')"
            value="sqlserver"
          />
          <ElOption
            :label="$t('database-connection.dbTypeOracle')"
            value="oracle"
          />
        </ElSelect>
      </ElFormItem>

      <div class="grid grid-cols-2 gap-3">
        <ElFormItem :label="$t('database-connection.host')" required>
          <ElInput
            v-model="formData.host"
            :placeholder="$t('database-connection.hostPlaceholder')"
          />
        </ElFormItem>
        <ElFormItem :label="$t('database-connection.port')" required>
          <ElInputNumber
            v-model="formData.port"
            :min="1"
            :max="65535"
            class="w-full"
          />
        </ElFormItem>
      </div>

      <div class="grid grid-cols-2 gap-3">
        <ElFormItem :label="$t('database-connection.user')">
          <ElInput
            v-model="formData.user"
            :placeholder="$t('database-connection.userPlaceholder')"
          />
        </ElFormItem>
        <ElFormItem :label="$t('database-connection.password')">
          <ElInput
            v-model="formData.password"
            type="password"
            show-password
            :placeholder="
              isEdit
                ? $t('database-connection.passwordKeepHint')
                : $t('database-connection.passwordPlaceholder')
            "
          />
        </ElFormItem>
      </div>

      <ElFormItem :label="$t('database-connection.defaultDatabase')">
        <ElInput
          v-model="formData.defaultDatabase"
          :placeholder="$t('database-connection.defaultDatabasePlaceholder')"
        />
      </ElFormItem>

      <ElFormItem :label="$t('database-connection.description')">
        <ElInput
          v-model="formData.description"
          type="textarea"
          :rows="2"
          :placeholder="$t('database-connection.descriptionPlaceholder')"
        />
      </ElFormItem>

      <ElFormItem :label="$t('database-connection.status')">
        <ElSwitch v-model="formData.status" />
      </ElFormItem>
    </ElForm>

    <template #footer>
      <ElButton @click="visible = false">
        {{ $t('common.cancel') }}
      </ElButton>
      <ElButton :loading="testing" @click="handleTest">
        {{ $t('database-connection.testConnection') }}
      </ElButton>
      <ElButton type="primary" :loading="submitLoading" @click="handleSubmit">
        {{ $t('common.confirm') }}
      </ElButton>
    </template>
  </ZqDialog>
</template>
