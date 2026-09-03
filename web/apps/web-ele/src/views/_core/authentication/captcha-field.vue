<script lang="ts" setup>
defineOptions({ name: 'CaptchaField' });

const modelValue = defineModel<string>({ default: '' });

const props = defineProps<{
  image?: string;
  loading?: boolean;
  onRefresh?: () => void;
}>();
</script>

<template>
  <div class="flex w-full items-center gap-2">
    <button
      class="border-input bg-background h-11 shrink-0 overflow-hidden rounded-lg border shadow-sm transition-shadow hover:shadow"
      type="button"
      title="点击刷新验证码"
      @click="props.onRefresh?.()"
    >
      <img
        v-if="image"
        :src="image"
        alt="captcha"
        class="h-11 w-[132px] cursor-pointer object-contain"
      />
      <span
        v-else
        class="text-muted-foreground flex h-11 w-[132px] items-center justify-center text-xs"
      >
        {{ loading ? '...' : '—' }}
      </span>
    </button>
    <input
      v-model="modelValue"
      class="border-input bg-background h-10 flex-1 rounded-md border px-3 text-sm outline-none focus:ring-2 focus:ring-[hsl(var(--primary))]"
      type="text"
      autocomplete="off"
      maxlength="6"
    />
  </div>
</template>
