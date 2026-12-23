<script setup lang="ts">
/**
 * Stub: directory picker requires Electron. On web, fall back to a plain text input.
 */
import { computed } from 'vue'
import ZqInput from './ZqInput.vue'

const props = defineProps<{
  modelValue?: string
  placeholder?: string
  error?: boolean
  disabled?: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const value = computed({
  get: () => props.modelValue || '',
  set: (v: string) => emit('update:modelValue', v),
})
</script>

<template>
  <ZqInput
    v-model="value"
    :placeholder="placeholder || 'Directory path (desktop only)'"
    :error="error"
    :disabled="disabled"
  />
</template>
