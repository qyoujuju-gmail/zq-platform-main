<script lang="ts" setup>
/**
 * 合同模板编辑弹窗 - 两步式设计
 */
import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import {
  ElButton,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
} from 'element-plus';

import {
  createTemplateApi,
  getTemplateDetailApi,
  updateTemplateApi,
} from '#/api/online-dev/contract';
import { ContractDesign } from '#/components/contract-design/index';
import { useContractDesignStore } from '#/components/contract-design/store/contractDesignStore';

interface Props {
  modelValue: boolean;
  editId?: null | string;
  mode: 'add' | 'edit' | 'view';
}

const props = defineProps<Props>();

const emit = defineEmits<{
  saved: [];
  'update:modelValue': [value: boolean];
}>();

const designStore = useContractDesignStore();
const loading = ref(false);
const isEditMode = computed(() => props.mode === 'edit');
const isReadonly = computed(() => props.mode === 'view');

// 当前步骤
const currentStep = ref(0);

// 基础信息表单
const basicForm = ref({
  name: '',
  code: '',
  category: '',
  description: '',
});

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const steps = [
  { title: $t('contract.basicInfo'), index: 1 },
  { title: $t('contract.variableFill'), index: 2 },
];

const canGoNext = computed(() => {
  if (currentStep.value === 0) {
    return basicForm.value.name && basicForm.value.code;
  }
  return true;
});

const canGoPrev = computed(() => currentStep.value > 0);

const isLastStep = computed(() => currentStep.value === steps.length - 1);

// 监听弹窗打开
watch(
  () => props.modelValue,
  async (visible) => {
    if (
      visible &&
      props.editId &&
      (props.mode === 'edit' || props.mode === 'view')
    ) {
      await loadTemplateData(props.editId);
    }
  },
);

// 加载模板数据
async function loadTemplateData(templateId: string) {
  loading.value = true;
  try {
    const template = await getTemplateDetailApi(templateId);

    // 恢复基础信息
    basicForm.value = {
      name: template.name,
      code: template.code,
      category: template.category,
      description: template.description,
    };

    // 恢复模板设计配置
    if (
      template.template_config &&
      Object.keys(template.template_config).length > 0
    ) {
      designStore.importConfig(JSON.stringify(template.template_config));
    } else {
      designStore.clearCanvas();
    }
  } catch (error: any) {
    ElMessage.error(error?.message || $t('contract.loadContractFailed'));
  } finally {
    loading.value = false;
  }
}

function handleNext() {
  if (currentStep.value < steps.length - 1) {
    currentStep.value++;
  }
}

function handlePrev() {
  if (currentStep.value > 0) {
    currentStep.value--;
  }
}

async function handleSave() {
  loading.value = true;
  try {
    // 获取模板设计配置
    const templateConfig = designStore.templateConfig;

    const templateData = {
      name: basicForm.value.name,
      code: basicForm.value.code,
      category: basicForm.value.category,
      description: basicForm.value.description,
      template_config: templateConfig,
    };

    if (isEditMode.value && props.editId) {
      await updateTemplateApi(props.editId, templateData);
      ElMessage.success($t('contract.saveSuccess'));
    } else {
      await createTemplateApi(templateData);
      ElMessage.success($t('contract.createSuccess'));
    }

    emit('saved');
    handleClose();
  } catch (error: any) {
    ElMessage.error(error?.message || $t('contract.saveFailed'));
  } finally {
    loading.value = false;
  }
}

function handleClose() {
  dialogVisible.value = false;
  // 重置状态
  currentStep.value = 0;
  basicForm.value = {
    name: '',
    code: '',
    category: '',
    description: '',
  };
  // 清空模板设计
  designStore.clearCanvas();
  designStore.setActive(null);
}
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
            <span class="text-foreground/70 text-base font-medium">
              {{
                isEditMode
                  ? $t('contract.editTemplate')
                  : isReadonly
                    ? $t('contract.viewTemplate')
                    : $t('contract.addTemplate')
              }}
            </span>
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
            @click="handleNext"
          >
            {{ $t('contract.nextStep') }}
          </ElButton>
          <ElButton
            v-if="isLastStep && !isReadonly"
            type="primary"
            :loading="loading"
            @click="handleSave"
          >
            {{ $t('contract.save') }}
          </ElButton>
          <ElButton @click="handleClose">
            {{ isReadonly ? $t('contract.close') : $t('contract.cancel') }}
          </ElButton>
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
              <ElFormItem :label="$t('contract.templateName')" required>
                <ElInput
                  v-model="basicForm.name"
                  :placeholder="$t('contract.inputTemplateName')"
                  clearable
                  :disabled="isReadonly"
                />
              </ElFormItem>
              <ElFormItem :label="$t('contract.templateCode')" required>
                <ElInput
                  v-model="basicForm.code"
                  :placeholder="$t('contract.inputTemplateCode')"
                  clearable
                  :disabled="isEditMode || isReadonly"
                />
              </ElFormItem>
              <ElFormItem :label="$t('contract.categoryLabel2')">
                <ElSelect
                  v-model="basicForm.category"
                  :placeholder="$t('contract.selectCategory')"
                  class="w-full"
                  clearable
                  :disabled="isReadonly"
                >
                  <ElOption
                    :label="$t('contract.categorySales')"
                    value="sales"
                  />
                  <ElOption
                    :label="$t('contract.categoryPurchase')"
                    value="purchase"
                  />
                  <ElOption
                    :label="$t('contract.categoryLabor')"
                    value="labor"
                  />
                  <ElOption
                    :label="$t('contract.categoryLease')"
                    value="lease"
                  />
                  <ElOption
                    :label="$t('contract.categoryService')"
                    value="service"
                  />
                  <ElOption
                    :label="$t('contract.categoryOther')"
                    value="other"
                  />
                </ElSelect>
              </ElFormItem>
              <ElFormItem :label="$t('contract.templateDescription')">
                <ElInput
                  v-model="basicForm.description"
                  type="textarea"
                  :rows="4"
                  :placeholder="$t('contract.inputTemplateDescription')"
                  :disabled="isReadonly"
                />
              </ElFormItem>
            </ElForm>
          </div>
        </div>
      </div>

      <!-- 步骤2: 模板设计 -->
      <div v-show="currentStep === 1" class="h-full overflow-hidden">
        <ContractDesign :readonly="isReadonly" />
      </div>
    </div>
  </ElDialog>
</template>
