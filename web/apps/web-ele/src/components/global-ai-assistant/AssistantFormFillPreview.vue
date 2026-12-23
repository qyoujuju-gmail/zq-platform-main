<script lang="ts" setup>
import { ZqDesc, ZqDescItem } from '#/components/zq-desc';

defineProps<{
  hint: string;
  items: Array<{ field: string; label: string; display: string }>;
}>();
</script>

<template>
  <div class="assistant-form-fill-preview">
    <p class="assistant-form-fill-preview__hint">{{ hint }}</p>
    <ZqDesc :column="1" class="assistant-form-fill-preview__desc">
      <ZqDescItem
        v-for="item in items"
        :key="item.field"
        :label="item.label"
      >
        {{ item.display }}
      </ZqDescItem>
    </ZqDesc>
  </div>
</template>

<style scoped>
.assistant-form-fill-preview {
  text-align: left;
}

.assistant-form-fill-preview__hint {
  margin: 0 0 12px;
  font-size: 14px;
  line-height: 1.6;
  color: var(--el-text-color-regular);
}

.assistant-form-fill-preview__desc :deep(.zq-desc__label) {
  width: 108px;
  padding: 10px 12px;
  font-size: 13px;
}

.assistant-form-fill-preview__desc :deep(.zq-desc__content) {
  padding: 10px 12px;
  font-size: 13px;
  font-weight: 500;
}
</style>
