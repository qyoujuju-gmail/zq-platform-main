<script setup lang="ts">
import type {
  ContractElement,
  ContractTemplateConfig,
} from '../store/contractDesignStore';

import { computed, nextTick, ref } from 'vue';

import { Check, Pencil } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElDialog, ElIcon, ElInput } from 'element-plus';

import ElementRenderer from './ElementRenderer.vue';
import SignatureDialog from './SignatureDialog.vue';

const props = withDefaults(
  defineProps<{
    config: ContractTemplateConfig;
    editable?: boolean; // 是否可编辑变量
    seals?: Record<string, string>;
    showBorder?: boolean;
    signable?: boolean; // 是否可签署模式
    signatures?: Record<string, string>;
    variables?: Record<string, any>;
  }>(),
  {
    variables: () => ({}),
    signatures: () => ({}),
    seals: () => ({}),
    showBorder: false,
    signable: false,
    editable: false,
  },
);

const emit = defineEmits<{
  (e: 'sign', elementId: string, signatureData: string): void;
  (e: 'update:variables', variables: Record<string, any>): void;
  (e: 'variableChange', code: string, value: string): void;
}>();

// 签名弹窗状态
const signDialogVisible = ref(false);
const currentSignElement = ref<ContractElement | null>(null);

// 页面尺寸映射
const pageSizeMap = {
  A4: { width: 794, height: 1123 },
  A5: { width: 559, height: 794 },
  Letter: { width: 816, height: 1056 },
};

// 画布样式
const canvasStyle = computed(() => {
  const size = pageSizeMap[props.config.pageSize];
  const margin = props.config.pageMargin;
  return {
    width: `${size.width}px`,
    minHeight: `${size.height}px`,
    // padding: `${margin.top}px ${margin.right}px ${margin.bottom}px ${margin.left}px`,
  };
});

// 合并变量值到元素
const getElementVariables = (element: any) => {
  if (element.type === 'variable' && element.props.variableCode) {
    return {
      ...props.variables,
      [element.props.variableCode]: props.variables[element.props.variableCode],
    };
  }
  return props.variables;
};

// 获取签名图片
const getSignatureImage = (element: any) => {
  if (element.signature?.partyType) {
    return props.signatures[element.signature.partyType];
  }
  return '';
};

// 获取印章图片
const getSealImage = (element: any) => {
  if (element.signature?.partyType) {
    return props.seals[element.signature.partyType];
  }
  return '';
};

// 检查元素是否已签署
const isSigned = (element: ContractElement) => {
  return !!props.signatures[element.id];
};

// 获取元素签名图片（按元素ID）
const getElementSignature = (element: ContractElement) => {
  return props.signatures[element.id] || '';
};

// 点击签名区
const handleSignClick = (element: ContractElement) => {
  if (!props.signable) return;
  currentSignElement.value = element;
  signDialogVisible.value = true;
};

// 确认签名
const handleSignConfirm = (signatureData: string) => {
  if (currentSignElement.value) {
    emit('sign', currentSignElement.value.id, signatureData);
  }
  currentSignElement.value = null;
};

// 签署区容器对齐样式
const getSignContainerStyle = (element: ContractElement) => {
  const align = element.props.align || 'right';
  return {
    display: 'flex',
    justifyContent:
      align === 'center'
        ? 'center'
        : align === 'right'
          ? 'flex-end'
          : 'flex-start',
  };
};

// ============ 变量编辑功能 ============

// 当前编辑的变量
const editingVariableCode = ref<null | string>(null);
const editingVariableValue = ref('');
const variableInputRef = ref<InstanceType<typeof ElInput> | null>(null);

// 获取变量显示值
const getVariableDisplayValue = (code: string, placeholder?: string) => {
  const value = props.variables[code];
  if (value !== undefined && value !== '') {
    return value;
  }
  return placeholder || $t('contract-design.clickToFill');
};

// 检查变量是否已填写
const isVariableFilled = (code: string) => {
  const value = props.variables[code];
  return value !== undefined && value !== '';
};

// 点击变量开始编辑
const handleVariableClick = (code: string) => {
  if (!props.editable) return;
  editingVariableCode.value = code;
  editingVariableValue.value = props.variables[code] || '';
  nextTick(() => {
    variableInputRef.value?.focus();
  });
};

// 保存变量编辑
const handleVariableSave = () => {
  if (editingVariableCode.value) {
    const newVariables = {
      ...props.variables,
      [editingVariableCode.value]: editingVariableValue.value,
    };
    emit('update:variables', newVariables);
    emit(
      'variableChange',
      editingVariableCode.value,
      editingVariableValue.value,
    );
  }
  editingVariableCode.value = null;
};

// 取消变量编辑
const handleVariableCancel = () => {
  editingVariableCode.value = null;
};
</script>

<template>
  <div class="contract-renderer">
    <div
      class="contract-paper bg-[var(--el-bg-color)]"
      :class="{ 'shadow-lg': showBorder }"
      :style="canvasStyle"
    >
      <template v-if="config.elements.length > 0">
        <div
          v-for="element in config.elements"
          :key="element.id"
          class="contract-element"
        >
          <!-- 签名区特殊处理 -->
          <template v-if="element.type === 'signature-zone'">
            <div
              class="signature-container"
              :style="getSignContainerStyle(element)"
            >
              <div class="signature-wrapper">
                <!-- 标签 -->
                <div
                  v-if="element.props.showLabel !== false"
                  class="signature-label mb-1 text-sm text-[var(--el-text-color-regular)]"
                >
                  {{
                    element.signature?.partyLabel ||
                    element.props.label ||
                    $t('contract-design.signature')
                  }}：
                </div>

                <!-- 已签名显示 -->
                <div
                  v-if="getElementSignature(element)"
                  class="signature-display signed"
                >
                  <img
                    :src="getElementSignature(element)"
                    class="signature-image"
                    :style="{
                      width: `${element.props.width}px`,
                      height: `${element.props.height}px`,
                    }"
                    alt="签名"
                  />
                  <div class="signed-badge">
                    <ElIcon :size="12"><Check /></ElIcon>
                    {{ $t('contract-design.signed') }}
                  </div>
                </div>

                <!-- 未签名 - 可签署模式 -->
                <div
                  v-else-if="signable"
                  class="signature-placeholder signable"
                  :style="{
                    width: `${element.props.width}px`,
                    height: `${element.props.height}px`,
                    border: element.props.showBorder
                      ? '2px dashed var(--el-color-primary)'
                      : 'none',
                  }"
                  @click="handleSignClick(element)"
                >
                  <ElIcon :size="24" class="mb-1"><Pencil /></ElIcon>
                  <span class="text-sm">{{
                    $t('contract-design.clickToSign')
                  }}</span>
                </div>

                <!-- 未签名 - 只读模式 -->
                <ElementRenderer
                  v-else
                  :element="element"
                  :is-design="false"
                  :variables="getElementVariables(element)"
                />

                <!-- 签署日期 -->
                <div
                  v-if="
                    element.signature?.showDate && getElementSignature(element)
                  "
                  class="signature-date mt-1 text-sm text-[var(--el-text-color-secondary)]"
                >
                  {{ $t('contract-design.dateLabel') }}：{{
                    new Date().toLocaleDateString('zh-CN')
                  }}
                </div>
              </div>
            </div>
          </template>

          <!-- 盖章区特殊处理 -->
          <template v-else-if="element.type === 'seal-zone'">
            <div class="seal-container" :style="getSignContainerStyle(element)">
              <div class="seal-wrapper">
                <!-- 标签 -->
                <div
                  v-if="element.props.showLabel !== false"
                  class="seal-label mb-1 text-sm text-[var(--el-text-color-regular)]"
                >
                  {{
                    element.signature?.partyLabel ||
                    element.props.label ||
                    $t('contract-design.sealArea')
                  }}：
                </div>

                <!-- 已盖章显示 -->
                <div
                  v-if="getSealImage(element) || getElementSignature(element)"
                  class="seal-display signed"
                >
                  <img
                    :src="getSealImage(element) || getElementSignature(element)"
                    class="seal-image"
                    :style="{
                      width: `${element.props.width}px`,
                      height: `${element.props.height}px`,
                    }"
                    alt="印章"
                  />
                  <div class="signed-badge">
                    <ElIcon :size="12"><Check /></ElIcon>
                    {{ $t('contract-design.sealed') }}
                  </div>
                </div>

                <!-- 未盖章 - 可签署模式 -->
                <div
                  v-else-if="signable"
                  class="seal-placeholder signable"
                  :style="{
                    width: `${element.props.width}px`,
                    height: `${element.props.height}px`,
                    border: element.props.showBorder
                      ? '2px dashed var(--el-color-primary)'
                      : 'none',
                  }"
                  @click="handleSignClick(element)"
                >
                  <ElIcon :size="32" class="mb-1"><Pencil /></ElIcon>
                  <span class="text-sm">{{
                    $t('contract-design.clickToSeal')
                  }}</span>
                </div>

                <!-- 未盖章 - 只读模式 -->
                <ElementRenderer
                  v-else
                  :element="element"
                  :is-design="false"
                  :variables="getElementVariables(element)"
                />
              </div>
            </div>
          </template>

          <!-- 变量元素 - 可编辑模式 -->
          <template v-else-if="element.type === 'variable' && editable">
            <span
              class="editable-variable"
              :class="{
                'variable-filled': isVariableFilled(element.props.variableCode),
                'variable-empty': !isVariableFilled(element.props.variableCode),
              }"
              :style="{
                borderBottom: element.props.underline
                  ? '1px solid currentColor'
                  : undefined,
                minWidth: element.props.minWidth
                  ? `${element.props.minWidth}px`
                  : '60px',
                display: 'inline-block',
              }"
              @click="handleVariableClick(element.props.variableCode)"
            >
              {{
                getVariableDisplayValue(
                  element.props.variableCode,
                  element.props.placeholder,
                )
              }}
            </span>
          </template>

          <!-- 其他元素 -->
          <template v-else>
            <ElementRenderer
              :element="element"
              :is-design="false"
              :variables="getElementVariables(element)"
              :editable="editable"
              @variable-click="handleVariableClick"
            />
          </template>
        </div>
      </template>
      <div
        v-else
        class="flex h-40 items-center justify-center text-[var(--el-text-color-placeholder)]"
      >
        {{ $t('contract-design.noContent') }}
      </div>
    </div>

    <!-- 签名弹窗 -->
    <SignatureDialog
      v-model:visible="signDialogVisible"
      :party-label="
        currentSignElement?.signature?.partyLabel ||
        currentSignElement?.props?.label
      "
      :width="currentSignElement?.props?.width || 400"
      :height="currentSignElement?.props?.height || 150"
      @confirm="handleSignConfirm"
    />

    <!-- 变量编辑弹窗 -->
    <ElDialog
      :model-value="!!editingVariableCode"
      :title="$t('contract-design.fillVariable')"
      width="400px"
      :close-on-click-modal="false"
      @close="handleVariableCancel"
    >
      <div class="variable-edit-dialog">
        <div class="mb-2 text-sm text-[var(--el-text-color-secondary)]">
          {{ $t('contract-design.enterVariableValue') }}
        </div>
        <ElInput
          ref="variableInputRef"
          v-model="editingVariableValue"
          :placeholder="$t('contract-design.enterVariableValue')"
          size="large"
          clearable
          @keyup.enter="handleVariableSave"
        />
      </div>
      <template #footer>
        <div class="flex justify-end gap-2">
          <button class="var-btn" @click="handleVariableCancel">
            {{ $t('contract-design.cancel') }}
          </button>
          <button class="var-btn var-btn-primary" @click="handleVariableSave">
            {{ $t('contract-design.confirm') }}
          </button>
        </div>
      </template>
    </ElDialog>
  </div>
</template>

<style scoped>
.contract-renderer {
  display: flex;
  justify-content: center;
}

.contract-paper {
  box-sizing: border-box;
}

.contract-element {
  margin-bottom: 4px;
}

.signature-display,
.seal-display {
  position: relative;
  display: inline-block;
}

.signature-display.signed,
.seal-display.signed {
  padding: 4px;
  background: var(--el-color-success-light-9);
  border: 1px solid var(--el-color-success-light-5);
  border-radius: 4px;
}

.signature-image,
.seal-image {
  display: block;
  object-fit: contain;
}

.signature-placeholder,
.seal-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--el-text-color-placeholder);
  background: var(--el-fill-color-light);
  border-radius: 4px;
  transition: all 0.2s;
}

.signature-placeholder.signable,
.seal-placeholder.signable {
  color: var(--el-color-primary);
  cursor: pointer;
  background: var(--el-color-primary-light-9);
}

.signature-placeholder.signable:hover,
.seal-placeholder.signable:hover {
  background: var(--el-color-primary-light-8);
  border-color: var(--el-color-primary) !important;
}

.signed-badge {
  position: absolute;
  top: -8px;
  right: -8px;
  display: flex;
  gap: 2px;
  align-items: center;
  padding: 2px 8px;
  font-size: 11px;
  color: var(--el-color-success);
  background: var(--el-bg-color);
  border: 1px solid var(--el-color-success);
  border-radius: 10px;
}

/* 可编辑变量样式 */
.editable-variable {
  padding: 2px 6px;
  cursor: pointer;
  border-radius: 3px;
  transition: all 0.2s;
}

.editable-variable:hover {
  background: var(--el-color-primary-light-9);
}

.editable-variable.variable-filled {
  color: var(--el-text-color-primary);
}

.editable-variable.variable-empty {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border: 1px dashed var(--el-color-primary-light-5);
}

.editable-variable.variable-empty:hover {
  background: var(--el-color-primary-light-8);
  border-color: var(--el-color-primary);
}

/* 变量编辑弹窗按钮 */
.var-btn {
  padding: 4px 12px;
  font-size: 12px;
  color: var(--el-text-color-regular);
  cursor: pointer;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  transition: all 0.2s;
}

.var-btn:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary);
}

.var-btn-primary {
  color: white;
  background: var(--el-color-primary);
  border-color: var(--el-color-primary);
}

.var-btn-primary:hover {
  background: var(--el-color-primary-light-3);
  border-color: var(--el-color-primary-light-3);
}
</style>
