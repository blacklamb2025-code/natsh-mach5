import asyncio
import importlib
import os

import pytest
from fastapi import HTTPException
from pydantic import ValidationError


def load_server():
    os.environ["MONGO_URL"] = os.environ.get("MONGO_URL") or "mongodb://127.0.0.1:27017"
    os.environ["DB_NAME"] = os.environ.get("DB_NAME") or "test_database"
    os.environ["JWT_SECRET"] = os.environ.get("JWT_SECRET") or "test-only-not-for-deployment"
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


def test_startup_does_not_delete_demo_businesses_by_default(monkeypatch):
    monkeypatch.delenv("SEED_CLEANUP", raising=False)

    class Collection:
        def __init__(self):
            self.deleted = []

        async def create_index(self, *_args, **_kwargs):
            pass

        async def find_one(self, *_args, **_kwargs):
            raise AssertionError("cleanup must not query MongoDB when disabled")

        async def delete_many(self, query):
            self.deleted.append(query)

    class Database:
        def __init__(self):
            self.users = Collection()
            self.login_attempts = Collection()
            self.meta = Collection()
            self.businesses = Collection()

    database = Database()
    monkeypatch.setattr(server, "db", database)

    async def skip_seed(*_args, **_kwargs):
        pass

    monkeypatch.setattr(server, "seed_collection", skip_seed)
    monkeypatch.setattr(server, "seed_admin", skip_seed)

    asyncio.run(server.startup())

    assert database.businesses.deleted == []
    assert database.meta.deleted == []


def test_osm_import_item_requires_source_metadata():
    item = server.ImportItem.model_validate({
        "osmId": "node/123",
        "name": "Taller de prueba",
        "category": "mecanica",
        "vehicles": ["auto"],
        "zone": "La Plata",
        "lat": -34.9,
        "lng": -57.9,
        "fuente_url": "https://www.openstreetmap.org/node/123",
        "fecha_fuente": "2026-12-09",
        "estado": "pendiente_verificacion",
    })

    assert item.fuente_url == "https://www.openstreetmap.org/node/123"
    assert item.fecha_fuente.isoformat() == "2026-12-09"
    assert item.estado == "pendiente_verificacion"

    with pytest.raises(ValidationError):
        server.ImportItem.model_validate({"osmId": "node/123", "name": "Taller de prueba"})
