/** 规则识别表单脚本 AI 用户消息意图（与后端 detect_form_script_user_intent 保持一致） */

export type FormScriptUserIntent = 'chat' | 'code' | 'unknown';

const CODE_INTENT_PATTERNS = [
  /(生成|创建|编写|写一个|写个|帮我写|帮我生成|帮我做|实现|修改|更新|替换|追加|添加|删除)/i,
  /(计算|汇总|统计|展示|显示|渲染|校验|拦截|阻止).{0,24}(脚本|字段|按钮|钩子|区块|区域|面板)?/i,
  /^(请|帮我)?(生成|创建|编写|实现)/i,
  /\b(generate|create|write|implement|modify|add|update)\b/i,
];

const CHAT_INTENT_PATTERNS = [
  /^(你|您)?(能|会|可以)(做|干|帮)?什么/i,
  /^(你|您)是谁/i,
  /^(如何|怎么|怎样)(使用|用|操作)/i,
  /^(介绍|说明|解释)(一下)?/i,
  /^什么(是|叫)/i,
  /(有什么|有哪些)(功能|能力|变量|API)/i,
  /^(help|what can you|who are you|how do i use|how to use)\b/i,
];

export function detectFormScriptUserIntent(
  userDescription: string,
): FormScriptUserIntent {
  const text = userDescription?.trim();
  if (!text) return 'unknown';

  if (CODE_INTENT_PATTERNS.some((pattern) => pattern.test(text))) {
    return 'code';
  }
  if (CHAT_INTENT_PATTERNS.some((pattern) => pattern.test(text))) {
    return 'chat';
  }
  return 'unknown';
}

export function shouldAutoApplyFormScript(
  userDescription: string,
  intent?: 'chat' | 'code',
): boolean {
  if (intent !== 'code') return false;
  const ruleIntent = detectFormScriptUserIntent(userDescription);
  return ruleIntent !== 'chat';
}
