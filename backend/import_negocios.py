"""Importa negocios desde una planilla CSV a la base de datos.

Uso (ver IMPORTAR_NEGOCIOS.md):
  python import_negocios.py negocios.csv              # solo revisa, NO guarda (prueba)
  python import_negocios.py negocios.csv --guardar    # guarda como "pendientes"
  python import_negocios.py negocios.csv --guardar --aprobar   # guarda ya publicados
"""
import argparse
import csv
import os
import re
import sys
import uuid
from datetime import date, datetime, timezone
from urllib.parse import urlparse

CATEGORIAS = {
    "mecanica", "gnc", "scanner", "neumaticos", "electrica", "alineacion", "optica",
    "chapa_soldadura", "pintura", "escapes_frenos", "repuestos", "lubricentros", "polarizados", "tapiceria",
    "seguridad_airbag", "accesorios", "personalizacion", "aire_acondicionado", "cascos",
    "importadores", "lavadero", "grua", "papeles_vtv", "asesoria_legal", "gestoria_aseguradoras",
}
ESTADOS = {"pendiente_verificacion", "verificado", "no_verificado"}
COLUMNAS = [
    "nombre", "categoria", "vehiculos", "zona", "whatsapp", "phone", "address",
    "descripcion", "servicios", "source", "source_id", "fuente_url", "fecha_fuente", "estado",
]


def limpiar_whatsapp(valor):
    return re.sub(r"\D", "", valor or "")


def leer_fila(fila):
    """Devuelve (negocio, error). Si hay error, negocio es None."""
    nombre = (fila.get("nombre") or "").strip()
    categoria = (fila.get("categoria") or "").strip().lower()
    zona = (fila.get("zona") or "").strip()
    whatsapp = limpiar_whatsapp(fila.get("whatsapp"))
    phone = limpiar_whatsapp(fila.get("phone"))
    address = (fila.get("address") or "").strip()
    vehiculos = [v.strip().lower() for v in re.split(r"[,;/ ]+", fila.get("vehiculos") or "") if v.strip()]
    vehiculos = [v for v in dict.fromkeys(vehiculos) if v in ("auto", "moto")]

    source = (fila.get("source") or "").strip().lower()
    source_id = (fila.get("source_id") or "").strip()
    fuente_url = (fila.get("fuente_url") or "").strip()
    fecha_fuente = (fila.get("fecha_fuente") or "").strip()
    estado = (fila.get("estado") or "").strip().lower()
    errores = []

    if len(nombre) < 2:
        errores.append("falta el nombre (mínimo 2 caracteres)")
    if categoria not in CATEGORIAS:
        errores.append(f"categoria '{categoria}' no existe (usá una de la lista de IMPORTAR_NEGOCIOS.md)")
    if not vehiculos:
        errores.append("vehiculos debe ser auto, moto o 'auto,moto'")
    if not zona:
        errores.append("falta la zona")
    if whatsapp and not 8 <= len(whatsapp) <= 15:
        errores.append("el whatsapp debe tener entre 8 y 15 números")
    if phone and not 8 <= len(phone) <= 15:
        errores.append("el teléfono debe tener entre 8 y 15 números")
    if not whatsapp and not phone:
        errores.append("falta teléfono: completá whatsapp o phone")
    if address and len(address) > 200:
        errores.append("la dirección no puede superar 200 caracteres")
    if not source or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,39}", source):
        errores.append("source es obligatorio y debe ser un identificador de 2 a 40 caracteres")
    if source == "osm":
        errores.append("OpenStreetMap debe cargarse por su importador usando osmId")
    if not source_id or len(source_id) > 120:
        errores.append("source_id es obligatorio y no puede superar 120 caracteres")
    parsed_url = urlparse(fuente_url)
    if parsed_url.scheme not in ("http", "https") or not parsed_url.netloc:
        errores.append("fuente_url debe ser una URL completa http:// o https://")
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha_fuente):
            raise ValueError
        date.fromisoformat(fecha_fuente)
    except ValueError:
        errores.append("fecha_fuente debe tener formato AAAA-MM-DD")
    if estado not in ESTADOS:
        errores.append("estado debe ser pendiente_verificacion, verificado o no_verificado")
    if errores:
        return None, "; ".join(errores)

    servicios = [s.strip()[:60] for s in re.split(r"[,;]", fila.get("servicios") or "") if s.strip()][:30]
    return {
        "name": nombre[:120], "category": categoria, "vehicles": vehiculos,
        "zone": zona[:80], "whatsapp": whatsapp, "phone": phone, "address": address,
        "description": (fila.get("descripcion") or "").strip()[:1000],
        "services": servicios, "source": source, "source_id": source_id,
        "fuente_url": fuente_url, "fecha_fuente": fecha_fuente, "estado": estado,
    }, None


def main():
    ap = argparse.ArgumentParser(description="Importar negocios desde CSV")
    ap.add_argument("archivo")
    ap.add_argument("--guardar", action="store_true", help="guardar en la base (sin esto solo revisa)")
    ap.add_argument("--aprobar", action="store_true", help="publicar directo (sin esto quedan pendientes)")
    args = ap.parse_args()

    with open(args.archivo, newline="", encoding="utf-8-sig") as f:
        muestra = f.read(4096)
        f.seek(0)
        delim = ";" if muestra.count(";") > muestra.count(",") else ","
        lector = csv.DictReader(f, delimiter=delim)
        faltan = [c for c in COLUMNAS if c not in (lector.fieldnames or [])]
        if faltan:
            sys.exit(f"Faltan columnas en la planilla: {', '.join(faltan)}")
        filas = list(lector)

    validos, errores = [], []
    vistos_fuente_csv = set()
    vistos_legacy_csv = set()
    conteos = {categoria: {"correctas": 0, "rechazadas": 0} for categoria in CATEGORIAS}
    categorias_rechazadas = {}
    for n, fila in enumerate(filas, start=2):
        if not any((v or "").strip() for v in fila.values()):
            continue
        negocio, error = leer_fila(fila)
        categoria = (fila.get("categoria") or "").strip().lower() or "(vacía)"
        if not error:
            clave_fuente = (negocio["source"], negocio["source_id"])
            clave_legacy = (negocio["name"].lower(), negocio["whatsapp"])
            if clave_fuente in vistos_fuente_csv:
                error = "source + source_id duplicado en la planilla"
            elif negocio["whatsapp"] and clave_legacy in vistos_legacy_csv:
                error = "nombre + WhatsApp duplicado en la planilla"
            else:
                vistos_fuente_csv.add(clave_fuente)
                if negocio["whatsapp"]:
                    vistos_legacy_csv.add(clave_legacy)
        if error:
            errores.append((n, categoria, error))
            if categoria in conteos:
                conteos[categoria]["rechazadas"] += 1
            else:
                categorias_rechazadas[categoria] = categorias_rechazadas.get(categoria, 0) + 1
        else:
            validos.append(negocio)
            conteos[negocio["category"]]["correctas"] += 1

    print(f"Filas correctas: {len(validos)} | Con errores: {len(errores)}")
    print("Conteos por categoría (correctas / rechazadas):")
    for categoria in sorted(conteos):
        cuenta = conteos[categoria]
        print(f"  {categoria}: {cuenta['correctas']} / {cuenta['rechazadas']}")
    for categoria, cantidad in sorted(categorias_rechazadas.items()):
        print(f"  {categoria}: 0 / {cantidad} (categoría no válida)")
    if errores:
        print("Rechazos:")
        for n, categoria, error in errores:
            print(f"  Fila {n} [{categoria}]: {error}")
    else:
        print("Rechazos: ninguno")

    if not args.guardar:
        print("\nPrueba terminada: NO se guardo nada. Agregá --guardar para cargarlos.")
        return
    if not validos:
        sys.exit("No hay filas correctas para guardar.")
    if args.aprobar and any(negocio["estado"] != "verificado" for negocio in validos):
        sys.exit("No se pueden publicar filas que no tengan estado=verificado.")

    from dotenv import load_dotenv
    from pathlib import Path
    from pymongo import MongoClient
    from pymongo.errors import PyMongoError
    load_dotenv(Path(__file__).parent / ".env")
    required = ("MONGO_URL", "DB_NAME")
    missing = [name for name in required if not os.environ.get(name, "").strip()]
    if missing:
        sys.exit(
            "Faltan variables de entorno requeridas: "
            + ", ".join(missing)
            + ". Configuralas en backend/.env."
        )

    estado = "approved" if args.aprobar else "pending"
    ahora = datetime.now(timezone.utc).isoformat()
    nuevos, repetidos = 0, 0
    vistos_fuente = set()
    vistos_legacy = set()
    try:
        with MongoClient(
            os.environ["MONGO_URL"].strip(), serverSelectionTimeoutMS=5000
        ) as client:
            client.admin.command("ping")
            db = client[os.environ["DB_NAME"].strip()]
            for negocio in validos:
                clave_fuente = (negocio["source"], negocio["source_id"])
                clave_legacy = (negocio["name"].lower(), negocio["whatsapp"])
                consulta = [{"source": negocio["source"], "source_id": negocio["source_id"]}]
                if negocio["whatsapp"]:
                    consulta.append({"name": negocio["name"], "whatsapp": negocio["whatsapp"]})
                if (
                    clave_fuente in vistos_fuente
                    or (negocio["whatsapp"] and clave_legacy in vistos_legacy)
                    or db.businesses.find_one({"$or": consulta})
                ):
                    repetidos += 1
                    continue
                vistos_fuente.add(clave_fuente)
                if negocio["whatsapp"]:
                    vistos_legacy.add(clave_legacy)
                negocio.update({
                    "id": str(uuid.uuid4()), "highlighted": False, "rating": 0.0, "reviewsCount": 0,
                    "photos": [], "status": estado, "createdAt": ahora,
                })
                db.businesses.insert_one(negocio)
                nuevos += 1
    except PyMongoError:
        sys.exit(
            "No se pudo conectar o guardar en MongoDB. Revisa MONGO_URL, DB_NAME "
            "y el acceso de red de MongoDB Atlas; puede que algunas filas ya se hayan guardado."
        )
    print(f"Guardados: {nuevos} ({'publicados' if args.aprobar else 'pendientes'}) | Repetidos omitidos: {repetidos}")


if __name__ == "__main__":
    main()
