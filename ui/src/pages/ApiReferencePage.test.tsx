import { describe, expect, it, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { renderAt, stubApi } from '../test/render';

describe('API reference page', () => {
  it('renders every operation from the OpenAPI document with a Swagger link', async () => {
    stubApi();
    renderAt('/api');
    await waitFor(() => expect(screen.getAllByTestId('operation')).toHaveLength(10));
    expect(screen.getByText('10 operations')).toBeTruthy();
    const swagger = screen.getByRole('link', { name: /Open Swagger UI/ });
    expect(swagger.getAttribute('href')).toBe('/docs');
    expect(screen.getByText('Start a research run; gated templates stop at the approval step')).toBeTruthy();
  });

  it('shows an error when the document cannot be loaded', async () => {
    vi.stubGlobal('fetch', async () => new Response('down', { status: 503 }));
    renderAt('/api');
    expect(await screen.findByText(/Could not load the OpenAPI document/)).toBeTruthy();
  });
});
