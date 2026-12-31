/** About this project. Every statement is checked against the README, PRD and code. */

export const PRD_PATH = 'PRDs/PRD-CH17-AGENT-ORCHESTRATION.md';

export const PURPOSE =
  'A research assistant whose templates run as LangGraph graphs, with a checkpoint after every node and a ' +
  'human approval gate. The same templates also run through a Strands adapter, and one test suite checks both.';

export const IMPLEMENTED: string[] = [
  'Template registry; duplicate names are rejected with 409 (TEMPLATE_EXISTS).',
  'LangGraph graph per template: retrieve, reason, approve (gated only), answer.',
  'Checkpoint after each node: MemorySaver without a database, PostgresSaver when ORCH_DATABASE_URL is set.',
  'Approval gate with interrupt(); a decision is recorded before the run resumes.',
  'Resume of a failed run from its last checkpoint (POST /v1/runs/{run_id}/resume).',
  'Cited answers, or the NO_SOURCES text when nothing matches.',
  'Strands adapter running the same search, draft and finalize functions.',
  'REST API with Swagger at /docs and OpenAPI at /openapi.json; seven MCP tools in app/mcp_server.py.',
  'Masking of emails, card-like and phone-like numbers at intake, in replies and in trace records.',
  'Docker compose stack: the API plus PostgreSQL with the pgvector image.',
];

/** Quoted verbatim from the README "Not exercised" section. */
export const NOT_EXERCISED: string[] = [
  'Live compose stack: Docker was not running when this project was built, so `docker compose up` and the curl checks above were not run in a container. The API was run locally with uvicorn instead.',
  'PostgreSQL store and `PostgresSaver` checkpointer (`app/store.py`, `app/agent.py::build_checkpointer`).',
  'DynamoDB adapter (`DynamoStore`) and AWS Lambda or AgentCore graph execution: not built. The API process runs the graphs.',
  'Amazon Bedrock model (`BedrockModel`): needs AWS credentials. The offline model is used.',
  'Concurrent approval decisions on Postgres (the in-memory store has no race; the check-then-write is not atomic).',
  'AWS deployment, dashboards and runbook (PRD week 3): out of scope for this batch.',
  'Strands checkpoints: Strands has none in this release, so a failed Strands run is resumed by running it again.',
];

export type CriterionStatus = 'Met (offline test)' | 'Partly met' | 'Not exercised';

export interface Criterion {
  text: string;
  status: CriterionStatus;
  evidence: string;
}

/** PRD section 8 acceptance criteria, with status from the README test table. */
export const CRITERIA: Criterion[] = [
  {
    text: 'A run resumed from a checkpoint produces the same final state as an uninterrupted run.',
    status: 'Met (offline test)',
    evidence: 'test_template_suite.py::test_resumed_run_matches_uninterrupted_run',
  },
  {
    text: 'An approval node cannot be passed without a recorded decision.',
    status: 'Met (offline test)',
    evidence: 'test_template_suite.py::test_approval_node_cannot_be_passed_without_a_recorded_decision',
  },
  {
    text: 'Both frameworks pass the shared template test suite.',
    status: 'Met (offline test)',
    evidence: 'test_template_suite.py (every case runs for langgraph and strands)',
  },
  {
    text: 'Every answer cites at least one source or says none was found.',
    status: 'Met (offline test)',
    evidence: 'test_agent.py::test_answer_cites_a_source, test_no_evidence_says_none_was_found',
  },
];

export const CHANGES_FROM_PRD: string[] = [
  'Checkpoints use LangGraph checkpointers (MemorySaver locally, PostgresSaver in compose), not DynamoDB.',
  'The PRD Lambda or AgentCore execution is replaced by the API process.',
  'The model is an offline extractive model; no Bedrock call is made in tests.',
];
