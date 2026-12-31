/** Code explainer. Excerpts are copied from the real files (short, exact lines). */

export interface FileNote {
  path: string;
  role: string;
  excerpt?: string;
  note: string;
}

export const LAYOUT: FileNote[] = [
  {
    path: 'app/main.py',
    role: 'HTTP API (FastAPI)',
    excerpt: '@app.post("/v1/runs", response_model=RunOut, status_code=201, tags=["runs"],',
    note: 'Defines every route with a summary, tags and typed models. Reads identity from the X-Account-Id and X-Roles headers. Maps DomainError to the {"code", "message"} envelope.',
  },
  {
    path: 'app/agent.py',
    role: 'Templates, LangGraph graphs and the Orchestrator',
    excerpt: 'view = interrupt({"approval_id": tools.approval_id_for(state["run_id"]), "draft": state.get("draft", "")})',
    note: 'TemplateRegistry rejects duplicates. build_graph wires the nodes. Orchestrator.start_run, resume_run and decide drive the runs. This is the one file for the agent, as the conventions require.',
  },
  {
    path: 'app/tools.py',
    role: 'Plain-Python domain functions',
    excerpt: 'if not isinstance(view, dict) or view.get("decision") not in DECISIONS or not str(view.get("decided_by") or "").strip():',
    note: 'Keyword search, masking, approval records and finalize_answer. The approve node calls validate_approval_view, so a missing decision raises APPROVAL_REQUIRED.',
  },
  {
    path: 'app/strands_adapter.py',
    role: 'Strands runner for the same templates',
    excerpt: 'agent = Agent(model=OfflineStrandsModel(question, chat_model, fail_at), tools=[knowledge_search],',
    note: 'Wraps knowledge_search as a Strands tool and runs the same finalize step. Strands has no checkpoints in this release, so a failed Strands run is run again.',
  },
  {
    path: 'app/llm.py',
    role: 'Model adapters',
    excerpt: 'NO_SOURCES = "No supporting sources were found for this question."',
    note: 'OfflineModel is deterministic and is the default. BedrockModel is behind the same interface and is only built when ORCH_MODEL_PROVIDER is bedrock.',
  },
  {
    path: 'app/store.py',
    role: 'Record storage',
    excerpt: '"CREATE TABLE IF NOT EXISTS records ("',
    note: 'MemoryStore for tests and local runs. PostgresStore keeps JSONB rows in one table named records. DynamoStore is an AWS adapter that is not exercised.',
  },
  {
    path: 'app/config.py',
    role: 'Settings',
    excerpt: 'model_config = SettingsConfigDict(env_prefix="ORCH_", extra="ignore")',
    note: 'Reads ORCH_DATABASE_URL, ORCH_MODEL_PROVIDER (default offline) and related variables.',
  },
  {
    path: 'app/mcp_server.py',
    role: 'MCP server (FastMCP)',
    excerpt: '@mcp.tool(name="run.start")',
    note: 'Seven tools, the same orchestrator methods as the REST routes. The host supplies account_id and approver_id.',
  },
  {
    path: 'app/seed.py',
    role: 'Synthetic demo data',
    excerpt: '"title": "Leave policy",',
    note: 'Six invented documents (doc-001 to doc-006) for "Example Retail Ltd". Loaded once at startup.',
  },
];

export interface FlowStep {
  title: string;
  detail: string;
}

/** Request flow for POST /v1/runs with the research-cited template (gated). */
export const REQUEST_FLOW: FlowStep[] = [
  { title: '1. Route', detail: 'main.py start_run checks X-Account-Id, then calls Orchestrator.start_run.' },
  { title: '2. Intake', detail: 'agent.py masks the question with tools.mask, then stores a run with status running.' },
  { title: '3. Graph', detail: 'build_graph compiles the template. The thread_id is the run id.' },
  { title: '4. Retrieve and reason', detail: 'retrieve calls tools.search_knowledge; reason calls the model draft.' },
  { title: '5. Pause', detail: 'approve calls interrupt(). The checkpoint is saved and the run becomes waiting_approval with an approval record.' },
  { title: '6. Decide', detail: 'POST /v1/approvals/{id}/decision needs the approver role. record_decision stores it first.' },
  { title: '7. Resume', detail: 'Command(resume=...) continues the graph; validate_approval_view passes; answer calls finalize_answer.' },
];

export const SNIPPET_RUN_STATUS = 'RUN_STATUSES = ("running", "waiting_approval", "succeeded", "rejected", "failed")';
