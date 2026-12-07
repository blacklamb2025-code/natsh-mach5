import asyncio
import importlib
import os

import pytest
from fastapi import HTTPException


def load_server():
    os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27017")
    os.environ.setdefault("DB_NAME", "test_database")
    os.environ.setdefault("JWT_SECRET", "test-only-not-for-deployment")
    return importlib.import_module("server")


server = load_server()


class HealthyDatabase:
    async def command(self, name):
        assert name == "ping"
        return {"ok": 1}


class UnavailableDatabase:
    async def command(self, name):
        raise server.PyMongoError("simulated failure")


def test_health_returns_ok_when_database_responds(monkeypatch):
    monkeypatch.setattr(server, "db", HealthyDatabase())

    assert asyncio.run(server.health()) == {"status": "ok", "database": "ok"}


def test_health_returns_503_when_database_is_unavailable(monkeypatch):
    monkeypatch.setattr(server, "db", UnavailableDatabase())

    with pytest.raises(HTTPException) as error:
        asyncio.run(server.health())

    assert error.value.status_code == 503
    assert error.value.detail == "Base de datos no disponible"
