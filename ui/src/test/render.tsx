import { vi } from 'vitest';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import App from '../App';
import spec from './openapi.fixture.json';

/** Stub fetch for the pages: the OpenAPI fixture for /openapi.json, small JSON for the status calls. */
export function stubApi() {
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    const body = (data: unknown) => new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } });
    if (url === '/openapi.json') return body(spec);
    if (url === '/health/ready') return body({ status: 'ok', model: 'offline', store: 'memory' });
    if (url === '/v1/templates') return body([{ name: 'research-cited', description: 'x', gated: true, frameworks: ['langgraph', 'strands'] }]);
    if (url.startsWith('/v1/approvals')) return body([]);
    return new Response('not found', { status: 404 });
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

export function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}
