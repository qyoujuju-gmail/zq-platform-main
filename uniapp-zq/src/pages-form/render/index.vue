<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="pageTitle" show-back />

    <view class="page-content">
      <!-- 列表模式 -->
      <template v-if="mode === 'list'">
        <form-data-list
          ref="listRef"
          :form-code="formCode"
          :form-meta="formMeta"
          @add="handleAdd"
          @view="handleView"
          @edit="handleEdit"
          @delete="handleDelete"
        />
      </template>

      <!-- 表单模式（新增/编辑/查看） -->
      <template v-else>
        <scroll-view class="form-scroll" scroll-y>
          <form-render
            :form-config="formConfig"
            :form-data="formData"
            :readonly="mode === 'view'"
            :is-edit="mode === 'edit'"
            :field-permissions="fieldPermissions"
            :loading="formLoading"
            :errors="formErrors"
            :form-code="formCode"
            :edit-id="editId"
            :mode="mode"
            :route-query="routeQuery"
            @update:form-data="handleFormDataUpdate"
          />
        </scroll-view>

        <!-- 底部操作栏（受列表属性 showConfirmButton 控制） -->
        <view v-if="mode !== 'view' && showConfirmButton" class="form-footer">
          <zq-button type="default" @click="handleCancel">
            {{ t('common.cancel') }}
          </zq-button>
          <zq-button type="primary" :loading="submitting" @click="handleSubmit">
            {{ t('form.submit') }}
          </zq-button>
        </view>
        <view v-else class="form-footer">
          <zq-button type="default" @click="handleBack">
            {{ t('common.back') }}
          </zq-button>
        </view>
      </template>
    </view>
  </view>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import FormRender from '@/components/form-render/form-render.vue'
import { getSubTableInitialRowCount } from '@/utils/subTableRows.js'
import { applyItemDefaultValue } from '@/utils/default-value-resolver.js'
import FormDataList from '@/components/form-render/form-data-list.vue'
import {
  runFormLoadPipeline,
  executeFormLifecycleHooks,
} from '@/utils/form-lifecycle-hooks'
import {
  getFormByCodeApi,
  getFormDataDetailApi,
  createFormDataApi,
  updateFormDataApi,
  getFieldPermissionsApi
} from '@/api/form'

const { t } = useI18n()
const { themeVars } = useTheme()

// 路由参数
const formCode = ref('')
const mode = ref('list') // list | add | edit | view
const editId = ref('')
const routeQuery = ref({})

// 表单元数据
const formMeta = ref(null)
const formLoading = ref(false)

// 表单数据
const formData = reactive({})
const formErrors = reactive({})
const fieldPermissions = ref({})
const submitting = ref(false)

// 列表引用
const listRef = ref(null)

// 页面标题
const pageTitle = computed(() => {
  if (!formMeta.value) return t('form.list')
  const name = formMeta.value.name || ''
  switch (mode.value) {
    case 'add':
      return `${t('form.addData')}${name}`
    case 'edit':
      return `${t('form.editData')}${name}`
    case 'view':
      return `${t('form.viewData')}${name}`
    default:
      return name || t('form.list')
  }
})

// 表单配置
const formConfig = computed(() => {
  return formMeta.value?.form_config || { items: [] }
})

const listConfig = computed(() => formMeta.value?.list_config || {})

const showConfirmButton = computed(() => listConfig.value.showConfirmButton !== false)

const afterSaveAction = computed(() => listConfig.value.afterSaveAction || 'close')

// 加载表单元数据
async function loadFormMeta() {
  if (!formCode.value) return
  
  formLoading.value = true
  try {
    const res = await getFormByCodeApi(formCode.value)
    formMeta.value = res
  } catch (e) {
    console.error('加载表单配置失败:', e)
    uni.showToast({ title: t('form.loadFailed'), icon: 'none' })
  } finally {
    formLoading.value = false
  }
}

// 加载字段权限
async function loadFieldPermissions() {
  if (!formCode.value) return
  
  try {
    const res = await getFieldPermissionsApi(formCode.value)
    fieldPermissions.value = res || {}
  } catch (e) {
    console.error('加载字段权限失败:', e)
    fieldPermissions.value = {}
  }
}

// 加载编辑数据
async function loadEditData() {
  if (!editId.value || !formCode.value) return
  
  formLoading.value = true
  try {
    const res = await getFormDataDetailApi(formCode.value, editId.value)
    // 填充主表数据
    const mainData = res.main || res
    Object.keys(mainData).forEach(key => {
      formData[key] = mainData[key]
    })
    // 填充子表数据
    if (res.sub_tables) {
      Object.keys(res.sub_tables).forEach(key => {
        formData[key] = res.sub_tables[key].map(row => ({
          ...row,
          _id: row.id || `${Date.now()}_${Math.random()}`
        }))
      })
    }
  } catch (e) {
    console.error('加载数据失败:', e)
    uni.showToast({ title: t('form.loadFailed'), icon: 'none' })
  } finally {
    formLoading.value = false
  }
}

// 初始化表单数据
function initFormData() {
  // 清空现有数据
  Object.keys(formData).forEach(key => {
    delete formData[key]
  })
  Object.keys(formErrors).forEach(key => {
    delete formErrors[key]
  })
  
  // 根据表单配置初始化默认值
  const items = formConfig.value.items || []
  initItemsData(items)
}

function initItemsData(items) {
  items.forEach(item => {
    if (item.type === 'grid' && item.columns) {
      item.columns.forEach(col => {
        initItemsData(col.children || [])
      })
    } else if ((item.type === 'tabs' || item.type === 'collapse' || item.type === 'steps') && item.items) {
      item.items.forEach(panel => {
        initItemsData(panel.children || [])
      })
    } else if (item.type === 'sub-table') {
      formData[item.field] = []
      const min = getSubTableInitialRowCount(item.props || {})
      for (let i = 0; i < min; i++) {
        const newRow = { _id: `${Date.now()}_${Math.random()}`, _isEditing: true }
        if (item.children) {
          item.children.forEach(col => {
            const colDefaults = {}
            if (applyItemDefaultValue(colDefaults, col)) {
              newRow[col.field] = colDefaults[col.field]
            } else if (col.props?.multiple) {
              newRow[col.field] = []
            } else {
              newRow[col.field] = null
            }
          })
        }
        formData[item.field].push(newRow)
      }
    } else if (item.field) {
      if (formData[item.field] !== undefined) return

      if (applyItemDefaultValue(formData, item)) {
        return
      }

      switch (item.type) {
          case 'checkbox':
            formData[item.field] = []
            break
          case 'switch':
            formData[item.field] = false
            break
          case 'input-number':
          case 'rate':
          case 'slider':
            formData[item.field] = 0
            break
          default:
            formData[item.field] = null
        }
    }
  })
}

// 校验表单
function validateForm() {
  // 清空错误
  Object.keys(formErrors).forEach(key => {
    delete formErrors[key]
  })
  
  let isValid = true
  const items = formConfig.value.items || []
  
  function validateItems(itemList) {
    itemList.forEach(item => {
      if (item.type === 'grid' && item.columns) {
        item.columns.forEach(col => {
          validateItems(col.children || [])
        })
      } else if ((item.type === 'tabs' || item.type === 'collapse') && item.items) {
        item.items.forEach(panel => {
          validateItems(panel.children || [])
        })
      } else if (item.type === 'sub-table' && item.props?.required) {
        const rows = formData[item.field]
        if (!Array.isArray(rows) || rows.length === 0) {
          formErrors[item.field] =
            `${item.label || ''}${t('form.required')}`
          isValid = false
        }
      } else if (item.field && item.rules) {
        const value = formData[item.field]
        item.rules.forEach(rule => {
          if (rule.required) {
            const isEmpty = value === '' || value === null || value === undefined ||
              (Array.isArray(value) && value.length === 0)
            if (isEmpty) {
              formErrors[item.field] = rule.message || `${item.label}${t('form.required')}`
              isValid = false
            }
          }
        })
      }
    })
  }
  
  validateItems(items)
  return isValid
}

// 提取主表数据
function extractMainData() {
  const mainData = {}
  const items = formConfig.value.items || []
  
  function extractFromItems(itemList) {
    itemList.forEach(item => {
      if (item.type === 'grid' && item.columns) {
        item.columns.forEach(col => {
          extractFromItems(col.children || [])
        })
      } else if ((item.type === 'tabs' || item.type === 'collapse') && item.items) {
        item.items.forEach(panel => {
          extractFromItems(panel.children || [])
        })
      } else if (item.field && item.type !== 'sub-table') {
        // 排除虚拟字段
        if (!item.props?.isVirtualField) {
          mainData[item.field] = formData[item.field]
        }
      }
    })
  }
  
  extractFromItems(items)
  return mainData
}

// 提取子表数据
function extractSubTables() {
  const subTables = {}
  const items = formConfig.value.items || []
  
  function findSubTables(itemList) {
    itemList.forEach(item => {
      if (item.type === 'sub-table' && item.field) {
        const rows = formData[item.field] || []
        subTables[item.field] = rows.map(row => {
          const { _id, _isEditing, ...rest } = row
          return rest
        })
      } else if (item.type === 'grid' && item.columns) {
        item.columns.forEach(col => {
          findSubTables(col.children || [])
        })
      } else if ((item.type === 'tabs' || item.type === 'collapse') && item.items) {
        item.items.forEach(panel => {
          findSubTables(panel.children || [])
        })
      }
    })
  }
  
  findSubTables(items)
  return subTables
}

// 合并更新表单数据（保持 reactive 引用，公式/脚本才能持续生效）
function handleFormDataUpdate(newData) {
  Object.keys(newData).forEach((key) => {
    formData[key] = newData[key]
  })
}

// 提交表单
async function handleSubmit() {
  if (!validateForm()) {
    uni.showToast({ title: t('form.submitFailed'), icon: 'none' })
    return
  }
  
  submitting.value = true
  try {
    const mainData = extractMainData()
    const subTables = extractSubTables()
    const payload = {
      main: mainData,
      sub_tables: subTables
    }

    const hookMode = mode.value === 'add' ? 'add' : 'edit'
    const lifecycleHooks = formConfig.value.lifecycleHooks
    const beforeResult = await executeFormLifecycleHooks(
      lifecycleHooks,
      'beforeSubmit',
      hookMode,
      {
        formCode: formCode.value,
        formData,
        savedId: hookMode === 'edit' ? editId.value : undefined,
        payload,
      },
    )
    if (beforeResult.blocked) {
      uni.showToast({ title: t('form.script.lifecycleBlocked'), icon: 'none' })
      return
    }
    
    const action = afterSaveAction.value
    let createdId = null

    if (mode.value === 'add') {
      const result = await createFormDataApi(formCode.value, payload)
      createdId = result?.id
      await executeFormLifecycleHooks(lifecycleHooks, 'afterSubmitSuccess', 'add', {
        formCode: formCode.value,
        formData,
        savedId: createdId,
        payload,
        response: result,
      })
    } else {
      await updateFormDataApi(formCode.value, editId.value, payload)
      await executeFormLifecycleHooks(lifecycleHooks, 'afterSubmitSuccess', 'edit', {
        formCode: formCode.value,
        formData,
        savedId: editId.value,
        payload,
      })
    }

    uni.showToast({ title: t('form.submitSuccess'), icon: 'success' })

    setTimeout(() => {
      if (action === 'editMode' && mode.value === 'add' && createdId) {
        mode.value = 'edit'
        editId.value = createdId
        loadEditData()
        return
      }
      if (action === 'continueAdd' && mode.value === 'add') {
        editId.value = ''
        initFormData()
        loadFieldPermissions()
        return
      }
      mode.value = 'list'
      listRef.value?.refresh()
    }, 800)
  } catch (e) {
    console.error('提交失败:', e)
    await executeFormLifecycleHooks(
      formConfig.value.lifecycleHooks,
      'afterSubmitFail',
      mode.value === 'add' ? 'add' : 'edit',
      {
        formCode: formCode.value,
        formData,
        error: e,
      },
    )
    uni.showToast({ title: e.message || t('form.submitFailed'), icon: 'none' })
  } finally {
    submitting.value = false
  }
}

// 取消
function handleCancel() {
  mode.value = 'list'
}

// 返回
function handleBack() {
  mode.value = 'list'
}

// 新增
async function handleAdd() {
  mode.value = 'add'
  editId.value = ''
  await runFormLoadPipeline({
    hooks: formConfig.value.lifecycleHooks,
    mode: 'add',
    formCode: formCode.value,
    formData,
    routeQuery: routeQuery.value,
    initForm: () => initFormData(),
    onBlocked: () => {
      mode.value = 'list'
    },
  })
  loadFieldPermissions()
}

// 查看
async function handleView(item) {
  mode.value = 'view'
  editId.value = item.id
  await runFormLoadPipeline({
    hooks: formConfig.value.lifecycleHooks,
    mode: 'view',
    formCode: formCode.value,
    formData,
    editId: item.id,
    routeQuery: routeQuery.value,
    initForm: () => initFormData(),
    fetchDetail: () => loadEditData(),
    onBlocked: () => {
      mode.value = 'list'
    },
  })
  loadFieldPermissions()
}

// 编辑
async function handleEdit(item) {
  mode.value = 'edit'
  editId.value = item.id
  await runFormLoadPipeline({
    hooks: formConfig.value.lifecycleHooks,
    mode: 'edit',
    formCode: formCode.value,
    formData,
    editId: item.id,
    routeQuery: routeQuery.value,
    initForm: () => initFormData(),
    fetchDetail: () => loadEditData(),
    onBlocked: () => {
      mode.value = 'list'
    },
  })
  loadFieldPermissions()
}

// 删除
function handleDelete(item) {
  // 列表组件已处理删除逻辑
}

// 解析路由参数
function parseRouteParams() {
  const pages = getCurrentPages()
  const currentPage = pages[pages.length - 1]
  const options = currentPage?.options || {}
  
  formCode.value = options.code || options.formCode || ''
  mode.value = options.mode || 'list'
  editId.value = options.id || ''
  routeQuery.value = options || {}
}

onMounted(() => {
  parseRouteParams()
  if (formCode.value) {
    loadFormMeta()
  }
})

// 监听页面显示
onShow(() => {
  parseRouteParams()
})
</script>

<style lang="scss" scoped>
.page {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.form-scroll {
  flex: 1;
  height: 0;
}

.form-footer {
  display: flex;
  gap: 24rpx;
  padding: 24rpx 32rpx;
  padding-bottom: calc(24rpx + env(safe-area-inset-bottom));
  background-color: var(--color-bg-card);
  border-top: 1rpx solid var(--color-divider);
}

.form-footer .zq-button {
  flex: 1;
}
</style>
