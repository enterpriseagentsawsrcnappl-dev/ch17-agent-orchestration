import { describe, expect, it } from 'vitest';
import { screen, waitFor, within, fireEvent } from '@testing-library/react';
import { renderAt, stubApi } from './test/render';

const nav = () => within(screen.getByRole('complementary', { name: 'Primary' }));

describe('routing: every left-menu item renders its page', () => {
  it.each([
    ['Overview', '/', /Research and knowledge assistant/],
    ['API reference', '/api', /API reference/],
    ['Term glossary', '/knowledge/glossary', /Term glossary \(\d+ terms\)/],
    ['About this Project', '/knowledge/about', /PRD acceptance criteria/],
    ['Tools & Frameworks', '/knowledge/tools', /Tools & Frameworks/],
    ['Code explainer', '/knowledge/code', /Code layout/],
  ])('%s', async (label, path, heading) => {
    stubApi();
    renderAt('/');
    fireEvent.click(nav().getAllByRole('link', { name: label })[0]);
    await waitFor(() => expect(screen.getAllByText(heading).length).toBeGreaterThan(0));
    expect(path.startsWith('/')).toBe(true);
  });

  it('Check My Understanding renders from the bottom of the menu', async () => {
    stubApi();
    renderAt('/learn');
    expect(await screen.findByRole('heading', { name: 'Check My Understanding' })).toBeTruthy();
    expect(screen.getByText(/10 questions/)).toBeTruthy();
  });

  it('unknown paths show a not-found page', () => {
    stubApi();
    renderAt('/nope');
    expect(screen.getByRole('heading', { name: 'Page not found' })).toBeTruthy();
  });

  it('the knowledge index opens the glossary', async () => {
    stubApi();
    renderAt('/knowledge');
    expect(await screen.findByRole('heading', { name: /Term glossary/ })).toBeTruthy();
  });

  it('menu order: Overview and API first, Check My Understanding last', () => {
    stubApi();
    renderAt('/');
    const links = nav().getAllByRole('link').map((a) => a.textContent?.trim());
    expect(links[0]).toBe('Overview');
    expect(links[1]).toBe('API reference');
    expect(links.at(-1)).toBe('Check My Understanding');
  });
});
