/**
 * 开发兜底：仅当 VITE_GLOBAL_AI_ASSISTANT_MOCK=true 时使用。
 */
import type { GlobalAssistantBootstrap } from './api';

export const MOCK_ASSISTANT_BOOTSTRAP: GlobalAssistantBootstrap = {
  enabled: true,
  agent: {
    id: 'mock-platform-assistant',
    code: 'platform-assistant',
    name: '平台助手',
    description: '跨页面可用的平台级 AI 助手（Mock）',
    welcome:
      '你好，我是平台助手。当前为本地 Mock，请关闭 VITE_GLOBAL_AI_ASSISTANT_MOCK 以对接真实 API。',
  },
};

export function getMockAssistantBootstrap(): GlobalAssistantBootstrap {
  return MOCK_ASSISTANT_BOOTSTRAP;
}
