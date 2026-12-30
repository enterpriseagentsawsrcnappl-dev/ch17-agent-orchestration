# MCP and agent invocations

The MCP server (`app/mcp_server.py`, FastMCP, `mcp==1.30.0`) exposes the same orchestrator
methods that the REST routes call. The host, not the model, supplies `account_id` and `approver_id`.

```mermaid
sequenceDiagram
  participant Host as MCP host (verified identity)
  participant MCP as FastMCP server
  participant O as Orchestrator
  participant G as LangGraph graph
  Host->>MCP: tools/call run.start (account_id, template, question)
  MCP->>O: start_run
  O->>G: invoke until approve interrupt
  G-->>O: paused
  O-->>MCP: run waiting_approval
  MCP-->>Host: run JSON
  Host->>MCP: tools/call approval.decide (approver_id, approval_id, decision)
  MCP->>O: decide
  O->>G: resume with recorded decision
  G-->>O: output
  O-->>MCP: approval and run
  MCP-->>Host: result JSON
```

Run the server over stdio with `python -m app.mcp_server` when an orchestrator has been bound
(the API process binds it at startup).
