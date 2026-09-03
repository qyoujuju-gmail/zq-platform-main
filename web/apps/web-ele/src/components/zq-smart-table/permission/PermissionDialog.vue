<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import {
  getRolesApi, getCollaboratorsApi, addCollaboratorApi,
  updateCollaboratorApi, removeCollaboratorApi,
  getFieldPermissionsApi, updateFieldPermissionsApi,
  getRowRulesApi, updateRowRuleApi,
  type TableRole, type Collaborator, type FieldPermMatrix,
  type RowRule,
} from '#/api/smart-table'
import ZqDialog from '#/components/zq-dialog/zq-dialog.vue'
import { ElMessage, ElMessageBox, ElSelect, ElOption, ElTag, ElEmpty } from 'element-plus'
import { Plus, Trash2, Shield, Columns3, Rows3, Users } from '@vben/icons'
import UserSelector from '#/components/zq-form/user-selector/user-selector.vue'
import { $t } from '@vben/locales';
import { SmartItemType } from '#/types/zq-smart-table/table'
const props = defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{
  'update:modelValue': [val: boolean]
}>()

const tableStore = useTableStore()
const activeTab = ref<'collaborators' | 'field-perm' | 'row-rule'>('collaborators')

const roles = ref<TableRole[]>([])
const collaborators = ref<Collaborator[]>([])
const fieldPermMatrix = ref<FieldPermMatrix[]>([])
const rowRules = ref<RowRule[]>([])
const loadingData = ref(false)

const tableId = computed(() => tableStore.activeTableId)

const isDocument = computed(() => tableStore.activeTable?.type === SmartItemType.Document)

const permTabs = computed(() => {
  const all = [
    { key: 'collaborators' as const, label: $t('permission.tabCollaborators'), icon: Users },
    { key: 'field-perm' as const, label: $t('permission.tabFieldPerm'), icon: Columns3 },
    { key: 'row-rule' as const, label: $t('permission.tabRowPerm'), icon: Rows3 },
  ]
  return isDocument.value ? [all[0]] : all
})

const editableRoles = computed(() =>
  roles.value.filter(r => r.role_type !== 'owner')
)

const addUserIds = ref<string[]>([])
const addRoleId = ref('')

async function loadData() {
  if (!tableId.value) return
  loadingData.value = true
  try {
    const [rolesRaw, collabsRaw] = await Promise.all([
      getRolesApi(tableId.value),
      getCollaboratorsApi(tableId.value),
    ])
    roles.value = ((rolesRaw as any)?.data ?? rolesRaw) || []
    collaborators.value = ((collabsRaw as any)?.data ?? collabsRaw) || []

    if (!addRoleId.value && editableRoles.value.length > 0) {
      const editorRole = roles.value.find(r => r.role_type === 'editor')
      addRoleId.value = editorRole?.id || editableRoles.value[0]!.id
    }
  } catch (e) {
    console.error('[Permission] Failed to load data', e)
  } finally {
    loadingData.value = false
  }
}

async function loadFieldPerms() {
  if (!tableId.value) return
  try {
    const raw = await getFieldPermissionsApi(tableId.value)
    const matrix: FieldPermMatrix[] = ((raw as any)?.data ?? raw) || []

    const allFields = tableStore.activeTable?.fields || []
    for (const m of matrix) {
      if (m.fields.length === 0 && allFields.length > 0) {
        m.fields = allFields.map(f => ({
          field_id: f.id,
          access: m.role_type === 'viewer' ? 'read' : 'write',
        }))
      }
    }

    fieldPermMatrix.value = matrix
  } catch (e) {
    console.error('[Permission] Failed to load field permissions', e)
  }
}

async function loadRowRules() {
  if (!tableId.value) return
  try {
    const raw = await getRowRulesApi(tableId.value)
    rowRules.value = ((raw as any)?.data ?? raw) || []
  } catch (e) {
    console.error('[Permission] Failed to load row rules', e)
  }
}

watch(() => props.modelValue, (val) => {
  if (val) {
    if (isDocument.value) {
      activeTab.value = 'collaborators'
    }
    loadData()
  }
})

watch(
  () => tableStore.activeTableId,
  () => {
    if (props.modelValue && isDocument.value) {
      activeTab.value = 'collaborators'
    }
  },
)

watch(activeTab, (tab) => {
  if (tab === 'field-perm') loadFieldPerms()
  else if (tab === 'row-rule') loadRowRules()
})

async function handleAddCollaborator() {
  if (!tableId.value || addUserIds.value.length === 0 || !addRoleId.value) return
  try {
    for (const uid of addUserIds.value) {
      await addCollaboratorApi(tableId.value, {
        subject_type: 'user',
        subject_id: uid,
        role_id: addRoleId.value,
      })
    }
    addUserIds.value = []
    ElMessage.success($t('permission.addSuccess'))
    await loadData()
  } catch (e: any) {
    ElMessage.error(e?.message || $t('permission.addFailed'))
  }
}

async function handleChangeRole(collab: Collaborator, newRoleId: string) {
  if (!tableId.value) return
  try {
    await updateCollaboratorApi(tableId.value, collab.id, { role_id: newRoleId })
    collab.role_id = newRoleId
    const role = roles.value.find(r => r.id === newRoleId)
    if (role) {
      collab.role_name = role.name
      collab.role_type = role.role_type
    }
  } catch (e: any) {
    ElMessage.error(e?.message || $t('permission.updateFailed'))
  }
}

async function handleRemoveCollaborator(collab: Collaborator) {
  if (!tableId.value) return
  try {
    await ElMessageBox.confirm($t('permission.removeConfirm', { name: collab.subject_name || collab.subject_id }), $t('permission.removeCollaborator'))
    await removeCollaboratorApi(tableId.value, collab.id)
    ElMessage.success($t('permission.removed'))
    await loadData()
  } catch {}
}

function getRoleColor(roleType?: string) {
  switch (roleType) {
    case 'owner': return '#e6a23c'
    case 'manager': return '#409eff'
    case 'editor': return '#67c23a'
    case 'viewer': return '#909399'
    default: return '#606266'
  }
}

function getRoleLabel(roleType?: string) {
  switch (roleType) {
    case 'owner': return $t('permission.roleOwner')
    case 'manager': return $t('permission.roleManager')
    case 'editor': return $t('permission.roleEditor')
    case 'viewer': return $t('permission.roleViewer')
    default: return $t('permission.roleCustom')
  }
}

function getFieldName(fieldId: string) {
  const field = tableStore.activeTable?.fields.find(f => f.id === fieldId)
  return field?.name || fieldId
}

function getAccessLabel(access: string) {
  switch (access) {
    case 'write': return $t('permission.accessWrite')
    case 'read': return $t('permission.accessRead')
    case 'hidden': return $t('permission.accessHidden')
    default: return access
  }
}

function getAccessColor(access: string) {
  switch (access) {
    case 'write': return '#67c23a'
    case 'read': return '#409eff'
    case 'hidden': return '#f56c6c'
    default: return '#909399'
  }
}

function cycleAccess(matrix: FieldPermMatrix, fieldIndex: number) {
  const field = matrix.fields[fieldIndex]
  if (!field) return
  const cycle = ['write', 'read', 'hidden']
  const idx = cycle.indexOf(field.access)
  field.access = cycle[(idx + 1) % cycle.length]!
}

async function saveFieldPerms(matrix: FieldPermMatrix) {
  if (!tableId.value) return
  try {
    await updateFieldPermissionsApi(tableId.value, {
      role_id: matrix.role_id,
      permissions: matrix.fields,
    })
    ElMessage.success($t('permission.fieldPermSaved'))
  } catch (e: any) {
    ElMessage.error(e?.message || $t('permission.saveFailed'))
  }
}

function getRowRuleForRole(roleId: string, ruleType: string) {
  return rowRules.value.find(r => r.role_id === roleId && r.rule_type === ruleType)
}

async function handleRowRuleModeChange(roleId: string, ruleType: string, mode: string) {
  if (!tableId.value) return
  try {
    await updateRowRuleApi(tableId.value, {
      role_id: roleId,
      rule_type: ruleType,
      mode,
      conditions: [],
    })
    ElMessage.success($t('permission.rowPermUpdated'))
    await loadRowRules()
  } catch (e: any) {
    ElMessage.error(e?.message || $t('permission.updateFailed'))
  }
}
</script>

<template>
  <ZqDialog
    :model-value="props.modelValue"
    @update:model-value="emit('update:modelValue', $event)"
    :title="$t('permission.title')"
    width="720px"
    :show-footer="false"
    content-height="520px"
  >
    <!-- Tabs -->
    <div class="perm-tabs">
      <div
        v-for="tab in permTabs"
        :key="tab.key"
        class="perm-tab"
        :class="{ active: activeTab === tab.key }"
        @click="activeTab = tab.key"
      >
        <component :is="tab.icon" class="tab-icon" />
        <span>{{ tab.label }}</span>
      </div>
    </div>

    <!-- Collaborators Panel -->
    <div v-if="activeTab === 'collaborators'" class="perm-panel">
      <div v-if="isDocument" class="perm-hint" style="margin-bottom: 12px;">
        <Shield class="hint-icon" />
        <span>{{ $t('permission.documentScopeHint') }}</span>
      </div>
      <!-- Add collaborator -->
      <div class="add-collab-row">
        <UserSelector
          v-model="addUserIds"
          :multiple="true"
          :placeholder="$t('permission.searchUser')"
          style="flex: 1;"
        />
        <ElSelect v-model="addRoleId" style="width: 120px; margin-left: 8px;" size="default">
          <ElOption
            v-for="role in editableRoles"
            :key="role.id"
            :label="role.name"
            :value="role.id"
          />
        </ElSelect>
        <button class="add-btn" @click="handleAddCollaborator" :disabled="addUserIds.length === 0">
          <Plus class="add-btn-icon" />
          {{ $t('permission.invite') }}
        </button>
      </div>

      <!-- Collaborator list -->
      <div class="collab-list">
        <div v-for="collab in collaborators" :key="collab.id" class="collab-item">
          <div class="collab-avatar">
            {{ (collab.subject_name || '?').charAt(0) }}
          </div>
          <div class="collab-info">
            <div class="collab-name">{{ collab.subject_name || collab.subject_id }}</div>
            <div class="collab-type">{{ collab.subject_type === 'user' ? $t('permission.subjectUser') : collab.subject_type === 'dept' ? $t('permission.subjectDept') : $t('permission.subjectRole') }}</div>
          </div>
          <div class="collab-actions">
            <ElSelect
              :model-value="collab.role_id"
              @update:model-value="(val: string) => handleChangeRole(collab, val)"
              size="small"
              style="width: 100px;"
              :disabled="collab.role_type === 'owner'"
            >
              <ElOption
                v-for="role in roles"
                :key="role.id"
                :label="role.name"
                :value="role.id"
              />
            </ElSelect>
            <button
              v-if="collab.role_type !== 'owner'"
              class="remove-btn"
              @click="handleRemoveCollaborator(collab)"
            >
              <Trash2 class="remove-icon" />
            </button>
          </div>
        </div>
        <ElEmpty v-if="collaborators.length === 0" :description="$t('permission.noCollaborators')" :image-size="60" />
      </div>
    </div>

    <!-- Field Permission Panel -->
    <div v-if="activeTab === 'field-perm'" class="perm-panel">
      <div class="perm-hint" style="margin-bottom: 12px;">
        <Shield class="hint-icon" />
        <span>{{ $t('permission.fieldPermTip') }}</span>
      </div>

      <div v-for="matrix in fieldPermMatrix.filter(m => m.role_type !== 'owner')" :key="matrix.role_id" class="field-perm-section">
        <div class="field-perm-header">
          <ElTag :color="getRoleColor(matrix.role_type)" effect="dark" size="small" style="border: none;">
            {{ matrix.role_name }}
          </ElTag>
          <button class="save-btn" @click="saveFieldPerms(matrix)">{{ $t('common.save') }}</button>
        </div>
        <div class="field-perm-grid">
          <div
            v-for="(fp, idx) in matrix.fields"
            :key="fp.field_id"
            class="field-perm-cell"
            @click="cycleAccess(matrix, idx)"
          >
            <span class="fp-field-name">{{ getFieldName(fp.field_id) }}</span>
            <span class="fp-access" :style="{ color: getAccessColor(fp.access) }">
              {{ getAccessLabel(fp.access) }}
            </span>
          </div>
        </div>
        <div v-if="matrix.fields.length === 0" class="field-perm-empty">
          {{ $t('permission.noFieldPerm') }}
        </div>
      </div>

    </div>

    <!-- Row Rule Panel -->
    <div v-if="activeTab === 'row-rule'" class="perm-panel">
      <div class="perm-hint" style="margin-bottom: 12px;">
        <Shield class="hint-icon" />
        <span>{{ $t('permission.rowPermTip') }}</span>
      </div>

      <div
        v-for="role in roles.filter(r => r.role_type !== 'owner' && r.role_type !== 'manager')"
        :key="role.id"
        class="row-rule-section"
      >
        <div class="row-rule-header">
          <ElTag :color="getRoleColor(role.role_type)" effect="dark" size="small" style="border: none;">
            {{ role.name }}
          </ElTag>
        </div>

        <div class="row-rule-row">
          <span class="rule-label">{{ $t('permission.viewRecords') }}</span>
          <ElSelect
            :model-value="getRowRuleForRole(role.id, 'view')?.mode || 'all'"
            @update:model-value="(val: string) => handleRowRuleModeChange(role.id, 'view', val)"
            size="small"
            style="width: 160px;"
          >
            <ElOption :label="$t('permission.allRecords')" value="all" />
            <ElOption :label="$t('permission.creatorOnly')" value="creator_only" />
          </ElSelect>
        </div>

        <div class="row-rule-row">
          <span class="rule-label">{{ $t('permission.editRecords') }}</span>
          <ElSelect
            :model-value="getRowRuleForRole(role.id, 'edit')?.mode || 'all'"
            @update:model-value="(val: string) => handleRowRuleModeChange(role.id, 'edit', val)"
            size="small"
            style="width: 160px;"
          >
            <ElOption :label="$t('permission.allRecords')" value="all" />
            <ElOption :label="$t('permission.creatorOnly')" value="creator_only" />
          </ElSelect>
        </div>
      </div>
    </div>
  </ZqDialog>
</template>

<style scoped>
.perm-tabs {
  display: flex;
  gap: 4px;
  padding: 0 0 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  margin-bottom: 16px;
}

.perm-tab {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s;
}

.perm-tab:hover {
  background: var(--el-fill-color-light);
  color: var(--el-text-color-primary);
}

.perm-tab.active {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  font-weight: 500;
}

.tab-icon {
  width: 16px;
  height: 16px;
}

.perm-panel {
  min-height: 300px;
}

.add-collab-row {
  display: flex;
  align-items: center;
  margin-bottom: 16px;
}

.add-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-left: 8px;
  padding: 8px 16px;
  font-size: 13px;
  color: #fff;
  background: var(--el-color-primary);
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: opacity 0.15s;
  white-space: nowrap;
}

.add-btn:hover { opacity: 0.85; }
.add-btn:disabled { opacity: 0.5; cursor: not-allowed; }

.add-btn-icon { width: 14px; height: 14px; }

.collab-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.collab-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-radius: 8px;
  transition: background 0.15s;
}

.collab-item:hover {
  background: var(--el-fill-color-light);
}

.collab-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, #8b9dff 0%, #a78bfa 100%);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
  flex-shrink: 0;
}

.collab-info {
  flex: 1;
  min-width: 0;
}

.collab-name {
  font-size: 14px;
  color: var(--el-text-color-primary);
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.collab-type {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 2px;
}

.collab-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.remove-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--el-text-color-secondary);
  cursor: pointer;
  transition: all 0.15s;
}

.remove-btn:hover {
  background: var(--el-color-danger-light-9);
  color: var(--el-color-danger);
}

.remove-icon { width: 14px; height: 14px; }

.perm-hint {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  background: var(--el-color-info-light-9);
  border-radius: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.hint-icon { width: 16px; height: 16px; flex-shrink: 0; }

.field-perm-section {
  margin-bottom: 16px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  padding: 12px;
}

.field-perm-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.save-btn {
  padding: 4px 12px;
  font-size: 12px;
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: opacity 0.15s;
}

.save-btn:hover { opacity: 0.8; }

.field-perm-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.field-perm-cell {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: var(--el-fill-color-lighter);
  border-radius: 6px;
  font-size: 12px;
  cursor: pointer;
  transition: background 0.15s;
  user-select: none;
}

.field-perm-cell:hover {
  background: var(--el-fill-color);
}

.fp-field-name {
  color: var(--el-text-color-primary);
}

.fp-access {
  font-weight: 500;
  font-size: 11px;
}

.field-perm-empty {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  text-align: center;
  padding: 12px;
}

.row-rule-section {
  margin-bottom: 16px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  padding: 12px;
}

.row-rule-header {
  margin-bottom: 10px;
}

.row-rule-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.rule-label {
  font-size: 13px;
  color: var(--el-text-color-primary);
  width: 100px;
  flex-shrink: 0;
}
</style>
