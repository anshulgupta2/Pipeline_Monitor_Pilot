"""Keep Snowflake client alive across monitor loop calls (adapted from Backend_AI_V1)."""

from __future__ import annotations

from src.integrations.snowflake_client import SnowflakeClient

_sessions: dict[str, SnowflakeClient] = {}


def bind_client(run_id: str, client: SnowflakeClient) -> None:
    if run_id:
        _sessions[run_id] = client


def get_client(run_id: str) -> SnowflakeClient | None:
    return _sessions.get(run_id)


def ensure_client(run_id: str, *, database: str, schema: str, warehouse: str) -> SnowflakeClient:
    existing = get_client(run_id)
    if existing is not None:
        try:
            existing.conn
            return existing
        except Exception:
            close_client(run_id)
    client = SnowflakeClient(database=database, schema=schema, warehouse=warehouse)
    client.connect()
    bind_client(run_id, client)
    return client


def close_client(run_id: str) -> None:
    client = get_client(run_id)
    if client:
        try:
            client.close()
        except Exception:
            pass
    if run_id in _sessions:
        del _sessions[run_id]
