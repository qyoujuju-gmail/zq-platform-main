<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="pageTitle" show-back />

    <view class="page-content">
      <!-- 加载状态 -->
      <view v-if="loading" class="loading-state">
        <zq-loading type="zq" vertical :text="t('common.loading')" />
      </view>

      <!-- 表单内容 -->
      <scroll-view v-else class="form-scroll" scroll-y>
        <view class="form-content">
          <!-- 流程标题（发起流程时显示） -->
          <view v-if="isWorkflow && mode === 'add'" class="workflow-title-section">
            <zq-input
              v-model="workflowTitle"
              :label="t('workflow.workflowTitle')"
              :placeholder="t('workflow.titlePlaceholder')"
              :maxlength="100"
              required
              :border="false"
            />
            <!-- <view class="workflow-title-hint">
              <text>{{ t('workflow.titleHint') }}</text>
            </view> -->
          </view>

          <form-render
            :form-config="formConfig"
            :form-data="formData"
            :readonly="mode === 'view'"
            :is-edit="mode === 'edit'"
            :field-permissions="fieldPermissions"
            :errors="formErrors"
            :form-code="formCode"
            :edit-id="editId"
            :mode="mode"
            :route-query="routeQuery"
            @update:form-data="handleFormDataUpdate"
            @select-item="handleSelectItemChange"
          />
        </view>
      </scroll-view>

      <!-- 底部操作栏（受列表属性 showConfirmButton 控制） -->
      <view v-if="mode !== 'view' && showConfirmButton" class="form-footer">
        <view class="form-footer__btn">
          <zq-button type="default" block @click="handleCancel">
            {{ t('common.cancel') }}
          </zq-button>
        </view>
        <view class="form-footer__btn">
          <zq-button type="primary" block :loading="submitting" @click="handleSubmit">
            {{ t('form.submit') }}
          </zq-button>
        </view>
      </view>
      <view v-else-if="mode === 'view'" class="form-footer">
        <view class="form-footer__btn">
          <zq-button v-if="showListEditButton" type="primary" block @click="handleEdit">
            {{ t('common.edit') }}
          </zq-button>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { getContentHeight, getSafeAreaBottom } from '@/utils/platform'
import FormRender from '@/components/form-render/form-render.vue'
import { getSubTableInitialRowCount } from '@/utils/subTableRows.js'
import { applyItemDefaultValue } from '@/utils/default-value-resolver.js'
import { hasReverseAutoFillEnabled } from '@/composables/useReverseAutoFill'
import {
  runFormLoadPipeline,
  executeFormLifecycleHooks,
} from '@/utils/form-lifecycle-hooks'
import {
  getFormByCodeApi,
  getFormDataDetailApi,
  createFormDataApi,
  updateFormDataApi,
  getFieldPermissionsApi,
  getFormPermissionsApi
} from '@/api/form'
import { startWorkflowApi, getWorkflowByCodeApi, getPublishedFormCode, getPublishedFlowDefinition } from '@/api/workflow'

const { t } = useI18n()
const { themeVars } = useTheme()

// 底部操作栏高度：padding-top(24rpx) + button高度(88rpx) + padding-bottom(24rpx) + safe-area
const FOOTER_HEIGHT = uni.upx2px(136) + getSafeAreaBottom()
const scrollHeight = getContentHeight(true, false, false, FOOTER_HEIGHT)

// 路由参数
const formCode = ref('')
const editId = ref('')
const mode = ref('view') // view | add | edit
const isWorkflow = ref(false)
const workflowCode = ref('')
const workflowName = ref('')
const workflowTitle = ref('')
const routeQuery = ref({})

// 表单元数据
const formMeta = ref(null)
const loading = ref(false)

// 表单数据
const formData = reactive({})
const formErrors = reactive({})
const fieldPermissions = ref({})
const permissions = ref({
  view: false,
  add: false,
  edit: false,
  delete: false
})
const submitting = ref(false)

// 值关联字段配置
const valueLinkFields = ref([])

// 页面标题
const pageTitle = computed(() => {
  const name = formMeta.value?.name || ''
  switch (mode.value) {
    case 'add':
      return `${t('form.addData')}${name ? ' - ' + name : ''}`
    case 'edit':
      return `${t('form.editData')}${name ? ' - ' + name : ''}`
    default:
      return `${t('form.viewData')}${name ? ' - ' + name : ''}`
  }
})

// 表单配置
const formConfig = computed(() => {
  return formMeta.value?.form_config || { items: [] }
})

const listConfig = computed(() => formMeta.value?.list_config || {})

const showConfirmButton = computed(() => listConfig.value.showConfirmButton !== false)

const showListEditButton = computed(() => {
  const cfg = listConfig.value.buttons || {}
  return (cfg.showEdit ?? false) && !!permissions.value.edit
})

// 提取启用值关联的字段配置
watch(
  () => formConfig.value.items,
  (items) => {
    if (items && items.length > 0) {
      valueLinkFields.value = extractValueLinkFields(items)
    }
  },
  { immediate: true }
)

// 提取启用值关联的字段配置
function extractValueLinkFields(items, result = []) {
  if (!items || !Array.isArray(items)) return result
  
  for (const item of items) {
    // 检查是否启用了值关联（关联自动填充字段不与值关联混用）
    if (
      item.props?.enableValueLink &&
      item.props?.valueSourceField &&
      item.props?.valueDisplayField &&
      !hasReverseAutoFillEnabled(item)
    ) {
      result.push({
        field: item.field,
        sourceField: item.props.valueSourceField,
        displayField: item.props.valueDisplayField
      })
    }
    
    // 递归处理嵌套结构
    if (item.type === 'grid' && item.columns) {
      for (const col of item.columns) {
        extractValueLinkFields(col.children || [], result)
      }
    }
    if ((item.type === 'tabs' || item.type === 'collapse') && item.items) {
      for (const panel of item.items) {
        extractValueLinkFields(panel.children || [], result)
      }
    }
    if (item.children && item.type !== 'sub-table') {
      extractValueLinkFields(item.children, result)
    }
  }
  
  return result
}

// 执行值关联
function executeValueLink(sourceField) {
  if (valueLinkFields.value.length === 0) return
  
  // 找到依赖该源字段的所有字段
  const dependentFields = valueLinkFields.value.filter(f => f.sourceField === sourceField)
  
  for (const fieldConfig of dependentFields) {
    const { field, displayField } = fieldConfig
    
    // 获取关联值
    let linkedValue = ''
    
    // 从 _selectedItem 获取
    const selectedItem = formData[`${sourceField}_selectedItem`]
    if (selectedItem && typeof selectedItem === 'object') {
      linkedValue = selectedItem[displayField] ?? ''
    }
    
    // 从 _selectedItems 获取（多选情况，取第一个）
    if (!linkedValue) {
      const selectedItems = formData[`${sourceField}_selectedItems`]
      if (Array.isArray(selectedItems) && selectedItems.length > 0) {
        const firstItem = selectedItems[0]
        if (typeof firstItem === 'object' && firstItem !== null) {
          linkedValue = firstItem[displayField] ?? ''
        }
      }
    }
    
    // 更新字段值
    if (linkedValue !== '' && linkedValue !== undefined && linkedValue !== null) {
      formData[field] = linkedValue
    }
  }
}

// 加载表单元数据
async function loadFormMeta() {
  if (!formCode.value) return
  loading.value = true
  try {
    const res = await getFormByCodeApi(formCode.value)
    formMeta.value = res
  } catch (e) {
    console.error('加载表单配置失败:', e)
    uni.showToast({ title: t('form.loadFailed'), icon: 'none' })
  } finally {
    if (mode.value === 'add') {
      loading.value = false
    }
  }
}

// 加载权限
async function loadPermissions() {
  try {
    const res = await getFormPermissionsApi(formCode.value)
    permissions.value = res
  } catch (e) {
    console.error('加载权限失败:', e)
  }
}

// 加载字段权限
async function loadFieldPermissions() {
  try {
    const res = await getFieldPermissionsApi(formCode.value)
    fieldPermissions.value = res || {}
  } catch (e) {
    console.error('加载字段权限失败:', e)
    fieldPermissions.value = {}
  }
}

// 初始化流程发起上下文（已发布表单 + 发起人字段权限）
async function initWorkflowStartContext() {
  if (!workflowCode.value) return
  try {
    const workflowDef = await getWorkflowByCodeApi(workflowCode.value)
    const publishedFormCode = getPublishedFormCode(workflowDef)
    if (publishedFormCode) {
      formCode.value = publishedFormCode
    }

    const flowDef = getPublishedFlowDefinition(workflowDef)
    const startNode = flowDef?.nodes
    if (startNode?.type === 'start' && startNode?.config?.formPermissions) {
      const accessMap = { editable: 'write', readonly: 'read', hidden: 'hidden' }
      const map = {}
      startNode.config.formPermissions.forEach(p => {
        map[p.field] = {
          permission_type: accessMap[p.access] || 'write',
        }
      })
      fieldPermissions.value = map
    }
  } catch (e) {
    console.error('加载流程发起人字段权限失败:', e)
  }
}

// 加载编辑数据
async function loadEditData() {
  if (!editId.value || !formCode.value) return
  loading.value = true
  try {
    const res = await getFormDataDetailApi(formCode.value, editId.value)
    const mainData = res.main || res
    Object.keys(mainData).forEach(key => {
      formData[key] = mainData[key]
    })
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
    loading.value = false
  }
}

// 处理表单数据更新（reactive 对象不能直接赋值替换）
function handleFormDataUpdate(newData) {
  Object.keys(newData).forEach(key => {
    const oldValue = formData[key]
    formData[key] = newData[key]
    
    // 如果值发生变化，进行实时校验并清除错误
    if (oldValue !== newData[key]) {
      // 检查是否是子表单数据
      const subTableItem = findSubTableItem(formConfig.value.items || [], key)
      if (subTableItem && Array.isArray(newData[key])) {
        // 子表单数据变化，校验所有行
        validateSubTableRealtime(subTableItem, newData[key])
      } else {
        validateFieldRealtime(key, newData[key])
      }
    }
  })
}

// 实时校验单个字段（用于清除错误）
function validateFieldRealtime(field, value) {
  // 查找字段配置
  const item = findFieldItem(formConfig.value.items || [], field)
  if (!item) return
  
  // 检查必填
  const isItemRequired = item.props?.required || (item.rules || []).some(r => r.required)
  const isEmpty = value === '' || value === null || value === undefined ||
    (Array.isArray(value) && value.length === 0)
  
  if (isItemRequired && isEmpty) {
    // 仍然为空，保持错误
    return
  }
  
  // 检查正则
  if (item.regList && item.regList.length > 0 && !isEmpty) {
    for (const reg of item.regList) {
      if (reg.pattern && reg.message) {
        try {
          const regex = parseRegex(reg.pattern)
          if (regex && !regex.test(String(value))) {
            formErrors[field] = reg.message
            return
          }
        } catch (e) {
          // 忽略无效正则
        }
      }
    }
  }
  
  // 校验通过，清除错误
  if (formErrors[field]) {
    delete formErrors[field]
  }
}

// 查找字段配置
function findFieldItem(items, field) {
  for (const item of items) {
    if (item.field === field) return item
    
    if (item.type === 'grid' && item.columns) {
      for (const col of item.columns) {
        const found = findFieldItem(col.children || [], field)
        if (found) return found
      }
    }
    if ((item.type === 'tabs' || item.type === 'collapse') && item.items) {
      for (const panel of item.items) {
        const found = findFieldItem(panel.children || [], field)
        if (found) return found
      }
    }
    if (item.children && item.type !== 'sub-table') {
      const found = findFieldItem(item.children, field)
      if (found) return found
    }
  }
  return null
}

// 查找子表单配置
function findSubTableItem(items, field) {
  for (const item of items) {
    if (item.type === 'sub-table' && item.field === field) return item
    
    if (item.type === 'grid' && item.columns) {
      for (const col of item.columns) {
        const found = findSubTableItem(col.children || [], field)
        if (found) return found
      }
    }
    if ((item.type === 'tabs' || item.type === 'collapse') && item.items) {
      for (const panel of item.items) {
        const found = findSubTableItem(panel.children || [], field)
        if (found) return found
      }
    }
    if (item.children) {
      const found = findSubTableItem(item.children, field)
      if (found) return found
    }
  }
  return null
}

// 子表单实时校验
function validateSubTableRealtime(subTableItem, rows) {
  const children = subTableItem.children || []
  const subTableField = subTableItem.field
  
  rows.forEach((row, rowIndex) => {
    children.forEach(child => {
      const errorKey = `${subTableField}[${rowIndex}].${child.field}`
      const value = row[child.field]
      
      // 检查必填
      const isChildRequired = child.props?.required || (child.rules || []).some(r => r.required)
      const isEmpty = value === '' || value === null || value === undefined ||
        (Array.isArray(value) && value.length === 0)
      
      if (isChildRequired && isEmpty) {
        // 仍然为空，保持错误（如果已有错误）
        return
      }
      
      // 检查正则
      if (child.regList && child.regList.length > 0 && !isEmpty) {
        for (const reg of child.regList) {
          if (reg.pattern && reg.message) {
            try {
              const regex = parseRegex(reg.pattern)
              if (regex && !regex.test(String(value))) {
                formErrors[errorKey] = reg.message
                return
              }
            } catch (e) {
              // 忽略无效正则
            }
          }
        }
      }
      
      // 校验通过，清除错误
      if (formErrors[errorKey]) {
        delete formErrors[errorKey]
      }
    })
  })
}

// 处理选中项变化（用于值关联）
function handleSelectItemChange(data) {
  const { field, selectedItem, selectedItems } = data
  // 存储选中项完整数据
  formData[`${field}_selectedItem`] = selectedItem
  formData[`${field}_selectedItems`] = selectedItems
  // 触发值关联
  executeValueLink(field)
}

// 初始化表单数据
function initFormData() {
  Object.keys(formData).forEach(key => {
    delete formData[key]
  })
  Object.keys(formErrors).forEach(key => {
    delete formErrors[key]
  })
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
      } else if (item.type === 'sub-table') {
        if (item.props?.required) {
          const rows = formData[item.field]
          if (!Array.isArray(rows) || rows.length === 0) {
            formErrors[item.field] = `${item.label || ''}${t('form.required')}`
            isValid = false
          }
        }
        // 子表单校验
        const subTableData = formData[item.field] || []
        const children = item.children || []
        subTableData.forEach((row, rowIndex) => {
          children.forEach(child => {
            const errorKey = `${item.field}[${rowIndex}].${child.field}`
            const value = row[child.field]
            
            // 必填校验（支持 props.required 和 rules 中的 required）
            const isChildRequired = child.props?.required || (child.rules || []).some(r => r.required)
            if (isChildRequired) {
              const isEmpty = value === '' || value === null || value === undefined ||
                (Array.isArray(value) && value.length === 0)
              if (isEmpty) {
                formErrors[errorKey] = `${child.label}${t('form.required')}`
                isValid = false
              }
            }
            
            // 正则校验（仅当有值且没有错误时）
            if (!formErrors[errorKey] && child.regList && child.regList.length > 0 && value !== '' && value !== null && value !== undefined) {
              for (const reg of child.regList) {
                if (reg.pattern && reg.message) {
                  try {
                    const regex = parseRegex(reg.pattern)
                    if (regex && !regex.test(String(value))) {
                      formErrors[errorKey] = reg.message
                      isValid = false
                      break
                    }
                  } catch (e) {
                    console.error('Invalid regex:', reg.pattern, e)
                  }
                }
              }
            }
          })
        })
      } else if (item.field) {
        const value = formData[item.field]
        
        // 必填校验（支持 props.required 和 rules 中的 required）
        const isItemRequired = item.props?.required || (item.rules || []).some(r => r.required)
        if (isItemRequired) {
          const isEmpty = value === '' || value === null || value === undefined ||
            (Array.isArray(value) && value.length === 0)
          if (isEmpty) {
            formErrors[item.field] = `${item.label}${t('form.required')}`
            isValid = false
          }
        }
        
        // 正则校验（仅当有值且没有错误时）
        if (!formErrors[item.field] && item.regList && item.regList.length > 0 && value !== '' && value !== null && value !== undefined) {
          for (const reg of item.regList) {
            if (reg.pattern && reg.message) {
              try {
                const regex = parseRegex(reg.pattern)
                if (regex && !regex.test(String(value))) {
                  formErrors[item.field] = reg.message
                  isValid = false
                  break
                }
              } catch (e) {
                console.error('Invalid regex:', reg.pattern, e)
              }
            }
          }
        }
      }
    })
  }

  validateItems(items)
  return isValid
}

// 解析正则表达式字符串
function parseRegex(pattern) {
  if (!pattern) return null
  try {
    // 解析正则字符串，例如 "/^...$/" 或 "/^...$/i"
    const match = pattern.match(/^\/(.+)\/([gim]*)$/)
    if (match) {
      return new RegExp(match[1], match[2])
    }
    // 尝试直接创建（兼容不带斜杠的情况）
    return new RegExp(pattern)
  } catch (e) {
    console.error('Invalid regex pattern:', pattern, e)
    return null
  }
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

// 提交表单
async function handleSubmit() {
  if (!validateForm()) {
    uni.showToast({ title: t('form.submitFailed'), icon: 'none' })
    return
  }

  if (isWorkflow.value && mode.value === 'add' && !workflowTitle.value.trim()) {
    uni.showToast({ title: t('workflow.titleRequired'), icon: 'none' })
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

    if (isWorkflow.value && mode.value === 'add') {
      await startWorkflowApi({
        workflow_code: workflowCode.value,
        title: workflowTitle.value.trim(),
        form_data: { main: mainData, sub_tables: subTables },
      })
      await executeFormLifecycleHooks(lifecycleHooks, 'afterSubmitSuccess', 'add', {
        formCode: formCode.value,
        formData,
        payload,
      })
      uni.showToast({ title: t('form.submitSuccess'), icon: 'success' })
      setTimeout(() => {
        // 跳转到审批中心的“我发起的”
        uni.navigateBack({ delta: 2 })
      }, 1500)
    } else if (mode.value === 'add') {
      const result = await createFormDataApi(formCode.value, payload)
      await executeFormLifecycleHooks(lifecycleHooks, 'afterSubmitSuccess', 'add', {
        formCode: formCode.value,
        formData,
        savedId: result?.id,
        payload,
        response: result,
      })
      uni.showToast({ title: t('form.submitSuccess'), icon: 'success' })
      setTimeout(() => {
        uni.navigateBack()
      }, 1500)
    } else {
      await updateFormDataApi(formCode.value, editId.value, payload)
      await executeFormLifecycleHooks(lifecycleHooks, 'afterSubmitSuccess', 'edit', {
        formCode: formCode.value,
        formData,
        savedId: editId.value,
        payload,
      })
      uni.showToast({ title: t('form.submitSuccess'), icon: 'success' })
      setTimeout(() => {
        uni.navigateBack()
      }, 1500)
    }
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
  uni.navigateBack()
}

// 编辑
function handleEdit() {
  mode.value = 'edit'
}

// 使用 UniApp 的 onLoad 生命周期接收页面参数
onLoad(async (options) => {
  formCode.value = options.code || ''
  editId.value = options.id || ''
  mode.value = options.mode || 'view'
  routeQuery.value = options || {}
  isWorkflow.value = options.workflow === 'true'
  workflowCode.value = options.workflowCode || ''
  workflowName.value = decodeURIComponent(options.workflowName || '')
  workflowTitle.value = workflowName.value

  if (isWorkflow.value && workflowCode.value && mode.value === 'add') {
    await initWorkflowStartContext()
  }

  if (formCode.value) {
    await loadFormMeta()

    const currentEditId =
      mode.value !== 'add' && editId.value ? editId.value : undefined

    const { loaded } = await runFormLoadPipeline({
      hooks: formConfig.value.lifecycleHooks,
      mode: mode.value,
      formCode: formCode.value,
      formData,
      editId: currentEditId,
      routeQuery: options,
      initForm: () => {
        if (mode.value === 'add') initFormData()
      },
      fetchDetail: currentEditId ? () => loadEditData() : undefined,
      onBlocked: () => {
        uni.navigateBack()
      },
    })

    if (!loaded) return

    loadPermissions()
    if (!(isWorkflow.value && mode.value === 'add' && workflowCode.value)) {
      loadFieldPermissions()
    }
  }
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

.loading-state {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
}

.form-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}

// .form-content {
//   margin: 12rpx;
// }

/* 流程标题输入区域 */
.workflow-title-section {
  background-color: var(--color-bg-card);
  padding: 24rpx 8rpx;
  // margin-bottom: 24rpx;
  border-radius: 40rpx;
  margin: 24rpx 24rpx 0 24rpx;
}

.workflow-title-hint {
  margin-top: 12rpx;
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

.form-footer {
  display: flex;
  gap: 24rpx;
  padding: 24rpx 32rpx;
  padding-bottom: calc(24rpx + env(safe-area-inset-bottom));
  background-color: var(--color-bg-card);
  border-top: 1rpx solid var(--color-divider);
  flex-shrink: 0;
}

.form-footer__btn {
  flex: 1;
}
</style>
