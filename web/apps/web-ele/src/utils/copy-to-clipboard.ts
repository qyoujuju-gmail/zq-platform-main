/**
 * 复制文本到剪贴板（兼容生产环境：Clipboard API 不可用时回退 execCommand）
 */
export async function copyTextToClipboard(text: string): Promise<boolean> {
  const value = String(text ?? '');
  if (!value) return false;

  if (
    typeof navigator !== 'undefined' &&
    navigator.clipboard?.writeText &&
    isClipboardWriteSupported()
  ) {
    try {
      await navigator.clipboard.writeText(value);
      return true;
    } catch {
      // 生产环境可能因 Permissions-Policy / 非安全上下文失败，继续回退
    }
  }

  return copyTextWithExecCommand(value);
}

function isClipboardWriteSupported(): boolean {
  if (typeof window === 'undefined') return false;
  if (window.isSecureContext) return true;
  const { hostname } = window.location;
  return hostname === 'localhost' || hostname === '127.0.0.1';
}

function copyTextWithExecCommand(text: string): boolean {
  if (typeof document === 'undefined') return false;

  const textarea = document.createElement('textarea');
  textarea.value = text;
  textarea.setAttribute('readonly', 'true');
  textarea.style.position = 'fixed';
  textarea.style.left = '-9999px';
  textarea.style.top = '0';
  textarea.style.opacity = '0';
  textarea.style.pointerEvents = 'none';

  document.body.append(textarea);
  textarea.focus();
  textarea.select();
  textarea.setSelectionRange(0, text.length);

  let copied = false;
  try {
    copied = document.execCommand('copy');
  } catch {
    copied = false;
  } finally {
    textarea.remove();
  }

  return copied;
}

/**
 * 选中 input/textarea 内容，便于用户手动复制
 */
export function selectInputText(input: HTMLInputElement | HTMLTextAreaElement): void {
  input.focus();
  input.select();
  if (typeof input.setSelectionRange === 'function') {
    input.setSelectionRange(0, input.value.length);
  }
}
