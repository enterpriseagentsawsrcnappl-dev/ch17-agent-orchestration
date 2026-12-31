export interface ToolEntry {
  name: string;
  version: string;
  role: string;
  source: string;
}

/** Taken from pyproject.toml, ui/package.json, docker-compose.yml and the code. No Azure entries. */
export const TOOLS: ToolEntry[] = [
  { name: 'FastAPI', version: '0.169.0', role: 'REST API, request validation and the generated OpenAPI spec and Swagger UI', source: 'pyproject.toml; app/main.py' },
  { name: 'Uvicorn', version: '0.38.0', role: 'ASGI server that runs the API container', source: 'pyproject.toml; Dockerfile' },
  { name: 'Pydantic', version: '2.14.4', role: 'Request and response models (TemplateIn, StartRunIn, RunOut, ...)', source: 'pyproject.toml; app/main.py' },
  { name: 'pydantic-settings', version: '2.10.1', role: 'Reads ORCH_ environment variables into Settings', source: 'pyproject.toml; app/config.py' },
  { name: 'LangGraph', version: '1.3.6', role: 'StateGraph, interrupt(), Command(resume), RetryPolicy and checkpointers', source: 'pyproject.toml; app/agent.py' },
  { name: 'langgraph-checkpoint-postgres', version: '3.3.0', role: 'PostgresSaver, the checkpointer used when ORCH_DATABASE_URL is set', source: 'pyproject.toml; app/agent.py: build_checkpointer' },
  { name: 'Strands Agents SDK', version: '1.71.0', role: 'Agent and @tool used by the Strands adapter', source: 'pyproject.toml; app/strands_adapter.py' },
  { name: 'psycopg', version: '3.3.11', role: 'PostgreSQL driver for PostgresStore and PostgresSaver', source: 'pyproject.toml; app/store.py' },
  { name: 'MCP Python SDK (FastMCP)', version: '1.30.0', role: 'Exposes the seven MCP tools in app/mcp_server.py', source: 'pyproject.toml; app/mcp_server.py' },
  { name: 'boto3', version: '1.40.0', role: 'AWS client used only by the DynamoStore and BedrockModel adapters (not exercised)', source: 'pyproject.toml; app/store.py, app/llm.py' },
  { name: 'pytest', version: '8.4.1', role: 'Unit test runner (test extra)', source: 'pyproject.toml [test]' },
  { name: 'httpx', version: '0.29.0', role: 'HTTP client used by FastAPI TestClient in API tests (test extra)', source: 'pyproject.toml [test]' },
  { name: 'pytest-cov', version: '6.2.1', role: 'Line coverage of app/ (test extra)', source: 'pyproject.toml [test]' },
  { name: 'PostgreSQL with pgvector image', version: 'pgvector/pgvector:pg16', role: 'Database for the compose stack (port 25017). The code stores JSONB rows; it does not use a vector column.', source: 'docker-compose.yml; app/store.py' },
  { name: 'Python', version: '3.12 (python:3.12-slim)', role: 'Runtime for the API image; runs as a non-root user', source: 'Dockerfile; pyproject.toml requires-python' },
  { name: 'Docker Compose', version: 'docker compose up --build', role: 'Starts the API, PostgreSQL and UI services together', source: 'docker-compose.yml' },
  { name: 'React', version: '18.3.1', role: 'UI component model for this console', source: 'ui/package.json' },
  { name: 'React Router', version: '7.18.8', role: 'Client-side routes for the left menu', source: 'ui/package.json; ui/src/App.tsx' },
  { name: 'Vite', version: '7.3.8', role: 'Dev server, production build and preview (port 18017); proxies /v1, /health, /openapi.json and /docs to the API', source: 'ui/package.json; ui/vite.config.ts' },
  { name: 'TypeScript', version: '5.9.3', role: 'Type checks in npm run build', source: 'ui/package.json; ui/tsconfig.json' },
  { name: 'Vitest and Testing Library', version: 'vitest 3.2.7, @testing-library/react 16.3.3', role: 'Offline UI tests with jsdom; no backend needed', source: 'ui/package.json; ui/src/test/setup.ts' },
  { name: 'Node.js', version: '22 (node:22-alpine)', role: 'Builds and serves the UI container', source: 'ui/Dockerfile' },
];
