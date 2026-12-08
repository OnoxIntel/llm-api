export type RunStatus = 'queued' | 'running' | 'completed' | 'failed';

export interface Prompt {
  id: number;
  dataset_id: number;
  text: string;
  category: string;
  expected: string | null;
}

export interface Dataset {
  id: number;
  name: string;
  description: string;
  created_at: string;
  prompts: Prompt[];
  prompt_count?: number;
}

export interface EvaluationResult {
  id: number;
  run_id: number;
  prompt_id: number;
  model: string;
  output: string;
  expected: string | null;
  input_tokens: number;
  output_tokens: number;
  latency_ms: number;
  cost_usd: number;
  is_exact_match: boolean | null;
  error: string | null;
  created_at: string;
}

export interface Run {
  id: number;
  dataset_id: number;
  models: string[];
  metrics: string[];
  status: RunStatus;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  error: string | null;
}

export interface RunDetail extends Run {
  results: EvaluationResult[];
  summary: { models: ModelMetrics[] };
}

export interface ModelMetrics {
  model: string;
  total_requests: number;
  successful_requests: number;
  failed_requests: number;
  avg_latency_ms: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
  total_input_tokens: number;
  total_output_tokens: number;
  total_tokens: number;
  total_cost_usd: number;
  exact_match_rate: number | null;
}
