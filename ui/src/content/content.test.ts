import { describe, expect, it } from 'vitest';
import { GLOSSARY } from './glossary';
import { QUESTIONS } from './quizzes';
import { TOOLS } from './tools';
import { CRITERIA, NOT_EXERCISED } from './about';
import { LAYOUT } from './codeExplainer';

describe('glossary', () => {
  it('has at least 12 entries, each with a term, definition and location', () => {
    expect(GLOSSARY.length).toBeGreaterThanOrEqual(12);
    for (const e of GLOSSARY) {
      expect(e.term.trim()).not.toBe('');
      expect(e.definition.trim()).not.toBe('');
      expect(e.location).toMatch(/^app\//);
    }
  });
});

describe('check my understanding', () => {
  it('has at least 7 questions with 4 options and one correct answer index', () => {
    expect(QUESTIONS.length).toBeGreaterThanOrEqual(7);
    for (const q of QUESTIONS) {
      expect(q.options).toHaveLength(4);
      expect(Number.isInteger(q.answer)).toBe(true);
      expect(q.answer).toBeGreaterThanOrEqual(0);
      expect(q.answer).toBeLessThan(4);
      expect(new Set(q.options).size).toBe(4);
      expect(q.explanation.length).toBeGreaterThan(10);
    }
  });
});

describe('content rules', () => {
  const everything = JSON.stringify({ TOOLS, GLOSSARY, CRITERIA, NOT_EXERCISED, LAYOUT });

  it('mentions no Azure, Redis, OpenTelemetry or LangChain tooling', () => {
    expect(everything).not.toMatch(/azure/i);
    expect(everything).not.toMatch(/redis/i);
    expect(everything).not.toMatch(/opentelemetry/i);
    expect(everything).not.toMatch(/langchain/i);
  });

  it('gives each tool a version and a role', () => {
    for (const t of TOOLS) {
      expect(t.version).toBeTruthy();
      expect(t.role).toBeTruthy();
    }
  });

  it('gives each acceptance criterion a status', () => {
    expect(CRITERIA.length).toBeGreaterThanOrEqual(4);
    for (const c of CRITERIA) expect(c.status).toBeTruthy();
  });
});
