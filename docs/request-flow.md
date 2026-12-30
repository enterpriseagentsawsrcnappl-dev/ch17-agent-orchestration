# Request flow

Two requests matter for a gated template: start the run (it pauses), then record the decision (it resumes).

```mermaid
sequenceDiagram
  participant A as Analyst client
  participant API as FastAPI
  participant O as Orchestrator
  participant G as LangGraph graph
  participant CP as Checkpointer
  participant S as Store
  participant P as Approver client
  A->>API: POST /v1/runs (X-Account-Id, template research-cited)
  API->>O: start_run
  O->>S: put run (status running)
  O->>G: invoke with input
  G->>CP: checkpoint after retrieve
  G->>CP: checkpoint after reason
  G-->>O: paused at approve (interrupt)
  O->>S: create approval (pending) and run status waiting_approval
  O-->>API: run with approval_id
  API-->>A: 201 waiting_approval
  P->>API: POST /v1/approvals/{id}/decision (role approver)
  API->>O: decide
  O->>S: record decision (approved or rejected)
  O->>G: invoke Command(resume=decision)
  G->>CP: checkpoint after approve
  G->>CP: checkpoint after answer
  G-->>O: output (answered or rejected)
  O->>S: run status succeeded or rejected
  O-->>API: approval and run
  API-->>P: 200
```

If a step fails, `invoke` raises, the run is saved as `failed` with `NODE_FAILED`, and
`POST /v1/runs/{id}/resume` invokes the graph with no input. LangGraph then runs only the pending step.
