<script setup lang="ts">
import type { DashboardWidget } from '#/components/dashboard-design';

import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { Grid, IconifyIcon } from '@vben/icons';

import { useUserStore } from '@vben/stores';

import { ElMessage } from 'element-plus';

import { useAppContextStore } from '#/store/app-context';

import { runWorkflowApi } from '#/api/ai-platform/ai-platform';

import { useDashboardDesignStore } from '../../store/dashboardDesignStore';

const props = defineProps<{
  widget: DashboardWidget;
}>();

const router = useRouter();
const appContextStore = useAppContextStore();

// 计算网格样式
const gridStyle = computed(() => {
  const cols = props.widget.props.columns || 4;
  const rows = props.widget.props.rows || 2;
  return {
    gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))`,
    gridTemplateRows: `repeat(${rows}, minmax(0, 1fr))`,
  };
});

// 计算总格子数
const totalCells = computed(() => {
  const cols = props.widget.props.columns || 4;
  const rows = props.widget.props.rows || 2;
  return cols * rows;
});

// 获取指定位置的菜单
const getMenuAt = (index: number) => {
  const menus = props.widget.props.menus || [];
  return menus[index] || null;
};

// 图标颜色样式
const iconColorStyle = computed(() => {
  const color = props.widget.props.iconColor;
  return color ? { color } : {};
});

// 获取 item 背景样式（支持渐变色）
const getItemBgStyle = (menu: any) => {
  if (!menu?.bgColor) return {};
  if (menu.bgColor.includes('gradient')) {
    return { background: menu.bgColor };
  }
  return { backgroundColor: menu.bgColor };
};

const store = useDashboardDesignStore();
const route = useRoute();
const userStore = useUserStore();

// 从 URL 参数优先、全局筛选参数兜底取值的映射：{ 输出参数名: 取值键 }
const resolveParams = (map: any) => {
  const out: Record<string, any> = {};
  if (!map || typeof map !== 'object') return out;
  for (const [key, paramKey] of Object.entries(map)) {
    const k = paramKey as string;
    const raw = route.query[k] ?? store.globalParams[k];
    const v = Array.isArray(raw) ? raw[0] : raw;
    if (v !== undefined && v !== null && v !== '') out[key] = v;
  }
  return out;
};

// 跳转（外链或应用内路由）：菜单自带 path 时直接跳，工作流跑完也可按配置跳
const navigateTo = (nav: any) => {
  if (!nav?.path) return;

  // 外链
  if (nav.path.startsWith('http://') || nav.path.startsWith('https://')) {
    window.open(nav.path, '_blank');
    return;
  }

  // 路由跳转（子应用模式下始终使用 /app/{code} 前缀）
  const code = appContextStore.appCode;
  let targetPath = code ? `/app/${code}${nav.path}` : nav.path;
  const query = resolveParams(nav.query);
  const qs = new URLSearchParams(query as Record<string, string>).toString();
  if (qs) targetPath += (targetPath.includes('?') ? '&' : '?') + qs;
  router.push(targetPath);
};

// 点击菜单项
const handleClick = (menu: any) => {
  if (!menu) return;

  // 执行工作流
  if (menu.actionType === 'workflow') {
    const inputs = resolveParams(menu.inputs);
    const uid = (userStore.userInfo as any)?.userId;
    if (uid) inputs.creator_id = uid;
    runWorkflowApi(menu.workflowId, inputs)
      .then((res: any) => {
        const out = res?.outputs || {};
        const cnt =
          out?.gen_result?.[0]?.generated_count ?? out?.gen_result_count ?? 0;
        // 文案支持 {count} 占位，未配置时沿用默认（生成委托场景）
        const tpl = (t: string) => t.replace('{count}', String(cnt));
        if (cnt > 0) {
          ElMessage.success(
            tpl(menu.successText || '已生成 {count} 张委托单'),
          );
        } else {
          ElMessage.warning(
            menu.emptyText || '没有可生成的委托（当前筛选下无未委托批次）',
          );
        }
        // 工作流成功后可按配置继续跳转（如「生成委托」→ 预委托结果页）
        if (menu.thenNavigate) navigateTo(menu.thenNavigate);
      })
      .catch((e: any) => {
        ElMessage.error(
          `${menu.errorText || '生成失败'}：${e?.message || e}`,
        );
      });
    return;
  }

  navigateTo(menu);
};
</script>

<template>
  <div class="quick-links flex h-full flex-col p-3">
    <div class="mb-3 flex items-center gap-2">
      <Grid class="text-muted-foreground h-4 w-4" />
      <span class="text-muted-foreground text-sm font-medium">{{
        widget.props.title
      }}</span>
    </div>
    <div class="grid flex-1 gap-2" :style="gridStyle">
      <template v-for="idx in totalCells" :key="idx">
        <div
          v-if="getMenuAt(idx - 1)"
          class="flex cursor-pointer flex-col items-center justify-center gap-1 rounded-lg p-2 transition-colors hover:bg-gray-100 dark:hover:bg-gray-800"
          :style="getItemBgStyle(getMenuAt(idx - 1))"
          @click="handleClick(getMenuAt(idx - 1))"
        >
          <IconifyIcon
            v-if="getMenuAt(idx - 1)?.icon"
            :icon="getMenuAt(idx - 1).icon"
            class="h-6 w-6"
            :class="{ 'text-primary': !widget.props.iconColor }"
            :style="iconColorStyle"
          />
          <Grid
            v-else
            class="h-6 w-6"
            :class="{ 'text-primary': !widget.props.iconColor }"
            :style="iconColorStyle"
          />
          <span
            class="text-muted-foreground w-full truncate text-center text-xs"
            >{{ getMenuAt(idx - 1)?.title }}</span
          >
        </div>
        <div
          v-else
          class="flex flex-col items-center justify-center gap-1 rounded-lg p-2"
        >
          <!-- 空位占位 -->
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
/* 背景色由 WidgetRenderer 控制 */
</style>
