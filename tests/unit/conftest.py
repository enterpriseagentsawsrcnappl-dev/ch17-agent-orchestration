import pytest
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import MemorySaver

from app.agent import Orchestrator
from app.llm import OfflineModel
from app.main import build_app
from app.seed import seed
from app.store import MemoryStore

ACCOUNT = {"X-Account-Id": "acct-demo-001"}
OTHER_ACCOUNT = {"X-Account-Id": "acct-demo-002"}
APPROVER = {"X-Account-Id": "approver-demo-01", "X-Roles": "approver"}
PLATFORM = {"X-Account-Id": "platform-demo-01", "X-Roles": "platform"}
QUESTION = "How many weeks of paid parental leave are provided?"
NO_EVIDENCE_QUESTION = "quantum tea ceremony"


@pytest.fixture
def store():
    s = MemoryStore()
    seed(s)
    return s


@pytest.fixture
def orch(store):
    return Orchestrator(store, OfflineModel(), checkpointer=MemorySaver())


@pytest.fixture
def client(orch):
    with TestClient(build_app(orch)) as c:
        yield c
