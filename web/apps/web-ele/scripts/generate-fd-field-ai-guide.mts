/**
 * 从 materialComponentCatalog 生成 fd-field AI 组件属性参考 JSON，供后端自定义区块 AI 节点加载。
 *
 * 运行：pnpm generate:fd-field-ai-guide
 */
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { buildFdFieldAIComponentGuidePayload } from '../src/components/form-design/utils/fdFieldAIComponentGuide.ts';

const __dirname = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(__dirname, '../../../..');
const outputPath = resolve(
  repoRoot,
  'backend-fastapi/ai_platform/data/fd_field_component_guide.json',
);

const payload = buildFdFieldAIComponentGuidePayload();
mkdirSync(dirname(outputPath), { recursive: true });
writeFileSync(outputPath, `${JSON.stringify(payload, null, 2)}\n`, 'utf8');

console.log(`Generated ${outputPath}`);
console.log(`Types: ${payload.typesCount}, guide length: ${payload.guideText.length} chars`);
