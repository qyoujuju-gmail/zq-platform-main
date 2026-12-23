import { describe, expect, it } from 'vitest';

import {
  detectFormScriptUserIntent,
  shouldAutoApplyFormScript,
} from '../jsScriptAIIntent';

describe('jsScriptAIIntent', () => {
  it('detects chat-only questions', () => {
    expect(detectFormScriptUserIntent('你能干什么？')).toBe('chat');
    expect(detectFormScriptUserIntent('你是谁')).toBe('chat');
    expect(detectFormScriptUserIntent('如何使用这个助手')).toBe('chat');
    expect(detectFormScriptUserIntent('what can you do')).toBe('chat');
  });

  it('detects code generation requests', () => {
    expect(detectFormScriptUserIntent('生成一个订单汇总区块')).toBe('code');
    expect(detectFormScriptUserIntent('帮我写一个审核按钮')).toBe('code');
    expect(detectFormScriptUserIntent('根据 amount 和 qty 计算合计')).toBe('code');
    expect(detectFormScriptUserIntent('generate order summary block')).toBe(
      'code',
    );
  });

  it('does not auto-apply when user is asking questions', () => {
    expect(shouldAutoApplyFormScript('你能干什么？', 'code')).toBe(false);
    expect(shouldAutoApplyFormScript('生成汇总区块', 'code')).toBe(true);
    expect(shouldAutoApplyFormScript('你好', 'chat')).toBe(false);
  });
});
