import { markRaw } from 'vue';

import AddButtonEdge from '../editor/edges/AddButtonEdge.vue';
import AppCreateNode from '../editor/nodes/AppCreateNode.vue';
import AppDesignNode from '../editor/nodes/AppDesignNode.vue';
import AppSettingsNode from '../editor/nodes/AppSettingsNode.vue';
import AppUpdateNode from '../editor/nodes/AppUpdateNode.vue';
import ChoiceNode from '../editor/nodes/ChoiceNode.vue';
import CodeNode from '../editor/nodes/CodeNode.vue';
import ConditionNode from '../editor/nodes/ConditionNode.vue';
import ConfirmNode from '../editor/nodes/ConfirmNode.vue';
import DashboardBasicInfoNode from '../editor/nodes/DashboardBasicInfoNode.vue';
import DashboardCreateNode from '../editor/nodes/DashboardCreateNode.vue';
import DashboardDesignNode from '../editor/nodes/DashboardDesignNode.vue';
import DashboardPublishNode from '../editor/nodes/DashboardPublishNode.vue';
import DbDeleteNode from '../editor/nodes/DbDeleteNode.vue';
import DbInsertNode from '../editor/nodes/DbInsertNode.vue';
import DbQueryNode from '../editor/nodes/DbQueryNode.vue';
import DbSqlNode from '../editor/nodes/DbSqlNode.vue';
import DbUpdateNode from '../editor/nodes/DbUpdateNode.vue';
import EndNode from '../editor/nodes/EndNode.vue';
import FormBasicInfoNode from '../editor/nodes/FormBasicInfoNode.vue';
import FormCreateNode from '../editor/nodes/FormCreateNode.vue';
import FormDatabaseCreateNode from '../editor/nodes/FormDatabaseCreateNode.vue';
import FormDatabaseDesignNode from '../editor/nodes/FormDatabaseDesignNode.vue';
import FormDataNode from '../editor/nodes/FormDataNode.vue';
import FormListDesignNode from '../editor/nodes/FormListDesignNode.vue';
import FormPublishNode from '../editor/nodes/FormPublishNode.vue';
import FormUIDesignNode from '../editor/nodes/FormUIDesignNode.vue';
import HttpNode from '../editor/nodes/HttpNode.vue';
import IntentNode from '../editor/nodes/IntentNode.vue';
import KnowledgeRetrievalNode from '../editor/nodes/KnowledgeRetrievalNode.vue';
import LLMNode from '../editor/nodes/LLMNode.vue';
import LoopNode from '../editor/nodes/LoopNode.vue';
import MergeNode from '../editor/nodes/MergeNode.vue';
import MessageNode from '../editor/nodes/MessageNode.vue';
import MessagePushNode from '../editor/nodes/MessagePushNode.vue';
import ExcelParseNode from '../editor/nodes/ExcelParseNode.vue';
import WordGenerateNode from '../editor/nodes/WordGenerateNode.vue';
import ParallelNode from '../editor/nodes/ParallelNode.vue';
import QuestionNode from '../editor/nodes/QuestionNode.vue';
import SnowflakeCortexAnalystNode from '../editor/nodes/SnowflakeCortexAnalystNode.vue';
import SnowflakeCortexLLMNode from '../editor/nodes/SnowflakeCortexLLMNode.vue';
import StartNode from '../editor/nodes/StartNode.vue';
import SubflowNode from '../editor/nodes/SubflowNode.vue';
import SystemSummaryNode from '../editor/nodes/SystemSummaryNode.vue';
import TemplateNode from '../editor/nodes/TemplateNode.vue';
import TextToSqlNode from '../editor/nodes/TextToSqlNode.vue';

export const workflowNodeTypes = {
  start: markRaw(StartNode),
  llm: markRaw(LLMNode),
  end: markRaw(EndNode),
  http: markRaw(HttpNode),
  code: markRaw(CodeNode),
  condition: markRaw(ConditionNode),
  template: markRaw(TemplateNode),
  parallel: markRaw(ParallelNode),
  merge: markRaw(MergeNode),
  db_insert: markRaw(DbInsertNode),
  db_update: markRaw(DbUpdateNode),
  db_query: markRaw(DbQueryNode),
  db_delete: markRaw(DbDeleteNode),
  db_sql: markRaw(DbSqlNode),
  question: markRaw(QuestionNode),
  choice: markRaw(ChoiceNode),
  message: markRaw(MessageNode),
  message_push: markRaw(MessagePushNode),
  excel_parse: markRaw(ExcelParseNode),
  word_generate: markRaw(WordGenerateNode),
  confirm: markRaw(ConfirmNode),
  intent: markRaw(IntentNode),
  snowflake_cortex_llm: markRaw(SnowflakeCortexLLMNode),
  snowflake_cortex_analyst: markRaw(SnowflakeCortexAnalystNode),
  loop: markRaw(LoopNode),
  form_basic_info: markRaw(FormBasicInfoNode),
  form_database_design: markRaw(FormDatabaseDesignNode),
  form_database_create: markRaw(FormDatabaseCreateNode),
  form_ui_design: markRaw(FormUIDesignNode),
  form_list_design: markRaw(FormListDesignNode),
  form_create: markRaw(FormCreateNode),
  form_publish: markRaw(FormPublishNode),
  app_create: markRaw(AppCreateNode),
  app_design: markRaw(AppDesignNode),
  app_settings: markRaw(AppSettingsNode),
  app_update: markRaw(AppUpdateNode),
  dashboard_basic_info: markRaw(DashboardBasicInfoNode),
  dashboard_design: markRaw(DashboardDesignNode),
  dashboard_create: markRaw(DashboardCreateNode),
  dashboard_publish: markRaw(DashboardPublishNode),
  system_summary: markRaw(SystemSummaryNode),
  subflow: markRaw(SubflowNode),
  form_data_create: markRaw(FormDataNode),
  form_data_read: markRaw(FormDataNode),
  form_data_update: markRaw(FormDataNode),
  form_data_delete: markRaw(FormDataNode),
  form_data_list: markRaw(FormDataNode),
  form_schema_to_llm: markRaw(FormDataNode),
  text_to_sql: markRaw(TextToSqlNode),
  knowledge_retrieval: markRaw(KnowledgeRetrievalNode),
};

export const workflowEdgeTypes = {
  addButton: markRaw(AddButtonEdge),
};
