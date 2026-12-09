import asyncio
import importlib
import os

import pytest
from fastapi import HTTPException
from pydantic import ValidationError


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
