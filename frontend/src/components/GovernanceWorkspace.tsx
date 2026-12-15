import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Activity, Database, GitBranch, ShieldCheck } from 'lucide-react'
import { apiClient } from '../services/api'

type Tab = 'Overview' | 'Quality' | 'Rules' | 'Issues' | 'Lineage' | 'Catalogue' | 'Audit' | 'Policies' | 'Access' | 'Users'
type Dataset = {
  dataset_id: string
  dataset_key: string
  name: string
  description: string | null
  source_system: string | null
  layer: string
  storage_location: string | null
  record_count: number
  column_names: string[]
  data_types: Record<string, string>
  last_updated: string | null
  quality_status: string | null
  quality_score: number | null
  classification: string
  owner_id: string | null
  steward_id: string | null
  owner: string | null
  steward: string | null
  column_definitions: Record<string, string>
}
type Rule = {
  id: string
  name: string
  dataset_key: string
  dimension: string
  rule_type: string
  column_name: string | null
  params: Record<string, unknown>
  warn_threshold: number
  fail_threshold: number
  severity: string
  enabled: boolean
}
type Issue = {
  id: string
  title: string
  dataset_key: string
  severity: string
  affected_records: number
  status: string
  assigned_to: string | null
}
type Score = {
  dataset_key: string
  source_name: string | null
  score: number | null
  classification: string
  rule_pass_rate: number | null
  records_evaluated: number
  records_failed: number
  missing_values: number
  duplicate_records: number
  dimension_scores: Record<string, number | null>
}
type AccessRequest = {
  id: string
  dataset_key: string
  requester_id: string
  reason: string
  status: string
  created_at: string
  expires_at: string | null
}
type Policy = {
  id: string
  name: string
  dataset_key: string
  classification: string
  purpose: string | null
  retention_days: number | null
  review_date: string | null
  review_due: boolean
  retention_due_date: string | null
  deletion_eligible: boolean
  deletion_action_enabled: boolean
  archival_status: string
  owner_id: string | null
  status: string
}
type User = { id: string; email: string; role: string; is_active: boolean }
type Steward = { id: string; email: string; role: string }
type ApiFailure = { response?: { status?: number }; message?: string }

const tabs: Tab[] = ['Overview', 'Quality', 'Rules', 'Issues', 'Lineage', 'Catalogue', 'Audit', 'Policies', 'Access', 'Users']
const formatDate = (value: string | null | undefined) => value ? new Date(value).toLocaleString('en-ZA') : '—'
const isUnauthorized = (error: unknown) => (error as ApiFailure | undefined)?.response?.status === 401
const isForbidden = (error: unknown) => (error as ApiFailure | undefined)?.response?.status === 403

export function GovernanceWorkspace({ initialTab = 'Overview' }: { initialTab?: Tab }) {
  const [tab, setTab] = useState<Tab>(initialTab)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [selectedDataset, setSelectedDataset] = useState('')
  const [search, setSearch] = useState('')
  const [selectedRule, setSelectedRule] = useState('')
  const [selectedIssue, setSelectedIssue] = useState('')
  const [auditAction, setAuditAction] = useState('')
  const [auditResource, setAuditResource] = useState('')
  const [ruleParams, setRuleParams] = useState('{}')
  const [formError, setFormError] = useState('')
  const queryClient = useQueryClient()

  const auth = useQuery({ queryKey: ['governance-auth'], queryFn: async () => (await apiClient.get('/auth/me')).data, retry: false })
  const overview = useQuery({ queryKey: ['governance-overview'], queryFn: async () => (await apiClient.get('/governance/quality/overview')).data, retry: false })
  const scores = useQuery({ queryKey: ['governance-scores'], queryFn: async () => (await apiClient.get<Score[]>('/governance/quality/scores')).data, retry: false })
  const rules = useQuery({ queryKey: ['governance-rules'], queryFn: async () => (await apiClient.get<Rule[]>('/governance/quality/rules')).data, retry: false })
  const issues = useQuery({ queryKey: ['governance-issues'], queryFn: async () => (await apiClient.get<Issue[]>('/governance/quality/issues')).data, retry: false })
  const catalogue = useQuery({
    queryKey: ['governance-catalogue', search],
    queryFn: async () => (await apiClient.get<Dataset[]>('/governance/catalogue', { params: { search: search || undefined } })).data,
    retry: false,
  })
  const stewards = useQuery({
    queryKey: ['governance-stewards'],
    queryFn: async () => (await apiClient.get<Steward[]>('/governance/stewards')).data,
    enabled: tab === 'Catalogue',
    retry: false,
  })
  const policies = useQuery({ queryKey: ['governance-policies'], queryFn: async () => (await apiClient.get<Policy[]>('/governance/policies')).data, retry: false })
  const audit = useQuery({
    queryKey: ['governance-audit', auditAction, auditResource],
    queryFn: async () => (await apiClient.get('/governance/audit-logs', { params: { limit: 100, action: auditAction || undefined, resource_type: auditResource || undefined } })).data,
    retry: false,
  })
  const access = useQuery({ queryKey: ['governance-access'], queryFn: async () => (await apiClient.get<AccessRequest[]>('/governance/access')).data, retry: false })
  const users = useQuery({ queryKey: ['governance-users'], queryFn: async () => (await apiClient.get<User[]>('/governance/users')).data, enabled: tab === 'Users', retry: false })
  const lineage = useQuery({
    queryKey: ['governance-lineage', selectedDataset || catalogue.data?.[0]?.dataset_id],
    queryFn: async () => {
      const datasetId = selectedDataset || catalogue.data?.[0]?.dataset_id
      return (await apiClient.get(`/governance/lineage/graph/${datasetId}`)).data
    },
    enabled: tab === 'Lineage' && Boolean(selectedDataset || catalogue.data?.[0]?.dataset_id),
    retry: false,
  })
  const ruleHistory = useQuery({
    queryKey: ['governance-rule-history', selectedRule],
    queryFn: async () => (await apiClient.get(`/governance/quality/rules/${selectedRule}/history`)).data,
    enabled: Boolean(selectedRule) && tab === 'Rules',
    retry: false,
  })
  const issueHistory = useQuery({
    queryKey: ['governance-issue-history', selectedIssue],
    queryFn: async () => (await apiClient.get(`/governance/quality/issues/${selectedIssue}/history`)).data,
    enabled: Boolean(selectedIssue) && tab === 'Issues',
    retry: false,
  })

  const refresh = () => queryClient.invalidateQueries({ queryKey: ['governance'] })
  const login = useMutation({
    mutationFn: async () => (await apiClient.post('/auth/login', { email, password })).data as { access_token: string; role: string },
    onSuccess: async result => {
      try {
        window.localStorage.setItem('impactflow_access_token', result.access_token)
        setPassword('')
        setFormError('')
        await refresh()
      } catch {
        setFormError('Browser storage is unavailable; the session could not be saved.')
      }
    },
    onError: error => setFormError(isUnauthorized(error) ? 'Email or password is incorrect.' : 'Sign-in failed. Check API authentication configuration.'),
  })
  const createRule = useMutation({
    mutationFn: async (payload: Record<string, unknown>) => apiClient.post('/governance/quality/rules', payload),
    onSuccess: () => { setFormError(''); void refresh() },
    onError: error => setFormError(isForbidden(error) ? 'Your role cannot manage quality rules.' : 'The quality rule could not be saved. Check its fields and parameters.'),
  })
  const toggleRule = useMutation({
    mutationFn: async (rule: Rule) => apiClient.put(`/governance/quality/rules/${rule.id}`, { ...rule, enabled: !rule.enabled }),
    onSuccess: () => void refresh(),
    onError: () => setFormError('Your role cannot change quality rules.'),
  })
  const runRules = useMutation({
    mutationFn: async (dataset_key: string) => (await apiClient.post('/governance/quality/run', { dataset_key })).data,
    onSuccess: () => void refresh(),
    onError: () => setFormError('Quality rules could not run for this dataset.'),
  })
  const updateIssue = useMutation({
    mutationFn: async ({ issue, status }: { issue: Issue; status: string }) => apiClient.patch(`/governance/quality/issues/${issue.id}`, { status }),
    onSuccess: () => void refresh(),
    onError: () => setFormError('Your role cannot update quality issues.'),
  })
  const updateCatalogue = useMutation({
    mutationFn: async ({ dataset, description, classification, owner_id, steward_id }: { dataset: Dataset; description: string; classification: string; owner_id: string | null; steward_id: string | null }) => apiClient.put(`/governance/catalogue/${dataset.dataset_id}`, {
      description,
      owner_id,
      steward_id,
      classification,
      column_definitions: dataset.column_definitions,
    }),
    onSuccess: () => void refresh(),
    onError: () => setFormError('Your role cannot update dataset metadata.'),
  })
  const createPolicy = useMutation({
    mutationFn: async (payload: Record<string, unknown>) => apiClient.post('/governance/policies', payload),
    onSuccess: () => { setFormError(''); void refresh() },
    onError: () => setFormError('Your role cannot create governance policies.'),
  })
  const requestAccess = useMutation({
    mutationFn: async (payload: { dataset_key: string; reason: string }) => apiClient.post('/governance/access-requests', payload),
    onSuccess: () => void refresh(),
    onError: () => setFormError('The access request could not be submitted.'),
  })
  const decideAccess = useMutation({
    mutationFn: async ({ id, status }: { id: string; status: 'approved' | 'denied' }) => apiClient.patch(`/governance/access-requests/${id}`, { status }),
    onSuccess: () => void refresh(),
    onError: () => setFormError('Your role cannot decide access requests.'),
  })
  const updateUser = useMutation({
    mutationFn: async (user: User) => apiClient.patch(`/governance/users/${user.id}`, { role: user.role, is_active: user.is_active }),
    onSuccess: () => void users.refetch(),
    onError: () => setFormError('User administration failed. At least one active administrator must remain.'),
  })

  const unauthorized = [auth.error, overview.error, scores.error, rules.error, issues.error, catalogue.error, policies.error, audit.error, access.error]
    .some(isUnauthorized)
  const can = (permission: string) => (auth.data?.permissions as string[] | undefined)?.includes(permission) ?? false
  const selectedLineageDataset = selectedDataset || catalogue.data?.[0]?.dataset_id || ''

  function submitLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    login.mutate()
  }

  function submitRule(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    try {
      const params = JSON.parse(String(form.get('params') || '{}')) as Record<string, unknown>
      createRule.mutate({
        name: String(form.get('name')),
        dataset_key: String(form.get('dataset_key')),
        dimension: String(form.get('dimension')),
        rule_type: String(form.get('rule_type')),
        column_name: String(form.get('column_name')),
        params,
        severity: String(form.get('severity')),
        warn_threshold: Number(form.get('warn_threshold')),
        fail_threshold: Number(form.get('fail_threshold')),
        enabled: true,
      })
    } catch {
      setFormError('Rule parameters must be valid JSON.')
    }
  }

  async function signOut() {
    try {
      await apiClient.post('/auth/logout')
    } catch {
      setFormError('Local sign-out completed, but the server could not record the logout event.')
    } finally {
      window.localStorage.removeItem('impactflow_access_token')
      queryClient.clear()
      setTab('Overview')
    }
  }

  return <div className="page-enter operations-workspace governance-workspace">
    <div className="page-header">
      <div><div className="eyebrow"><span className="eyebrow-line" /> OPERATIONS / TRUST & CONTROL</div><h1>{initialTab === 'Lineage' ? 'Data Lineage' : initialTab === 'Audit' ? 'Audit Logs' : 'Data Governance'}<span className="heading-period">.</span></h1><p>Measure quality, investigate issues, trace lineage, and manage responsible access.</p></div>
      <span className="preview-pill"><ShieldCheck size={14} /> LIVE API</span>
    </div>
    {unauthorized && <form className="panel governance-login" onSubmit={submitLogin}>
      <h2>Sign in to Data Governance</h2>
      <p>Use an API account provisioned by an administrator. The browser demo identity is not an API account.</p>
      <label>Email<input autoComplete="username" onChange={event => setEmail(event.target.value)} required type="email" value={email} /></label>
      <label>Password<input autoComplete="current-password" onChange={event => setPassword(event.target.value)} required type="password" value={password} /></label>
      {formError && <p className="ingestion-message" role="alert">{formError}</p>}
      <button className="button button-primary" disabled={login.isPending} type="submit">{login.isPending ? 'Signing in…' : 'Sign in'}</button>
    </form>}
    {!unauthorized && <button className="governance-signout" onClick={signOut} type="button">Sign out of governance</button>}
    {formError && !unauthorized && <div className="ingestion-message" role="alert">{formError}</div>}
    {!unauthorized && <nav className="governance-tabs" aria-label="Data governance sections">
      {tabs.map(name => <button className={tab === name ? 'active' : ''} key={name} onClick={() => setTab(name)} type="button">{name}</button>)}
    </nav>}

    {!unauthorized && tab === 'Overview' && <section aria-label="Governance overview">
      {overview.isLoading && <p className="processing-empty" aria-busy="true">Loading governance metrics…</p>}
      {overview.error && <p className="ingestion-message" role="alert">{isForbidden(overview.error) ? 'Your role cannot view governance metrics.' : 'Governance metrics could not be loaded.'}</p>}
      <div className="operations-metrics governance-metrics">
        <article><span>Record-check score</span><strong>{overview.data?.overall_quality_score == null ? '—' : `${overview.data.overall_quality_score}%`}</strong><small>{overview.data?.quality_classification ?? 'Insufficient data'}</small></article>
        <article><span>Monitored datasets</span><strong>{overview.data?.total_datasets_monitored ?? 0}</strong><small>Based on imported datasets</small></article>
        <article><span>Open issues</span><strong>{overview.data?.open_issues ?? 0}</strong><small>Needs investigation</small></article>
        <article><span>Critical failures</span><strong>{overview.data?.critical_failures ?? 0}</strong><small>Open critical issues</small></article>
      </div>
      <div className="governance-grid">
        <article className="panel"><h2>Latest dataset quality</h2>{scores.data?.length ? <div className="governance-list">{scores.data.map(item => <div key={item.dataset_key}><span><Database size={14} />{item.dataset_key}</span><strong>{item.score == null ? 'N/A' : `${item.score}%`}</strong><small>{item.classification} · rule pass rate {item.rule_pass_rate == null ? 'N/A' : `${item.rule_pass_rate}%`}</small></div>)}</div> : <p className="processing-empty">No applicable quality checks have been recorded.</p>}</article>
        <article className="panel"><h2>Quality dimensions</h2>{Object.keys(overview.data?.dimension_scores ?? {}).length ? <div className="governance-list">{Object.entries(overview.data.dimension_scores).map(([dimension, score]) => <div key={dimension}><span>{dimension.replaceAll('_', ' ')}</span><strong>{score == null ? 'N/A' : `${score}%`}</strong></div>)}</div> : <p className="processing-empty">No dimension scores are available yet.</p>}</article>
      </div>
    </section>}

    {!unauthorized && tab === 'Quality' && <section className="panel">
      <div className="pipeline-toolbar"><div><span className="section-kicker">LATEST RESULT PER RULE</span><h2>Dataset quality scores</h2></div></div>
      {scores.isLoading && <p className="processing-empty" aria-busy="true">Loading quality scores…</p>}
      {scores.error && <p className="ingestion-message" role="alert">{isForbidden(scores.error) ? 'Permission denied.' : 'Quality results could not be loaded.'}</p>}
      <div className="table-scroll"><table className="execution-table pipeline-table"><thead><tr><th>Dataset</th><th>Source</th><th>Score</th><th>Rule pass rate</th><th>Evaluated</th><th>Failed</th><th>Missing</th><th>Duplicates</th><th /></tr></thead><tbody>
        {(scores.data ?? []).map(item => <tr key={item.dataset_key}><td>{item.dataset_key}</td><td>{item.source_name ?? '—'}</td><td>{item.score == null ? 'N/A' : `${item.score}%`}</td><td>{item.rule_pass_rate == null ? 'N/A' : `${item.rule_pass_rate}%`}</td><td>{item.records_evaluated}</td><td>{item.records_failed}</td><td>{item.missing_values}</td><td>{item.duplicate_records}</td><td><button className="button button-small" disabled={runRules.isPending} onClick={() => runRules.mutate(item.dataset_key)} type="button">Run rules</button></td></tr>)}
      </tbody></table></div>
      {!scores.data?.length && <p className="processing-empty">No quality checks exist yet. Create rules, then process a dataset or run checks here.</p>}
    </section>}

    {!unauthorized && tab === 'Rules' && <section className="governance-grid">
      {can('quality.rule.manage') && <article className="panel"><h2>Create a quality rule</h2><form className="governance-form" onSubmit={submitRule}>
        <label>Rule name<input name="name" required maxLength={160} /></label>
        <label>Dataset<select name="dataset_key" required>{(catalogue.data ?? []).map(item => <option key={item.dataset_id} value={item.dataset_key}>{item.name}</option>)}</select></label>
        <label>Dimension<select name="dimension">{['completeness', 'accuracy', 'consistency', 'uniqueness', 'validity', 'referential_integrity', 'timeliness'].map(value => <option key={value}>{value}</option>)}</select></label>
        <label>Rule type<select name="rule_type">{['not_null', 'unique', 'range', 'allowed_values', 'regex', 'date_not_future', 'date_format', 'referential_integrity'].map(value => <option key={value}>{value}</option>)}</select></label>
        <label>Column<input name="column_name" required maxLength={120} /></label>
        <label>Severity<select name="severity">{['low', 'medium', 'high', 'critical'].map(value => <option key={value}>{value}</option>)}</select></label>
        <label>Warning threshold (%)<input defaultValue="98" max="100" min="0" name="warn_threshold" type="number" /></label>
        <label>Failure threshold (%)<input defaultValue="90" max="100" min="0" name="fail_threshold" type="number" /></label>
        <label className="governance-wide">Rule parameters (JSON)<textarea onChange={event => setRuleParams(event.target.value)} name="params" value={ruleParams} /></label>
        <p className="governance-hint governance-wide">Examples: range: {"{"}"min": 0, "max": 120{"}"}; allowed_values: {"{"}"values": ["Gauteng"]{"}"}; referential_integrity: {"{"}"reference_dataset": "Members", "reference_column": "id"{"}"}.</p>
        <button className="button button-primary" disabled={createRule.isPending || !catalogue.data?.length} type="submit">Save rule</button>
      </form></article>}
      <article className="panel"><h2>Configured rules</h2>
        {rules.error && <p className="ingestion-message" role="alert">{isForbidden(rules.error) ? 'Permission denied.' : 'Rule catalogue is unavailable.'}</p>}
        <div className="governance-list">{(rules.data ?? []).map(rule => <div key={rule.id}><span>{rule.name} · {rule.dataset_key}</span><strong>{rule.enabled ? 'Enabled' : 'Disabled'}</strong><small>{rule.dimension} / {rule.rule_type} · {rule.severity}</small>{can('quality.rule.manage') && <button className="button button-small" onClick={() => toggleRule.mutate(rule)} type="button">{rule.enabled ? 'Disable' : 'Enable'}</button>}<button className="button button-small" onClick={() => setSelectedRule(selectedRule === rule.id ? '' : rule.id)} type="button">Execution history</button></div>)}</div>
        {selectedRule && <div className="governance-history" aria-live="polite">{(ruleHistory.data ?? []).map((run: { id: string; status: string; records_evaluated: number; records_failed: number; executed_at: string }) => <p key={run.id}>{formatDate(run.executed_at)} · {run.status} · {run.records_failed}/{run.records_evaluated} record-checks failed</p>)}</div>}
        {!rules.data?.length && <p className="processing-empty">No configurable rules are recorded.</p>}
      </article>
    </section>}

    {!unauthorized && tab === 'Issues' && <section className="panel"><h2>Quality issues and investigation history</h2>
      {issues.isLoading && <p className="processing-empty" aria-busy="true">Loading quality issues…</p>}
      {issues.error && <p className="ingestion-message" role="alert">{isForbidden(issues.error) ? 'Permission denied.' : 'Issues could not be loaded.'}</p>}
      <div className="table-scroll"><table className="execution-table pipeline-table"><thead><tr><th>Issue</th><th>Dataset</th><th>Severity</th><th>Affected</th><th>Status</th><th>Workflow</th></tr></thead><tbody>
        {(issues.data ?? []).map(issue => <tr key={issue.id}><td>{issue.title}<button className="button button-small" onClick={() => setSelectedIssue(selectedIssue === issue.id ? '' : issue.id)} type="button">History</button></td><td>{issue.dataset_key}</td><td>{issue.severity}</td><td>{issue.affected_records}</td><td>{issue.status}</td><td>{can('quality.issue.manage') ? <select aria-label={`Update ${issue.title}`} onChange={event => updateIssue.mutate({ issue, status: event.target.value })} value={issue.status}><option>Open</option><option>Investigating</option><option>In Progress</option><option>Resolved</option><option>Accepted Risk</option></select> : 'View only'}</td></tr>)}
      </tbody></table></div>
      {selectedIssue && <div className="governance-history" aria-live="polite">{(issueHistory.data ?? []).map((event: { id: string; event: string; actor: string | null; note: string | null; created_at: string }) => <p key={event.id}>{formatDate(event.created_at)} · {event.event} · {event.actor ?? 'system'} {event.note ?? ''}</p>)}</div>}
      {!issues.data?.length && <p className="processing-empty">No quality issues have been recorded.</p>}
    </section>}

    {!unauthorized && tab === 'Lineage' && <section className="panel lineage-governance">
      <div className="pipeline-toolbar"><div><span className="section-kicker">RECORDED DEPENDENCIES ONLY</span><h2>Dataset lineage</h2></div><GitBranch size={18} /></div>
      <label className="governance-filter">Dataset<select value={selectedLineageDataset} onChange={event => setSelectedDataset(event.target.value)}>{(catalogue.data ?? []).map(item => <option key={item.dataset_id} value={item.dataset_id}>{item.name}</option>)}</select></label>
      {lineage.isLoading && <p className="processing-empty" aria-busy="true">Loading recorded lineage…</p>}
      {lineage.error && <p className="ingestion-message" role="alert">{isForbidden(lineage.error) ? 'Access to this dataset is restricted.' : 'Lineage could not be loaded.'}</p>}
      {lineage.data?.nodes?.length ? <div className="governance-lineage-list">{lineage.data.nodes.map((node: { id: string; label: string }) => <div key={node.id}><span><Database size={14} />Recorded dataset</span><strong>{node.label}</strong></div>)}</div> : !lineage.isLoading && <p className="processing-empty">No lineage edges have been recorded for this dataset.</p>}
      {lineage.data?.links?.length > 0 && <div className="table-scroll"><table className="execution-table pipeline-table"><thead><tr><th>Upstream</th><th>Relationship</th><th>Downstream</th><th>Pipeline run</th><th>Status</th><th>Recorded</th></tr></thead><tbody>
        {lineage.data.links.map((edge: { id: string; source: string; target: string; relationship: string; pipeline_run_id: string | null; status: string; execution_timestamp: string }) => <tr key={edge.id}><td>{edge.source}</td><td>{edge.relationship}</td><td>{edge.target}</td><td>{edge.pipeline_run_id ?? '—'}</td><td>{edge.status}</td><td>{formatDate(edge.execution_timestamp)}</td></tr>)}
      </tbody></table></div>}
    </section>}

    {!unauthorized && tab === 'Catalogue' && <section className="panel"><div className="pipeline-toolbar"><h2>Data catalogue and dictionary</h2><label className="governance-filter">Search<input onChange={event => setSearch(event.target.value)} placeholder="Dataset or description" value={search} /></label></div>
      {catalogue.isLoading && <p className="processing-empty" aria-busy="true">Loading catalogue…</p>}
      {catalogue.error && <p className="ingestion-message" role="alert">{isForbidden(catalogue.error) ? 'Permission denied.' : 'Catalogue could not be loaded.'}</p>}
      <div className="table-scroll"><table className="execution-table pipeline-table"><thead><tr><th>Dataset</th><th>Layer</th><th>Source</th><th>Records</th><th>Classification</th><th>Owner / steward</th><th>Schema</th><th>Quality</th><th>Business definition</th></tr></thead><tbody>
        {(catalogue.data ?? []).map(dataset => <tr key={dataset.dataset_id}><td>{dataset.name}</td><td>{dataset.layer}<small>{dataset.storage_location ?? ''}</small></td><td>{dataset.source_system ?? '—'}</td><td>{dataset.record_count}</td><td>{can('metadata.modify') ? <select aria-label={`Classification for ${dataset.name}`} defaultValue={dataset.classification} onChange={event => updateCatalogue.mutate({ dataset, description: dataset.description ?? '', classification: event.target.value, owner_id: dataset.owner_id, steward_id: dataset.steward_id })}><option>unclassified</option><option>public</option><option>internal</option><option>confidential</option><option>restricted</option></select> : dataset.classification}</td><td>{can('metadata.modify') ? <><select aria-label={`Owner for ${dataset.name}`} value={dataset.owner_id ?? ''} onChange={event => updateCatalogue.mutate({ dataset, description: dataset.description ?? '', classification: dataset.classification, owner_id: event.target.value || null, steward_id: dataset.steward_id })}><option value="">Unassigned owner</option>{(stewards.data ?? []).filter(user => user.role === 'admin' || user.role === 'data_owner').map(user => <option key={user.id} value={user.id}>{user.email}</option>)}</select><select aria-label={`Steward for ${dataset.name}`} value={dataset.steward_id ?? ''} onChange={event => updateCatalogue.mutate({ dataset, description: dataset.description ?? '', classification: dataset.classification, owner_id: dataset.owner_id, steward_id: event.target.value || null })}><option value="">Unassigned steward</option>{(stewards.data ?? []).filter(user => user.role === 'admin' || user.role === 'data_steward').map(user => <option key={user.id} value={user.id}>{user.email}</option>)}</select></> : <>{dataset.owner ?? 'Unassigned'}<small>{dataset.steward ?? 'No steward'}</small></>}</td><td>{dataset.column_names.map(column => `${column}: ${dataset.data_types[column] ?? 'unknown'}`).join(', ') || 'Schema unavailable'}</td><td>{dataset.quality_score == null ? 'N/A' : `${dataset.quality_score}% · ${dataset.quality_status}`}</td><td>{can('metadata.modify') ? <input aria-label={`Description for ${dataset.name}`} defaultValue={dataset.description ?? ''} onBlur={event => { if (event.target.value !== (dataset.description ?? '')) updateCatalogue.mutate({ dataset, description: event.target.value, classification: dataset.classification, owner_id: dataset.owner_id, steward_id: dataset.steward_id }) }} /> : dataset.description ?? 'Not documented'}</td></tr>)}
      </tbody></table></div>
      {!catalogue.data?.length && <p className="processing-empty">No datasets are registered in the catalogue.</p>}
      <p className="governance-hint">Only schema metadata is shown; record values are not exposed in the catalogue.</p>
    </section>}

    {!unauthorized && tab === 'Audit' && <section className="panel"><div className="pipeline-toolbar"><h2>Append-only governance audit events</h2><div className="governance-filter"><label>Action<input onChange={event => setAuditAction(event.target.value)} value={auditAction} /></label><label>Resource<input onChange={event => setAuditResource(event.target.value)} value={auditResource} /></label></div></div>
      {audit.error && <p className="ingestion-message" role="alert">{isForbidden(audit.error) ? 'Your role cannot review audit logs.' : 'Audit events could not be loaded.'}</p>}
      <div className="table-scroll"><table className="execution-table pipeline-table"><thead><tr><th>Timestamp</th><th>Actor</th><th>Action</th><th>Resource</th><th>Outcome</th><th>Details</th></tr></thead><tbody>
        {(audit.data ?? []).map((item: { id: string; created_at: string; actor: string; action: string; resource_type: string; resource_id: string | null; outcome: string; details: Record<string, unknown> }) => <tr key={item.id}><td>{formatDate(item.created_at)}</td><td>{item.actor}</td><td>{item.action}</td><td>{item.resource_type}{item.resource_id ? ` · ${item.resource_id.slice(0, 8)}` : ''}</td><td>{item.outcome}</td><td>{JSON.stringify(item.details)}</td></tr>)}
      </tbody></table></div>
      {!audit.data?.length && !audit.error && <p className="processing-empty">No audit events are recorded yet.</p>}
    </section>}

    {!unauthorized && tab === 'Policies' && <section className="governance-grid">
      {can('policy.manage') && <article className="panel"><h2>Create retention policy</h2><form className="governance-form" onSubmit={event => {
        event.preventDefault()
        const values = new FormData(event.currentTarget)
        createPolicy.mutate({
          name: String(values.get('name')),
          dataset_key: String(values.get('dataset_key')),
          classification: String(values.get('classification')),
          purpose: String(values.get('purpose')),
          retention_days: values.get('retention_days') ? Number(values.get('retention_days')) : null,
          review_date: values.get('review_date') ? new Date(`${String(values.get('review_date'))}T00:00:00Z`).toISOString() : null,
        })
      }}>
        <label>Policy name<input name="name" required /></label>
        <label>Dataset<select name="dataset_key" required>{(catalogue.data ?? []).map(item => <option key={item.dataset_id} value={item.dataset_key}>{item.name}</option>)}</select></label>
        <label>Classification<select name="classification">{['internal', 'public', 'confidential', 'restricted'].map(value => <option key={value}>{value}</option>)}</select></label>
        <label>Retention days<input min="1" name="retention_days" type="number" /></label>
        <label>Review date<input name="review_date" type="date" /></label>
        <label>Purpose<input name="purpose" maxLength={500} /></label>
        <button className="button button-primary" disabled={createPolicy.isPending} type="submit">Save policy</button>
      </form></article>}
      <article className="panel"><h2>Retention and review status</h2>
        <div className="governance-list">{(policies.data ?? []).map(policy => <div key={policy.id}><span>{policy.name} · {policy.dataset_key}</span><strong>{policy.classification}</strong><small>{policy.retention_days == null ? 'No retention period defined' : `${policy.retention_days} days`} · review {policy.review_due ? 'overdue' : formatDate(policy.review_date)}</small><small>{policy.deletion_eligible ? 'Retention period elapsed; review eligibility only' : 'No deletion eligibility recorded'}</small></div>)}</div>
        {!policies.data?.length && <p className="processing-empty">No governance policies are recorded.</p>}
        <p className="governance-hint">Eligibility is informational only; ImpactFlow does not automatically archive or delete data. Governance support is not legal advice or POPIA certification.</p>
      </article>
    </section>}

    {!unauthorized && tab === 'Access' && <section className="governance-grid">
      <article className="panel"><h2>Request dataset access</h2><form className="governance-form" onSubmit={event => {
        event.preventDefault()
        const values = new FormData(event.currentTarget)
        requestAccess.mutate({ dataset_key: String(values.get('dataset_key')), reason: String(values.get('reason')) })
        event.currentTarget.reset()
      }}>
        <label>Dataset<select name="dataset_key" required>{(catalogue.data ?? []).map(item => <option key={item.dataset_id} value={item.dataset_key}>{item.name} · {item.classification}</option>)}</select></label>
        <label>Business purpose<textarea name="reason" maxLength={500} required /></label>
        <button className="button button-primary" disabled={requestAccess.isPending || !catalogue.data?.length} type="submit">Submit request</button>
      </form></article>
      <article className="panel"><h2>Access request workflow</h2>
        {access.error && <p className="ingestion-message" role="alert">{isForbidden(access.error) ? 'Permission denied.' : 'Access requests could not be loaded.'}</p>}
        <div className="governance-list">{(access.data ?? []).map(item => <div key={item.id}><span>{item.dataset_key} · {item.reason}</span><strong>{item.status}</strong><small>{formatDate(item.created_at)}</small>{can('access.approve') && item.status === 'pending' && <span><button className="button button-small" onClick={() => decideAccess.mutate({ id: item.id, status: 'approved' })} type="button">Approve</button> <button className="button button-small" onClick={() => decideAccess.mutate({ id: item.id, status: 'denied' })} type="button">Deny</button></span>}</div>)}</div>
        {!access.data?.length && !access.error && <p className="processing-empty">No access requests are recorded.</p>}
      </article>
    </section>}

    {!unauthorized && tab === 'Users' && <section className="panel"><h2>Users and role assignments</h2>
      {users.error && <p className="ingestion-message" role="alert">{isForbidden(users.error) ? 'Only administrators can manage users.' : 'User accounts could not be loaded.'}</p>}
      <div className="table-scroll"><table className="execution-table pipeline-table"><thead><tr><th>User</th><th>Role</th><th>Status</th><th>Action</th></tr></thead><tbody>
        {(users.data ?? []).map(user => <tr key={user.id}><td>{user.email}</td><td><select aria-label={`Role for ${user.email}`} value={user.role} onChange={event => updateUser.mutate({ ...user, role: event.target.value })}>{['admin', 'data_owner', 'data_steward', 'data_engineer', 'viewer'].map(role => <option key={role}>{role}</option>)}</select></td><td>{user.is_active ? 'Active' : 'Inactive'}</td><td><button className="button button-small" onClick={() => updateUser.mutate({ ...user, is_active: !user.is_active })} type="button">{user.is_active ? 'Deactivate' : 'Activate'}</button></td></tr>)}
      </tbody></table></div>
      <p className="governance-hint">Account creation is performed through the backend CLI so passwords are entered interactively and never logged.</p>
    </section>}

    {!unauthorized && <footer className="governance-footer"><Activity size={14} /> Quality score = passed record-checks / applicable record-checks. Rule pass rate is reported separately. An empty evaluation set has no score.</footer>}
  </div>
}
