import { useEffect, useState } from 'react';
import { listOperations, type OpenApiSpec, type OperationRow } from '../lib/openapi';

export function ApiReferencePage() {
  const [rows, setRows] = useState<OperationRow[] | null>(null);
  const [title, setTitle] = useState('');
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    fetch('/openapi.json')
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return (await res.json()) as OpenApiSpec;
      })
      .then((spec) => {
        if (!alive) return;
        setTitle(spec.info?.title ?? 'API');
        setRows(listOperations(spec));
      })
      .catch((err: unknown) => alive && setError(err instanceof Error ? err.message : 'request failed'));
    return () => {
      alive = false;
    };
  }, []);

  const byTag = new Map<string, OperationRow[]>();
  for (const row of rows ?? []) {
    const tag = row.tags[0] ?? 'untagged';
    byTag.set(tag, [...(byTag.get(tag) ?? []), row]);
  }

  return (
    <>
      <div className="page-header">
        <div>
          <p className="eyebrow">Developer</p>
          <h1>API reference</h1>
          <p className="muted">
            Every operation in the OpenAPI document served at <code>/openapi.json</code>.
            {title && <> Title: {title}.</>}
          </p>
        </div>
        <div className="page-actions">
          <a className="btn btn-primary" href="/docs" target="_blank" rel="noreferrer">Open Swagger UI (/docs)</a>
          <a className="btn" href="/openapi.json" target="_blank" rel="noreferrer">openapi.json</a>
        </div>
      </div>

      {error && <p className="banner banner-bad">Could not load the OpenAPI document ({error}). Start the API first.</p>}
      {!rows && !error && <p className="muted">Loading operations…</p>}
      {rows && <p className="chip">{rows.length} operations</p>}

      {[...byTag.entries()].map(([tag, ops]) => (
        <section className="api-group" key={tag} aria-labelledby={`tag-${tag}`}>
          <h2 id={`tag-${tag}`} className="api-tag">{tag}</h2>
          {ops.map((op) => (
            <article className="card op-card" key={`${op.method} ${op.path}`} data-testid="operation">
              <div className="op-head">
                <span className={`method method-${op.method.toLowerCase()}`}>{op.method}</span>
                <code className="op-path">{op.path}</code>
              </div>
              <p>{op.summary}</p>
              <dl className="op-meta small">
                <dt>Tags</dt><dd>{op.tags.join(', ') || '-'}</dd>
                <dt>Request model</dt><dd>{op.requestModel ?? 'none'}</dd>
                <dt>Response model</dt><dd>{op.responseModel ?? 'none'}</dd>
                <dt>Status codes</dt><dd>{op.statuses.join(', ')}</dd>
              </dl>
            </article>
          ))}
        </section>
      ))}
    </>
  );
}
