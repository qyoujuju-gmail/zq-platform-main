<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('workflow.taskDetail')" show-back />

    <view v-if="loading" class="page-loading">
      <zq-loading type="zq" vertical :text="t('common.loading')" />
    </view>

    <template v-else-if="taskDetail">
      <scroll-view class="page-scroll" scroll-y :style="{ height: scrollHeight }">
        <view class="page-inner">
          <workflow-info-card
            :title="taskDetail.instance_title"
            :status="instanceDetail ? instanceDetail.status : 'pending'"
            :instance-no="taskDetail.instance_no"
            :workflow-name="taskDetail.workflow_name"
            :workflow-version="instanceDetail?.workflow_version"
            :initiator-name="taskDetail.initiator_name"
            :current-node-name="taskDetail.node_name"
            :started-at="taskDetail.started_at"
            :pending-tasks="pendingTasks"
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
            <view v-if="activeTab === 0" class="tab-pane-form">
              <view v-if="taskDetail.form_config" class="form-section">
                <form-render
                  :form-config="{ ...taskDetail.form_config, formPadding: 0, formPaddingTop: 0, formPaddingRight: 0, formPaddingBottom: 0, formPaddingLeft: 0 }"
                  :form-data="formData"
                  :readonly="!isFormEditable"
                  :field-permissions="fieldPermissionsMap"
                  :errors="formErrors"
                  :form-code="taskDetail.form_code || ''"
                  :edit-id="formData.id || ''"
                  :mode="taskHookMode"
                  @update:form-data="handleFormDataUpdate"
                />
              </view>
              <view v-else class="tab-empty">
                <zq-empty :description="t('form.noFields')" />
              </view>
            </view>

            <!-- 审批记录 Tab -->
            <view v-if="activeTab === 1" class="tab-pane">
              <approval-timeline :logs="logs" :loading="logsLoading" />
            </view>

            <!-- 流程进度 Tab -->
            <view v-if="activeTab === 2" class="tab-pane">
              <flow-progress :nodes="progressNodes" :loading="progressLoading" />
            </view>
          </view>
        </view>
      </scroll-view>

      <!-- 底部操作栏 -->
      <approval-action
        :task-type="taskDetail.task_type"
        :task-status="taskDetail.status"
        :cancel-reason="taskDetail.cancel_reason || ''"
        :action-permissions="taskDetail.action_permissions || []"
        :require-signature="taskDetail.require_signature || false"
        :require-approve-comment="taskDetail.require_approve_comment || false"
        :require-reject-comment="taskDetail.require_reject_comment !== false"
        :submitting="submitting"
        :last-return-log="taskDetail.last_return_log"
        :handled-at="taskDetail.handled_at"
        @approve="handleApprove"
        @reject="handleReject"
        @return="handleReturn"
        @transfer="handleTransfer"
        @delegate="handleDelegate"
        @add-sign="handleAddSign"
        @handle="handleHandle"
        @mark-read="handleMarkRead"
        @revise="handleRevise"
      />
    </template>

    <view v-else class="page-error">
      <zq-empty :description="t('workflow.taskNotFound')" />
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { getContentHeightCSS, getSafeAreaBottom } from '@/utils/platform'
import FormRender from '@/components/form-render/form-render.vue'
import WorkflowInfoCard from './components/workflow-info-card.vue'
import ApprovalTimeline from './components/approval-timeline.vue'
import FlowProgress from './components/flow-progress.vue'
import ApprovalAction from './components/approval-action.vue'
import {
  runFormLoadPipeline,
  executeFormLifecycleHooks,
} from '@/utils/form-lifecycle-hooks'
import {
  getTaskDetailApi,
  getInstanceDetailApi,
  getInstanceLogsApi,
  getInstanceProgressApi,
  getInstancePendingTasksApi,
  approveTaskApi,
  handleTaskApi,
  transferTaskApi,
  delegateTaskApi,
  addSignTaskApi,
  markCopyReadApi,
  reviseTaskApi,
} from '@/api/workflow'

const { t } = useI18n()
const { themeVars } = useTheme()

const taskId = ref('')
const loading = ref(true)
const submitting = ref(false)
const taskDetail = ref(null)
const instanceDetail = ref(null)
const pendingTasks = ref([])
const formData = ref({})
const formErrors = ref({})
const logs = ref([])
const logsLoading = ref(false)
const progressNodes = ref([])
const progressLoading = ref(false)
const activeTab = ref(0)
const loadedTabs = ref(new Set([0]))

// 底部操作栏高度：ApprovalAction 组件约 120rpx + safe-area
const ACTION_BAR_HEIGHT = uni.upx2px(120) + getSafeAreaBottom()
const scrollHeight = getContentHeightCSS(true, false, false, ACTION_BAR_HEIGHT)

const tabList = computed(() => [
  { title: t('workflow.tabs.form') },
  { title: t('workflow.tabs.logs') },
  { title: t('workflow.tabs.progress') },
])

// 将数组格式的 form_permissions 转换为对象格式，并映射 access -> permission_type
// access: editable -> write, readonly -> read, hidden -> hidden
const fieldPermissionsMap = computed(() => {
  const perms = taskDetail.value?.form_permissions || []
  const map = {}
  perms.forEach(p => {
    const accessMap = {
      editable: 'write',
      readonly: 'read',
      hidden: 'hidden',
    }
    map[p.field] = {
      permission_type: accessMap[p.access] || 'write',
    }
  })
  return map
})

const isFormEditable = computed(() => {
  if (!taskDetail.value) return false
  // 抄送任务不可编辑
  if (taskDetail.value.task_type === 'copy') return false
  // 修改任务（驳回后重新提交）可编辑
  if (taskDetail.value.task_type === 'revise') return true
  // 审批/办理任务：字段级别权限控制，表单整体不设置 readonly
  // 让 form-render-item 根据 fieldPermissionsMap 控制每个字段的可编辑状态
  return true
})

const taskHookMode = computed(() => {
  if (!taskDetail.value) return 'view'
  if (taskDetail.value.task_type === 'revise') return 'edit'
  if (taskDetail.value.task_type === 'copy') return 'view'
  if (!isFormEditable.value) return 'view'
  return 'edit'
})

function resolveTaskHookMode(res) {
  if (!res) return 'view'
  if (res.task_type === 'revise') return 'edit'
  if (res.task_type === 'copy') return 'view'
  return 'edit'
}

function handleTabChange(index) {
  if (!loadedTabs.value.has(index)) {
    loadedTabs.value.add(index)
    if (index === 1) loadLogs()
    if (index === 2) loadProgress()
  }
}

async function loadTaskDetail() {
  loading.value = true
  try {
    const res = await getTaskDetailApi(taskId.value)
    taskDetail.value = res
    // 展开 form_data：主表字段 + sub_tables 里的子表数据平铺到顶层（与 web 端一致）
    const rawData = res.form_data || {}
    const merged = {}
    Object.keys(rawData).forEach(key => {
      if (key !== 'sub_tables') {
        merged[key] = rawData[key]
      }
    })
    if (rawData.sub_tables && typeof rawData.sub_tables === 'object') {
      Object.keys(rawData.sub_tables).forEach(tableName => {
        merged[tableName] = rawData.sub_tables[tableName]
      })
    }
    formData.value = merged

    const { loaded } = await runFormLoadPipeline({
      hooks: res.form_config?.lifecycleHooks,
      mode: resolveTaskHookMode(res),
      formCode: res.form_code,
      formData: formData.value,
      editId: formData.value?.id,
      routeQuery: {},
      onBlocked: () => {
        uni.navigateBack()
      },
    })
    if (!loaded) return

    // 加载实例详情 + 当前待办人
    if (res.instance_id) {
      try {
        instanceDetail.value = await getInstanceDetailApi(res.instance_id)
      } catch (e) {
        console.error('加载实例详情失败:', e)
      }
      try {
        pendingTasks.value = await getInstancePendingTasksApi(res.instance_id) || []
      } catch (e) {
        console.error('加载待办任务失败:', e)
      }
    }
  } catch (e) {
    console.error('加载任务详情失败:', e)
    uni.showToast({ title: t('form.loadFailed'), icon: 'none' })
  } finally {
    loading.value = false
  }
}

async function loadLogs() {
  if (!taskDetail.value?.instance_id) return
  logsLoading.value = true
  try {
    logs.value = await getInstanceLogsApi(taskDetail.value.instance_id) || []
  } catch (e) {
    console.error('加载审批日志失败:', e)
  } finally {
    logsLoading.value = false
  }
}

async function loadProgress() {
  if (!taskDetail.value?.instance_id) return
  progressLoading.value = true
  try {
    const res = await getInstanceProgressApi(taskDetail.value.instance_id)
    progressNodes.value = res?.nodes || []
  } catch (e) {
    console.error('加载流程进度失败:', e)
  } finally {
    progressLoading.value = false
  }
}

function handleFormDataUpdate(data) {
  Object.keys(data).forEach((key) => {
    formData.value[key] = data[key]
  })
}

async function executeAction(actionFn, successMsg) {
  submitting.value = true
  try {
    await actionFn()
    uni.showToast({ title: successMsg || t('common.success'), icon: 'success' })
    setTimeout(() => {
      uni.navigateBack()
    }, 500)
  } catch (e) {
    console.error('操作失败:', e)
    uni.showToast({ title: e.message || t('common.fail'), icon: 'none' })
  } finally {
    submitting.value = false
  }
}

// 提取子表数据
function extractSubTables(items) {
  const subTables = {}

  function traverse(list) {
    if (!list) return

    list.forEach(item => {
      if (item.type === 'sub-table' && item.field) {
        const rows = formData.value[item.field] || []
        // 移除临时 _id 字段
        subTables[item.field] = rows.map(row => {
          const { _id, _isEditing, ...rest } = row
          return rest
        })
      }
      // 递归处理容器
      if (item.columns) {
        item.columns.forEach(col => traverse(col.children || []))
      }
      if (item.items) {
        item.items.forEach(sub => traverse(sub.children || []))
      }
      if (item.children && item.type !== 'sub-table') {
        traverse(item.children)
      }
    })
  }

  traverse(items)
  return subTables
}

// 提取主表数据（排除子表字段和虚拟字段）
function extractMainData(items) {
  const subTableFields = new Set()
  const virtualFields = new Set()

  function findExcludedFields(list) {
    if (!list) return

    list.forEach(item => {
      if (item.type === 'sub-table' && item.field) {
        subTableFields.add(item.field)
      }
      if (item.field && item.props?.isVirtualField) {
        virtualFields.add(item.field)
      }
      if (item.columns) {
        item.columns.forEach(col => findExcludedFields(col.children || []))
      }
      if (item.items) {
        item.items.forEach(sub => findExcludedFields(sub.children || []))
      }
      if (item.children && item.type !== 'sub-table') {
        findExcludedFields(item.children)
      }
    })
  }

  findExcludedFields(items)

  // 过滤掉子表字段和虚拟字段，只保留主表字段
  const mainData = {}
  Object.keys(formData.value).forEach(key => {
    if (!subTableFields.has(key) && !virtualFields.has(key)) {
      mainData[key] = formData.value[key]
    }
  })

  return mainData
}

// 构建表单数据（与 Web 端保持一致）
function buildFormData() {
  if (!isFormEditable.value) return undefined

  const items = taskDetail.value?.form_config?.items || []
  const mainData = extractMainData(items)
  const subTables = extractSubTables(items)

  // 排除 id 字段
  delete mainData.id

  return {
    main: mainData,
    sub_tables: subTables,
  }
}

async function runBeforeSubmitHooks() {
  if (!isFormEditable.value) return { blocked: false }
  const payload = buildFormData()
  if (!payload) return { blocked: false }
  return executeFormLifecycleHooks(
    taskDetail.value?.form_config?.lifecycleHooks,
    'beforeSubmit',
    taskHookMode.value,
    {
      formCode: taskDetail.value?.form_code,
      formData: formData.value,
      savedId: formData.value?.id,
      payload,
    },
  )
}

async function guardBeforeSubmit() {
  const beforeResult = await runBeforeSubmitHooks()
  if (beforeResult.blocked) {
    uni.showToast({ title: t('form.script.lifecycleBlocked'), icon: 'none' })
    return false
  }
  return true
}

function handleApprove(data) {
  executeAction(async () => {
    if (!(await guardBeforeSubmit())) return
    await approveTaskApi(taskId.value, {
      action: 'approve',
      comment: data.comment || t('workflow.approve'),
      signature: data.signature || undefined,
      form_data: buildFormData(),
    })
  }, t('workflow.approveSuccess'))
}

function handleReject(data) {
  executeAction(async () => {
    if (!(await guardBeforeSubmit())) return
    await approveTaskApi(taskId.value, {
      action: 'reject',
      comment: data.comment,
      form_data: buildFormData(),
    })
  }, t('workflow.rejectSuccess'))
}

function handleReturn(data) {
  executeAction(async () => {
    if (!(await guardBeforeSubmit())) return
    await approveTaskApi(taskId.value, {
      action: 'return',
      comment: data.comment,
      return_to: data.return_to,
      form_data: buildFormData(),
    })
  }, t('workflow.returnSuccess'))
}

function handleTransfer(data) {
  executeAction(
    () => transferTaskApi(taskId.value, {
      to_user_id: data.to_user_id,
      comment: data.comment || t('workflow.transfer'),
    }),
    t('workflow.transferSuccess'),
  )
}

function handleDelegate(data) {
  executeAction(
    () => delegateTaskApi(taskId.value, {
      to_user_id: data.to_user_id,
      comment: data.comment || t('workflow.delegate'),
    }),
    t('workflow.delegateSuccess'),
  )
}

function handleAddSign(data) {
  executeAction(
    () => addSignTaskApi(taskId.value, {
      sign_type: data.sign_type,
      to_user_ids: data.to_user_ids,
      comment: data.comment,
    }),
    t('workflow.addSignSuccess'),
  )
}

function handleHandle(data) {
  executeAction(async () => {
    if (!(await guardBeforeSubmit())) return
    await handleTaskApi(taskId.value, {
      comment: data.comment || t('workflow.handle'),
      form_data: buildFormData(),
    })
  }, t('workflow.handleSuccess'))
}

function handleMarkRead() {
  executeAction(
    () => markCopyReadApi(taskId.value),
    t('workflow.markReadSuccess'),
  )
}

function handleRevise(data) {
  executeAction(async () => {
    if (!(await guardBeforeSubmit())) return
    await reviseTaskApi(taskId.value, {
      form_data: formData.value,
      comment: data.comment || t('workflow.resubmit'),
    })
  }, t('workflow.reviseSuccess'))
}

onLoad((options) => {
  taskId.value = options?.id || options?.taskId || ''
  if (taskId.value) {
    loadTaskDetail()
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
  margin-top: 24rpx;
  
}

.tab-content {
  margin-top: 16rpx;
}

.tab-pane-form {
  min-height: 400rpx;
}

.tab-pane {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  padding: 28rpx;
  min-height: 200rpx;
}

.tab-empty {
  padding: 48rpx 0;
}

.form-section {
  min-height: 100rpx;
}
</style>
