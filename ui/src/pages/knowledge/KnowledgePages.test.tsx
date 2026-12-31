import { describe, expect, it } from 'vitest';
import { fireEvent, screen } from '@testing-library/react';
import { renderAt, stubApi } from '../../test/render';

describe('Knowledge Base pages', () => {
  it('glossary filter narrows the term list', () => {
    stubApi();
    renderAt('/knowledge/glossary');
    fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'checkpoint' } });
    expect(screen.getByRole('heading', { name: 'Checkpoint' })).toBeTruthy();
    expect(screen.queryByRole('heading', { name: 'Masking' })).toBeNull();
  });

  it('about page quotes the README not-exercised list', () => {
    stubApi();
    renderAt('/knowledge/about');
    expect(screen.getByText(/Live compose stack: Docker was not running/)).toBeTruthy();
    expect(screen.getAllByText(/Met \(offline test\)/).length).toBe(4);
  });

  it('code explainer shows real file paths and excerpts', () => {
    stubApi();
    renderAt('/knowledge/code');
    expect(screen.getAllByText('app/agent.py').length).toBeGreaterThan(0);
    expect(screen.getByText('NO_SOURCES = "No supporting sources were found for this question."')).toBeTruthy();
  });
});
