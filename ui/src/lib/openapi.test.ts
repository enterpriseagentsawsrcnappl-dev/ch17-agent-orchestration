import { describe, expect, it } from 'vitest';
import spec from '../test/openapi.fixture.json';
import { listOperations, type OpenApiSpec } from './openapi';

const rows = listOperations(spec as unknown as OpenApiSpec);

describe('listOperations', () => {
  it('lists every operation in the API document', () => {
    const count = Object.values(spec.paths).reduce((n, item) => n + Object.keys(item).length, 0);
    expect(rows).toHaveLength(count);
    expect(rows).toHaveLength(10);
  });

  it('includes each real route of the API', () => {
    const keys = rows.map((r) => `${r.method} ${r.path}`);
    for (const k of [
      'GET /health/live', 'GET /health/ready', 'GET /v1/templates', 'POST /v1/templates',
      'POST /v1/runs', 'GET /v1/runs/{run_id}', 'POST /v1/runs/{run_id}/resume',
      'GET /v1/approvals', 'POST /v1/approvals/{approval_id}/decision', 'GET /v1/knowledge/search',
    ]) {
      expect(keys).toContain(k);
    }
  });

  it('reads request and response model names', () => {
    const start = rows.find((r) => r.method === 'POST' && r.path === '/v1/runs');
    expect(start?.requestModel).toBe('StartRunIn');
    expect(start?.responseModel).toBe('RunOut');
    const list = rows.find((r) => r.method === 'GET' && r.path === '/v1/templates');
    expect(list?.responseModel).toBe('list[TemplateOut]');
    expect(list?.requestModel).toBeNull();
  });
});
