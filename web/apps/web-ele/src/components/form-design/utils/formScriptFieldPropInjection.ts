import type { createFieldControlHelpers } from './form-script-helpers';

export const FIELD_PROP_SCRIPT_PARAM_NAMES = [
  '$setFieldProp',
  '$getFieldProp',
  '$setFieldProps',
  '$resetFieldProp',
  '$setRequired',
] as const;

type FieldControlHelpers = ReturnType<typeof createFieldControlHelpers>;

export function appendFieldPropScriptParams(
  argNames: string[],
  argValues: any[],
  fieldCtrl: FieldControlHelpers,
) {
  argNames.push(...FIELD_PROP_SCRIPT_PARAM_NAMES);
  argValues.push(
    fieldCtrl.$setFieldProp,
    fieldCtrl.$getFieldProp,
    fieldCtrl.$setFieldProps,
    fieldCtrl.$resetFieldProp,
    fieldCtrl.$setRequired,
  );
}
