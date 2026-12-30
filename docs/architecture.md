# Architecture

The service runs research templates as LangGraph graphs with checkpoints and a human approval gate.
The same template definitions can run through a Strands adapter, so the two frameworks share one test suite.

```mermaid
flowchart LR
  Client["Analyst or approver client"] --> API["FastAPI app in app/main.py"]
  Host["MCP host (verified identity)"] --> MCP["FastMCP server in app/mcp_server.py"]
  API --> ORCH["Orchestrator in app/agent.py"]
  MCP --> ORCH
  ORCH --> REG["TemplateRegistry: research-cited, knowledge-qa"]
  ORCH --> LG["LangGraph StateGraph per template"]
  ORCH --> SA["Strands adapter in app/strands_adapter.py"]
  LG --> TOOLS["Domain functions in app/tools.py"]
  SA --> TOOLS
  LG --> LLM["Chat model adapter in app/llm.py"]
  SA --> LLM
  LG --> CP[("Checkpointer: MemorySaver or PostgresSaver")]
  ORCH --> STORE[("Store: MemoryStore, PostgresStore or DynamoStore")]
  TOOLS --> STORE
```

## Components

| Module | Role |
|---|---|
| `app/agent.py` | Template registry, LangGraph graph builder, orchestrator (start, resume, decide) |
| `app/tools.py` | Knowledge search, masking, approval records, final answer shape |
| `app/strands_adapter.py` | One Strands agent with a `knowledge_search` tool and the same draft and finalize steps |
| `app/llm.py` | Offline extractive model (default) and Bedrock adapter (not exercised) |
| `app/store.py` | Record store interface; memory, PostgreSQL and DynamoDB implementations |
| `app/main.py` | REST API, error envelope, OpenAPI |
| `app/mcp_server.py` | MCP tools that call the same orchestrator methods |

## Design rules

- Identity comes from headers (REST) or the host (MCP). Model output never sets account or approver.
- A gated graph pauses in `approve`. The only way past it is a decision recorded in the approvals store.
- A failed step ends the run as `failed`. It is never reported as success. Resume starts from the last checkpoint.
- Every answer cites at least one source, or its status is `no_sources` with the text "No supporting sources were found".
