import { useQuery } from '@tanstack/react-query'
import { BarChart3, Database, FileText, RefreshCw, ShieldCheck } from 'lucide-react'
import {
  getBiDatasets,
  getBiMetricsSummary,
  getBiRefreshStatus,
  getBiReports,
} from '../services/bi'

const numberFormatter = new Intl.NumberFormat('en-ZA')
const dateFormatter = new Intl.DateTimeFormat('en-ZA', {
  dateStyle: 'medium',
  timeStyle: 'short',
})

export function BiWorkspace() {
  const reports = useQuery({ queryKey: ['bi-reports'], queryFn: getBiReports, retry: false })
  const datasets = useQuery({ queryKey: ['bi-datasets'], queryFn: getBiDatasets, retry: false })
  const refresh = useQuery({ queryKey: ['bi-refresh-status'], queryFn: getBiRefreshStatus, retry: false })
  const metrics = useQuery({ queryKey: ['bi-metrics-summary'], queryFn: getBiMetricsSummary, retry: false })
  const hasError = reports.isError || datasets.isError || refresh.isError || metrics.isError

  return <div className="page-enter operations-workspace bi-workspace">
    <div className="page-header">
      <div><div className="eyebrow"><span className="eyebrow-line" /> INTELLIGENCE / BUSINESS REPORTING</div><h1>Business Intelligence<span className="heading-period">.</span></h1><p>Power BI report catalog, curated data sources and refresh readiness.</p></div>
      <span className="preview-pill">{refresh.isSuccess ? 'POWER BI NOT CONFIGURED' : 'BI API'}</span>
    </div>
    {hasError && <div className="ingestion-message" role="alert">One or more BI metadata requests failed. The report catalog is not available.</div>}
    {(reports.isLoading || refresh.isLoading || metrics.isLoading) && <div className="panel operations-loading" aria-busy="true">Loading BI metadata…</div>}
    <div className="demo-notice">
      <span className="demo-notice-icon"><ShieldCheck size={16} /></span>
      <p><strong>Configuration required</strong><span> Report catalog and warehouse status are API-backed. Power BI Service embedding, tenant credentials and automated refresh are not configured.</span></p>
    </div>
    {metrics.data && <section aria-label="Business intelligence metrics" className="kpi-grid analytics-kpi-grid">
      <Metric label="Programme targets" value={metrics.data.total_target} icon={BarChart3} />
      <Metric label="Actual outcomes" value={metrics.data.total_actual} icon={BarChart3} />
      <Metric label="Participation" value={metrics.data.total_participation} icon={Database} />
      <Metric label="Quality score" value={metrics.data.overall_data_quality_score ?? 'No checks'} icon={ShieldCheck} />
    </section>}
    <div className="module-grid">
      <article className="panel module-main">
        <div className="dashboard-section-title"><div><span className="section-kicker">REPORT CATALOGUE</span><h2>Available report definitions</h2></div><span>Power BI links require tenant configuration.</span></div>
        {reports.data && <div className="report-grid bi-report-grid">{reports.data.map((report) => <article className="bi-report-card" key={report.report_id}>
          <span className="bi-report-category">{report.category}</span>
          <strong>{report.name}</strong>
          <p>{report.description}</p>
          <span className="sample-tag">CONFIGURATION REQUIRED</span>
          <small>{report.pages.join(' · ')}</small>
        </article>)}</div>}
      </article>
      <article className="panel module-side">
        <div className="dashboard-section-title"><div><span className="section-kicker">REFRESH READINESS</span><h2>Warehouse to Power BI</h2></div></div>
        {refresh.data && <>
          <div className="feature-list">
            <div><span>POWER BI SERVICE</span><strong>Not configured</strong></div>
            <div><span>WAREHOUSE READY</span><strong>{refresh.data.warehouse_ready ? 'Yes' : 'No'}</strong></div>
            <div><span>LAST WAREHOUSE LOAD</span><strong>{formatDate(refresh.data.last_warehouse_load_at)}</strong></div>
            <div><span>LAST SUCCESSFUL LOAD</span><strong>{formatDate(refresh.data.last_successful_warehouse_load_at)}</strong></div>
          </div>
          <div className="bi-refresh-sequence">{refresh.data.refresh_sequence.map((step, index) => <div key={step}><span>{String(index + 1).padStart(2, '0')}</span>{step}</div>)}</div>
        </>}
        <div className="module-info"><RefreshCw size={17} /><div><strong>No refresh is claimed</strong><p>Power BI refresh history is empty until a configured service confirms success.</p></div></div>
      </article>
    </div>
    <article className="panel bi-datasets">
      <div className="dashboard-section-title"><div><span className="section-kicker">CURATED DATASETS</span><h2>Reporting sources</h2></div><span>PostgreSQL views and warehouse coverage</span></div>
      {datasets.data && <div className="capability-list">{datasets.data.map((dataset) => <div key={dataset.dataset_name}>
        <span className="capability-number"><FileText size={15} /></span>
        <div><strong>{dataset.dataset_name}</strong><span>{dataset.purpose}</span></div>
        <span className="sample-tag">{dataset.availability === 'supported' ? 'SUPPORTED' : 'SCHEMA ONLY'}</span>
      </div>)}</div>}
    </article>
  </div>
}

function Metric({ label, value, icon: Icon }: { label: string; value: number | string; icon: typeof Database }) {
  return <article className="kpi-card">
    <div className="kpi-card-top"><span className="kpi-label">{label}</span><Icon size={17} /></div>
    <strong className="kpi-value">{typeof value === 'number' ? numberFormatter.format(value) : value}</strong>
    <span className="kpi-description">database-backed metric</span>
  </article>
}

function formatDate(value: string | null): string {
  return value ? dateFormatter.format(new Date(value)) : 'Not available'
}
