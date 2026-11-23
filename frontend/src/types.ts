export type DataState = 'loading' | 'ready' | 'unavailable' | 'error'

export type ApiHealth = {
  status: string
  database_connected: boolean
  application_version: string
}

export type DashboardSummary = {
  survey_name: string
  analytical_cohort_size: number
  eligible_clustering_population: number
  provisional_class_count: number
  unweighted_cluster_counts: Record<string, number>
  weighted_prevalence: Record<string, number>
  model_validation_status: string
  external_validation_status: string
  last_experiment_date: string | null
  interpretation_notice: string
}

export type Dataset = {
  id: number
  name: string
  version: string
  survey_name: string
  survey_year: string
  geography: string
  record_count: number
  eligible_count: number
  status: string
}

export type DatasetDetail = Dataset & {
  quality_summary: Record<string, unknown>
  sources: Array<{ source_name: string; survey_period: string; source_description: string; source_uri: string | null }>
}

export type DatasetQuality = { dataset_id: number; status: string; summary: Record<string, unknown> }

export type PipelineRun = {
  id: number
  run_key: string
  status: string
  input_dataset_version: string
  preprocessing_config: Record<string, unknown>
  execution_history: Array<Record<string, unknown>>
  output_metadata: Record<string, unknown>
  created_at: string
  finished_at: string | null
}

export type Experiment = {
  id: number
  experiment_key: string
  name: string
  version: string
  algorithm: string
  model_version_label: string
  dataset_id: number
  dataset_version: string | null
  parameters: Record<string, unknown>
  class_count: number
  status: string
  last_run_at: string | null
  evaluation_information: Record<string, unknown>
}

export type ClusterProfile = {
  id: number
  cluster_code: string
  label: string
  sample_household_count: number
  sample_prevalence: number
  weighted_prevalence: number | null
  barrier_response_probabilities: Record<string, number>
  interpretation: string
  limitations: string[]
  model_status: string
}

export type ClusterDetail = ClusterProfile & { feature_summaries: Record<string, unknown> }

export type EvaluationMetric = {
  metric_name: string
  value: number | null
  unit: string
  split_name: string
  interpretation: string
  details: Record<string, unknown>
}

export type Evaluation = {
  model_version: string | null
  model_status: string
  metrics: EvaluationMetric[]
  local_dependence: Array<Record<string, unknown>>
  convergence: Record<string, unknown>
  external_validation_status: string
}

export type Stability = {
  model_version: string | null
  method: string
  repeats: number
  ari_mean: number | null
  ari_sd: number | null
  mean_max_posterior: number | null
  split_metrics: Array<Record<string, unknown>>
  limitations: string[]
}

export type ModelSelection = {
  selected_reference_classes: number
  criterion_context: string
  candidates: Array<Record<string, unknown>>
  interpretation: string
}

export type Validation = Record<string, unknown> & {
  model_version?: string
  status?: string
  method?: string
  repeat_count?: number
  ari_mean?: number | null
  ari_sd?: number | null
  mean_max_posterior?: number | null
  external_validation_status?: string
  details?: Record<string, unknown>
}

export type District = {
  district_code: string
  sample_household_count: number
  class_counts: Record<string, number>
  weighted_class_prevalence: Record<string, number>
  available_metrics: string[]
  unavailable_metrics: string[]
  limitations: string[]
}

export type Intervention = {
  id: number
  cluster_id: number
  relevant_barrier_profile: string
  supporting_indicators: Record<string, unknown>
  suggested_intervention: string
  explanation: string
  limitations: string[]
  evidence_type: string
}

export type ResearchBundle = {
  datasets: Dataset[]
  quality: DatasetQuality | null
  pipelineRuns: PipelineRun[]
  experiments: Experiment[]
}

export type EvaluationBundle = {
  evaluation: Evaluation
  stability: Stability
  modelSelection: ModelSelection
  validation: Validation
}

export const endpointCatalog = [
  '/api/health', '/api/dashboard/summary', '/api/datasets', '/api/pipeline/runs', '/api/experiments',
  '/api/clusters', '/api/evaluation', '/api/evaluation/stability', '/api/evaluation/model-selection',
  '/api/evaluation/validation', '/api/districts', '/api/interventions', '/api/reports'
] as const

export function safeNumber(value: number | null | undefined, digits = 3) {
  return typeof value === 'number' && Number.isFinite(value) ? value.toFixed(digits) : '—'
}

export function asPercent(value: number | null | undefined, digits = 1) {
  return typeof value === 'number' && Number.isFinite(value) ? `${(value * 100).toFixed(digits)}%` : '—'
}
