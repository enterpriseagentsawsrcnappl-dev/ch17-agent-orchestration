# ch17-agent-orchestration

Book chapter 17: **Multi-Agent Orchestration with Strands and LangGraph**. A research assistant whose
templates run as LangGraph graphs with a checkpoint after every node and a human approval gate. The same
templates also run through a Strands adapter, and one test suite checks both.

- PRD: [PRD-CH17-AGENT-ORCHESTRATION](../../PRDs/PRD-CH17-AGENT-ORCHESTRATION.md)
- Ports: API `19017`, PostgreSQL (pgvector) `25017`
- All demo data is synthetic (company "Example Retail Ltd", documents `doc-001`..`doc-006`).

## Diagrams

Architecture: [docs/architecture.md](docs/architecture.md). Request flow: [docs/request-flow.md](docs/request-flow.md).
Run states: [docs/agentic-flow.md](docs/agentic-flow.md). MCP calls: [docs/mcp-agent-invocations.md](docs/mcp-agent-invocations.md).

```mermaid
flowchart LR
  Analyst --> API["REST API :19017"]
  Approver --> API
  API --> ORCH["Orchestrator"]
  ORCH --> LG["LangGraph: retrieve, reason, approve, answer"]
  ORCH --> ST["Strands adapter"]
  LG --> CP[("Checkpoints")]
  ORCH --> DB[("PostgreSQL :25017")]
```

## Run it

Unit tests (no Docker, no AWS credentials):

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[test]"
python -m pytest -q tests/unit --cov=app --cov-report=term
```

Compose stack (API, PostgreSQL with pgvector, and the React UI):

```bash
docker compose up --build
open http://localhost:18017        # UI
open http://localhost:19017/docs   # Swagger UI
```

## UI

The React console is in `ui/` (Vite, React 18, TypeScript). It runs in compose on **port 18017** and
proxies `/v1`, `/health`, `/openapi.json` and `/docs` to the API on 19017. Without Docker:

```bash
cd ui && npm ci
npm test          # vitest, offline, no backend needed
npm run build
npm run dev       # http://localhost:18017, API proxied to localhost:19017
```

Left menu, in order:

- **Overview**: the research flow as an animated SVG, status cards (API readiness, templates, pending approvals).
- **API reference**: every operation from `/openapi.json` with method, path, summary, tags, models and status codes, plus a link to Swagger UI.
- **Knowledge Base**: Term glossary (23 terms with their location in the code), About this Project (purpose,
  implemented, not exercised, PRD acceptance criteria with status), Tools & Frameworks (versions from
  pyproject.toml and package.json), and Code explainer (file layout and request flow with code excerpts).
- **Check My Understanding** (bottom of the menu): 10 multiple-choice questions with explanations.

The animations use CSS and are turned off by `prefers-reduced-motion`. No external images or CDNs are used.

Try it:

```bash
curl -s -X POST localhost:19017/v1/runs -H 'X-Account-Id: acct-demo-001' -H 'Content-Type: application/json' \
  -d '{"template":"research-cited","question":"How many weeks of paid parental leave are provided?"}'
# status is waiting_approval; copy approval_id, then:
curl -s -X POST localhost:19017/v1/approvals/<approval_id>/decision -H 'X-Account-Id: approver-demo-01' \
  -H 'X-Roles: approver' -H 'Content-Type: application/json' -d '{"decision":"approve","reason":"Checked"}'
```

Failure and resume (demo hook): start a run with `"simulate_failure":"reason"`, which ends `failed`,
then `POST /v1/runs/{id}/resume`.

## Endpoints

All routes have a summary, tags and typed models. Swagger UI is at `/docs`, OpenAPI at `/openapi.json`.
Errors use `{"code", "message"}`.

| Method | Path | Purpose | Header rule |
|---|---|---|---|
| GET | `/health/live`, `/health/ready` | Probes | none |
| GET | `/v1/templates` | List templates (gated or not, frameworks) | none |
| POST | `/v1/templates` | Register a template; duplicates get 409 | role `platform` |
| POST | `/v1/runs` | Start a run; `framework` is `langgraph` or `strands` | `X-Account-Id` |
| GET | `/v1/runs/{run_id}` | Status, trace, cited output | `X-Account-Id` (own runs only) |
| POST | `/v1/runs/{run_id}/resume` | Resume a failed run from its last checkpoint | `X-Account-Id` |
| GET | `/v1/approvals?status=` | List approvals | none |
| POST | `/v1/approvals/{approval_id}/decision` | Record approve or reject and resume the run | role `approver` |
| GET | `/v1/knowledge/search?q=&top_k=` | Search the demo documents | none |

## MCP tools

`app/mcp_server.py` (FastMCP). Same orchestrator methods as the REST routes. The host supplies
`account_id` and `approver_id`.

`template.list`, `run.start`, `run.get`, `run.resume`, `approval.pending`, `approval.decide`, `knowledge.search`.

## Acceptance criteria and tests

| PRD criterion | Test |
|---|---|
| Resumed run gives the same final state as an uninterrupted run | `test_template_suite.py::test_resumed_run_matches_uninterrupted_run` (both frameworks, both templates) |
| Approval node cannot be passed without a recorded decision | `test_template_suite.py::test_approval_node_cannot_be_passed_without_a_recorded_decision`, `test_tools.py::test_validate_approval_view_refuses_missing_decision` |
| Both frameworks pass the shared template suite | every case in `test_template_suite.py` runs for `langgraph` and `strands`; `test_both_frameworks_give_the_same_answer` |
| Every answer cites a source or says none was found | `test_answer_cites_a_source`, `test_no_evidence_says_none_was_found`, `test_finalize_answer_*` |
| FR1 duplicates rejected | `test_agent.py::test_registry_rejects_duplicate_template_name`, `test_api.py::test_template_registration_needs_platform_role_and_rejects_duplicates` |
| FR2 checkpoint after each node | `test_agent.py::test_checkpoint_is_saved_after_each_node` |
| FR3 pause at approval until decision | `test_gated_run_pauses_before_the_answer`, `test_api.py::test_gated_run_waits_and_an_approver_resumes_it` |
| FR4 resume failed run from checkpoint | `test_agent.py::test_resume_from_checkpoint_does_not_search_again`, `test_api.py::test_failed_run_can_be_resumed_and_succeeded_run_cannot` |
| FR5 citations | `test_answer_cites_a_source`, `test_api.py::test_start_run_returns_201_with_cited_answer` |
| Failures reported, never success | `test_step_failure_is_reported_as_failed_not_success`, `test_agent.py::test_unexpected_error_is_reported_as_internal_error`, `test_strands_adapter.py::test_run_with_strands_*_failure_is_not_success` |
| Deny by default, roles | `test_api.py::test_decision_requires_the_approver_role`, `test_missing_account_header_returns_401_envelope` |
| Masking of personal data | `test_tools.py::test_mask_*`, `test_agent.py::test_question_is_masked_before_it_is_stored` |

## Tests

UI tests (`ui/`, vitest, offline): **25 passed, 0 failed**; `npm run build` passes.

Unit tests: **98 passed, 0 failed**. Coverage of `app/`: **99%** (line, `pytest-cov`).
Measured with `python -m pytest -q -p no:cacheprovider tests/unit --cov=app --cov-report=term`.
The PostgreSQL, DynamoDB and Bedrock classes are marked `pragma: no cover`. The remaining uncovered lines are
the Bedrock branch in `build_model`, the MCP `__main__` entry point and one early return in `seed`.

## Not exercised

- Live compose stack: Docker was not running when this project was built, so `docker compose up` and
  the curl checks above were not run in a container. The API was run locally with uvicorn instead.
- PostgreSQL store and `PostgresSaver` checkpointer (`app/store.py`, `app/agent.py::build_checkpointer`).
- DynamoDB adapter (`DynamoStore`) and AWS Lambda or AgentCore graph execution: not built. The API
  process runs the graphs.
- Amazon Bedrock model (`BedrockModel`): needs AWS credentials. The offline model is used.
- Concurrent approval decisions on Postgres (the in-memory store has no race; the check-then-write is not atomic).
- AWS deployment, dashboards and runbook (PRD week 3): out of scope for this batch.
- Strands checkpoints: Strands has none in this release, so a failed Strands run is resumed by running it again.

## Changes from the PRD

- Checkpoints use LangGraph's checkpointer (`MemorySaver` locally, `PostgresSaver` in compose), not DynamoDB. DynamoDB is available only as the record-store adapter.
- The PRD's "Lambda or AgentCore" execution is replaced by the API process. The adapter boundary is in `build_orchestrator`.
- The model reasons over retrieved text with an offline extractive model; no Bedrock call is made in tests.

## Check My Understanding

1. **Why does the approve node call `interrupt()` instead of waiting in a loop?**
   It returns control and saves a checkpoint, so the run can stop for hours and survive a restart. A later `Command(resume=...)` continues from that point.

2. **What stops a run from passing the approval node without a decision?**
   The graph is only resumed by `Orchestrator.decide`, which records the decision first. The node also calls `validate_approval_view`, which raises `APPROVAL_REQUIRED` for a missing or unknown decision.

3. **Why is the approval id `apr-<run_id>`?**
   The id is deterministic, so a resumed run finds the same record and `create_approval` stays idempotent.

4. **What happens when a retrieve step fails?**
   LangGraph raises, the orchestrator saves the run as `failed` with `NODE_FAILED`, and nothing is reported as an answer. A retry policy with `max_attempts=2` applies only to connection and timeout errors.

5. **How does a resume avoid repeating finished work?**
   The orchestrator invokes the graph with no input. LangGraph loads the last checkpoint and runs only pending nodes. The test `test_resume_from_checkpoint_does_not_search_again` counts search calls.

6. **How can a Strands run and a LangGraph run be compared fairly?**
   Both use `tools.search_knowledge`, the same `OfflineModel.draft` and `tools.finalize_answer`. `test_both_frameworks_give_the_same_answer` checks that the outputs match.

7. **Why does the API take the account and approver from headers, not the body?**
   The gateway verifies identity and sets `X-Account-Id` and `X-Roles`. A request body cannot grant the approver role. The MCP host plays the same role for MCP calls.

8. **Why is the question masked before it is stored?**
   Emails, phone-like and card-like numbers are masked at intake, so the run record, the approval view and the trace never hold them.

9. **Why does an answer with no matching source say "No supporting sources were found"?**
   The PRD requires every answer to cite a source or state that none was found. `finalize_answer` returns `no_sources` with that text and no citations.

10. **What would change for production?**
    Use PostgreSQL or DynamoDB with atomic decisions, put the gateway in front of the API for real identity, run Bedrock behind the model adapter, and add live tests and dashboards (not built here).

## Screenshots

UI pages, captured from the running compose stack with headless Chrome:

![Overview](docs/screenshots/ui-overview.png)

![API reference](docs/screenshots/ui-api-reference.png)

![Term glossary](docs/screenshots/ui-kb-glossary.png)

![About this Project](docs/screenshots/ui-kb-about.png)

![Code explainer](docs/screenshots/ui-kb-code.png)

![Check My Understanding](docs/screenshots/ui-check-my-understanding.png)

**Compose verification (31 Dec 2026):** `docker compose up --build` started the API and PostgreSQL containers, and `GET http://localhost:19017/health/live` returned HTTP 200. Statements elsewhere in this README that say the stack was not run describe the original build pass; this check ran afterwards.

![Swagger UI](docs/screenshots/swagger.png)

Swagger UI (`/docs`), captured from the running docker compose stack.
