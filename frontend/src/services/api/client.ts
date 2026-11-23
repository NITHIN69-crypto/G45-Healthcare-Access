import type { ApiHealth, ClusterDetail, ClusterProfile, DashboardSummary, Dataset, DatasetDetail, DatasetQuality, District, Evaluation, Experiment, Intervention, ModelSelection, PipelineRun, ResearchBundle, Stability, Validation, EvaluationBundle } from '../../types'

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000/api').replace(/\/$/, '')
const cache = new Map<string, Promise<unknown>>()

export class ApiUnavailableError extends Error {
  constructor(message = 'The G45 FastAPI service is not available in this environment.') {
    super(message)
    this.name = 'ApiUnavailableError'
  }
}

async function request<T>(path: string): Promise<T> {
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), 6000)
  try {
    const response = await fetch(`${API_BASE}${path}`, { headers: { Accept: 'application/json' }, signal: controller.signal })
    if (!response.ok) throw new ApiUnavailableError(`G45 API returned HTTP ${response.status} for ${path}.`)
    return await response.json() as T
  } catch (error) {
    if (error instanceof ApiUnavailableError) throw error
    throw new ApiUnavailableError()
  } finally {
    window.clearTimeout(timeout)
  }
}

function cached<T>(path: string) {
  const existing = cache.get(path)
  if (existing) return existing as Promise<T>
  const pending = request<T>(path).catch((error) => { cache.delete(path); throw error })
  cache.set(path, pending)
  return pending
}

export const api = {
  baseUrl: API_BASE,
  health: () => cached<ApiHealth>('/health'),
  summary: () => cached<DashboardSummary>('/dashboard/summary'),
  datasets: () => cached<Dataset[]>('/datasets'),
  dataset: (id: number) => cached<DatasetDetail>(`/datasets/${id}`),
  datasetQuality: (id: number) => cached<DatasetQuality>(`/datasets/${id}/quality`),
  pipelineRuns: () => cached<PipelineRun[]>('/pipeline/runs'),
  experiments: () => cached<Experiment[]>('/experiments'),
  clusters: () => cached<ClusterProfile[]>('/clusters'),
  cluster: (id: number) => cached<ClusterDetail>(`/clusters/${id}`),
  clusterProfile: (id: number) => cached<ClusterDetail>(`/clusters/${id}/profile`),
  evaluation: () => cached<Evaluation>('/evaluation'),
  stability: () => cached<Stability>('/evaluation/stability'),
  modelSelection: () => cached<ModelSelection>('/evaluation/model-selection'),
  validation: () => cached<Validation>('/evaluation/validation'),
  districts: () => cached<District[]>('/districts'),
  district: (code: string) => cached<District>(`/districts/${encodeURIComponent(code)}`),
  interventions: () => cached<Intervention[]>('/interventions'),
  researchBundle: async (): Promise<ResearchBundle> => {
    const [datasets, pipelineRuns, experiments] = await Promise.all([api.datasets(), api.pipelineRuns(), api.experiments()])
    const quality = datasets[0] ? await api.datasetQuality(datasets[0].id) : null
    return { datasets, quality, pipelineRuns, experiments }
  },
  evaluationBundle: async (): Promise<EvaluationBundle> => {
    const [evaluation, stability, modelSelection, validation] = await Promise.all([api.evaluation(), api.stability(), api.modelSelection(), api.validation()])
    return { evaluation, stability, modelSelection, validation }
  },
}
