export interface CodeInputItem {
  variable: string;
  default_value: string;
}

export interface CodeEditorData {
  code: string;
  inputs: CodeInputItem[];
  output_variable: string;
  timeout: number;
}
