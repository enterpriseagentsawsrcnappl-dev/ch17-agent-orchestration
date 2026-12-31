export interface GlossaryEntry {
  term: string;
  definition: string;
  location: string;
}

/** Terms from this project's domain. Each location names a real file and symbol. */
export const GLOSSARY: GlossaryEntry[] = [
  {
    term: 'Template',
    definition: 'A named agent definition: description, whether it is gated by approval, and which frameworks can run it.',
    location: 'app/agent.py: TemplateSpec, BUILTIN_TEMPLATES',
  },
  {
    term: 'Template registry',
    definition: 'Holds templates by name. Registering a name that already exists is rejected with a conflict error.',
    location: 'app/agent.py: TemplateRegistry.register (code TEMPLATE_EXISTS)',
  },
  {
    term: 'LangGraph StateGraph',
    definition: 'The graph library that wires a template as nodes and edges. Each template becomes one compiled graph.',
    location: 'app/agent.py: build_graph',
  },
  {
    term: 'Node',
    definition: 'One workflow step. This project uses retrieve, reason, approve (gated templates only) and answer.',
    location: 'app/agent.py: build_graph (add_node calls)',
  },
  {
    term: 'Checkpoint',
    definition: 'A saved copy of graph state taken after each node, so a failed or paused run can continue later.',
    location: 'app/agent.py: build_checkpointer; MemorySaver without a database, PostgresSaver with one',
  },
  {
    term: 'interrupt()',
    definition: 'LangGraph call that pauses a run at a node and returns control. The run stays paused until it is resumed.',
    location: 'app/agent.py: approve node',
  },
  {
    term: 'Command(resume=...)',
    definition: 'Resumes a paused graph and passes the recorded human decision into the interrupted node.',
    location: 'app/agent.py: Orchestrator._run_langgraph',
  },
  {
    term: 'thread_id',
    definition: 'The checkpoint key for one run. This project uses the run id, so each run has its own saved state.',
    location: 'app/agent.py: Orchestrator._run_langgraph (config)',
  },
  {
    term: 'Approval gate',
    definition: 'A node that cannot pass until a human decision is recorded. Gated templates use it before the answer.',
    location: 'app/agent.py: approve node; app/tools.py: validate_approval_view',
  },
  {
    term: 'Approval id',
    definition: 'One approval per run, named apr-<run id>. Being deterministic, it lets a resumed run find the same record.',
    location: 'app/tools.py: approval_id_for, create_approval',
  },
  {
    term: 'Decision',
    definition: 'An approve or reject choice with the approver id and an optional reason. A decided approval cannot be decided again.',
    location: 'app/tools.py: record_decision (code APPROVAL_DECIDED)',
  },
  {
    term: 'Citation',
    definition: 'A numbered reference such as [1] that points to the document an answer came from.',
    location: 'app/tools.py: finalize_answer',
  },
  {
    term: 'NO_SOURCES',
    definition: 'The fixed answer text used when retrieval finds nothing, so the reply still says that no source was found.',
    location: 'app/llm.py: NO_SOURCES',
  },
  {
    term: 'Keyword search',
    definition: 'Scores each demo document by how many query terms it shares. Returns the top hits (TOP_K = 3).',
    location: 'app/tools.py: search_knowledge, TOP_K',
  },
  {
    term: 'Masking',
    definition: 'Replaces email addresses, card-like and phone-like numbers with placeholders before storage or display.',
    location: 'app/tools.py: mask',
  },
  {
    term: 'Trace',
    definition: 'The ordered list of workflow steps a run took, for example retrieve, reason, approve, answer. It holds no personal data.',
    location: 'app/agent.py: _trace; app/main.py: RunOut.trace',
  },
  {
    term: 'RetryPolicy',
    definition: 'Retries a node on connection or timeout errors only. The retrieve node allows two attempts.',
    location: 'app/agent.py: build_graph (retrieve node)',
  },
  {
    term: 'Strands adapter',
    definition: 'Runs the same template through a Strands agent, using the same search, draft model and finalize step.',
    location: 'app/strands_adapter.py: run_with_strands',
  },
  {
    term: 'Offline model',
    definition: 'A deterministic model that quotes the first sentence of each source and numbers it. It is the default provider.',
    location: 'app/llm.py: OfflineModel',
  },
  {
    term: 'Store protocol',
    definition: 'The put, get and list interface for records. MemoryStore is used in tests; PostgresStore keeps JSONB rows.',
    location: 'app/store.py: Store, MemoryStore, PostgresStore',
  },
  {
    term: 'Caller headers',
    definition: 'X-Account-Id identifies the caller and X-Roles lists roles. The gateway sets both; request bodies cannot grant a role.',
    location: 'app/main.py: caller_account, caller_roles, approver_account',
  },
  {
    term: 'Error envelope',
    definition: 'Every error response has the shape {"code", "message"}, produced from DomainError subclasses.',
    location: 'app/tools.py: DomainError; app/main.py: domain_error handler',
  },
  {
    term: 'MCP tool',
    definition: 'A tool exposed over the Model Context Protocol. This project serves seven, calling the same orchestrator methods as the REST routes.',
    location: 'app/mcp_server.py (FastMCP)',
  },
];
