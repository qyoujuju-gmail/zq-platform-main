import type { ContractTemplateConfig, PartyType } from './contractDesignStore';

import { computed, ref } from 'vue';

import { defineStore } from 'pinia';

// 签署数据
export interface SignatureData {
  elementId: string; // 对应的元素 ID
  partyType: PartyType; // 签署方类型
  partyLabel: string; // 签署方标签
  signatureImage: string; // 签名图片（base64）
  signedAt: string; // 签署时间
  signedBy?: string; // 签署人
}

// 变量填写数据
export interface VariableData {
  code: string;
  value: string;
}

// 合同签署状态
export interface ContractSignState {
  contractId: string;
  templateConfig: ContractTemplateConfig | null;
  signatures: SignatureData[];
  variables: VariableData[];
  status: 'completed' | 'draft' | 'signing';
  startedAt?: string;
  completedAt?: string;
}

export const useContractSignStore = defineStore('contract-sign', () => {
  // 合同模板配置
  const templateConfig = ref<ContractTemplateConfig | null>(null);

  // 签署数据
  const signatures = ref<SignatureData[]>([]);

  // 变量数据
  const variables = ref<VariableData[]>([]);

  // 签署状态
  const status = ref<'completed' | 'draft' | 'signing'>('draft');

  // 加载合同模板
  const loadTemplate = (config: ContractTemplateConfig) => {
    templateConfig.value = JSON.parse(JSON.stringify(config));
    signatures.value = [];
    variables.value = [];
    status.value = 'signing';
  };

  // 获取元素的签名数据
  const getSignature = (elementId: string): SignatureData | undefined => {
    return signatures.value.find((s) => s.elementId === elementId);
  };

  // 添加或更新签名
  const setSignature = (data: Omit<SignatureData, 'signedAt'>) => {
    const index = signatures.value.findIndex(
      (s) => s.elementId === data.elementId,
    );
    const signatureData: SignatureData = {
      ...data,
      signedAt: new Date().toISOString(),
    };

    if (index === -1) {
      signatures.value.push(signatureData);
    } else {
      signatures.value[index] = signatureData;
    }
  };

  // 移除签名
  const removeSignature = (elementId: string) => {
    const index = signatures.value.findIndex((s) => s.elementId === elementId);
    if (index !== -1) {
      signatures.value.splice(index, 1);
    }
  };

  // 获取变量值
  const getVariable = (code: string): string => {
    const variable = variables.value.find((v) => v.code === code);
    return variable?.value || '';
  };

  // 设置变量值
  const setVariable = (code: string, value: string) => {
    const index = variables.value.findIndex((v) => v.code === code);
    if (index === -1) {
      variables.value.push({ code, value });
    } else {
      variables.value[index]!.value = value;
    }
  };

  // 获取所有需要签署的元素
  const signatureElements = computed(() => {
    if (!templateConfig.value) return [];
    return templateConfig.value.elements.filter(
      (e) => e.type === 'signature-zone' || e.type === 'seal-zone',
    );
  });

  // 获取所有必须签署的元素
  const requiredSignatureElements = computed(() => {
    return signatureElements.value.filter((e) => e.signature?.required);
  });

  // 检查是否所有必须签署的元素都已签署
  const allRequiredSigned = computed(() => {
    return requiredSignatureElements.value.every((e) =>
      signatures.value.some((s) => s.elementId === e.id),
    );
  });

  // 获取签署进度
  const signProgress = computed(() => {
    const total = requiredSignatureElements.value.length;
    if (total === 0) return 100;

    const signed = requiredSignatureElements.value.filter((e) =>
      signatures.value.some((s) => s.elementId === e.id),
    ).length;

    return Math.round((signed / total) * 100);
  });

  // 完成签署
  const completeSign = () => {
    if (!allRequiredSigned.value) {
      return false;
    }
    status.value = 'completed';
    return true;
  };

  // 重置
  const reset = () => {
    templateConfig.value = null;
    signatures.value = [];
    variables.value = [];
    status.value = 'draft';
  };

  // 导出签署后的合同数据
  const exportSignedContract = () => {
    return {
      template: templateConfig.value,
      signatures: signatures.value,
      variables: variables.value,
      status: status.value,
      completedAt:
        status.value === 'completed' ? new Date().toISOString() : undefined,
    };
  };

  return {
    templateConfig,
    signatures,
    variables,
    status,
    signatureElements,
    requiredSignatureElements,
    allRequiredSigned,
    signProgress,
    loadTemplate,
    getSignature,
    setSignature,
    removeSignature,
    getVariable,
    setVariable,
    completeSign,
    reset,
    exportSignedContract,
  };
});
