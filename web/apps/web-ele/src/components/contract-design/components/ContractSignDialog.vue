<script setup lang="ts">
import type {
  ContractTemplateConfig,
  PartyType,
  VariableConfig,
} from '../store/contractDesignStore';

import { computed, ref, watch } from 'vue';

import { Check, FileSignature, Pencil } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDatePicker,
  ElDialog,
  ElDivider,
  ElForm,
  ElFormItem,
  ElIcon,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElScrollbar,
  ElStep,
  ElSteps,
  ElTabPane,
  ElTabs,
} from 'element-plus';

import ContractRenderer from './ContractRenderer.vue';
import SignaturePad from './SignaturePad.vue';

const props = defineProps<{
  config: ContractTemplateConfig;
  partyType?: PartyType;
  visible: boolean;
}>();

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void;
  (
    e: 'signed',
    data: { seal?: string; signature: string; variables: Record<string, any> },
  ): void;
}>();

const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit('update:visible', val),
});

// 当前步骤
const currentStep = ref(0);

// 变量值
const variableValues = ref<Record<string, any>>({});

// 签名数据
const signatureData = ref('');
const sealData = ref('');

// 签名板引用
const signaturePadRef = ref<InstanceType<typeof SignaturePad> | null>(null);

// 当前签署方标签
const currentPartyLabel = computed(() => {
  const party = props.config.parties.find((p) => p.type === props.partyType);
  return party?.label || $t('contract-design.signer');
});

// 需要填写的变量（根据签署方过滤）
const requiredVariables = computed(() => {
  const partyPrefix = props.partyType?.replace('party_', '') || '';
  return props.config.variables.filter((v) => {
    // 通用变量
    if (!v.code.startsWith('party_')) return true;
    // 当前签署方的变量
    if (v.code.startsWith(`party_${partyPrefix}_`)) return true;
    return false;
  });
});

// 初始化变量值
watch(
  () => props.visible,
  (visible) => {
    if (visible) {
      currentStep.value = 0;
      signatureData.value = '';
      sealData.value = '';
      // 初始化变量默认值
      const values: Record<string, any> = {};
      requiredVariables.value.forEach((v) => {
        values[v.code] = v.defaultValue || '';
      });
      variableValues.value = values;
    }
  },
);

// 获取变量输入类型
const getVariableInputType = (variable: VariableConfig) => {
  switch (variable.type) {
    case 'date': {
      return 'date';
    }
    case 'money':
    case 'number': {
      return 'number';
    }
    default: {
      return 'text';
    }
  }
};

// 下一步
const handleNext = () => {
  if (currentStep.value === 0) {
    // 验证必填变量
    const missingRequired = requiredVariables.value.filter(
      (v) => v.required && !variableValues.value[v.code],
    );
    if (missingRequired.length > 0) {
      ElMessage.warning(
        $t('contract-design.pleaseCompleteMandatoryFields', {
          fields: missingRequired.map((v) => v.name).join('、'),
        }),
      );
      return;
    }
  }
  currentStep.value++;
};

// 上一步
const handlePrev = () => {
  currentStep.value--;
};

// 确认签署
const handleSign = () => {
  if (!signatureData.value) {
    ElMessage.warning($t('contract-design.pleaseSignFirst'));
    return;
  }

  emit('signed', {
    variables: variableValues.value,
    signature: signatureData.value,
    seal: sealData.value,
  });

  dialogVisible.value = false;
  ElMessage.success($t('contract-design.signedSuccessfully'));
};

// 签名变化
const handleSignatureChange = (data: string) => {
  signatureData.value = data;
};
</script>

<template>
  <ElDialog
    v-model="dialogVisible"
    :title="`${$t('contract-design.contractSigning')} - ${currentPartyLabel}`"
    width="900px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <template #header>
      <div class="flex items-center gap-2">
        <ElIcon :size="20" class="text-[var(--el-color-primary)]">
          <FileSignature />
        </ElIcon>
        <span
          >{{ $t('contract-design.contractSigning') }} -
          {{ currentPartyLabel }}</span
        >
      </div>
    </template>

    <!-- 步骤条 -->
    <ElSteps :active="currentStep" finish-status="success" class="mb-6">
      <ElStep :title="$t('contract-design.fillInformation')" />
      <ElStep :title="$t('contract-design.previewContract')" />
      <ElStep :title="$t('contract-design.signatureConfirmation')" />
    </ElSteps>

    <!-- 步骤内容 -->
    <div class="step-content">
      <!-- 步骤1：填写变量 -->
      <div v-show="currentStep === 0" class="step-panel">
        <ElScrollbar max-height="400px">
          <ElForm label-position="top" label-width="auto">
            <div class="grid grid-cols-2 gap-4">
              <ElFormItem
                v-for="variable in requiredVariables"
                :key="variable.code"
                :label="variable.name"
                :required="variable.required"
              >
                <!-- 文本输入 -->
                <ElInput
                  v-if="getVariableInputType(variable) === 'text'"
                  v-model="variableValues[variable.code]"
                  :placeholder="
                    $t('contract-design.pleaseEnter', { field: variable.name })
                  "
                />
                <!-- 数字输入 -->
                <ElInputNumber
                  v-else-if="getVariableInputType(variable) === 'number'"
                  v-model="variableValues[variable.code]"
                  :placeholder="
                    $t('contract-design.pleaseEnter', { field: variable.name })
                  "
                  :precision="variable.type === 'money' ? 2 : 0"
                  :controls="false"
                  class="w-full"
                />
                <!-- 日期选择 -->
                <ElDatePicker
                  v-else-if="getVariableInputType(variable) === 'date'"
                  v-model="variableValues[variable.code]"
                  type="date"
                  :placeholder="
                    $t('contract-design.pleaseSelect', { field: variable.name })
                  "
                  :format="variable.format || 'YYYY-MM-DD'"
                  :value-format="variable.format || 'YYYY-MM-DD'"
                  class="w-full"
                />
              </ElFormItem>
            </div>
          </ElForm>
        </ElScrollbar>
      </div>

      <!-- 步骤2：预览合同 -->
      <div v-show="currentStep === 1" class="step-panel">
        <ElScrollbar max-height="500px">
          <div class="flex justify-center bg-[var(--el-fill-color-light)] p-4">
            <ContractRenderer
              :config="config"
              :variables="variableValues"
              show-border
            />
          </div>
        </ElScrollbar>
      </div>

      <!-- 步骤3：签名确认 -->
      <div v-show="currentStep === 2" class="step-panel">
        <ElTabs type="border-card">
          <ElTabPane>
            <template #label>
              <span class="flex items-center gap-1">
                <ElIcon><Pencil /></ElIcon>
                {{ $t('contract-design.drawSignature') }}
              </span>
            </template>
            <div class="flex flex-col items-center py-4">
              <div class="mb-2 text-sm text-[var(--el-text-color-secondary)]">
                {{ $t('contract-design.pleaseSignInArea') }}
              </div>
              <SignaturePad
                ref="signaturePadRef"
                :width="400"
                :height="150"
                :model-value="signatureData"
                @change="handleSignatureChange"
              />
            </div>
          </ElTabPane>
        </ElTabs>

        <ElDivider />

        <!-- 签名预览 -->
        <div v-if="signatureData" class="signature-preview">
          <div class="mb-2 text-sm font-bold">
            {{ $t('contract-design.signaturePreview') }}：
          </div>
          <div class="flex items-center gap-4">
            <div class="rounded border border-[var(--el-border-color)] p-2">
              <img
                :src="signatureData"
                :alt="$t('contract-design.signaturePreview')"
                class="h-16"
              />
            </div>
            <div class="text-sm text-[var(--el-text-color-secondary)]">
              <div>
                {{ $t('contract-design.signer') }}：{{ currentPartyLabel }}
              </div>
              <div>
                {{ $t('contract-design.signingTime') }}：{{
                  new Date().toLocaleString('zh-CN')
                }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="flex justify-between">
        <div>
          <ElButton v-if="currentStep > 0" @click="handlePrev">
            {{ $t('contract-design.previousStep') }}
          </ElButton>
        </div>
        <div>
          <ElButton @click="dialogVisible = false">
            {{ $t('contract-design.cancel') }}
          </ElButton>
          <ElButton v-if="currentStep < 2" type="primary" @click="handleNext">
            {{ $t('contract-design.nextStep') }}
          </ElButton>
          <ElButton
            v-else
            type="primary"
            :disabled="!signatureData"
            @click="handleSign"
          >
            <ElIcon class="mr-1"><Check /></ElIcon>
            {{ $t('contract-design.confirmSigning') }}
          </ElButton>
        </div>
      </div>
    </template>
  </ElDialog>
</template>

<style scoped>
.step-content {
  min-height: 300px;
}

.step-panel {
  padding: 16px 0;
}

:deep(.el-input-number) {
  width: 100%;
}

:deep(.el-input-number .el-input__wrapper) {
  padding-right: 11px;
  padding-left: 11px;
}
</style>
