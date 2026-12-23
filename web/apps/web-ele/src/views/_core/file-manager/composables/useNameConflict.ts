import { ref, watch } from 'vue';

export type NameConflictAction = 'rename' | 'replace' | 'skip' | 'abort';

export interface NameConflictDecision {
  action: NameConflictAction;
  applyToAll: boolean;
}

interface PendingAsk {
  filename: string;
  resolve: (decision: NameConflictDecision) => void;
}

const visible = ref(false);
const filename = ref('');
const action = ref<'rename' | 'replace' | 'skip'>('rename');
const applyToAll = ref(false);
let pending: null | PendingAsk = null;

function settlePending(decision: NameConflictDecision) {
  if (!pending) return;
  const { resolve } = pending;
  pending = null;
  resolve(decision);
}

/**
 * 弹出同名冲突对话框（由 NameConflictDialog 消费状态）
 */
export function askNameConflict(fileName: string): Promise<NameConflictDecision> {
  return new Promise((resolve) => {
    if (pending) {
      // 理论上串行上传不会叠问；若有则中止前一个，避免挂起
      settlePending({ action: 'abort', applyToAll: false });
    }
    pending = { filename: fileName, resolve };
    filename.value = fileName;
    action.value = 'rename';
    applyToAll.value = false;
    visible.value = true;
  });
}

// 点 X / ESC 关闭时 ZqDialog 不会触发 cancel，需在此兜底，避免上传 Promise 挂起
watch(visible, (val) => {
  if (!val) {
    settlePending({ action: 'abort', applyToAll: false });
  }
});

export function useNameConflictDialogState() {
  function confirm() {
    const decision: NameConflictDecision = {
      action: action.value,
      applyToAll: applyToAll.value,
    };
    // 先 settle 再关，避免 watch(visible) 把结果改成 abort
    settlePending(decision);
    visible.value = false;
  }

  function cancel() {
    // 取消/关闭 = 中止剩余上传（与「跳过」单选项区分）
    settlePending({ action: 'abort', applyToAll: false });
    visible.value = false;
  }

  return {
    visible,
    filename,
    action,
    applyToAll,
    confirm,
    cancel,
  };
}
