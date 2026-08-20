export interface DatasetMetadata {
  dataset_id: string;
  filename: string;
  rows: number;
  columns: number;
  column_names: string[];
  numeric_columns: string[];
  categorical_columns: string[];
  datetime_columns: string[];
  missing_values: Record<string, number>;
}

export interface DatasetPreview {
  dataset_id: string;
  rows_returned: number;
  data: Record<string, any>[];
}

export interface ChatRequest {
  dataset_id: string;
  message: string;
  conversation_id?: string;
}

export interface ChatResponse {
  run_id: string;
  conversation_id: string;
  dataset_id: string;
  status: string;
}

export interface ConversationMessage {
  role: "user" | "assistant";
  content: string;
}

export interface Conversation {
  conversation_id: string;
  dataset_id: string;
  message_count: number;
  created_at: string;
  updated_at: string;
  messages: ConversationMessage[];
}

export type RunStatus = "queued" | "running" | "completed" | "failed";

export interface ToolCall {
  tool: string;
  args: Record<string, any>;
  result: any;
  error: string | null;
  duration_sec: number;
}

export interface Run {
  run_id: string;
  conversation_id: string;
  dataset_id: string;
  question: string;
  status: RunStatus;
  created_at: string;
  started_at?: string;
  completed_at?: string;
  answer?: string;
  error?: { type: string; message: string; code?: string };
  steps: number;
  tool_calls: ToolCall[];
  duration_sec?: number;
  termination_reason?: string;
}

export interface ErrorResponse {
  error: {
    code: string;
    message: string;
  };
  request_id?: string;
}
