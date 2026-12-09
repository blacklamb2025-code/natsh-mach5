import sys
from pathlib import Path

import import_negocios
import pytest


def test_leer_fila_valida_y_normaliza_vehiculos():
    negocio, error = import_negocios.leer_fila({
        "nombre": "Taller de prueba",
        "categoria": "mecanica",
        "vehiculos": "auto,moto,auto",
        "zona": "La Plata",
        "whatsapp": "+54 9 221 123-4567",
        "descripcion": "Service",
        "servicios": "Frenos, Motor",
        "source": "directorio_local",
        "source_id": "ficha-123",
        "fuente_url": "https://example.com/ficha-123",
        "fecha_fuente": "2026-12-09",
        "estado": "pendiente_verificacion",
    })

    assert error is None
    assert negocio["vehicles"] == ["auto", "moto"]
    assert negocio["whatsapp"] == "5492211234567"
    assert negocio["source"] == "directorio_local"
    assert negocio["fuente_url"] == "https://example.com/ficha-123"


def test_leer_fila_rechaza_whatsapp_invalido():
    negocio, error = import_negocios.leer_fila({
        "nombre": "Taller de prueba",
        "categoria": "mecanica",
        "vehiculos": "auto",
        "zona": "La Plata",
        "whatsapp": "123",
        "source": "directorio_local",
        "source_id": "ficha-123",
        "fuente_url": "https://example.com/ficha-123",
        "fecha_fuente": "2026-12-09",
        "estado": "pendiente_verificacion",
    })

    assert negocio is None
    assert "whatsapp" in error


def test_leer_fila_acepta_telefono_publico_sin_whatsapp_y_categoria_frontend():
    negocio, error = import_negocios.leer_fila({
        "nombre": "Servicio de prueba",
        "categoria": "escapes_frenos",
        "vehiculos": "auto",
        "zona": "La Plata",
        "phone": "+54 221 123-4567",
        "address": "Calle 1 123",
        "source": "paginas_amarillas",
        "source_id": "123456",
        "fuente_url": "https://www.paginasamarillas.com.ar/fichas/prueba_123456/",
        "fecha_fuente": "2026-12-09",
        "estado": "pendiente_verificacion",
    })

    assert error is None
    assert negocio["category"] == "escapes_frenos"
    assert negocio["whatsapp"] == ""
    assert negocio["phone"] == "542211234567"
    assert negocio["address"] == "Calle 1 123"


def test_leer_fila_rechaza_fila_sin_contacto_y_procedencia():
    negocio, error = import_negocios.leer_fila({
        "nombre": "Servicio de prueba",
        "categoria": "mecanica",
        "vehiculos": "auto",
        "zona": "La Plata",
        "estado": "pendiente_verificacion",
    })

    assert negocio is None
    assert "falta teléfono" in error
    assert "source_id es obligatorio" in error
    assert "fuente_url debe ser" in error


def test_aprobar_no_publica_filas_pendientes(monkeypatch):
    muestra = Path(__file__).resolve().parents[1] / "negocios_muestra_publicos.csv"
    monkeypatch.setattr(
        sys,
        "argv",
        ["import_negocios.py", str(muestra), "--guardar", "--aprobar"],
    )

    with pytest.raises(SystemExit, match="No se pueden publicar filas"):
        import_negocios.main()
