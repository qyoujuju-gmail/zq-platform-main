<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import { ref } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import {
  batchCreatePermissionsFromRoutesApi,
  getAllRoutesApi,
  getPermissionsByMenuApi,
} from '#/api/core/permission';

import RouteSelector from './route-selector.vue';

interface RouteItem {
  path: string;
  method: string;
  operation_id?: string;
  summary: string;
  name?: string;
  code?: string;
  permission_type?: number;
  http_method?: number;
  is_active?: boolean;
  selected?: boolean;
  alreadyAdded?: boolean;
}

const HTTP_METHOD_ALL = 5;

const emit = defineEmits<{
  success: [];
}>();

const loading = ref(false);
const allRoutes = ref<RouteItem[]>([]);
const existingCodes = ref<string[]>([]);
const currentMenuId = ref<string>('');
const currentMenuName = ref<string>('');
const routeSelectorRef = ref<InstanceType<typeof RouteSelector>>();
const visible = ref(false);
const confirmLoading = ref(false);

const methodMap: Record<string, { code: number; name: string }> = {
  GET: { name: 'read', code: 0 },
  POST: { name: 'create', code: 1 },
  PUT: { name: 'update', code: 2 },
  DELETE: { name: 'delete', code: 3 },
  PATCH: { name: 'part_update', code: 4 },
};

let loadSeq = 0;

function normalizeApiPath(path?: string) {
  if (!path) return '';
  const normalized = path.trim();
  if (normalized.length > 1 && normalized.endsWith('/')) {
    return normalized.slice(0, -1);
  }
  return normalized;
}

function toPermissionCode(path: string, methodName: string) {
  const parts = path.split('/').filter(Boolean);
  const rawModule = parts[2] || parts[parts.length - 1] || 'api';
  const modulePart =
    rawModule.replaceAll(/[^\w]/g, '_').replaceAll(/_+/g, '_').replaceAll(/^_|_$/g, '') ||
    'api';
  const action =
    methodName.toLowerCase().replaceAll(/[^\w]/g, '_') || 'read';
  return `${modulePart}:${action}`.slice(0, 225);
}

function toPermissionName(route: {
  summary?: string;
  name?: string;
  method: string;
  path: string;
  operation_id?: string;
}) {
  const name =
    route.summary ||
    route.name ||
    route.operation_id ||
    `${route.method} ${route.path}`;
  return String(name).trim().slice(0, 225);
}

function isRouteAlreadyAdded(
  route: { path: string; http_method?: number },
  existing: Array<{
    api_path?: string;
    http_method?: number;
    permission_type?: number;
  }>,
) {
  const routePath = normalizeApiPath(route.path);
  const routeMethod = route.http_method ?? 0;

  return existing.some((perm) => {
    if (perm.permission_type !== 1) {
      return false;
    }
    const permPath = normalizeApiPath(perm.api_path);
    if (!permPath || permPath !== routePath) {
      return false;
    }
    const permMethod = perm.http_method ?? 0;
    if (permMethod === HTTP_METHOD_ALL) {
      return true;
    }
    return permMethod === routeMethod;
  });
}

async function onSubmit() {
  if (!currentMenuId.value) {
    ElMessage.warning($t('permission.selectMenuFirst'));
    return;
  }
  if (loading.value || confirmLoading.value) {
    return;
  }

  const checkResult = routeSelectorRef.value?.checkDuplicates();
  if (checkResult?.hasError) {
    ElMessage.error(checkResult.message);
    return;
  }

  const selectedRoutes = allRoutes.value.filter(
    (route) => route.selected && !route.alreadyAdded,
  );
  if (selectedRoutes.length === 0) {
    ElMessage.warning($t('permission.selectUnaddedRoute'));
    return;
  }

  confirmLoading.value = true;

  try {
    const result = await batchCreatePermissionsFromRoutesApi({
      menu_id: currentMenuId.value,
      routes: selectedRoutes.map((route) => ({
        path: normalizeApiPath(route.path) || route.path,
        method: String(route.method || 'GET').toUpperCase(),
        name: (route.name || '').trim(),
        code: (route.code || '').trim(),
        summary: route.summary,
        permission_type: route.permission_type ?? 1,
        http_method: route.http_method ?? 0,
        is_active: route.is_active ?? true,
      })),
    });

    if (result.created === 0) {
      if (result.failed > 0) {
        ElMessage.warning(
          $t('permission.createFailed', {
            failed: result.failed,
            errors: result.errors.join('; '),
          }),
        );
      } else {
        ElMessage.warning($t('permission.noneCreatedAllSkipped'));
      }
      return;
    }

    ElMessage.success(
      $t('permission.createSuccess', {
        created: result.created,
        skipped:
          result.skipped > 0
            ? $t('permission.skipped', { count: result.skipped })
            : '',
      }),
    );

    if (result.failed > 0) {
      ElMessage.warning(
        $t('permission.createFailed', {
          failed: result.failed,
          errors: result.errors.join('; '),
        }),
      );
    }

    visible.value = false;
    emit('success');
  } catch {
    ElMessage.error($t('permission.createError'));
  } finally {
    confirmLoading.value = false;
  }
}

async function initRoutes() {
  const seq = ++loadSeq;
  loading.value = true;
  try {
    let existingLoadFailed = false;
    const [routes, existingPermissions] = await Promise.all([
      getAllRoutesApi(),
      getPermissionsByMenuApi(currentMenuId.value, false).catch(() => {
        existingLoadFailed = true;
        return [];
      }),
    ]);
    if (seq !== loadSeq) {
      return;
    }

    const routeList = Array.isArray(routes) ? routes : [];
    const existingList = Array.isArray(existingPermissions)
      ? existingPermissions
      : [];
    const existingApiPermissions = existingList.filter(
      (perm) => perm.permission_type === 1 && perm.api_path,
    );
    existingCodes.value = existingList
      .map((perm) => perm.code?.trim())
      .filter((code): code is string => Boolean(code));

    if (existingLoadFailed) {
      ElMessage.warning($t('permission.getExistingPermissionsFailed'));
    }

    allRoutes.value = routeList.map((route) => {
      const method = String(route.method || 'GET').toUpperCase();
      const methodInfo = methodMap[method] || {
        name: method.toLowerCase(),
        code: 0,
      };
      const normalizedPath = normalizeApiPath(route.path) || route.path;
      const mapped: RouteItem = {
        ...route,
        path: normalizedPath,
        method,
        name: toPermissionName({ ...route, method, path: normalizedPath }),
        code: toPermissionCode(normalizedPath, methodInfo.name),
        permission_type: 1,
        http_method: methodInfo.code,
        is_active: true,
        selected: false,
        alreadyAdded: false,
      };
      mapped.alreadyAdded = isRouteAlreadyAdded(mapped, existingApiPermissions);
      return mapped;
    });
  } catch {
    if (seq === loadSeq) {
      ElMessage.error($t('permission.getRoutesFailed'));
    }
  } finally {
    if (seq === loadSeq) {
      loading.value = false;
    }
  }
}

function open(data: { menuId: string; menuName: string }) {
  loading.value = true;
  currentMenuId.value = data.menuId;
  currentMenuName.value = data.menuName;
  allRoutes.value = [];
  existingCodes.value = [];
  visible.value = true;
  initRoutes();
}

defineExpose({
  open,
});
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="
      currentMenuName
        ? `${$t('permission.autoGenerateApi')} · ${currentMenuName}`
        : $t('permission.autoGenerateApi')
    "
    :confirm-loading="confirmLoading || loading"
    :default-fullscreen="true"
    @confirm="onSubmit"
  >
    <div class="auto-generate-container">
      <RouteSelector
        :key="`${currentMenuId}-${visible}`"
        ref="routeSelectorRef"
        :routes="allRoutes"
        :existing-codes="existingCodes"
        :loading="loading"
        @update:routes="(routes) => (allRoutes = routes)"
      />
    </div>
  </ZqDialog>
</template>

<style scoped lang="scss">
.auto-generate-container {
  display: flex;
  flex-direction: column;
  height: 100%;
}
</style>
