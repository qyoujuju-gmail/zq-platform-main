<template>
  <zq-tag
    :text="statusLabel"
    :type="statusType"
    :size="size"
    plain
    round
  />
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps({
  status: { type: String, default: '' },
  size: { type: String, default: 'small' },
})

const statusConfig = computed(() => {
  const map = {
    pending: { type: 'warning', label: t('workflow.status.pending') },
    approved: { type: 'success', label: t('workflow.status.approved') },
    rejected: { type: 'danger', label: t('workflow.status.rejected') },
    canceled: { type: 'default', label: t('workflow.status.canceled') },
    cancelled: { type: 'default', label: t('workflow.status.canceled') },
    handled: { type: 'success', label: t('workflow.status.handled') },
    transferred: { type: 'primary', label: t('workflow.status.transferred') },
    delegated: { type: 'primary', label: t('workflow.status.delegated') },
    returned: { type: 'warning', label: t('workflow.status.returned') },
    read: { type: 'default', label: t('workflow.status.read') },
    waiting: { type: 'warning', label: t('workflow.status.waiting') },
  }
  return map[props.status] || { type: 'default', label: props.status || '' }
})

const statusType = computed(() => statusConfig.value.type)
const statusLabel = computed(() => statusConfig.value.label)
</script>
