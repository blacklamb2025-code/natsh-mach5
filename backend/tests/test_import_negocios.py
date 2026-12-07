import import_negocios


def test_leer_fila_valida_y_normaliza_vehiculos():
    negocio, error = import_negocios.leer_fila({
        "nombre": "Taller de prueba",
        "categoria": "mecanica",
        "vehiculos": "auto,moto,auto",
        "zona": "La Plata",
        "whatsapp": "+54 9 221 123-4567",
        "descripcion": "Service",
        "servicios": "Frenos, Motor",
    })

    assert error is None
    assert negocio["vehicles"] == ["auto", "moto"]
    assert negocio["whatsapp"] == "5492211234567"


def test_leer_fila_rechaza_whatsapp_invalido():
    negocio, error = import_negocios.leer_fila({
        "nombre": "Taller de prueba",
        "categoria": "mecanica",
        "vehiculos": "auto",
        "zona": "La Plata",
        "whatsapp": "123",
    })

    assert negocio is None
    assert "whatsapp" in error
