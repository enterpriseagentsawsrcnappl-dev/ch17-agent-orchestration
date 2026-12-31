import { describe, expect, it } from 'vitest';
import { fireEvent, screen, within } from '@testing-library/react';
import { QUESTIONS } from '../content/quizzes';
import { renderAt, stubApi } from '../test/render';

describe('Check My Understanding', () => {
  it('shows an explanation after an answer and tracks the score', () => {
    stubApi();
    renderAt('/learn');
    const q = QUESTIONS[0];
    const correct = within(screen.getAllByRole('group')[0]).getByRole('button', { name: new RegExp(q.options[q.answer]) });
    fireEvent.click(correct);
    expect(screen.getByRole('status').textContent).toContain('Correct.');
    expect(screen.getByTestId('score').textContent).toBe('Score: 1 of 1 answered');
  });

  it('marks a wrong choice and locks the question', () => {
    stubApi();
    renderAt('/learn');
    const q = QUESTIONS[0];
    const wrongIndex = (q.answer + 1) % 4;
    const first = within(screen.getAllByRole('group')[0]);
    fireEvent.click(first.getByRole('button', { name: new RegExp(q.options[wrongIndex]) }));
    expect(screen.getByRole('status').textContent).toContain('Not quite.');
    const buttons = first.getAllByRole('button');
    expect(buttons.every((b) => b.hasAttribute('disabled'))).toBe(true);
  });
});
