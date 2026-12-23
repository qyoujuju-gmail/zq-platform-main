<script lang="ts" setup>
import type {
  ContractInstance,
  ContractTemplate,
  ContractTemplateListItem,
} from '#/api/online-dev/contract';
import type { VariableConfig } from '#/components/contract-design/store/contractDesignStore';

/**
 * 合同编辑弹窗 - 两步式：基础信息 -> 变量填写
 * 支持：创建、编辑、复制
 */
import { computed, ref, watch } from 'vue';

import { FileText } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDialog,
  ElForm,
  ElFormItem,
  ElIcon,
  ElInput,
  ElMessage,
  ElOption,
  ElScrollbar,
  ElSelect,
} from 'element-plus';

import {
  checkContractNoApi,
  createInstanceApi,
  generateContractNoApi,
  getInstanceDetailApi,
  getTemplateDetailApi,
  getTemplateListApi,
  updateInstanceApi,
} from '#/api/online-dev/contract';
import { ContractRenderer } from '#/components/contract-design/index';
import { predefinedVariables } from '#/components/contract-design/store/contractDesignStore';

interface Props {
  modelValue: boolean;
  contractId?: null | string; // 编辑或复制时传入
  mode?: 'copy' | 'create' | 'edit'; // 模式
}

const props = withDefaults(defineProps<Props>(), {
  contractId: null,
  mode: 'create',
});

const emit = defineEmits<{
  (e: 'saved'): void;
  (e: 'update:modelValue', value: boolean): void;
}>();

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

// 是否编辑模式
const isEditMode = computed(() => props.mode === 'edit');
const isCopyMode = computed(() => props.mode === 'copy');

// 当前步骤：0-基础信息，1-变量填写
const currentStep = ref(0);
const loading = ref(false);

// 表单数据
const basicForm = ref({
  template_id: '',
  title: '',
  contract_no: '',
});

// 合同编号校验状态
const contractNoValid = ref(true);
const contractNoChecking = ref(false);
const contractNoError = ref('');

// 变量数据
const variableData = ref<Record<string, string>>({});

// 模板列表
const templates = ref<ContractTemplateListItem[]>([]);
const loadingTemplates = ref(false);

// 选中的模板详情
const selectedTemplate = ref<ContractTemplate | null>(null);

// 原合同数据（编辑/复制时）
const originalContract = ref<ContractInstance | null>(null);

// 步骤配置
const steps = [
  { title: $t('contract.basicInfo'), index: 1 },
  { title: $t('contract.variableFill'), index: 2 },
];

// 变量配置列表
const variableConfigs = computed<VariableConfig[]>(() => {
  if (!selectedTemplate.value?.template_config) return [];
  const customVars = selectedTemplate.value.template_config.variables || [];
  return [...predefinedVariables, ...customVars];
});

// 模板配置
const templateConfig = computed(() => {
  return selectedTemplate.value?.template_config || null;
});

// 弹窗标题
const dialogTitle = computed(() => {
  if (isEditMode.value) return $t('contract.editDialog');
  if (isCopyMode.value) return $t('contract.copyDialog');
  return $t('contract.createDialog');
});

// 是否可以下一步
const canGoNext = computed(() => {
  if (currentStep.value === 0) {
    return (
      basicForm.value.template_id &&
      basicForm.value.title &&
      basicForm.value.contract_no &&
      contractNoValid.value
    );
  }
  return true;
});

const canGoPrev = computed(() => currentStep.value > 0);
const isLastStep = computed(() => currentStep.value === steps.length - 1);

// 生成合同编号
async function generateContractNo() {
  try {
    const res = await generateContractNoApi();
    basicForm.value.contract_no = res.contract_no;
    contractNoValid.value = true;
    contractNoError.value = '';
  } catch (error) {
    console.error('Generate contract no failed:', error);
  }
}

// 校验合同编号唯一性
let checkTimeout: null | ReturnType<typeof setTimeout> = null;
async function checkContractNo() {
  if (!basicForm.value.contract_no) {
    contractNoValid.value = false;
    contractNoError.value = $t('contract.pleaseInputContractNo');
    return;
  }

  // 防抖
  if (checkTimeout) {
    clearTimeout(checkTimeout);
  }

  checkTimeout = setTimeout(async () => {
    contractNoChecking.value = true;
    try {
      const excludeId = isEditMode.value ? props.contractId : undefined;
      const res = await checkContractNoApi(
        basicForm.value.contract_no,
        excludeId || undefined,
      );
      contractNoValid.value = res.valid;
      contractNoError.value = res.valid
        ? ''
        : $t('contract.contractNoDuplicate');
    } catch (error) {
      console.error('Check contract no failed:', error);
    } finally {
      contractNoChecking.value = false;
    }
  }, 300);
}

// 加载已发布的模板
async function loadTemplates() {
  loadingTemplates.value = true;
  try {
    const res = await getTemplateListApi({
      status: 'published',
      pageSize: 100,
    });
    templates.value = res.items;
  } catch (error) {
    console.error('Load templates failed:', error);
  } finally {
    loadingTemplates.value = false;
  }
}

// 加载模板详情
async function loadTemplateDetail(templateId: string) {
  loading.value = true;
  try {
    selectedTemplate.value = await getTemplateDetailApi(templateId);
  } catch (error) {
    console.error('Load template detail failed:', error);
    ElMessage.error($t('contract.loadTemplateFailed'));
  } finally {
    loading.value = false;
  }
}

// 加载合同数据（编辑/复制时）
async function loadContractData(contractId: string) {
  loading.value = true;
  try {
    const contract = await getInstanceDetailApi(contractId);
    originalContract.value = contract;

    // 恢复基础信息
    if (isCopyMode.value) {
      // 复制模式：生成新的合同编号
      const res = await generateContractNoApi();
      basicForm.value = {
        template_id: contract.template_id || '',
        title: `${contract.title} - 副本`,
        contract_no: res.contract_no,
      };
    } else {
      // 编辑模式：保留原合同编号
      basicForm.value = {
        template_id: contract.template_id || '',
        title: contract.title,
        contract_no: contract.contract_no,
      };
    }

    contractNoValid.value = true;
    contractNoError.value = '';

    // 恢复变量数据
    variableData.value = { ...contract.variable_data };

    // 加载模板详情
    if (contract.template_id) {
      await loadTemplateDetail(contract.template_id);
    }
  } catch (error: any) {
    ElMessage.error(error?.message || $t('contract.loadContractFailed'));
  } finally {
    loading.value = false;
  }
}

// 下一步
async function handleNext() {
  if (!canGoNext.value) {
    if (!basicForm.value.template_id) {
      ElMessage.warning($t('contract.pleaseSelectTemplate'));
    } else if (!basicForm.value.title) {
      ElMessage.warning($t('contract.pleaseInputTitle'));
    } else if (!basicForm.value.contract_no) {
      ElMessage.warning($t('contract.pleaseInputContractNo'));
    } else if (!contractNoValid.value) {
      ElMessage.warning(
        contractNoError.value || $t('contract.contractNoInvalid'),
      );
    }
    return;
  }

  // 如果模板变了，重新加载模板详情
  if (
    !selectedTemplate.value ||
    selectedTemplate.value.id !== basicForm.value.template_id
  ) {
    await loadTemplateDetail(basicForm.value.template_id);
  }

  // 自动填入合同编号到变量中（如果变量中有 contract_no）
  if (basicForm.value.contract_no) {
    variableData.value.contract_no = basicForm.value.contract_no;
  }

  currentStep.value++;
}

// 上一步
function handlePrev() {
  if (currentStep.value > 0) {
    currentStep.value--;
  }
}

// 保存
async function handleSave() {
  loading.value = true;
  try {
    if (isEditMode.value && props.contractId) {
      // 编辑模式：不能修改合同编号
      await updateInstanceApi(props.contractId, {
        title: basicForm.value.title,
        variable_data: variableData.value,
      });
      ElMessage.success($t('contract.saveSuccess'));
    } else {
      // 创建或复制模式：传入合同编号
      await createInstanceApi({
        template_id: basicForm.value.template_id,
        title: basicForm.value.title,
        contract_no: basicForm.value.contract_no,
        variable_data: variableData.value,
      });
      ElMessage.success(
        isCopyMode.value
          ? $t('contract.copySuccess')
          : $t('contract.createSuccess'),
      );
    }

    emit('saved');
    handleClose();
  } catch (error: any) {
    console.error('Save failed:', error);
    ElMessage.error(error.message || $t('contract.saveFailed'));
  } finally {
    loading.value = false;
  }
}

// 关闭弹窗
function handleClose() {
  dialogVisible.value = false;
  // 重置状态
  currentStep.value = 0;
  basicForm.value = {
    template_id: '',
    title: '',
    contract_no: '',
  };
  variableData.value = {};
  selectedTemplate.value = null;
  originalContract.value = null;
  contractNoValid.value = true;
  contractNoChecking.value = false;
  contractNoError.value = '';
}

// 变量值变化
function handleVariableChange(code: string, value: string) {
  variableData.value[code] = value;
}

// 监听弹窗打开
watch(
  () => props.modelValue,
  async (visible) => {
    if (visible) {
      await loadTemplates();
      if (props.contractId && (isEditMode.value || isCopyMode.value)) {
        await loadContractData(props.contractId);
      } else {
        // 创建模式：自动生成合同编号
        await generateContractNo();
      }
    }
  },
);
</script>

<template>
  <ElDialog
    v-model="dialogVisible"
    :show-close="false"
    fullscreen
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    body-class="h-[calc(100vh-106px)]"
    header-class="!pb-0"
  >
    <template #header>
      <div
        class="bg-background-deep mb-4 flex h-14 w-full items-center justify-between rounded-[8px] px-6 shadow-sm"
      >
        <!-- 左侧：Logo和标题 -->
        <div class="flex items-center gap-3">
          <div class="flex items-center gap-2">
            <div
              class="bg-primary flex h-8 w-8 items-center justify-center rounded"
            >
              <span class="text-sm font-bold text-white">C</span>
            </div>
            <span class="text-foreground/70 text-base font-medium">{{
              dialogTitle
            }}</span>
          </div>
        </div>

        <!-- 中间：步骤条 -->
        <div class="absolute left-1/2 flex -translate-x-1/2 items-center">
          <template v-for="(step, index) in steps" :key="index">
            <div
              class="flex cursor-pointer items-center px-4 py-1"
              @click="index < currentStep ? (currentStep = index) : null"
            >
              <div
                class="flex items-center justify-center rounded-full border px-3 py-1 text-sm transition-all"
                :class="[
                  index === currentStep
                    ? 'border-primary text-primary bg-primary/10 font-medium'
                    : index < currentStep
                      ? 'border-primary/50 text-primary/80 bg-transparent'
                      : 'border-border text-muted-foreground bg-transparent',
                ]"
              >
                <span
                  class="mr-2 flex h-5 w-5 items-center justify-center rounded-full text-xs"
                  :class="
                    index === currentStep
                      ? 'bg-primary text-white'
                      : index < currentStep
                        ? 'bg-primary/80 text-white'
                        : 'bg-muted text-muted-foreground'
                  "
                >
                  {{ step.index }}
                </span>
                {{ step.title }}
              </div>
            </div>
            <div
              v-if="index < steps.length - 1"
              class="bg-border h-[1px] w-8"
              :class="{ 'bg-primary/50': index < currentStep }"
            ></div>
          </template>
        </div>

        <!-- 右侧：操作按钮 -->
        <div class="flex items-center gap-3">
          <ElButton v-if="canGoPrev" @click="handlePrev">
            {{ $t('contract.previousStep') }}
          </ElButton>
          <ElButton
            v-if="!isLastStep"
            type="primary"
            :disabled="!canGoNext"
            :loading="loading"
            @click="handleNext"
          >
            {{ $t('contract.nextStep') }}
          </ElButton>
          <ElButton
            v-if="isLastStep"
            type="primary"
            :loading="loading"
            @click="handleSave"
          >
            {{
              isEditMode
                ? $t('contract.save')
                : isCopyMode
                  ? $t('contract.copy')
                  : $t('contract.createContract')
            }}
          </ElButton>
          <ElButton @click="handleClose"> {{ $t('contract.close') }} </ElButton>
        </div>
      </div>
    </template>

    <!-- 步骤内容 -->
    <div class="h-full overflow-hidden">
      <!-- 步骤1: 基础信息 -->
      <div
        v-show="currentStep === 0"
        class="flex h-full items-center justify-center overflow-y-auto"
      >
        <div class="align-self-center w-[600px] translate-y-[-30%]">
          <div class="border-border bg-card rounded-lg border p-8 shadow-sm">
            <h3 class="mb-6 text-center text-lg font-medium">
              {{ $t('contract.basicInfoConfig') }}
            </h3>
            <ElForm
              :model="basicForm"
              label-width="100px"
              label-position="right"
              class="form-content"
            >
              <ElFormItem :label="$t('contract.contractTemplate')" required>
                <ElSelect
                  v-model="basicForm.template_id"
                  :placeholder="$t('contract.selectTemplate')"
                  :loading="loadingTemplates"
                  :disabled="isEditMode"
                  class="w-full"
                  filterable
                >
                  <ElOption
                    v-for="template in templates"
                    :key="template.id"
                    :label="template.name"
                    :value="template.id"
                  >
                    <div class="flex items-center justify-between">
                      <span>{{ template.name }}</span>
                      <span
                        class="text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{ template.code }}
                      </span>
                    </div>
                  </ElOption>
                </ElSelect>
              </ElFormItem>

              <ElFormItem
                :label="$t('contract.contractNoLabel')"
                required
                :error="contractNoError"
              >
                <div class="flex w-full gap-2">
                  <ElInput
                    v-model="basicForm.contract_no"
                    :placeholder="$t('contract.inputContractNo')"
                    maxlength="50"
                    :disabled="isEditMode"
                    :class="{ 'is-error': !contractNoValid && contractNoError }"
                    @input="checkContractNo"
                  />
                  <ElButton
                    v-if="!isEditMode"
                    :loading="contractNoChecking"
                    @click="generateContractNo"
                  >
                    {{ $t('contract.regenerate') }}
                  </ElButton>
                </div>
              </ElFormItem>

              <ElFormItem :label="$t('contract.contractTitleLabel')" required>
                <ElInput
                  v-model="basicForm.title"
                  :placeholder="$t('contract.inputContractTitle')"
                  maxlength="200"
                  show-word-limit
                />
              </ElFormItem>
            </ElForm>

            <!--            <ElEmpty-->
            <!--              v-if="templates.length === 0 && !loadingTemplates"-->
            <!--              description="暂无可用模板，请先发布合同模板"-->
            <!--            />-->
          </div>
        </div>
      </div>

      <!-- 步骤2: 变量填写 -->
      <div v-show="currentStep === 1" class="h-full overflow-hidden">
        <div class="flex h-full gap-4 p-4">
          <!-- 左侧：合同预览 -->
          <div
            class="flex-1 overflow-hidden rounded border border-[var(--el-border-color)]"
          >
            <div
              class="flex h-10 items-center border-b border-[var(--el-border-color)] bg-[var(--el-fill-color-light)] px-4"
            >
              <ElIcon class="mr-2"><FileText /></ElIcon>
              <span class="text-sm font-medium">{{
                $t('contract.contractPreview')
              }}</span>
              <span class="ml-2 text-xs text-[var(--el-text-color-secondary)]">
                {{ $t('contract.variableRealtime') }}
              </span>
            </div>
            <ElScrollbar height="calc(100vh - 180px)">
              <div
                v-loading="loading"
                class="flex justify-center bg-[var(--el-fill-color-light)] p-6"
              >
                <ContractRenderer
                  v-if="templateConfig"
                  :config="templateConfig"
                  v-model:variables="variableData"
                  editable
                  show-border
                  @variable-change="handleVariableChange"
                />
              </div>
            </ElScrollbar>
          </div>

          <!-- 右侧：变量填写 -->
          <!-- <div
            class="w-96 flex-shrink-0 overflow-hidden rounded border border-[var(--el-border-color)]"
          >
            <div
              class="flex h-10 items-center border-b border-[var(--el-border-color)] bg-[var(--el-fill-color-light)] px-4"
            >
              <span class="text-sm font-medium">{{ $t('contract.variableFillForm') }}</span>
            </div>
            <ElScrollbar height="calc(100vh - 180px)">
              <div class="p-4">
                <VariableForm
                  v-if="variableConfigs.length > 0"
                  v-model="variableData"
                  :variables="variableConfigs"
                  @change="handleVariableChange"
                />
                <ElEmpty v-else :description="$t('contract.noVariables')" />
              </div>
            </ElScrollbar>
          </div> -->
        </div>
      </div>
    </div>
  </ElDialog>
</template>
