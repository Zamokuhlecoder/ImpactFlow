import { apiClient } from './api'

export interface BiReport {
  report_id: string
  name: string
  category: string
  description: string
  status: 'configuration_required'
  power_bi_url: string | null
  data_sources: string[]
  pages: string[]
}

export interface BiDataset {
  dataset_name: string
  source: 'postgresql_view' | 'warehouse_table'
  purpose: string
  availability: 'supported' | 'schema_only'
}

export interface BiRefreshStatus {
  status: 'not_configured'
  power_bi_service_configured: boolean
  warehouse_ready: boolean
  last_warehouse_load_at: string | null
  last_successful_warehouse_load_at: string | null
  last_successful_power_bi_refresh_at: string | null
  refresh_sequence: string[]
}

export interface BiMetricsSummary {
  total_programmes: number
  total_beneficiaries: number
  total_participation: number
  total_target: number
  total_actual: number
  achievement_percentage: number | null
  total_budget: number
  actual_expenditure: number
  remaining_budget: number
  budget_utilisation_percentage: number | null
  overall_data_quality_score: number | null
  total_datasets: number
  failed_validation_checks: number
  open_quality_issues: number
  rejected_records: number
  data_quality_pass_rate: number | null
  financial_data_available: boolean
}

export async function getBiReports(): Promise<BiReport[]> {
  const { data } = await apiClient.get<BiReport[]>('/bi/reports')
  return data
}

export async function getBiDatasets(): Promise<BiDataset[]> {
  const { data } = await apiClient.get<BiDataset[]>('/bi/datasets')
  return data
}

export async function getBiRefreshStatus(): Promise<BiRefreshStatus> {
  const { data } = await apiClient.get<BiRefreshStatus>('/bi/refresh/status')
  return data
}

export async function getBiMetricsSummary(): Promise<BiMetricsSummary> {
  const { data } = await apiClient.get<BiMetricsSummary>('/bi/metrics/summary')
  return data
}
