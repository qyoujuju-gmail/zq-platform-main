<script lang="ts" setup>
import { useElementPlusDesignTokens } from '@vben/hooks';

import { ElConfigProvider } from 'element-plus';

import { CodePreviewHost } from '#/components/code-preview';
import { MediaPreviewHost } from '#/components/media-preview';
import { elementLocale } from '#/locales';

defineOptions({ name: 'App' });

useElementPlusDesignTokens();
</script>

<template>
  <ElConfigProvider :locale="elementLocale">
    <!-- 挂在应用根：无基础布局的菜单页也能弹层预览音视频 -->
    <MediaPreviewHost />
    <!-- 代码/文本文件预览弹层（点击文件先弹窗，可再打开完整编辑器页） -->
    <CodePreviewHost />
    <RouterView />
  </ElConfigProvider>
</template>
