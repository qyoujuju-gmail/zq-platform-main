<script setup lang="ts">
/**
 * 兼容旧路由 /tool/file/search：跳回文件管理并打开全局搜索弹窗。
 */
import { onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';

const route = useRoute();
const router = useRouter();

onMounted(() => {
  const q = Array.isArray(route.query.q)
    ? String(route.query.q[0] ?? '')
    : String(route.query.q ?? '');
  router.replace({
    path: '/tool/file',
    query: q.trim() ? { globalSearch: '1', q: q.trim() } : { globalSearch: '1' },
  });
});
</script>

<template>
  <div></div>
</template>
