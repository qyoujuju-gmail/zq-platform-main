import { generateCodeApi } from '#/api/core/code-generator';
import { buildFieldLabelsMap } from '#/components/form-design/utils/codeCompositionHelpers';
import { isV2Rule, resolveGenerateTrigger } from '#/components/zq-form/code-generator/types';

function walkItems(items: any[], visitor: (item: any) => void) {
  if (!items?.length) return;
  for (const item of items) {
    visitor(item);
    if (item.columns) {
      for (const col of item.columns) {
        walkItems(col.children || [], visitor);
      }
    }
    if (item.items) {
      for (const sub of item.items) {
        walkItems(sub.children || [], visitor);
      }
    }
    if (item.children) {
      walkItems(item.children, visitor);
    }
  }
}

/** 提交前为 on_submit 模式的编码字段生成值 */
export async function ensureSubmitCodeGenerators(
  items: any[],
  formData: Record<string, any>,
  formCode: string,
): Promise<void> {
  const fieldLabels = buildFieldLabelsMap(items, formData);
  const tasks: Promise<void>[] = [];

  walkItems(items, (item) => {
    if (item.type !== 'code-generator' || !item.field) return;
    const props = item.props || {};
    if (resolveGenerateTrigger(props) !== 'on_submit') return;
    if (formData[item.field]) return;

    tasks.push(
      (async () => {
        if (isV2Rule(props)) {
          const res = await generateCodeApi({
            rule_version: 2,
            segments: props.segments || [],
            form_code: formCode,
            field_code: item.field,
            separator: props.separator || '',
            form_context: formData,
            field_labels: fieldLabels,
            reserved_enabled: props.reservedEnabled !== false,
          });
          if (res.code && !res.incomplete) {
            formData[item.field] = res.code;
          }
        } else {
          const res = await generateCodeApi({
            rule_version: 1,
            prefix: props.prefix || '',
            separator: props.separator || '',
            generate_mode: props.generateMode || 'date_seq',
            date_format: props.dateFormat || 'YYYYMMDD',
            seq_length: props.seqLength || 4,
            seq_reset_rule: props.seqResetRule || 'daily',
            random_length: props.randomLength || 6,
            custom_template: props.customTemplate || '',
            business_type: props.businessType || 'default',
          });
          if (res.code) {
            formData[item.field] = res.code;
          }
        }
      })(),
    );
  });

  await Promise.all(tasks);
}
