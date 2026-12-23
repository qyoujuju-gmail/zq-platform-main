export interface SchemaField {
  name: string;
  type: string;
  description: string;
  required: boolean;
  items?: SchemaField;
  properties?: SchemaField[];
  enum?: string[];
  default?: any;
  minimum?: number;
  maximum?: number;
}
