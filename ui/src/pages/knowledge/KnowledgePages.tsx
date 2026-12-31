import { useMemo, useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { GLOSSARY } from '../../content/glossary';
import { CHANGES_FROM_PRD, CRITERIA, IMPLEMENTED, NOT_EXERCISED, PRD_PATH, PURPOSE } from '../../content/about';
import { TOOLS } from '../../content/tools';
import { LAYOUT, REQUEST_FLOW, SNIPPET_RUN_STATUS } from '../../content/codeExplainer';

const TABS = [
  { to: '/knowledge/glossary', label: 'Term glossary' },
  { to: '/knowledge/about', label: 'About this Project' },
  { to: '/knowledge/tools', label: 'Tools & Frameworks' },
  { to: '/knowledge/code', label: 'Code explainer' },
];

/** Shared header and tab bar for every Knowledge Base page. */
export function KnowledgeLayout() {
  return (
    <>
      <div className="page-header">
        <div>
          <p className="eyebrow">Knowledge Base</p>
          <h1>Knowledge Base</h1>
          <p className="muted">Reference material for this project: terms, scope, tools and code.</p>
        </div>
      </div>
      <nav className="tabbar" aria-label="Knowledge Base sections">
        {TABS.map((t) => (
          <NavLink key={t.to} to={t.to} className={({ isActive }) => `tab ${isActive ? 'tab-active' : ''}`}>
            {t.label}
          </NavLink>
        ))}
      </nav>
      <Outlet />
    </>
  );
}

export function GlossaryPage() {
  const [q, setQ] = useState('');
  const items = useMemo(() => {
    const needle = q.trim().toLowerCase();
    if (!needle) return GLOSSARY;
    return GLOSSARY.filter((e) => `${e.term} ${e.definition} ${e.location}`.toLowerCase().includes(needle));
  }, [q]);
  return (
    <section aria-labelledby="glossary-title">
      <h2 id="glossary-title">Term glossary ({GLOSSARY.length} terms)</h2>
      <label className="field">
        <span className="sr-only">Filter terms</span>
        <input className="search-box" type="search" placeholder="Filter terms" value={q}
          onChange={(e) => setQ(e.target.value)} />
      </label>
      <div className="grid-3 glossary-grid">
        {items.map((e) => (
          <article className="card term" key={e.term}>
            <h3>{e.term}</h3>
            <p>{e.definition}</p>
            <p className="small muted"><strong>Where:</strong> <code>{e.location}</code></p>
          </article>
        ))}
      </div>
      {items.length === 0 && <p className="muted">No term matches “{q}”.</p>}
    </section>
  );
}

/** Renders `backtick` spans as code, so quoted README text reads cleanly. */
function Inline({ text }: { text: string }) {
  return <>{text.split('`').map((part, i) => (i % 2 === 1 ? <code key={i}>{part}</code> : <span key={i}>{part}</span>))}</>;
}

export function AboutPage() {
  return (
    <section className="about-page">
      <div className="card">
        <h2>Purpose</h2>
        <p>{PURPOSE}</p>
        <p>PRD: <code>{PRD_PATH}</code> (kept in the course PRDs folder, outside this project; the README links it as ../../PRDs/).</p>
      </div>
      <div className="grid-2">
        <div className="card">
          <h2>What is implemented</h2>
          <ul className="check-list">
            {IMPLEMENTED.map((i) => <li key={i}><span className="check" aria-hidden="true">✓</span>{i}</li>)}
          </ul>
        </div>
        <div className="card">
          <h2>What is not exercised</h2>
          <ul className="cross-list">
            {NOT_EXERCISED.map((i) => <li key={i}><Inline text={i} /></li>)}
          </ul>
        </div>
      </div>
      <div className="card">
        <h2>PRD acceptance criteria</h2>
        <ol className="criteria">
          {CRITERIA.map((c) => (
            <li key={c.text}>
              <p>{c.text}</p>
              <span className={`pill ${c.status.startsWith('Met') ? 'pill-good' : 'pill-warn'}`}>{c.status}</span>
              <p className="small muted">Evidence: <code>{c.evidence}</code></p>
            </li>
          ))}
        </ol>
      </div>
      <div className="card">
        <h2>Changes from the PRD</h2>
        <ul>{CHANGES_FROM_PRD.map((c) => <li key={c}>{c}</li>)}</ul>
      </div>
    </section>
  );
}

export function ToolsPage() {
  return (
    <section>
      <h2>Tools &amp; Frameworks ({TOOLS.length})</h2>
      <p className="muted">Versions come from pyproject.toml, ui/package.json, docker-compose.yml and the Dockerfiles.</p>
      <div className="tool-grid">
        {TOOLS.map((t) => (
          <article className="card tool-card" key={t.name}>
            <h3>{t.name}</h3>
            <span className="pill pill-info">{t.version}</span>
            <p className="small">{t.role}</p>
            <p className="small muted"><code>{t.source}</code></p>
          </article>
        ))}
      </div>
    </section>
  );
}

export function CodePage() {
  return (
    <section className="code-page">
      <div className="card">
        <h2>Code layout</h2>
        <p className="muted">Each file has one job. Excerpts are short, exact lines from the real file.</p>
        <div className="layout-list">
          {LAYOUT.map((f) => (
            <div className="layout-item" key={f.path}>
              <code className="file-path">{f.path}</code>
              <p className="small"><strong>{f.role}.</strong> {f.note}</p>
              {f.excerpt && <pre className="snippet"><code>{f.excerpt}</code></pre>}
            </div>
          ))}
        </div>
      </div>
      <div className="card">
        <h2>Request flow: gated run</h2>
        <ol className="flow-steps">
          {REQUEST_FLOW.map((s) => (
            <li key={s.title}><strong>{s.title}.</strong> {s.detail}</li>
          ))}
        </ol>
        <p className="small muted">Run states are defined in app/agent.py:</p>
        <pre className="snippet"><code>{SNIPPET_RUN_STATUS}</code></pre>
      </div>
    </section>
  );
}
