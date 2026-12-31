import { useState } from 'react';
import { QUESTIONS } from '../content/quizzes';

/** Check My Understanding: multiple-choice questions taken from this project's code and README. */
export function LearnPage() {
  const [picked, setPicked] = useState<Record<string, number>>({});
  const answered = Object.keys(picked).length;
  const score = QUESTIONS.filter((q) => picked[q.id] === q.answer).length;

  return (
    <section className="learn-page">
      <div className="page-header">
        <div>
          <p className="eyebrow">Check My Understanding</p>
          <h1>Check My Understanding</h1>
          <p className="muted">{QUESTIONS.length} questions. Choose an option to see whether it is right and why.</p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn" onClick={() => setPicked({})}>Reset</button>
        </div>
      </div>

      <div className="quiz-progress" aria-label="Progress">
        <div className="quiz-progress-fill" style={{ width: `${(answered / QUESTIONS.length) * 100}%` }} />
      </div>
      <p className="small muted" data-testid="score">Score: {score} of {answered} answered</p>

      {QUESTIONS.map((q, qi) => {
        const choice = picked[q.id];
        return (
          <fieldset className="card quiz" key={q.id}>
            <legend><strong>{qi + 1}. {q.question}</strong></legend>
            {q.options.map((opt, oi) => {
              const isChoice = choice === oi;
              const cls = choice === undefined ? '' : oi === q.answer ? 'option-correct' : isChoice ? 'option-wrong' : '';
              return (
                <button type="button" key={opt} className={`option ${cls}`} aria-pressed={isChoice}
                  disabled={choice !== undefined}
                  onClick={() => setPicked((p) => ({ ...p, [q.id]: oi }))}>
                  <span className="option-letter">{String.fromCharCode(65 + oi)}</span> {opt}
                </button>
              );
            })}
            {choice !== undefined && (
              <p className={`explain ${choice === q.answer ? 'explain-good' : 'explain-bad'}`} role="status">
                {choice === q.answer ? 'Correct. ' : 'Not quite. '}{q.explanation}
              </p>
            )}
          </fieldset>
        );
      })}
    </section>
  );
}
