export interface Question {
  id: string;
  question: string;
  options: [string, string, string, string];
  /** Index into options of the single correct answer. */
  answer: number;
  explanation: string;
}

/** Answerable from this project's code and README. Each has four options and one correct answer. */
export const QUESTIONS: Question[] = [
  {
    id: 'q1',
    question: 'Which graph node calls interrupt() to pause a gated run?',
    options: ['retrieve', 'reason', 'approve', 'answer'],
    answer: 2,
    explanation: 'The approve node in app/agent.py calls interrupt(). The run then stays paused until Command(resume=...) is sent.',
  },
  {
    id: 'q2',
    question: 'What status does POST /v1/runs return for the gated research-cited template?',
    options: ['succeeded', 'running', 'waiting_approval', 'failed'],
    answer: 2,
    explanation: 'The README example says the status is waiting_approval. The approval id is then used with the decision route.',
  },
  {
    id: 'q3',
    question: 'Which request header carries the roles that the decision route checks for "approver"?',
    options: ['X-Account-Id', 'X-Roles', 'Authorization', 'X-Approver'],
    answer: 1,
    explanation: 'app/main.py reads X-Roles through caller_roles. A role in the request body cannot grant approver.',
  },
  {
    id: 'q4',
    question: 'What HTTP status does registering a duplicate template name return?',
    options: ['400', '201', '409', '422'],
    answer: 2,
    explanation: 'TemplateRegistry.register raises Conflict with the code TEMPLATE_EXISTS, and Conflict has status 409.',
  },
  {
    id: 'q5',
    question: 'How is the approval id for a run formed?',
    options: ['A random uuid4 for each approval', 'apr- followed by the run id', 'The question text', 'approval- and a timestamp'],
    answer: 1,
    explanation: 'tools.approval_id_for returns f"apr-{run_id}". The id is deterministic, so a resumed run finds the same record.',
  },
  {
    id: 'q6',
    question: 'What is the default ORCH_MODEL_PROVIDER?',
    options: ['bedrock', 'offline', 'strands', 'langchain'],
    answer: 1,
    explanation: 'app/config.py sets model_provider to "offline". Bedrock is used only when the setting is changed.',
  },
  {
    id: 'q7',
    question: 'Which checkpointer is used when ORCH_DATABASE_URL is not set?',
    options: ['PostgresSaver', 'A DynamoDB table', 'MemorySaver', 'An S3 bucket'],
    answer: 2,
    explanation: 'build_checkpointer returns MemorySaver when there is no database URL. With a URL it uses PostgresSaver.',
  },
  {
    id: 'q8',
    question: 'What does an answer say when the keyword search finds no document?',
    options: ['An empty string with status answered', 'A 404 error', 'No supporting sources were found for this question.', 'The first document as a citation'],
    answer: 2,
    explanation: 'NO_SOURCES in app/llm.py holds that text, and finalize_answer returns status no_sources with no citations.',
  },
  {
    id: 'q9',
    question: 'Which errors does the retrieve node retry?',
    options: ['Every exception', 'Only ConnectionError and TimeoutError', 'Only validation errors', 'None; it never retries'],
    answer: 1,
    explanation: 'The RetryPolicy in build_graph has max_attempts=2 and retry_on=(ConnectionError, TimeoutError).',
  },
  {
    id: 'q10',
    question: 'Where is the question masked so that emails and phone-like numbers are never stored?',
    options: ['In the browser before the request is sent', 'In the Strands adapter only', 'At intake in Orchestrator.start_run, using tools.mask', 'In the MCP server only'],
    answer: 2,
    explanation: 'start_run calls tools.mask on the question before the run record is stored, so the trace and approval never hold the raw text.',
  },
];
