<!-- eslint-disable vue/no-unused-vars -->
<script lang="ts" setup>
import type { ApplicationListItem } from '#/api/core/application';
import type { Role } from '#/api/core/role';

import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  provide,
  ref,
  watch,
} from 'vue';

import { Search } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCard,
  ElEmpty,
  ElInput,
  ElMessage,
  ElScrollbar,
  ElSkeleton,
  ElSkeletonItem,
} from 'element-plus';

import { getApplicationListApi } from '#/api/core/application';
import {
  getRoleAllPermissionsApi,
  getRoleMenusApi,
  updateRoleMenusPermissionsApi,
} from '#/api/core/role';
import { useAppContextStore } from '#/store/app-context';

import FieldPermissionConfig from './field-permission-config.vue';
import RenderMenuTree from './render-menu-tree.vue';
import ResourceScopeConfig from './resource-scope-config.vue';

const props = defineProps<Props>();

const emit = defineEmits<{
  success: [];
}>();

const appContextStore = useAppContextStore();

interface MenuNode {
  id: string;
  name: string;
  label?: string;
  parent_id?: string;
  application_id?: string;
  is_system?: boolean;
  permission_count?: number;
  children?: Array<MenuNode | PermissionNode>;
}

interface PermissionNode {
  id: string;
  name: string;
  label?: string;
  code?: string;
  menu_id?: string;
  api_path?: string;
  http_method?: number;
  http_method_display?: string;
  permission_type?: number;
  permission_type_display?: string;
  checked?: boolean;
}

interface Props {
  role?: Role;
}

const currentStep = ref(0);

const steps = [
  { title: $t('role.permissions.steps.menuApi'), index: 1 },
  { title: $t('role.permissions.steps.fieldData'), index: 2 },
];

const loading = ref(false);
const saving = ref(false);
const allTreeData = ref<MenuNode[]>([]);

/**
 * 子树是否包含指定应用的菜单
 */
function isMenuNode(
  node: MenuNode | PermissionNode,
): node is MenuNode {
  return !('permission_type' in node);
}

function subtreeHasAppMenu(node: MenuNode, appId: string): boolean {
  if (node.application_id === appId) {
    return true;
  }
  return (node.children || []).some(
    (child) => isMenuNode(child) && subtreeHasAppMenu(child, appId),
  );
}

/**
 * 根据选中的应用过滤菜单树（前端过滤）
 * 保留应用菜单，以及作为应用菜单祖先的系统脚手架目录
 */
function filterTreeByApp(nodes: MenuNode[], appId?: string): MenuNode[] {
  if (!appId) return nodes;
  return nodes
    .filter(
      (node) =>
        node.application_id === appId ||
        (!!node.is_system && subtreeHasAppMenu(node, appId)),
    )
    .map((node) => ({
      ...node,
      children: node.children
        ? filterTreeByApp(
            (node.children as Array<MenuNode | PermissionNode>).filter(
              isMenuNode,
            ),
            appId,
          )
        : [],
    }));
}

const treeData = computed(() =>
  filterTreeByApp(allTreeData.value, selectedAppId.value),
);

const menuSearchKeyword = ref('');
const apiSearchKeyword = ref('');

function getMenuDisplayName(menu: MenuNode): string {
  return menu.label ? $t(menu.label) : menu.name;
}

function filterTreeByKeyword(nodes: MenuNode[], keyword: string): MenuNode[] {
  const query = keyword.trim().toLowerCase();
  if (!query) return nodes;

  const result: MenuNode[] = [];
  for (const node of nodes) {
    const childMenus = (node.children || []).filter(isMenuNode);
    const selfMatch = getMenuDisplayName(node).toLowerCase().includes(query);
    if (selfMatch) {
      result.push({ ...node, children: childMenus });
      continue;
    }
    const matchedChildren = filterTreeByKeyword(childMenus, keyword);
    if (matchedChildren.length > 0) {
      result.push({ ...node, children: matchedChildren });
    }
  }
  return result;
}

const filteredTreeData = computed(() =>
  filterTreeByKeyword(treeData.value, menuSearchKeyword.value),
);

const selectedMenuIds = ref<Set<string>>(new Set());
const selectedPermissions = ref<Set<string>>(new Set());
const expandedMenuIds = ref<Set<string>>(new Set());
const selectedMenuId = ref<string>();
const menuPermissionsCache = ref<Record<string, PermissionNode[]>>({});

// 应用列表
const appList = ref<ApplicationListItem[]>([]);
const selectedAppId = ref<string | undefined>(undefined);
const loadingApps = ref(false);

const resourceScopeConfigRef = ref<InstanceType<typeof ResourceScopeConfig>>();
const layoutContainerRef = ref<HTMLElement | null>(null);
const scrollAreaHeight = ref(400);
const menuScrollHeight = computed(() =>
  Math.max(scrollAreaHeight.value - 56, 240),
);

function updateScrollAreaHeight() {
  nextTick(() => {
    if (!layoutContainerRef.value) return;
    const rect = layoutContainerRef.value.getBoundingClientRect();
    const padding = 60; // 预留底部空间
    const availableHeight = window.innerHeight - rect.top - padding;
    scrollAreaHeight.value = Math.max(Math.floor(availableHeight), 240);
  });
}

/**
 * 加载应用列表
 */
async function loadApps() {
  try {
    loadingApps.value = true;
    const res = await getApplicationListApi({ pageSize: 100 });
    appList.value = res.items || [];
  } catch (error) {
    console.error($t('role.permissions.loadAppsFailed'), error);
    ElMessage.error($t('role.permissions.loadAppsFailed'));
  } finally {
    loadingApps.value = false;
  }
}

onMounted(() => {
  updateScrollAreaHeight();
  window.addEventListener('resize', updateScrollAreaHeight);
  loadApps();
});

onBeforeUnmount(() => {
  window.removeEventListener('resize', updateScrollAreaHeight);
});

// 权限类型映射
function getPermissionTypeName(type: number): string {
  const typeMap: Record<number, string> = {
    0: $t('role.permissions.types.button'),
    1: $t('role.permissions.types.api'),
    2: $t('role.permissions.types.data'),
    3: $t('role.permissions.types.other'),
  };
  return typeMap[type] || '';
}

/**
 * 计算菜单总数
 */
const totalMenuCount = computed(() => {
  let count = 0;
  function countMenus(nodes: Array<MenuNode | PermissionNode> | undefined) {
    if (!nodes) return;
    nodes.forEach((node) => {
      if (!('code' in node)) {
        count++;
        if ((node as MenuNode).children) {
          countMenus((node as MenuNode).children);
        }
      }
    });
  }
  countMenus(treeData.value);
  return count;
});

/**
 * 当前应用下可见的菜单 ID
 */
const visibleMenuIds = computed(() => {
  const ids = new Set<string>();
  function collect(nodes: Array<MenuNode | PermissionNode> | undefined) {
    if (!nodes) return;
    nodes.forEach((node) => {
      if (!('code' in node)) {
        const menu = node as MenuNode;
        ids.add(menu.id);
        collect(menu.children);
      }
    });
  }
  collect(treeData.value);
  return ids;
});

const menuNameMap = computed(() => {
  const map = new Map<string, string>();
  function collect(nodes: Array<MenuNode | PermissionNode> | undefined) {
    if (!nodes) return;
    nodes.forEach((node) => {
      if (!('code' in node)) {
        const menu = node as MenuNode;
        map.set(menu.id, menu.label ? $t(menu.label) : menu.name);
        collect(menu.children);
      }
    });
  }
  collect(allTreeData.value);
  return map;
});

/**
 * 当前展示的权限：未选菜单显示全部（按当前应用过滤），选中菜单后只显示该菜单
 */
const currentMenuPermissions = computed(() => {
  const grouped: Record<number, PermissionNode[]> = {
    0: [],
    1: [],
    2: [],
    3: [],
  };

  const source = selectedMenuId.value
    ? menuPermissionsCache.value[selectedMenuId.value] || []
    : Object.entries(menuPermissionsCache.value).flatMap(([menuId, perms]) =>
        visibleMenuIds.value.has(menuId) ? perms : [],
      );

  const keyword = apiSearchKeyword.value.trim().toLowerCase();

  source.forEach((perm) => {
    if (keyword) {
      const haystack = [
        perm.label,
        perm.name,
        perm.code,
        perm.api_path,
        perm.http_method_display,
        perm.menu_id ? menuNameMap.value.get(perm.menu_id) : '',
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();
      if (!haystack.includes(keyword)) return;
    }
    const type = perm.permission_type ?? 3;
    if (grouped[type]) {
      grouped[type].push(perm);
    }
  });

  return grouped;
});

/**
 * 加载菜单列表（不包含权限）
 */
async function loadMenuTree() {
  if (!props.role?.id) return;

  try {
    loading.value = true;
    // 始终加载全部菜单，前端按应用过滤
    const [data, permData] = await Promise.all([
      getRoleMenusApi(props.role.id),
      getRoleAllPermissionsApi(props.role.id),
    ]);

    // 使用后端返回的菜单树结构
    allTreeData.value = data.menu_tree || [];

    // 初始化已选菜单
    const selectedMenuIdsList = data.selected_menu_ids || [];
    selectedMenuIds.value = new Set(selectedMenuIdsList);

    const cache: Record<string, PermissionNode[]> = {};
    selectedPermissions.value.clear();
    (permData.permissions || []).forEach((perm: PermissionNode) => {
      if (!perm.menu_id) return;
      if (!cache[perm.menu_id]) {
        cache[perm.menu_id] = [];
      }
      cache[perm.menu_id].push(perm);
      if (perm.checked) {
        selectedPermissions.value.add(perm.id);
      }
    });
    menuPermissionsCache.value = cache;
    selectedMenuId.value = undefined;

    // 默认展开全部菜单
    expandAllMenus();
  } catch (error) {
    console.error($t('role.permissions.loadMenuFailed'), error);
    ElMessage.error($t('role.permissions.loadMenuFailed'));
  } finally {
    loading.value = false;
    updateScrollAreaHeight();
  }
}

/**
 * 选择菜单（用于筛选右侧 API；再次点击取消筛选，恢复显示全部）
 */
function selectMenu(menuId: string) {
  selectedMenuId.value =
    selectedMenuId.value === menuId ? undefined : menuId;
  updateScrollAreaHeight();
}

/**
 * 递归获取菜单的所有子孙菜单ID
 */
function getDescendantMenuIds(menuId: string): string[] {
  const ids: string[] = [];

  function findAndCollect(nodes: Array<MenuNode | PermissionNode> | undefined) {
    if (!nodes) return;
    nodes.forEach((node) => {
      if (!('code' in node)) {
        const menu = node as MenuNode;
        if (menu.id === menuId) {
          // 找到目标菜单，收集所有子孙菜单
          collectDescendants(menu.children);
        } else {
          // 继续查找
          findAndCollect(menu.children);
        }
      }
    });
  }

  function collectDescendants(
    nodes: Array<MenuNode | PermissionNode> | undefined,
  ) {
    if (!nodes) return;
    nodes.forEach((node) => {
      if (!('code' in node)) {
        const menu = node as MenuNode;
        ids.push(menu.id);
        collectDescendants(menu.children);
      }
    });
  }

  findAndCollect(treeData.value);
  return ids;
}

/**
 * 递归查找菜单的父级菜单ID
 */
function getAncestorMenuIds(menuId: string): string[] {
  const ancestors: string[] = [];

  function findParent(
    nodes: Array<MenuNode | PermissionNode> | undefined,
    targetId: string,
    parentId?: string,
  ): boolean {
    if (!nodes) return false;

    for (const node of nodes) {
      if (!('code' in node)) {
        const menu = node as MenuNode;
        if (menu.id === targetId) {
          if (parentId) {
            ancestors.push(parentId);
            // 继续向上查找
            findParent(treeData.value, parentId);
          }
          return true;
        }
        if (findParent(menu.children, targetId, menu.id)) {
          return true;
        }
      }
    }
    return false;
  }

  findParent(treeData.value, menuId);
  return ancestors;
}

/**
 * 检查菜单是否有任何子节点被选中
 */
function hasSelectedDescendants(menuId: string): boolean {
  const descendants = getDescendantMenuIds(menuId);
  return descendants.some((id) => selectedMenuIds.value.has(id));
}

/**
 * 切换菜单选中状态（级联选择）。菜单与 API 权限相互独立，勾选/取消菜单不影响已选权限。
 */
function toggleMenu(menuId: string) {
  if (selectedMenuIds.value.has(menuId)) {
    // 取消选中：取消该菜单及其所有子孙菜单
    selectedMenuIds.value.delete(menuId);
    const descendants = getDescendantMenuIds(menuId);
    descendants.forEach((id) => selectedMenuIds.value.delete(id));

    // 检查父级菜单是否还应该保持选中
    const ancestors = getAncestorMenuIds(menuId);
    ancestors.forEach((ancestorId) => {
      // 如果父级菜单没有任何子节点被选中，则取消选中父级
      if (!hasSelectedDescendants(ancestorId)) {
        selectedMenuIds.value.delete(ancestorId);
      }
    });
  } else {
    // 选中：选中该菜单及其所有子孙菜单和所有父级菜单
    selectedMenuIds.value.add(menuId);
    const descendants = getDescendantMenuIds(menuId);
    descendants.forEach((id) => selectedMenuIds.value.add(id));

    // 自动选中所有父级菜单
    const ancestors = getAncestorMenuIds(menuId);
    ancestors.forEach((id) => selectedMenuIds.value.add(id));
  }
  updateScrollAreaHeight();
}

/**
 * 切换菜单展开/折叠
 */
function toggleMenuExpanded(menuId: string) {
  if (expandedMenuIds.value.has(menuId)) {
    expandedMenuIds.value.delete(menuId);
  } else {
    expandedMenuIds.value.add(menuId);
  }
  updateScrollAreaHeight();
}

/**
 * 切换权限选中状态
 */
function togglePermission(permissionId: string) {
  if (selectedPermissions.value.has(permissionId)) {
    selectedPermissions.value.delete(permissionId);
  } else {
    selectedPermissions.value.add(permissionId);
  }
}

function formatPermissionApi(permission: PermissionNode): string {
  return [permission.http_method_display, permission.api_path]
    .filter(Boolean)
    .join(' ');
}

function getPermissionMenuName(permission: PermissionNode): string {
  if (!permission.menu_id) return '';
  return menuNameMap.value.get(permission.menu_id) || '';
}

const currentApiFilterLabel = computed(() => {
  if (!selectedMenuId.value) {
    return $t('role.permissions.allApis');
  }
  return menuNameMap.value.get(selectedMenuId.value) || '';
});

/**
 * 全选所有菜单
 */
function selectAllMenus() {
  function collectMenus(nodes: Array<MenuNode | PermissionNode> | undefined) {
    if (!nodes) return;
    nodes.forEach((node) => {
      if (!('code' in node)) {
        // 这是菜单项
        selectedMenuIds.value.add(node.id);
        if ((node as MenuNode).children) {
          collectMenus((node as MenuNode).children);
        }
      }
    });
  }
  collectMenus(filteredTreeData.value);
}

/**
 * 取消当前视图（应用过滤后）下的所有菜单选中
 */
function unselectAllMenus() {
  function collectMenus(nodes: Array<MenuNode | PermissionNode> | undefined) {
    if (!nodes) return;
    nodes.forEach((node) => {
      if (!('code' in node)) {
        const menu = node as MenuNode;
        selectedMenuIds.value.delete(menu.id);
        if (menu.children) {
          collectMenus(menu.children);
        }
      }
    });
  }
  collectMenus(filteredTreeData.value);
}

/**
 * 收集本次需要提交权限变更的菜单 ID
 */
function collectLoadedMenuIds(): string[] {
  return Object.keys(menuPermissionsCache.value);
}

/**
 * 收集已加载菜单下用户选中的权限 ID（仅提交已加载菜单的权限变更）
 */
function collectLoadedPermissionIds(): string[] {
  return Object.keys(menuPermissionsCache.value).flatMap((menuId) =>
    (menuPermissionsCache.value[menuId] || [])
      .filter((perm) => selectedPermissions.value.has(perm.id))
      .map((perm) => perm.id),
  );
}

/**
 * 全选指定类型的权限
 */
function selectPermissionsByType(type: number) {
  const permissions = currentMenuPermissions.value[type] || [];
  permissions.forEach((perm) => {
    selectedPermissions.value.add(perm.id);
  });
}

/**
 * 反选指定类型的权限
 */
function unselectPermissionsByType(type: number) {
  const permissions = currentMenuPermissions.value[type] || [];
  permissions.forEach((perm) => {
    selectedPermissions.value.delete(perm.id);
  });
}

/**
 * 展开所有菜单
 */
function expandAllMenus() {
  function expandAll(nodes: Array<MenuNode | PermissionNode> | undefined) {
    if (!nodes) return;
    nodes.forEach((node) => {
      if (!('code' in node)) {
        // 这是菜单项
        expandedMenuIds.value.add(node.id);
        if ((node as MenuNode).children) {
          expandAll((node as MenuNode).children);
        }
      }
    });
  }
  expandAll(treeData.value);
}

/**
 * 保存菜单和权限选择
 */
async function saveSelection() {
  if (!props.role?.id) {
    ElMessage.warning($t('role.permissions.noRoleSelected'));
    return;
  }

  // if (selectedMenuIds.value.size === 0) {
  //   ElMessage.warning('请至少选择一个菜单');
  //   return;
  // }

  try {
    saving.value = true;
    const menuIds = [...selectedMenuIds.value];
    const loadedMenuIds = collectLoadedMenuIds();
    const permissionIds = collectLoadedPermissionIds();

    await updateRoleMenusPermissionsApi(props.role.id, {
      menu_ids: menuIds,
      permission_ids: permissionIds,
      loaded_menu_ids: loadedMenuIds,
    });

    ElMessage.success($t('role.permissions.saveSuccess'));
    emit('success');
  } catch (error) {
    console.error($t('role.permissions.saveFailed'), error);
    ElMessage.error($t('role.permissions.saveFailed'));
  } finally {
    saving.value = false;
  }
}

/**
 * 统一保存（根据当前步骤调用对应接口）
 */
async function handleSave() {
  await (currentStep.value === 0
    ? saveSelection()
    : resourceScopeConfigRef.value?.save());
}

// 切换应用时清空菜单选中和权限状态
watch(
  () => selectedAppId.value,
  () => {
    selectedMenuId.value = undefined;
    expandAllMenus();
  },
);

watch(
  () => props.role?.id,
  () => {
    currentStep.value = 0;
    if (props.role?.id) {
      expandedMenuIds.value.clear();
      selectedMenuId.value = undefined;
      menuSearchKeyword.value = '';
      apiSearchKeyword.value = '';
      loadMenuTree();
    } else {
      allTreeData.value = [];
      selectedMenuIds.value.clear();
      selectedPermissions.value.clear();
      expandedMenuIds.value.clear();
      selectedMenuId.value = undefined;
      menuSearchKeyword.value = '';
      apiSearchKeyword.value = '';
    }
    updateScrollAreaHeight();
  },
);

// 提供给递归组件使用
provide('toggleMenu', toggleMenu);
provide('selectMenu', selectMenu);
provide('toggleMenuExpanded', toggleMenuExpanded);
provide('togglePermission', togglePermission);
provide('selectedMenuIds', selectedMenuIds);
provide('selectedMenuId', selectedMenuId);
provide('selectedPermissions', selectedPermissions);
provide('expandedMenuIds', expandedMenuIds);
</script>

<template>
  <ElCard
    class="h-full"
    :class="[role ? 'flex flex-col' : 'empty-state-card']"
    shadow="never"
    style="border: none"
    :body-style="!role ? { height: '100%', padding: 0 } : { padding: '6px' }"
  >
    <!-- 未选择角色时显示空状态 -->
    <div v-if="!role" class="flex h-full w-full items-center justify-center">
      <ElEmpty :description="$t('role.permissions.selectRoleFirst')" />
    </div>

    <!-- 角色信息 -->
    <template v-if="role" #header>
      <div class="flex w-full items-center justify-between">
        <div class="flex items-center gap-4">
          <span class="text-base font-medium"> {{ role.name }}</span>
          <span class="text-sm text-gray-500"> </span>
        </div>

        <!-- 步骤条 -->
        <div class="flex items-center">
          <template v-for="(step, index) in steps" :key="index">
            <div
              class="flex cursor-pointer items-center px-4 py-1"
              @click="currentStep = index"
            >
              <div
                class="flex items-center justify-center rounded-full border px-3 py-1 text-sm transition-all"
                :class="[
                  index === currentStep
                    ? 'border-primary text-primary bg-primary/10 font-medium'
                    : 'border-border text-muted-foreground bg-transparent',
                ]"
              >
                <span
                  class="mr-2 flex h-5 w-5 items-center justify-center rounded-full text-xs"
                  :class="
                    index === currentStep
                      ? 'bg-primary text-white'
                      : 'bg-muted text-muted-foreground'
                  "
                >
                  {{ step.index }}
                </span>
                {{ step.title }}
              </div>
            </div>
            <div
              v-if="index < steps.length - 1"
              class="bg-border h-[1px] w-8"
            ></div>
          </template>
        </div>

        <ElButton
          type="primary"
          :loading="saving"
          :disabled="!role"
          @click="handleSave"
        >
          {{ $t('role.permissions.save') }}
        </ElButton>
      </div>
    </template>

    <!-- 主要内容 -->
    <div v-if="role" class="flex flex-1 flex-col overflow-hidden">
      <!-- 加载状态 - 骨架屏 -->
      <div v-if="loading" class="flex-1 p-3">
        <div class="flex h-full gap-3">
          <!-- 左侧：菜单列表骨架 -->
          <div class="w-64 pr-3">
            <ElCard
              class="h-full border border-[var(--el-border-color)]"
              shadow="never"
            >
              <template #header>
                <div class="flex items-center justify-between">
                  <ElSkeleton :loading="true" animated :throttle="0">
                    <template #template>
                      <div class="flex items-center gap-2">
                        <ElSkeletonItem
                          variant="text"
                          style="width: 40px; height: 16px"
                        />
                        <ElSkeletonItem
                          variant="text"
                          style="width: 40px; height: 16px"
                        />
                      </div>
                    </template>
                  </ElSkeleton>
                  <ElSkeleton :loading="true" animated :throttle="0">
                    <template #template>
                      <div class="flex gap-1">
                        <ElSkeletonItem
                          variant="text"
                          style="width: 40px; height: 16px"
                        />
                        <ElSkeletonItem
                          variant="text"
                          style="width: 40px; height: 16px"
                        />
                      </div>
                    </template>
                  </ElSkeleton>
                </div>
              </template>
              <ElSkeleton :loading="true" animated :rows="10" :throttle="0">
                <template #template>
                  <div class="space-y-2">
                    <div
                      v-for="i in 10"
                      :key="i"
                      class="flex h-[42px] items-center gap-2"
                    >
                      <ElSkeletonItem
                        variant="text"
                        style="width: 16px; height: 16px; border-radius: 4px"
                      />
                      <ElSkeletonItem
                        variant="text"
                        style="width: 16px; height: 16px; border-radius: 4px"
                      />
                      <ElSkeletonItem
                        variant="text"
                        :style="{
                          width: `${50 + Math.random() * 40}%`,
                          height: '16px',
                        }"
                      />
                      <div class="flex-1"></div>
                      <!-- <ElSkeletonItem variant="text" style="width: 50px; height: 14px" /> -->
                    </div>
                  </div>
                </template>
              </ElSkeleton>
            </ElCard>
          </div>

          <!-- 右侧：4个权限卡片骨架 -->
          <div class="grid flex-1 grid-cols-4 gap-4">
            <ElCard
              v-for="i in 4"
              :key="i"
              class="border border-[var(--el-border-color)]"
              shadow="never"
            >
              <template #header>
                <ElSkeleton :loading="true" animated :throttle="0">
                  <template #template>
                    <div class="flex items-center justify-between">
                      <div class="flex items-center gap-2">
                        <ElSkeletonItem
                          variant="text"
                          style="width: 35px; height: 16px"
                        />
                        <ElSkeletonItem
                          variant="text"
                          style="width: 35px; height: 16px"
                        />
                      </div>
                      <div class="flex gap-1">
                        <ElSkeletonItem
                          variant="text"
                          style="width: 35px; height: 16px"
                        />
                        <ElSkeletonItem
                          variant="text"
                          style="width: 35px; height: 16px"
                        />
                      </div>
                    </div>
                  </template>
                </ElSkeleton>
              </template>
              <ElSkeleton :loading="true" animated :rows="8" :throttle="0">
                <template #template>
                  <div class="space-y-2">
                    <div
                      v-for="j in 8"
                      :key="j"
                      class="flex h-[36px] items-center gap-2"
                    >
                      <ElSkeletonItem
                        variant="text"
                        style="width: 14px; height: 14px; border-radius: 3px"
                      />
                      <ElSkeletonItem
                        variant="text"
                        :style="{
                          width: `${45 + Math.random() * 40}%`,
                          height: '14px',
                        }"
                      />
                    </div>
                  </div>
                </template>
              </ElSkeleton>
            </ElCard>
          </div>
        </div>
      </div>

      <div
        v-else-if="allTreeData.length === 0"
        class="flex flex-1 items-center justify-center"
      >
        <ElEmpty :description="$t('role.permissions.noPermissionData')" />
      </div>

      <!-- 步骤内容 -->
      <div v-else ref="layoutContainerRef" class="min-h-0 flex-1 p-3">
        <!-- 步骤1：菜单与API权限 -->
        <div v-show="currentStep === 0" class="flex h-full min-h-0">
          <!-- 应用列表（仅主应用模式显示） -->
          <div
            v-if="appContextStore.isMainApp"
            class="min-h-0 w-[250px] flex-shrink-0 pr-3"
          >
            <ElCard
              class="flex flex-col border border-[var(--el-border-color)]"
              shadow="never"
              :style="{ height: `${scrollAreaHeight}px` }"
              :body-style="{
                padding: '0',
                display: 'flex',
                flexDirection: 'column',
                flex: 1,
              }"
            >
              <template #header>
                <div class="flex items-center gap-2">
                  <span class="text-sm font-medium text-gray-600">{{
                    $t('role.permissions.appList')
                  }}</span>
                  <span class="text-xs text-gray-400">
                    ({{ appList.length }})
                  </span>
                </div>
              </template>
              <ElScrollbar :height="menuScrollHeight" class="p-3">
                <div class="space-y-0.5">
                  <!-- 全部应用 -->
                  <div
                    class="flex h-[42px] cursor-pointer items-center rounded-[6px] px-3 text-xs transition-colors"
                    :class="[
                      selectedAppId === undefined
                        ? 'bg-[var(--el-color-primary-light-9)] font-medium text-[var(--el-color-primary)]'
                        : 'hover:bg-[var(--el-fill-color-light)]',
                    ]"
                    @click="selectedAppId = undefined"
                  >
                    {{ $t('role.permissions.allApps') }}
                  </div>
                  <!-- 应用列表 -->
                  <div
                    v-for="app in appList"
                    :key="app.id"
                    class="flex h-[36px] cursor-pointer items-center rounded-[6px] px-3 text-xs transition-colors"
                    :class="[
                      selectedAppId === app.id
                        ? 'bg-[var(--el-color-primary-light-9)] font-medium text-[var(--el-color-primary)]'
                        : 'hover:bg-[var(--el-fill-color-light)]',
                    ]"
                    @click="selectedAppId = app.id"
                  >
                    <span class="truncate" :title="app.name">{{
                      app.name
                    }}</span>
                  </div>
                  <!-- 加载中 -->
                  <div
                    v-if="loadingApps"
                    class="flex h-20 items-center justify-center"
                  >
                    <span class="text-xs text-gray-400">{{
                      $t('role.permissions.loading')
                    }}</span>
                  </div>
                </div>
              </ElScrollbar>
            </ElCard>
          </div>

          <!-- 菜单树 -->
          <div class="min-h-0 w-[280px] flex-shrink-0 pr-3">
            <ElCard
              class="flex flex-col border border-[var(--el-border-color)]"
              shadow="never"
              :style="{ height: `${scrollAreaHeight}px` }"
              :body-style="{
                padding: '0',
                display: 'flex',
                flexDirection: 'column',
                height: '100%',
                minHeight: 0,
              }"
            >
              <template #header>
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <span class="text-sm font-medium text-gray-600">{{
                      $t('role.permissions.menuList')
                    }}</span>
                    <span class="text-xs text-gray-400">
                      ({{ selectedMenuIds.size }}/{{ totalMenuCount }})
                    </span>
                  </div>
                  <div class="flex flex-shrink-0 gap-1">
                    <ElButton
                      link
                      type="primary"
                      size="small"
                      @click="selectAllMenus"
                    >
                      {{ $t('role.permissions.selectAll') }}
                    </ElButton>
                    <ElButton
                      link
                      type="primary"
                      size="small"
                      @click="unselectAllMenus"
                    >
                      {{ $t('role.permissions.unselectAll') }}
                    </ElButton>
                  </div>
                </div>
              </template>
              <div class="px-3 pt-2">
                <ElInput
                  v-model="menuSearchKeyword"
                  clearable
                  size="small"
                  :prefix-icon="Search"
                  :placeholder="$t('role.permissions.searchMenu')"
                />
              </div>
              <div class="min-h-0 flex-1">
                <ElScrollbar height="100%">
                  <div class="space-y-0.5 p-3 pt-2">
                    <div
                      v-if="filteredTreeData.length === 0"
                      class="flex h-20 items-center justify-center"
                    >
                      <span
                        class="text-xs text-[var(--el-text-color-secondary)]"
                      >
                        {{ $t('role.permissions.noSearchResults') }}
                      </span>
                    </div>
                    <template v-else>
                      <template
                        v-for="menu in filteredTreeData"
                        :key="menu.id"
                      >
                        <RenderMenuTree :menu="menu" :level="0" />
                      </template>
                    </template>
                  </div>
                </ElScrollbar>
              </div>
            </ElCard>
          </div>

          <!-- 右侧：API 权限列表 -->
          <div class="flex min-h-0 min-w-0 flex-1 flex-col">
            <div class="flex flex-col gap-2 pb-2">
              <!-- 只显示 API 权限 -->
              <template v-for="type in [1]" :key="type">
                <ElCard
                  class="flex flex-col border border-[var(--el-border-color)]"
                  shadow="never"
                  :style="{ height: `${scrollAreaHeight}px` }"
                  :body-style="{
                    padding: '0',
                    display: 'flex',
                    flexDirection: 'column',
                    height: '100%',
                  }"
                >
                  <!-- 权限类型标题 -->
                  <template #header>
                    <div class="flex items-center justify-between gap-2">
                      <div class="flex min-w-0 items-center gap-2">
                        <span class="text-sm font-medium text-gray-600">
                          {{ getPermissionTypeName(type) }}
                        </span>
                        <span
                          class="truncate text-xs text-gray-400"
                          :title="currentApiFilterLabel"
                        >
                          {{ currentApiFilterLabel }}
                        </span>
                        <span class="flex-shrink-0 text-xs text-gray-400">
                          ({{
                            currentMenuPermissions[type]?.filter(
                              (p: PermissionNode) =>
                                selectedPermissions.has(p.id),
                            ).length || 0
                          }}/{{ currentMenuPermissions[type]?.length || 0 }})
                        </span>
                      </div>
                      <div class="flex flex-shrink-0 gap-1">
                        <ElButton
                          link
                          type="primary"
                          size="small"
                          @click="selectPermissionsByType(type)"
                        >
                          {{ $t('role.permissions.selectAll') }}
                        </ElButton>
                        <ElButton
                          link
                          type="primary"
                          size="small"
                          @click="unselectPermissionsByType(type)"
                        >
                          {{ $t('role.permissions.unselectAll') }}
                        </ElButton>
                      </div>
                    </div>
                  </template>

                  <div class="px-3 pt-2">
                    <ElInput
                      v-model="apiSearchKeyword"
                      clearable
                      size="small"
                      :prefix-icon="Search"
                      :placeholder="$t('role.permissions.searchApi')"
                    />
                  </div>

                  <!-- 权限列表 -->
                  <div class="min-h-0 flex-1">
                    <ElScrollbar style="height: 100%">
                      <div
                        v-if="
                          !currentMenuPermissions[type] ||
                          currentMenuPermissions[type].length === 0
                        "
                        class="flex h-20 items-center justify-center"
                      >
                        <span
                          class="text-xs text-[var(--el-text-color-secondary)]"
                        >
                          {{
                            apiSearchKeyword.trim()
                              ? $t('role.permissions.noSearchResults')
                              : $t('role.permissions.noPermissions')
                          }}
                        </span>
                      </div>
                      <div v-else class="space-y-0.5 p-3">
                        <div
                          v-for="permission in currentMenuPermissions[type]"
                          :key="permission.id"
                          class="flex h-[42px] cursor-pointer items-center rounded-[8px] px-3 transition-colors hover:bg-[var(--el-fill-color-light)]"
                          @click="togglePermission(permission.id)"
                        >
                          <input
                            type="checkbox"
                            :checked="selectedPermissions.has(permission.id)"
                            class="mr-2 size-4 flex-shrink-0 cursor-pointer rounded border-gray-300 transition-colors"
                            @change="togglePermission(permission.id)"
                            @click.stop
                          />
                          <span
                            class="min-w-0 flex-shrink truncate text-xs"
                            :title="permission.label || permission.name"
                          >
                            {{ permission.label || permission.name }}
                          </span>
                          <span
                            v-if="
                              !selectedMenuId &&
                              getPermissionMenuName(permission)
                            "
                            class="ml-2 min-w-0 flex-shrink-0 truncate text-xs text-gray-400"
                            :title="getPermissionMenuName(permission)"
                          >
                            {{ getPermissionMenuName(permission) }}
                          </span>
                          <span
                            v-if="permission.api_path"
                            class="ml-2 min-w-0 flex-1 truncate text-xs text-gray-400"
                            :title="formatPermissionApi(permission)"
                          >
                            {{ formatPermissionApi(permission) }}
                          </span>
                        </div>
                      </div>
                    </ElScrollbar>
                  </div>
                </ElCard>
              </template>
            </div>
          </div>
        </div>

        <!-- 步骤2：字段与数据权限 -->
        <div v-show="currentStep === 1" class="flex h-full min-h-0 gap-3">
          <!-- 字段权限配置 -->
          <div class="min-h-0 flex-1">
            <FieldPermissionConfig
              :role-id="props.role?.id"
              :height="scrollAreaHeight"
              @success="emit('success')"
            />
          </div>
          <!-- 数据权限配置 -->
          <div class="min-h-0 flex-1">
            <ResourceScopeConfig
              ref="resourceScopeConfigRef"
              :role-id="props.role?.id"
              :height="scrollAreaHeight"
              @success="emit('success')"
            />
          </div>
        </div>
      </div>
    </div>
  </ElCard>
</template>

<style scoped>
.empty-state-card :deep(.el-card__body) {
  height: 100%;
  padding: 0;
}

input[type='checkbox'] {
  accent-color: var(--el-color-primary);
  cursor: pointer;
}

input[type='checkbox']:indeterminate {
  accent-color: var(--el-color-primary);
}
</style>
