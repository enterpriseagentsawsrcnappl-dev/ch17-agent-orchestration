import { Link } from 'react-router-dom';
import { FlowDiagram } from '../components/FlowDiagram';
import { useJson } from '../lib/useJson';

interface Ready { status: string; model: string; store: string }
interface Template { name: string; description: string; gated: boolean; frameworks: string[] }
interface Approval { id: string; run_id: string; status: string }

const ROUTES = [
  { method: 'POST', path: '/v1/runs', use: 'Start a run; gated templates stop at approve' },
  { method: 'GET', path: '/v1/runs/{run_id}', use: 'Status, trace and cited output' },
  { method: 'POST', path: '/v1/runs/{run_id}/resume', use: 'Resume a failed run from its checkpoint' },
  { method: 'GET', path: '/v1/approvals', use: 'List approvals by status' },
  { method: 'POST', path: '/v1/approvals/{approval_id}/decision', use: 'Record approve or reject (approver role)' },
  { method: 'GET', path: '/v1/knowledge/search', use: 'Keyword search over the six demo documents' },
];

export function OverviewPage() {
  const ready = useJson<Ready>('/health/ready');
  const templates = useJson<Template[]>('/v1/templates');
  const pending = useJson<Approval[]>('/v1/approvals?status=pending');

  return (
    <>
      <div className="page-header">
        <div>
          <p className="eyebrow">Chapter 17 · Multi-agent orchestration</p>
          <h1>Research and knowledge assistant</h1>
          <p className="muted">
            Templates run as LangGraph graphs with a checkpoint after each node and a human approval gate.
            The same templates also run through a Strands adapter.
          </p>
        </div>
        <div className="page-actions">
          <a className="btn btn-primary" href="/docs" target="_blank" rel="noreferrer">Open Swagger</a>
          <Link className="btn" to="/api">API reference</Link>
        </div>
      </div>

      <FlowDiagram />

      <section className="grid-4 status-grid" aria-label="Status">
        <article className="card status-card">
          <p className="kpi-label">API readiness</p>
          {ready.loading && <p className="muted">Checking…</p>}
          {ready.error && <span className="pill pill-bad">unavailable ({ready.error})</span>}
          {ready.data && (
            <>
              <span className="pill pill-good"><span className="pill-dot" />{ready.data.status}</span>
              <p className="small muted">model {ready.data.model} · store {ready.data.store}</p>
            </>
          )}
        </article>
        <article className="card status-card">
          <p className="kpi-label">Templates registered</p>
          {templates.error && <span className="pill pill-bad">unavailable</span>}
          {templates.data && <p className="kpi-value">{templates.data.length}</p>}
          {templates.data && <p className="small muted">{templates.data.map((t) => t.name).join(', ')}</p>}
        </article>
        <article className="card status-card">
          <p className="kpi-label">Pending approvals</p>
          {pending.error && <span className="pill pill-bad">unavailable</span>}
          {pending.data && <p className="kpi-value">{pending.data.length}</p>}
          <p className="small muted">Approvers record a decision before a gated run continues.</p>
        </article>
        <article className="card status-card">
          <p className="kpi-label">Frameworks</p>
          <div className="chips">
            <span className="pill pill-info">LangGraph</span>
            <span className="pill pill-info">Strands</span>
          </div>
          <p className="small muted">Same search, draft and finalize functions in both.</p>
        </article>
      </section>

      <section className="card">
        <h2>Endpoints this flow uses</h2>
        <div className="route-list">
          {ROUTES.map((r) => (
            <div className="route-row" key={`${r.method} ${r.path}`}>
              <span className={`method method-${r.method.toLowerCase()}`}>{r.method}</span>
              <code>{r.path}</code>
              <span className="muted small">{r.use}</span>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
