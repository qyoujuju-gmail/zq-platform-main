export { default as CodeGenerator } from './code-generator.vue';
export type {
  CodeGeneratorEmits,
  CodeGeneratorProps,
  CodeSegment,
  CodeSegmentType,
  GenerateMode,
  GenerateTrigger,
  SeqResetRule,
} from './types';
export {
  createDefaultSegment,
  DEFAULT_V2_SEGMENTS,
  getSegmentDependencyFields,
  isV2Rule,
  migrateLegacyToSegments,
  resolveGenerateTrigger,
} from './types';
