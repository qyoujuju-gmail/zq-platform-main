export type CodeSegmentType =
  | 'string'
  | 'year'
  | 'month'
  | 'day'
  | 'field'
  | 'browse'
  | 'serial';

export type GenerateMode =
  | 'custom'
  | 'date_seq'
  | 'datetime'
  | 'random'
  | 'snowflake'
  | 'uuid';

export type SeqResetRule =
  | 'by_composition'
  | 'daily'
  | 'monthly'
  | 'never'
  | 'yearly';

export type GenerateTrigger =
  | 'deps_ready'
  | 'manual'
  | 'on_mount'
  | 'on_submit';

export interface CodeSegment {
  id: string;
  type: CodeSegmentType;
  value?: string;
  dateSource?: 'current';
  yearFormat?: 'YY' | 'YYYY';
  padZero?: boolean;
  sourceField?: string;
  valueSource?: 'alias' | 'label' | 'value';
  aliasMap?: Record<string, string>;
  browseCodeField?: string;
  seqLength?: number;
  seqResetRule?: SeqResetRule;
}

export interface CodeGeneratorProps {
  modelValue?: string;
  /** v1 legacy */
  prefix?: string;
  separator?: string;
  generateMode?: GenerateMode;
  dateFormat?: string;
  seqLength?: number;
  seqResetRule?: SeqResetRule;
  randomLength?: number;
  customTemplate?: string;
  businessType?: string;
  disabled?: boolean;
  readonly?: boolean;
  placeholder?: string;
  generateOnMount?: boolean;
  isEdit?: boolean;
  /** v2 segment rule */
  ruleVersion?: number;
  segments?: CodeSegment[];
  formData?: Record<string, any>;
  formCode?: string;
  fieldCode?: string;
  generateTrigger?: GenerateTrigger;
  reservedEnabled?: boolean;
  previewMode?: boolean;
  designMode?: boolean;
  fieldLabels?: Record<string, string>;
}

export interface CodeGeneratorEmits {
  (e: 'update:modelValue', value: string): void;
  (e: 'change', value: string): void;
}

export interface FormFieldOption {
  field: string;
  label: string;
  type?: string;
}

export const DEFAULT_V2_SEGMENTS: CodeSegment[] = [
  { id: 'year-1', type: 'year', yearFormat: 'YYYY' },
  { id: 'serial-1', type: 'serial', seqLength: 4, seqResetRule: 'by_composition' },
];

export function createDefaultSegment(type: CodeSegmentType): CodeSegment {
  const id = `${type}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
  switch (type) {
    case 'string':
      return { id, type, value: '' };
    case 'year':
      return { id, type, yearFormat: 'YYYY' };
    case 'month':
      return { id, type, padZero: true };
    case 'day':
      return { id, type, padZero: true };
    case 'field':
      return {
        id,
        type,
        sourceField: '',
        valueSource: 'alias',
        aliasMap: {},
      };
    case 'browse':
      return {
        id,
        type,
        sourceField: '',
        browseCodeField: 'code',
        aliasMap: {},
      };
    case 'serial':
      return {
        id,
        type,
        seqLength: 4,
        seqResetRule: 'by_composition',
      };
    default:
      return { id, type: 'string', value: '' };
  }
}

export function migrateLegacyToSegments(props: Record<string, any>): CodeSegment[] {
  const mode = props.generateMode || 'date_seq';
  const segments: CodeSegment[] = [];

  if (props.prefix) {
    segments.push({
      id: `string-${Date.now()}`,
      type: 'string',
      value: props.prefix,
    });
  }

  if (mode === 'date_seq' || mode === 'datetime') {
    const fmt = props.dateFormat || 'YYYYMMDD';
    if (fmt.includes('DD')) {
      segments.push({ id: `year-${Date.now()}`, type: 'year', yearFormat: 'YYYY' });
      if (fmt.includes('MM')) {
        segments.push({ id: `month-${Date.now()}`, type: 'month', padZero: true });
      }
      if (fmt.includes('DD')) {
        segments.push({ id: `day-${Date.now()}`, type: 'day', padZero: true });
      }
    } else if (fmt.includes('MM')) {
      segments.push({ id: `year-${Date.now()}`, type: 'year', yearFormat: 'YYYY' });
      segments.push({ id: `month-${Date.now()}`, type: 'month', padZero: true });
    } else {
      segments.push({ id: `year-${Date.now()}`, type: 'year', yearFormat: 'YYYY' });
    }
  }

  if (mode === 'date_seq' || mode === 'custom') {
    segments.push({
      id: `serial-${Date.now()}`,
      type: 'serial',
      seqLength: props.seqLength || 4,
      seqResetRule:
        props.seqResetRule === 'never' ? 'by_composition' : props.seqResetRule || 'daily',
    });
  }

  if (segments.length === 0) {
    return [...DEFAULT_V2_SEGMENTS];
  }
  return segments;
}

export function resolveGenerateTrigger(props: Record<string, any>): GenerateTrigger {
  if (props.generateTrigger) {
    return props.generateTrigger;
  }
  if (props.generateOnMount === false) {
    return 'manual';
  }
  return 'deps_ready';
}

export function getSegmentDependencyFields(segments: CodeSegment[] = []): string[] {
  const fields: string[] = [];
  for (const seg of segments) {
    if ((seg.type === 'field' || seg.type === 'browse') && seg.sourceField) {
      fields.push(seg.sourceField);
    }
  }
  return [...new Set(fields)];
}

export function isV2Rule(props: Record<string, any>): boolean {
  return props.ruleVersion === 2 && Array.isArray(props.segments) && props.segments.length > 0;
}
