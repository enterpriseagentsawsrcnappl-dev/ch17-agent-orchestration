# Agentic flow (run state machine)

```mermaid
stateDiagram-v2
  [*] --> running : start_run
  running --> waiting_approval : gated template reaches approve
  running --> succeeded : answer node finishes with answered or no_sources
  running --> failed : step error, Strands error or unexpected error
  waiting_approval --> running : decision recorded and resumed
  running --> rejected : approver rejects at approve
  failed --> running : resume_run from last checkpoint
  succeeded --> [*]
  rejected --> [*]
```

The `knowledge-qa` template has no approve node, so it goes from `running` straight to `succeeded`.
The `research-cited` template always passes through `waiting_approval` before any answer is written.
