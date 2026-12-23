<script lang="ts" setup>
import type { Menu, MenuTreeNode } from '#/api/core/menu';

import { computed, onMounted, ref, watch } from 'vue';

import { IconifyIcon, Plus, Search } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCard,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElScrollbar,
  ElSkeleton,
  ElSkeletonItem,
  ElTooltip,
} from 'element-plus';

import {
  deleteMenuApi,
  getAllMenuTreeApi,
  getMenuDetailApi,
} from '#/api/core/menu';
import { ZqTabs } from '@zq/ui';
import { useAppContextStore } from '#/store/app-context';

import MenuFormModal from './menu-form-modal.vue';

type MenuTreeViewNode = MenuTreeNode & {
  hasHiddenAppChildren?: boolean;
  hasChild?: boolean;
  meta?: Record<string, any>;
};

const emit = defineEmits<{
  select: [menu: Menu | undefined, autoEdit?: boolean];
}>();

// 菜单编辑弹窗

const appContextStore = useAppContextStore();

const treeData = ref<MenuTreeViewNode[]>([]);
const loading = ref(false);
const selectedMenuId = ref<string>();
const searchKeyword = ref<string>('');
const menuTab = ref('app');
const menuTabItems = computed(() => [
  { key: 'app', label: $t('menu.appMenu') },
  { key: 'system', label: $t('menu.systemMenu') },
]);
const hoveredMenuId = ref<string>();
const expandedMenuIds = ref<Set<string>>(new Set());
const menuFormModalRef = ref<InstanceType<typeof MenuFormModal>>();

/**
 * 转换树形菜单数据结构（递归处理）
 * 将后端返回的树形数据转换为前端期望的 meta 结构
 */
function transformMenuTreeData(menus: any[]): MenuTreeViewNode[] {
  return menus.map((menu) => {
    const transformed: MenuTreeViewNode = {
      ...menu,
      // 判断是否有子节点
      hasChild: menu.children && menu.children.length > 0,
      meta: {
        title: menu.title,
        icon: menu.icon,
        activeIcon: menu.activeIcon,
        activePath: menu.activePath,
        affixTab: menu.affixTab,
        badge: menu.badge,
        badgeType: menu.badgeType,
        badgeVariants: menu.badgeVariants,
        hideChildrenInMenu: menu.hideChildrenInMenu,
        hideInBreadcrumb: menu.hideInBreadcrumb,
        hideInMenu: menu.hideInMenu,
        hideInTab: menu.hideInTab,
        keepAlive: menu.keepAlive,
        link: menu.link,
        iframeSrc: menu.iframeSrc,
        openInNewWindow: menu.openInNewWindow,
        order: menu.order,
        query: menu.query,
        noBasicLayout: menu.noBasicLayout,
        maxNumOfOpenTab: menu.maxNumOfOpenTab,
      },
    };

    // 递归处理子菜单
    if (menu.children && menu.children.length > 0) {
      transformed.children = transformMenuTreeData(menu.children);
    }

    return transformed;
  });
}

/**
 * 加载所有菜单数据（全量加载）
 */
async function fetchMenuList(autoSelectFirst = false) {
  try {
    loading.value = true;
    // 获取完整的菜单树（全量加载），传入当前应用ID
    const applicationId = appContextStore.currentApp?.id;
    const data = await getAllMenuTreeApi(applicationId, false);
    treeData.value = transformMenuTreeData(Array.isArray(data) ? data : []);

    // 自动选中当前 Tab 下可见的第一个菜单（避免选中被过滤隐藏的节点）
    if (autoSelectFirst) {
      syncSelectionToVisibleTree(true);
    }
  } finally {
    loading.value = false;
  }
}

/**
 * 切换节点展开/折叠（替换 Set 以触发响应式）
 */
function toggleNodeExpanded(menu: MenuTreeNode) {
  const next = new Set(expandedMenuIds.value);
  if (next.has(menu.id)) {
    next.delete(menu.id);
  } else {
    next.add(menu.id);
  }
  expandedMenuIds.value = next;
}

/**
 * 选择菜单
 */
function onMenuSelect(menu: MenuTreeNode) {
  selectedMenuId.value = menu.id;
  emit('select', menu);
}

/**
 * 添加菜单
 */
function onAddMenu() {
  menuFormModalRef.value?.open();
}

/**
 * 在当前菜单下新建子菜单
 */
function onAddChildMenu(menu: MenuTreeNode) {
  menuFormModalRef.value?.open({
    parent_id: menu.id,
    parent_path: menu.path,
  });
}

/**
 * 删除菜单
 */
async function onDeleteMenu(menu: MenuTreeNode) {
  ElMessageBox.confirm(
    $t('ui.actionMessage.deleteConfirm', [menu.name]),
    $t('common.delete'),
    {
      confirmButtonText: $t('common.confirm'),
      cancelButtonText: $t('common.cancel'),
      type: 'warning',
      showClose: false,
    },
  )
    .then(async () => {
      try {
        await deleteMenuApi(menu.id);
        ElMessage.success($t('ui.actionMessage.deleteSuccess', [menu.name]));

        // 如果删除的是当前选中的菜单，清除选中状态
        if (selectedMenuId.value === menu.id) {
          selectedMenuId.value = undefined;
          emit('select', undefined);
        }

        // 保存当前展开的节点ID
        const currentExpandedIds = new Set(expandedMenuIds.value);
        // 从展开列表中移除被删除的菜单
        currentExpandedIds.delete(menu.id);

        // 重新加载整个菜单树
        await fetchMenuList();

        // 恢复展开状态
        expandedMenuIds.value = currentExpandedIds;
      } catch {
        ElMessage.error($t('ui.actionMessage.deleteError'));
      }
    })
    .catch(() => {
      // 用户取消了操作
    });
}

/**
 * 表单成功回调（新增菜单后）
 */
async function onMenuFormSuccess(menuData?: any) {
  // 保存当前展开的节点ID
  const currentExpandedIds = new Set(expandedMenuIds.value);

  // 重新加载整个菜单树
  await fetchMenuList();

  // 恢复展开状态
  expandedMenuIds.value = currentExpandedIds;

  if (menuData?.id) {
    // 自动选中新创建的菜单，并进入编辑模式
    const newMenu = findMenuById(menuData.id);
    if (newMenu) {
      // 新建菜单默认为应用菜单，确保落在可见 Tab
      if (!newMenu.is_system && menuTab.value !== 'app') {
        menuTab.value = 'app';
      } else if (newMenu.is_system && menuTab.value !== 'system') {
        menuTab.value = 'system';
      }

      selectedMenuId.value = newMenu.id;
      emit('select', newMenu, true); // 传递 autoEdit = true

      // 自动展开新菜单的父节点
      if (menuData.parent_id) {
        const next = new Set(expandedMenuIds.value);
        next.add(menuData.parent_id);
        expandedMenuIds.value = next;
      }
    }
  }
}

/**
 * 检查菜单是否有子菜单
 */
function hasChildren(menu: MenuTreeNode): boolean {
  // 全量加载模式下，直接检查 children 属性
  return menu.children !== undefined && menu.children.length > 0;
}

/**
 * 自动展开搜索结果中的所有节点（替换 Set 以触发响应式）
 */
function autoExpandSearchResults(nodes: MenuTreeViewNode[]) {
  const next = new Set(expandedMenuIds.value);
  const walk = (list: MenuTreeViewNode[]) => {
    list.forEach((node) => {
      next.add(node.id);
      if (node.children && node.children.length > 0) {
        walk(node.children as MenuTreeViewNode[]);
      }
    });
  };
  walk(nodes);
  expandedMenuIds.value = next;
}

/**
 * 判断节点是否存在于当前可见树中
 */
function findInTree(
  nodes: MenuTreeViewNode[],
  menuId: string,
): MenuTreeViewNode | null {
  for (const node of nodes) {
    if (node.id === menuId) {
      return node;
    }
    if (node.children?.length) {
      const found = findInTree(node.children as MenuTreeViewNode[], menuId);
      if (found) {
        return found;
      }
    }
  }
  return null;
}

/**
 * 将选中态同步到当前 Tab/搜索过滤后的可见树
 */
function syncSelectionToVisibleTree(forceFirst = false) {
  const visible = filteredTreeData.value;
  if (!forceFirst && selectedMenuId.value) {
    const current = findInTree(visible, selectedMenuId.value);
    if (current) {
      return;
    }
  }
  const first = visible[0];
  if (first) {
    selectedMenuId.value = first.id;
    emit('select', first);
  } else {
    selectedMenuId.value = undefined;
    emit('select', undefined);
  }
}

/**
 * 子树中是否包含应用菜单（非系统节点）
 * 用于应用 Tab：保留「系统祖先 + 应用子孙」的脚手架结构
 */
function subtreeHasAppMenu(node: MenuTreeViewNode): boolean {
  if (!node.is_system) {
    return true;
  }
  return (node.children || []).some((child) =>
    subtreeHasAppMenu(child as MenuTreeViewNode),
  );
}

/**
 * 子树中是否包含被系统 Tab 隐藏的应用菜单
 */
function detectHiddenAppChildren(node: MenuTreeViewNode): boolean {
  return (node.children || []).some(
    (child) =>
      !child.is_system || detectHiddenAppChildren(child as MenuTreeViewNode),
  );
}

/**
 * 按关键词过滤菜单树（本地搜索，保留匹配节点的祖先路径）
 */
function filterTreeByKeyword(
  nodes: MenuTreeViewNode[],
  keyword: string,
): MenuTreeViewNode[] {
  const kw = keyword.trim().toLowerCase();
  if (!kw) {
    return nodes;
  }

  const result: MenuTreeViewNode[] = [];
  for (const node of nodes) {
    const title = String(node.meta?.title || node.title || '');
    const name = String(node.name || '');
    const label = title ? String($t(title)) : '';
    const selfMatch =
      name.toLowerCase().includes(kw) ||
      title.toLowerCase().includes(kw) ||
      label.toLowerCase().includes(kw);
    const children = node.children
      ? filterTreeByKeyword(node.children as MenuTreeViewNode[], keyword)
      : [];

    if (selfMatch || children.length > 0) {
      result.push({
        ...node,
        // 自身匹配保留完整子树；否则只保留命中路径
        children: selfMatch
          ? node.children
          : children.length > 0
            ? children
            : undefined,
      });
    }
  }
  return result;
}

/**
 * 按 Tab 过滤菜单树：
 * - 系统 Tab：只保留系统节点，剥除应用子节点（标记 hasHiddenAppChildren）
 * - 应用 Tab：保留应用节点，以及作为应用菜单祖先的系统脚手架节点
 */
function filterTreeBySystem(
  nodes: MenuTreeViewNode[],
  isSystem: boolean,
): MenuTreeViewNode[] {
  if (isSystem) {
    return nodes
      .filter((node) => !!node.is_system)
      .map((node) => ({
        ...node,
        hasHiddenAppChildren: detectHiddenAppChildren(node),
        children: node.children
          ? filterTreeBySystem(node.children as MenuTreeViewNode[], true)
          : undefined,
      }));
  }

  return nodes
    .filter((node) => !node.is_system || subtreeHasAppMenu(node))
    .map((node) => ({
      ...node,
      hasHiddenAppChildren: false,
      children: node.children
        ? filterTreeBySystem(node.children as MenuTreeViewNode[], false)
        : undefined,
    }));
}

/**
 * 过滤树数据：本地关键词搜索 + Tab（系统/应用）过滤
 */
const filteredTreeData = computed(() => {
  const keyword = searchKeyword.value.trim();
  const searched = keyword
    ? filterTreeByKeyword(treeData.value, keyword)
    : treeData.value;
  const isSystem = menuTab.value === 'system';
  return filterTreeBySystem(searched, isSystem);
});

/**
 * 监听搜索文本变化：本地过滤后自动展开匹配路径
 */
watch(searchKeyword, (newVal) => {
  if (!newVal.trim()) {
    return;
  }
  setTimeout(() => {
    autoExpandSearchResults(filteredTreeData.value);
  }, 0);
});

/**
 * Tab 切换后，若当前选中项不在可见树中则同步选中态
 */
watch(menuTab, () => {
  syncSelectionToVisibleTree(false);
});

/**
 * 渲染树形列表
 */
const renderTreeList = (nodes: MenuTreeNode[], level: number = 0): any[] => {
  return nodes.flatMap((node) => [
    { node, level, isNode: true },
    ...(expandedMenuIds.value.has(node.id) &&
    node.children &&
    node.children.length > 0
      ? renderTreeList(node.children, level + 1)
      : []),
  ]);
};

const flattenedTree = computed(() => renderTreeList(filteredTreeData.value));

/**
 * 暴露给父组件的方法：刷新整个树
 */
async function refreshTree() {
  // 保存当前展开的节点ID
  const currentExpandedIds = new Set(expandedMenuIds.value);

  // 重新加载整个菜单树
  await fetchMenuList();

  // 恢复展开状态
  expandedMenuIds.value = currentExpandedIds;
}

/**
 * 根据 ID 查找菜单（用于选中新创建的菜单）
 */
function findMenuById(menuId: string): MenuTreeNode | null {
  function search(nodes: MenuTreeNode[]): MenuTreeNode | null {
    for (const node of nodes) {
      if (node.id === menuId) {
        return node;
      }
      if (node.children && node.children.length > 0) {
        const found = search(node.children);
        if (found) return found;
      }
    }
    return null;
  }
  return search(treeData.value);
}

/**
 * 递归更新树中的指定节点
 */
function updateNodeInTree(
  nodes: MenuTreeNode[],
  menuId: string,
  updatedData: Menu,
): boolean {
  for (let i = 0; i < nodes.length; i++) {
    if (nodes[i].id === menuId) {
      // 保留 children 和 hasChild，更新其他属性
      const children = nodes[i].children;
      const hasChild = nodes[i].hasChild;

      // 将扁平化的 Menu 数据转换为带 meta 的结构
      nodes[i] = {
        ...updatedData,
        children,
        hasChild,
        meta: {
          title: updatedData.title,
          icon: updatedData.icon,
          activeIcon: updatedData.activeIcon,
          activePath: updatedData.activePath,
          affixTab: updatedData.affixTab,
          badge: updatedData.badge,
          badgeType: updatedData.badgeType,
          badgeVariants: updatedData.badgeVariants,
          hideChildrenInMenu: updatedData.hideChildrenInMenu,
          hideInBreadcrumb: updatedData.hideInBreadcrumb,
          hideInMenu: updatedData.hideInMenu,
          hideInTab: updatedData.hideInTab,
          keepAlive: updatedData.keepAlive,
          link: updatedData.link,
          iframeSrc: updatedData.iframeSrc,
          openInNewWindow: updatedData.openInNewWindow,
          order: updatedData.order,
          query: updatedData.query,
          noBasicLayout: updatedData.noBasicLayout,
          maxNumOfOpenTab: updatedData.maxNumOfOpenTab,
        },
      } as MenuTreeNode;
      return true;
    }
    if (
      nodes[i].children &&
      nodes[i].children!.length > 0 &&
      updateNodeInTree(nodes[i].children!, menuId, updatedData)
    ) {
      return true;
    }
  }
  return false;
}

/**
 * 暴露给父组件的方法：刷新指定节点（只更新当前节点，不刷新整个树）
 */
async function refreshCurrentNode(menuId: string) {
  try {
    // 获取最新的菜单详情
    const updatedMenu = await getMenuDetailApi(menuId);

    // 更新树中的节点数据
    updateNodeInTree(treeData.value, menuId, updatedMenu);

    // is_system 变更可能导致当前 Tab 不可见，需同步选中态
    if (!findInTree(filteredTreeData.value, menuId)) {
      syncSelectionToVisibleTree(false);
      return;
    }

    const updatedNode = findMenuById(menuId);
    if (updatedNode) {
      emit('select', updatedNode);
    }
  } catch (error) {
    console.error($t('menu.refreshFailed'), error);
    ElMessage.error($t('menu.refreshFailed'));
  }
}

// 暴露方法给父组件
defineExpose({
  refreshTree,
  refreshCurrentNode,
});

onMounted(() => {
  fetchMenuList(true); // 首次加载时自动选中第一个菜单
});
</script>

<template>
  <ElCard
    style="border: none"
    class="mr-[10px] h-full"
    shadow="never"
    :body-style="{
      padding: '20px',
      display: 'flex',
      flexDirection: 'column',
      height: '100%',
    }"
  >
    <MenuFormModal ref="menuFormModalRef" @success="onMenuFormSuccess" />

    <!-- 搜索和添加区域 -->
    <div class="mb-3 flex flex-shrink-0 gap-2">
      <ElInput
        v-model="searchKeyword"
        :placeholder="$t('common.search')"
        clearable
        :prefix-icon="Search"
      />
      <ElButton :icon="Plus" @click="onAddMenu" />
    </div>

    <!-- 菜单类型切换 -->
    <div class="mb-3 flex-shrink-0">
      <ZqTabs v-model="menuTab" :items="menuTabItems" />
    </div>

    <!-- 菜单树列表 -->
    <div class="min-h-0 flex-1 overflow-hidden">
      <ElSkeleton :loading="loading" animated :count="8">
        <template #template>
          <div class="space-y-1">
            <div v-for="i in 8" :key="i" class="menu-skeleton-item">
              <ElSkeletonItem
                variant="text"
                style="width: 100%; height: 40px"
              />
            </div>
          </div>
        </template>
        <template #default>
          <div style="height: 100%">
            <ElScrollbar style="height: 100%">
              <div class="space-y-1 pr-2">
                <div
                  v-for="(item, index) in flattenedTree"
                  :key="`${item.node.id}-${index}`"
                  class="flex h-[42px] cursor-pointer items-center justify-between rounded-[8px] px-3 transition-colors"
                  :class="[
                    selectedMenuId === item.node.id
                      ? 'bg-primary/15 dark:bg-accent text-primary'
                      : 'hover:bg-[var(--el-fill-color-light)]',
                  ]"
                  :style="{ paddingLeft: `calc(12px + ${item.level * 20}px)` }"
                  @mouseenter="hoveredMenuId = item.node.id"
                  @mouseleave="hoveredMenuId = undefined"
                  @click="onMenuSelect(item.node)"
                >
                  <!-- 菜单名称和展开/折叠按钮 -->
                  <div class="flex min-w-0 flex-1 items-center gap-1.5">
                    <!-- 展开/折叠按钮 -->
                    <div
                      v-if="hasChildren(item.node)"
                      class="hover:text-primary flex w-4 flex-shrink-0 cursor-pointer items-center justify-center"
                      @click.stop="toggleNodeExpanded(item.node)"
                    >
                      <IconifyIcon
                        icon="ep:caret-right"
                        class="size-4 transform transition-transform"
                        :class="
                          expandedMenuIds.has(item.node.id) ? 'rotate-90' : ''
                        "
                      />
                    </div>
                    <div v-else class="w-4 flex-shrink-0"></div>

                    <!-- 菜单图标 -->
                    <div class="text-primary size-4 flex-shrink-0">
                      <IconifyIcon
                        :icon="item.node.meta?.icon || 'carbon:circle-dash'"
                        class="size-full"
                      />
                    </div>

                    <!-- 菜单名称 -->
                    <div
                      class="truncate text-sm"
                      :title="
                        item.node.meta?.title
                          ? $t(item.node.meta.title)
                          : item.node.name
                      "
                    >
                      {{
                        item.node.meta?.title
                          ? $t(item.node.meta.title)
                          : item.node.name
                      }}
                    </div>
                    <!-- 应用 Tab 中作为脚手架保留的系统祖先 -->
                    <span
                      v-if="menuTab === 'app' && item.node.is_system"
                      class="bg-primary/10 text-primary ml-1 flex-shrink-0 rounded px-1 text-[10px] leading-4"
                    >
                      {{ $t('menu.systemScaffold') }}
                    </span>
                    <!-- 系统 Tab 中提示仍有应用子菜单（本 Tab 已隐藏） -->
                    <span
                      v-if="menuTab === 'system' && item.node.hasHiddenAppChildren"
                      class="ml-1 flex-shrink-0 rounded bg-[var(--el-color-warning-light-9)] px-1 text-[10px] leading-4 text-[var(--el-color-warning)]"
                      :title="$t('menu.hasAppChildrenHint')"
                    >
                      {{ $t('menu.hasAppChildren') }}
                    </span>
                  </div>

                  <!-- 操作图标 -->
                  <div
                    v-if="hoveredMenuId === item.node.id"
                    class="ml-2 flex flex-shrink-0 gap-0.5"
                    @click.stop
                  >
                    <ElTooltip
                      :content="$t('menu.addChildMenu')"
                      placement="top"
                    >
                      <ElButton
                        type="primary"
                        text
                        size="small"
                        circle
                        @click="onAddChildMenu(item.node)"
                      >
                        <IconifyIcon icon="ep:plus" class="size-4" />
                      </ElButton>
                    </ElTooltip>
                    <ElTooltip :content="$t('menu.deleteMenu')" placement="top">
                      <ElButton
                        type="danger"
                        text
                        size="small"
                        circle
                        style="margin-left: 0"
                        :title="$t('common.delete')"
                        @click="onDeleteMenu(item.node)"
                      >
                        <IconifyIcon icon="ep:delete" class="size-4" />
                      </ElButton>
                    </ElTooltip>
                  </div>
                </div>
              </div>
            </ElScrollbar>
          </div>
        </template>
      </ElSkeleton>
    </div>
  </ElCard>
</template>

<style scoped>
/* 输入框前置图标样式 */
:deep(.el-input__icon) {
  cursor: pointer;
}

/* 文本按钮样式 */
:deep(.el-button--text) {
  padding: 0 4px;
}

/* 骨架屏样式 */
.menu-skeleton-item {
  box-sizing: border-box;
  display: flex;
  align-items: center;
  width: 100%;
  padding: 8px 12px;
}
</style>
