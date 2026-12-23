<script lang="ts" setup>
import { computed, ref } from 'vue';

import { CircleCheck } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCard,
  ElCheckbox,
  ElInput,
  ElOption,
  ElScrollbar,
  ElSelect,
  ElSkeleton,
  ElSkeletonItem,
  ElSwitch,
  ElTag,
} from 'element-plus';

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

interface Props {
  routes: RouteItem[];
  existingCodes?: string[];
  loading?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  existingCodes: () => [],
  loading: false,
});

const emit = defineEmits<{
  'toggle-select': [route: RouteItem];
  'toggle-select-all': [];
  'update:routes': [routes: RouteItem[]];
}>();

const segmentValues = ref<(null | string)[]>(['api', null, null]);
const hideAlreadyAdded = ref(false);

function getPathSegments(routes: RouteItem[]): string[][] {
  const segments: string[][] = [];

  routes.forEach((route) => {
    const parts = route.path.split('/').filter(Boolean);
    parts.forEach((part, index) => {
      if (!segments[index]) {
        segments[index] = [];
      }
      if (!segments[index].includes(part)) {
        segments[index].push(part);
      }
    });
  });

  return segments.map((seg) => seg.sort());
}

function getSegmentOptions(segmentIndex: number): string[] {
  const allSegments = getPathSegments(props.routes);
  return allSegments[segmentIndex] || [];
}

const pathFilteredRoutes = computed(() => {
  const selectedPath = segmentValues.value.filter((v) => v !== null).join('/');

  if (!selectedPath) return props.routes;

  return props.routes.filter((route) => {
    const routePath = route.path.replace(/^\//, '');
    return (
      routePath === selectedPath || routePath.startsWith(`${selectedPath}/`)
    );
  });
});

const filteredRoutes = computed(() => {
  if (!hideAlreadyAdded.value) {
    return pathFilteredRoutes.value;
  }
  return pathFilteredRoutes.value.filter((route) => !route.alreadyAdded);
});

const selectableFilteredRoutes = computed(() =>
  filteredRoutes.value.filter((route) => !route.alreadyAdded),
);

const selectedCount = computed(
  () =>
    pathFilteredRoutes.value.filter((r) => r.selected && !r.alreadyAdded)
      .length,
);

const alreadyAddedCount = computed(
  () => pathFilteredRoutes.value.filter((r) => r.alreadyAdded).length,
);

const allFilteredSelected = computed(() => {
  return (
    selectableFilteredRoutes.value.length > 0 &&
    selectableFilteredRoutes.value.every((r) => r.selected)
  );
});

const duplicateNames = computed(() => {
  const selectedRoutes = props.routes.filter(
    (r) => r.selected && !r.alreadyAdded,
  );
  const nameCount = new Map<string, number>();
  const duplicates = new Set<string>();

  selectedRoutes.forEach((route) => {
    const name = route.name?.trim();
    if (name) {
      const count = nameCount.get(name) || 0;
      nameCount.set(name, count + 1);
      if (count > 0) {
        duplicates.add(name);
      }
    }
  });

  return duplicates;
});

const duplicateCodes = computed(() => {
  const selectedRoutes = props.routes.filter(
    (r) => r.selected && !r.alreadyAdded,
  );
  const codeCount = new Map<string, number>();
  const duplicates = new Set<string>();

  selectedRoutes.forEach((route) => {
    const code = route.code?.trim();
    if (code) {
      const count = codeCount.get(code) || 0;
      codeCount.set(code, count + 1);
      if (count > 0) {
        duplicates.add(code);
      }
    }
  });

  return duplicates;
});

const existingCodeSet = computed(
  () =>
    new Set(
      props.existingCodes.map((code) => code.trim()).filter(Boolean),
    ),
);

function isNameDuplicate(route: RouteItem): boolean {
  const name = route.name?.trim();
  return name ? duplicateNames.value.has(name) : false;
}

function isCodeDuplicate(route: RouteItem): boolean {
  const code = route.code?.trim();
  return code ? duplicateCodes.value.has(code) : false;
}

function isCodeTaken(route: RouteItem): boolean {
  const code = route.code?.trim();
  return !!(code && existingCodeSet.value.has(code));
}

function generateExtendedCode(route: RouteItem): string {
  const extraParts = route.path
    .split('/')
    .slice(4)
    .filter(Boolean)
    .join('_')
    .replaceAll(/[^\w]/g, '_')
    .replaceAll(/_+/g, '_')
    .replaceAll(/^_|_$/g, '');

  const baseCode = (route.code || '').trim();
  if (!extraParts) {
    return baseCode;
  }

  const suffix = `_${extraParts}`;
  if (baseCode.endsWith(suffix)) {
    return baseCode;
  }
  return `${baseCode}${suffix}`.slice(0, 225);
}

function fixDuplicateCodes() {
  const selectedRoutes = props.routes.filter(
    (r) => r.selected && !r.alreadyAdded,
  );
  const codeMap = new Map<string, RouteItem[]>();

  selectedRoutes.forEach((route) => {
    const code = route.code?.trim();
    if (code) {
      if (!codeMap.has(code)) {
        codeMap.set(code, []);
      }
      codeMap.get(code)!.push(route);
    }
  });

  let fixedCount = 0;
  codeMap.forEach((routes) => {
    if (routes.length > 1) {
      routes.forEach((route) => {
        const extendedCode = generateExtendedCode(route);
        if (extendedCode !== route.code) {
          route.code = extendedCode;
          fixedCount++;
        }
      });
    }
  });

  selectedRoutes.forEach((route) => {
    const code = route.code?.trim();
    if (code && existingCodeSet.value.has(code)) {
      const extendedCode = generateExtendedCode(route);
      if (extendedCode !== route.code) {
        route.code = extendedCode;
        fixedCount++;
      }
    }
  });

  if (fixedCount > 0) {
    emit('update:routes', [...props.routes]);
  }

  return fixedCount;
}

function checkDuplicates(): { hasError: boolean; message: string } {
  const selectedRoutes = props.routes.filter(
    (r) => r.selected && !r.alreadyAdded,
  );

  if (selectedRoutes.length === 0) {
    return {
      hasError: true,
      message: $t('permission.selectUnaddedRoute'),
    };
  }

  const emptyNames = selectedRoutes.filter((route) => !route.name?.trim());
  const emptyCodes = selectedRoutes.filter((route) => !route.code?.trim());
  if (emptyNames.length > 0 || emptyCodes.length > 0) {
    const messages: string[] = [];
    if (emptyNames.length > 0) {
      messages.push($t('permission.validationErrors.nameRequired'));
    }
    if (emptyCodes.length > 0) {
      messages.push($t('permission.validationErrors.codeRequired'));
    }
    return { hasError: true, message: messages.join('; ') };
  }

  const duplicateNameList = [...duplicateNames.value];
  const duplicateCodeList = [...duplicateCodes.value];
  const takenCodes = [
    ...new Set(
      selectedRoutes
        .map((route) => route.code?.trim())
        .filter(
          (code): code is string => !!code && existingCodeSet.value.has(code),
        ),
    ),
  ];

  const messages: string[] = [];
  if (duplicateNameList.length > 0) {
    messages.push(
      $t('permission.duplicateNameInSelection', {
        names: duplicateNameList.join(', '),
      }),
    );
  }
  if (duplicateCodeList.length > 0) {
    messages.push(
      $t('permission.duplicateCodeCannotFix', {
        codes: duplicateCodeList.join(', '),
      }),
    );
  }
  if (takenCodes.length > 0) {
    messages.push(
      $t('permission.codeAlreadyExistsInMenu', {
        codes: takenCodes.join(', '),
      }),
    );
  }

  if (messages.length > 0) {
    return { hasError: true, message: messages.join('; ') };
  }

  return { hasError: false, message: '' };
}

defineExpose({
  checkDuplicates,
});

function getMethodTagType(
  method: string,
): 'danger' | 'info' | 'success' | 'warning' {
  const typeMap: Record<string, 'danger' | 'info' | 'success' | 'warning'> = {
    GET: 'info',
    POST: 'success',
    PUT: 'warning',
    DELETE: 'danger',
    PATCH: 'warning',
  };
  return typeMap[method.toUpperCase()] || 'info';
}

function toggleSelect(route: RouteItem) {
  if (route.alreadyAdded) {
    return;
  }

  route.selected = !route.selected;

  if (route.selected) {
    fixDuplicateCodes();
  }

  emit('update:routes', [...props.routes]);
}

function toggleSelectAll() {
  const shouldSelect = !allFilteredSelected.value;
  selectableFilteredRoutes.value.forEach((route) => {
    route.selected = shouldSelect;
  });

  if (shouldSelect) {
    fixDuplicateCodes();
  }

  emit('update:routes', [...props.routes]);
}
</script>


<template>
  <div class="route-selector">
    <!-- 卡片容器 -->
    <ElCard class="routes-card" shadow="never">
      <!-- 卡片头部 -->
      <template #header>
        <div class="card-header">
          <!-- 左侧：搜索框 -->
          <div class="search-box">
            <div class="segment-selects">
              <div
                v-for="(_, index) in segmentValues"
                :key="index"
                class="segment-item"
              >
                <ElSelect
                  v-model="segmentValues[index]"
                  :placeholder="$t('permission.selectPathSegment')"
                  clearable
                  filterable
                  class="segment-select"
                >
                  <ElOption
                    v-for="option in getSegmentOptions(index)"
                    :key="option"
                    :label="option"
                    :value="option"
                  />
                </ElSelect>

                <!-- 最后一个 select 后添加加号按钮 -->
                <ElButton
                  v-if="index === segmentValues.length - 1"
                  type="primary"
                  link
                  size="small"
                  @click="segmentValues.push(null)"
                  class="add-segment-btn"
                >
                  +
                </ElButton>
              </div>
            </div>
          </div>

          <!-- 右侧：统计和全选 -->
          <div class="toolbar">
            <ElSwitch
              v-model="hideAlreadyAdded"
              :disabled="alreadyAddedCount === 0"
              size="small"
            />
            <span class="hide-added-label">
              {{ $t('permission.hideAlreadyAdded') }}
            </span>
            <span class="stats">
              {{
                $t('permission.routeListStats', {
                  total: pathFilteredRoutes.length,
                  added: alreadyAddedCount,
                  selected: selectedCount,
                })
              }}
            </span>
            <ElButton
              type="primary"
              link
              size="small"
              :disabled="selectableFilteredRoutes.length === 0"
              @click="toggleSelectAll"
            >
              {{
                allFilteredSelected
                  ? $t('permission.unselectAll')
                  : $t('permission.selectAll')
              }}
            </ElButton>
          </div>
        </div>
      </template>

      <!-- 卡片内容：路由列表 -->
      <ElScrollbar class="routes-list">
        <!-- 加载中 - 骨架屏 -->
        <div v-if="loading" class="routes-container">
          <ElSkeleton :loading="true" animated :throttle="0">
            <template #template>
              <div v-for="i in 8" :key="i" class="skeleton-item">
                <div class="skeleton-checkbox">
                  <ElSkeletonItem
                    variant="circle"
                    style="width: 16px; height: 16px"
                  />
                </div>
                <div class="skeleton-content">
                  <div class="skeleton-header">
                    <ElSkeletonItem
                      variant="text"
                      style="width: 50px; height: 22px; border-radius: 4px"
                    />
                    <ElSkeletonItem
                      variant="text"
                      :style="{
                        width: `${150 + Math.random() * 100}px`,
                        height: '16px',
                      }"
                    />
                    <ElSkeletonItem
                      variant="text"
                      :style="{
                        width: `${80 + Math.random() * 60}px`,
                        height: '14px',
                      }"
                    />
                  </div>
                  <div class="skeleton-fields">
                    <ElSkeletonItem
                      variant="text"
                      style="width: 100%; height: 32px; border-radius: 4px"
                    />
                    <ElSkeletonItem
                      variant="text"
                      style="width: 100%; height: 32px; border-radius: 4px"
                    />
                  </div>
                </div>
              </div>
            </template>
          </ElSkeleton>
        </div>

        <div v-else-if="filteredRoutes.length === 0" class="empty-state">
          <p>{{ $t('permission.noRoutes') }}</p>
        </div>

        <div v-else class="routes-container">
          <div
            v-for="route in filteredRoutes"
            :key="`${route.path}-${route.method}`"
            class="route-item"
            :class="{
              selected: route.selected,
              'already-added': route.alreadyAdded,
            }"
          >
            <!-- 复选框 -->
            <div class="route-checkbox">
              <ElCheckbox
                :model-value="route.selected"
                :disabled="route.alreadyAdded"
                @change="toggleSelect(route)"
              />
            </div>

            <!-- 路由信息 -->
            <div class="route-info">
              <!-- 方法和路径 -->
              <div class="route-header">
                <ElTag
                  :type="getMethodTagType(route.method)"
                  class="method-tag"
                >
                  {{ route.method }}
                </ElTag>

                <span class="route-path">{{ route.path }}</span>
                <!-- 描述 -->
                <span v-if="route.summary" class="route-summary">
                  {{ route.summary }}
                </span>
              </div>

              <!-- 编辑字段 -->
              <div class="route-fields">
                <div class="field-group">
                  <label>{{ $t('permission.permissionName') }}</label>
                  <ElInput
                    v-model="route.name"
                    :placeholder="$t('permission.permissionName')"
                    size="small"
                    :disabled="route.alreadyAdded"
                    :class="{
                      'is-error':
                        route.selected &&
                        !route.alreadyAdded &&
                        isNameDuplicate(route),
                    }"
                  />
                  <span
                    v-if="
                      route.selected &&
                      !route.alreadyAdded &&
                      isNameDuplicate(route)
                    "
                    class="error-text"
                  >
                    {{ $t('permission.nameDuplicate') }}
                  </span>
                </div>
                <div class="field-group">
                  <label>{{ $t('permission.permissionCode') }}</label>
                  <ElInput
                    v-model="route.code"
                    :placeholder="$t('permission.permissionCode')"
                    size="small"
                    :disabled="route.alreadyAdded"
                    :class="{
                      'is-error':
                        route.selected &&
                        !route.alreadyAdded &&
                        (isCodeDuplicate(route) || isCodeTaken(route)),
                    }"
                  />
                  <span
                    v-if="
                      route.selected &&
                      !route.alreadyAdded &&
                      isCodeDuplicate(route)
                    "
                    class="error-text"
                  >
                    {{ $t('permission.codeDuplicate') }}
                  </span>
                  <span
                    v-else-if="
                      route.selected &&
                      !route.alreadyAdded &&
                      isCodeTaken(route)
                    "
                    class="error-text"
                  >
                    {{ $t('permission.codeExists') }}
                  </span>
                </div>
              </div>
            </div>

            <div v-if="route.alreadyAdded" class="route-added-badge">
              <ElTag type="success" effect="dark" class="added-tag">
                <span class="added-tag-inner">
                  <CircleCheck class="h-3.5 w-3.5" />
                  {{ $t('permission.alreadyAdded') }}
                </span>
              </ElTag>
            </div>
          </div>
        </div>
      </ElScrollbar>
    </ElCard>
  </div>
</template>

<style scoped lang="scss">
.route-selector {
  display: flex;
  flex-direction: column;
  height: 100%;

  .routes-card {
    display: flex;
    flex-direction: column;
    height: 100%;

    :deep(.el-card__header) {
      flex-shrink: 0;
      padding: 12px 16px;
      border-bottom: 1px solid hsl(var(--border));
    }

    :deep(.el-card__body) {
      display: flex;
      flex: 1;
      flex-direction: column;
      padding: 0;
      overflow: hidden;
    }

    .card-header {
      display: flex;
      flex-wrap: wrap;
      gap: 16px;
      align-items: center;
      justify-content: space-between;

      .search-box {
        flex: 1;

        .segment-selects {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          align-items: center;

          .segment-item {
            display: flex;
            gap: 4px;
            align-items: center;

            .segment-select {
              flex-shrink: 0;
              width: 120px;

              :deep(.el-input__wrapper) {
                border-radius: 6px;
                box-shadow: 0 1px 2px hsl(var(--foreground) / 5%);
              }
            }

            .add-segment-btn {
              padding: 0 8px;
              font-size: 16px;
              line-height: 1;
            }
          }
        }
      }

      .toolbar {
        display: flex;
        flex-shrink: 0;
        gap: 12px;
        align-items: center;
        font-size: 13px;
        white-space: nowrap;

        .stats {
          color: hsl(var(--foreground) / 65%);
        }

        .hide-added-label {
          font-size: 13px;
          color: hsl(var(--foreground) / 65%);
        }
      }
    }
  }

  .routes-list {
    flex: 1;
    min-height: 0;
    background-color: hsl(var(--background));

    :deep(.el-scrollbar__wrap) {
      padding: 0;
    }

    :deep(.el-scrollbar__view) {
      display: flex;
      flex-direction: column;
    }

    .skeleton-item {
      display: grid;
      grid-template-columns: auto 1fr;
      gap: 12px;
      align-items: start;
      padding: 12px;
      background-color: hsl(var(--background) / 50%);
      border: 1px solid hsl(var(--border));
      border-radius: 6px;

      .skeleton-checkbox {
        padding-top: 2px;
      }

      .skeleton-content {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 8px;
        min-width: 0;

        .skeleton-header {
          display: flex;
          grid-column: 1 / -1;
          gap: 8px;
          align-items: center;
        }

        .skeleton-fields {
          display: grid;
          grid-template-columns: 1fr 1fr;
          grid-column: 1 / -1;
          gap: 8px;
        }
      }
    }

    .empty-state {
      display: flex;
      align-items: center;
      justify-content: center;
      height: 200px;

      p {
        font-size: 14px;
        color: hsl(var(--foreground) / 65%);
      }
    }

    .routes-container {
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 8px;
    }
  }

  .route-item {
    display: grid;
    grid-template-columns: auto 1fr auto;
    gap: 12px;
    align-items: start;
    padding: 12px;
    background-color: hsl(var(--background) / 50%);
    border: 1px solid hsl(var(--border));
    border-radius: 6px;
    transition: all 0.2s ease;

    &:hover {
      background-color: hsl(var(--background) / 80%);
      border-color: hsl(var(--border) / 80%);
    }

    &.selected {
      background-color: hsl(var(--primary) / 5%);
      border-color: hsl(var(--primary));
      box-shadow: 0 0 0 2px hsl(var(--primary) / 10%);
    }

    &.already-added {
      cursor: default;
      background-color: var(--el-color-success-light-9);
      border-color: var(--el-color-success-light-5);

      &:hover {
        background-color: var(--el-color-success-light-9);
        border-color: var(--el-color-success-light-5);
      }
    }

    .route-checkbox {
      display: flex;
      flex-shrink: 0;
      align-items: flex-start;
      padding-top: 2px;
      cursor: pointer;

      :deep(.el-checkbox) {
        margin-right: 0;
      }
    }

    .route-added-badge {
      display: flex;
      flex-shrink: 0;
      align-items: center;
      align-self: center;
      padding-right: 4px;

      .added-tag {
        font-weight: 600;
        letter-spacing: 0.02em;
      }

      .added-tag-inner {
        display: inline-flex;
        gap: 4px;
        align-items: center;
      }
    }

    .route-info {
      display: grid;
      flex: 1;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      min-width: 0;

      .route-header {
        display: flex;
        grid-column: 1 / -1;
        gap: 8px;
        align-items: center;

        .method-tag {
          flex-shrink: 0;
        }

        .route-path {
          font-family: Monaco, Menlo, 'Ubuntu Mono', monospace;
          font-size: 13px;
          color: hsl(var(--foreground));
          word-break: break-all;
        }

        .route-summary {
          font-size: 12px;
          line-height: 1.4;
          color: hsl(var(--foreground) / 65%);
        }
      }

      .route-fields {
        display: grid;
        grid-template-columns: 1fr 1fr;
        grid-column: 1 / -1;
        gap: 8px;

        .field-group {
          display: flex;
          flex-direction: column;
          gap: 4px;

          label {
            font-size: 11px;
            font-weight: 500;
            color: hsl(var(--foreground) / 65%);
          }

          .error-text {
            margin-top: 2px;
            font-size: 11px;
            color: var(--el-color-danger);
          }

          :deep(.el-input__wrapper) {
            border-radius: 4px;
          }

          :deep(.is-error .el-input__wrapper) {
            border-color: var(--el-color-danger);
            box-shadow: 0 0 0 1px var(--el-color-danger-light-7);
          }

          :deep(.is-error .el-input__wrapper:hover) {
            border-color: var(--el-color-danger);
          }

          :deep(.is-error .el-input__wrapper.is-focus) {
            border-color: var(--el-color-danger);
            box-shadow: 0 0 0 1px var(--el-color-danger-light-7);
          }
        }
      }
    }
  }
}
</style>
