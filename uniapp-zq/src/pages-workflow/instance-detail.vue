<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('workflow.instanceDetail')" show-back />

    <view v-if="loading" class="page-loading">
      <zq-loading type="zq" vertical :text="t('common.loading')" />
    </view>

    <template v-else-if="instance">
      <scroll-view
        class="page-scroll"
        scroll-y
        :style="{ height: scrollHeight }"
      >
        <view class="page-inner">
          <!-- 流程信息卡片 -->
          <workflow-info-card
            :title="instance.title"
            :status="instance.status"
            :instance-no="instance.instance_no"
            :workflow-name="instance.workflow_name"
            :workflow-version="instance.workflow_version"
            :initiator-name="instance.initiator_name"
            :initiator-id="instance.initiator_id"
            :current-node-name="instance.current_node_name"
            :started-at="instance.started_at"
            :completed-at="instance.completed_at"
          />

          <!-- Tab 切换 -->
          <view class="detail-tabs">
            <zq-tabs
              v-model="activeTab"
              :tabs="tabList"
              type="card"
              bg-color="var(--color-bg-card)"
              @change="handleTabChange"
            />
          </view>

          <!-- Tab 内容 -->
          <view class="tab-content">
            <!-- 表单 Tab -->
            <view v-if="activeTab === 0" class="tab-pane">
              <view v-if="formConfig" class="form-section">
                <form-render
                  :form-config="formConfig"
                  :form-data="formData"
                  :readonly="true"
                  :form-code="instance?.form_code || ''"
                  :edit-id="formData?.id || instance?.form_data_id || ''"
                  mode="view"
                />
              </view>
              <view v-else-if="!formLoading" class="tab-empty">
                <zq-empty :description="t('form.noFields')" />
              </view>
              <view v-else class="tab-loading">
                <zq-loading type="zq" size="60" vertical :text="t('common.loading')" />
              </view>
            </view>

            <!-- 审批记录 Tab -->
            <view v-if="activeTab === 1" class="tab-pane">
              <approval-timeline :logs="logs" :loading="logsLoading" />
            </view>

            <!-- 流程进度 Tab -->
            <view v-if="activeTab === 2" class="tab-pane">
              <flow-progress :progress="progressData" :loading="progressLoading" />
            </view>
          </view>
        </view>
      </scroll-view>

      <!-- 底部操作栏（仅发起人可操作） -->
      <view v-if="showActions" class="action-bar">
        <view class="action-bar__inner">
          <view class="action-bar__btns">
            <view v-if="hasDocuments" class="action-bar__btn">
              <zq-button
                type="primary"
                block
                @click="handleViewDocuments"
              >
                <zq-icon name="file-text" :size="16" color="#fff" style="margin-right: 8rpx;" />
                {{ t('workflow.documents') }}
              </zq-button>
            </view>
            <view v-if="canCancel" class="action-bar__btn">
              <zq-button
                type="warning"
                plain
                block
                :loading="submitting"
                @click="handleCancel"
              >
                {{ t('workflow.cancel') }}
              </zq-button>
            </view>
            <view v-if="canUrge" class="action-bar__btn">
              <zq-button
                type="primary"
                plain
                block
                :loading="urging"
                @click="handleUrge"
              >
                {{ t('workflow.urge') }}
              </zq-button>
            </view>
          </view>
        </view>
      </view>

      <!-- 抄送标记已读 -->
      <view v-if="isCopyTask && !isRead" class="action-bar">
        <zq-button
          type="primary"
          block
          :loading="submitting"
          @click="handleMarkRead"
        >
          {{ t('workflow.markRead') }}
        </zq-button>
      </view>
    </template>

    <view v-else class="page-error">
      <zq-empty :description="t('workflow.instanceNotFound')" />
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { getContentHeightCSS, getSafeAreaBottom } from '@/utils/platform'
import { useUserStore } from '@/stores/user'
import FormRender from '@/components/form-render/form-render.vue'
import WorkflowInfoCard from './components/workflow-info-card.vue'
import ApprovalTimeline from './components/approval-timeline.vue'
import FlowProgress from './components/flow-progress.vue'
import {
  getInstanceDetailApi,
  getInstanceFormDataApi,
  getInstanceLogsApi,
  getInstanceProgressApi,
  cancelInstanceApi,
  urgeInstanceApi,
  markCopyReadApi,
} from '@/api/workflow'
import { getFormByCodeApi } from '@/api/form'
import { runFormLoadPipeline } from '@/utils/form-lifecycle-hooks'

const { t } = useI18n()
const { themeVars } = useTheme()
const userStore = useUserStore()

const instanceId = ref('')
const taskId = ref('')
const pageType = ref('')
const loading = ref(true)
const submitting = ref(false)
const urging = ref(false)
const instance = ref(null)
const formConfig = ref(null)
const formData = ref({})
const formLoading = ref(false)
const logs = ref([])
const logsLoading = ref(false)
const progressData = ref(null)
const progressLoading = ref(false)
const activeTab = ref(0)
const loadedTabs = ref(new Set([0]))

// 底部操作栏高度：padding 16rpx*2 + button高度约80rpx + safe-area
const ACTION_BAR_HEIGHT = uni.upx2px(112) + getSafeAreaBottom()

// 动态计算 scroll-view 高度（computed）
const scrollHeight = computed(() => {
  const hasActionBar = showActions.value || (isCopyTask.value && !isRead.value)
  const extraOffset = hasActionBar ? ACTION_BAR_HEIGHT : 0
  return getContentHeightCSS(true, false, false, extraOffset)
})


const tabList = computed(() => [
  { title: t('workflow.tabs.form') },
  { title: t('workflow.tabs.logs') },
  { title: t('workflow.tabs.progress') },
])

const isInitiator = computed(() => {
  return instance.value?.initiator_id === userStore.userInfo?.id
})

const canCancel = computed(() => {
  return isInitiator.value && instance.value?.status === 'pending'
})

const canUrge = computed(() => {
  return isInitiator.value && instance.value?.status === 'pending'
})

const hasDocuments = computed(() => {
  return instance.value?.status === 'approved' && instance.value?.has_document_templates
})

const showActions = computed(() => {
  return canCancel.value || canUrge.value || hasDocuments.value
})

const isCopyTask = computed(() => {
  return pageType.value === 'copy'
})

const isRead = ref(false)

function handleTabChange(index) {
  if (!loadedTabs.value.has(index)) {
    loadedTabs.value.add(index)
    if (index === 1) loadLogs()
    if (index === 2) loadProgress()
  }
}

async function loadInstanceDetail() {
  loading.value = true
  try {
    instance.value = await getInstanceDetailApi(instanceId.value)
    loadFormData()
  } catch (e) {
    console.error('加载实例详情失败:', e)
    uni.showToast({ title: t('form.loadFailed'), icon: 'none' })
  } finally {
    loading.value = false
  }
}

async function loadFormData() {
  if (!instance.value?.form_code) return
  formLoading.value = true
  try {
    const [formMeta, fData] = await Promise.all([
      getFormByCodeApi(instance.value.form_code),
      getInstanceFormDataApi(instanceId.value),
    ])
    formConfig.value = formMeta?.form_config || null
    formData.value = fData || {}

    await runFormLoadPipeline({
      hooks: formConfig.value?.lifecycleHooks,
      mode: 'view',
      formCode: instance.value.form_code,
      formData: formData.value,
      editId: formData.value?.id,
      routeQuery: {},
    })
  } catch (e) {
    console.error('加载表单数据失败:', e)
  } finally {
    formLoading.value = false
  }
}

async function loadLogs() {
  logsLoading.value = true
  try {
    logs.value = await getInstanceLogsApi(instanceId.value) || []
  } catch (e) {
    console.error('加载审批日志失败:', e)
  } finally {
    logsLoading.value = false
  }
}

async function loadProgress() {
  progressLoading.value = true
  try {
    progressData.value = await getInstanceProgressApi(instanceId.value)
  } catch (e) {
    console.error('加载流程进度失败:', e)
  } finally {
    progressLoading.value = false
  }
}

async function handleCancel() {
  uni.showModal({
    title: t('workflow.cancelConfirmTitle'),
    content: t('workflow.cancelConfirmContent'),
    success: async (res) => {
      if (!res.confirm) return
      submitting.value = true
      try {
        await cancelInstanceApi(instanceId.value)
        uni.showToast({ title: t('workflow.cancelSuccess'), icon: 'success' })
        setTimeout(() => uni.navigateBack(), 500)
      } catch (e) {
        uni.showToast({ title: e.message || t('common.fail'), icon: 'none' })
      } finally {
        submitting.value = false
      }
    },
  })
}

async function handleUrge() {
  urging.value = true
  try {
    await urgeInstanceApi(instanceId.value)
    uni.showToast({ title: t('workflow.urgeSuccess'), icon: 'success' })
  } catch (e) {
    uni.showToast({ title: e.message || t('common.fail'), icon: 'none' })
  } finally {
    urging.value = false
  }
}

async function handleMarkRead() {
  if (!taskId.value) return
  submitting.value = true
  try {
    await markCopyReadApi(taskId.value)
    isRead.value = true
    uni.showToast({ title: t('workflow.markReadSuccess'), icon: 'success' })
  } catch (e) {
    uni.showToast({ title: e.message || t('common.fail'), icon: 'none' })
  } finally {
    submitting.value = false
  }
}

function handleViewDocuments() {
  uni.navigateTo({
    url: `/pages-workflow/documents?instanceId=${instanceId.value}`,
  })
}

onLoad((options) => {
  console.log('[instance-detail] onLoad 触发, options:', options)
  // 兼容 id 和 instanceId 两种参数（消息通知使用 id，其他地方可能使用 instanceId）
  instanceId.value = options?.instanceId || options?.id || ''
  taskId.value = options?.taskId || ''
  pageType.value = options?.type || ''
  console.log('[instance-detail] instanceId:', instanceId.value, 'taskId:', taskId.value, 'pageType:', pageType.value)
  if (instanceId.value) {
    console.log('[instance-detail] 开始加载实例详情')
    loadInstanceDetail()
  } else {
    console.warn('[instance-detail] instanceId 为空，不加载数据')
  }
})
</script>

<style lang="scss" scoped>
.page {
  height: 100vh;
  background-color: var(--color-bg-page);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.page-loading {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
}

.page-error {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
}

.page-scroll {
  flex: 1;
  height: 0;
}

.page-inner {
  padding: 24rpx;
}

.detail-tabs {
  margin-top: 16rpx;
}

.tab-content {
  margin-top: 16rpx;
  border-radius: 40rpx;
  background-color: var(--color-bg-card);
}

.tab-pane {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  padding: 24rpx;
  min-height: 200rpx;
}

.tab-empty,
.tab-loading {
  padding: 48rpx 0;
  display: flex;
  justify-content: center;
}

.form-section {
  min-height: 100rpx;
}

.action-bar {
  background-color: var(--color-bg-card);
  border-top: 1rpx solid var(--color-divider);
  padding-bottom: env(safe-area-inset-bottom);
  flex-shrink: 0;
}

.action-bar__inner {
  display: flex;
  flex-direction: row;
  align-items: center;
  padding: 16rpx 24rpx;
  box-sizing: border-box;
}

.action-bar__btns {
  flex: 1;
  display: flex;
  flex-direction: row;
  gap: 16rpx;
}

.action-bar__btn {
  flex: 1;
  min-width: 0;
}
</style>
