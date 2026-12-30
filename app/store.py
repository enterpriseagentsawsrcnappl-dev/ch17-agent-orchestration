"""Record store. MemoryStore for tests and demos; PostgresStore for compose; DynamoStore is the AWS adapter.

One logical table of records keyed by (kind, id). Kinds used: document, run, approval.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Protocol

from app.config import Settings


class Store(Protocol):
    def put(self, kind: str, record: dict[str, Any]) -> dict[str, Any]: ...
    def get(self, kind: str, record_id: str) -> dict[str, Any] | None: ...
    def list(self, kind: str) -> list[dict[str, Any]]: ...


class MemoryStore:
    def __init__(self) -> None:
        self._data: dict[tuple[str, str], dict[str, Any]] = {}

    def put(self, kind: str, record: dict[str, Any]) -> dict[str, Any]:
        rec = dict(record)
        rec.setdefault("id", str(uuid.uuid4()))
        self._data[(kind, rec["id"])] = rec
        return dict(rec)

    def get(self, kind: str, record_id: str) -> dict[str, Any] | None:
        rec = self._data.get((kind, record_id))
        return dict(rec) if rec else None

    def list(self, kind: str) -> list[dict[str, Any]]:
        return [dict(v) for (k, _), v in self._data.items() if k == kind]


class PostgresStore:  # pragma: no cover - exercised by the compose check, not by unit tests
    """Stores records as JSONB in one table. Creates the table on first use."""

    def __init__(self, database_url: str) -> None:
        import psycopg

        self._conn = psycopg.connect(database_url, autocommit=True)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS records ("
            " kind text NOT NULL, id text NOT NULL, data jsonb NOT NULL,"
            " created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (kind, id))"
        )

    def put(self, kind: str, record: dict[str, Any]) -> dict[str, Any]:
        rec = dict(record)
        rec.setdefault("id", str(uuid.uuid4()))
        self._conn.execute(
            "INSERT INTO records (kind, id, data) VALUES (%s, %s, %s::jsonb) "
            "ON CONFLICT (kind, id) DO UPDATE SET data = EXCLUDED.data",
            (kind, rec["id"], json.dumps(rec)),
        )
        return rec

    def get(self, kind: str, record_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT data FROM records WHERE kind = %s AND id = %s", (kind, record_id)
        ).fetchone()
        return row[0] if row else None

    def list(self, kind: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT data FROM records WHERE kind = %s ORDER BY created_at", (kind,)
        ).fetchall()
        return [r[0] for r in rows]


class DynamoStore:  # pragma: no cover - AWS adapter, used only when ORCH_DYNAMODB_TABLE is set
    """DynamoDB adapter with the same interface. Each item holds the record as a JSON string."""

    def __init__(self, table_name: str, region: str) -> None:
        import boto3

        self._table = boto3.resource("dynamodb", region_name=region).Table(table_name)

    def put(self, kind: str, record: dict[str, Any]) -> dict[str, Any]:
        rec = dict(record)
        rec.setdefault("id", str(uuid.uuid4()))
        self._table.put_item(Item={"pk": f"{kind}#{rec['id']}", "kind": kind, "data": json.dumps(rec)})
        return rec

    def get(self, kind: str, record_id: str) -> dict[str, Any] | None:
        item = self._table.get_item(Key={"pk": f"{kind}#{record_id}"}).get("Item")
        return json.loads(item["data"]) if item else None

    def list(self, kind: str) -> list[dict[str, Any]]:
        from boto3.dynamodb.conditions import Attr

        items = self._table.scan(FilterExpression=Attr("kind").eq(kind)).get("Items", [])
        return [json.loads(i["data"]) for i in items]


def build_store(settings: Settings) -> Store:
    if settings.dynamodb_table:  # pragma: no cover
        return DynamoStore(settings.dynamodb_table, settings.aws_region)
    if settings.database_url:  # pragma: no cover
        return PostgresStore(settings.database_url)
    return MemoryStore()
