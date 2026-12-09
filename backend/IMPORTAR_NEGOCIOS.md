# Cargar muchos negocios de una vez

## 1. Armar la planilla
Abrí `negocios_modelo.csv` con Excel o Google Sheets y completá **una fila por negocio**.

| Columna | Qué poner | Ejemplo |
|---|---|---|
| nombre | Nombre del negocio | Taller El Fierro |
| categoria | Una de la lista de abajo (tal cual, en minúscula) | mecanica |
| vehiculos | `auto`, `moto` o `auto,moto` | auto,moto |
| zona | Barrio o localidad | City Bell |
| whatsapp | Opcional; solo números, 8 a 15 dígitos | 5492211234567 |
| phone | Teléfono público opcional; solo números, 8 a 15 dígitos | 542214707864 |
| address | Domicilio de la ficha; opcional | Calle 12 817 |
| descripcion | Texto corto (opcional) | Service completo |
| servicios | Separados por coma (opcional) | Service, Frenos |
| source | Fuente en minúsculas, sin espacios | paginas_amarillas |
| source_id | Identificador estable en esa fuente | 16832410 |
| fuente_url | URL exacta de la ficha consultada | https://www.paginasamarillas.com.ar/fichas/... |
| fecha_fuente | Fecha de consulta, `AAAA-MM-DD` | 2026-12-09 |
| estado | `pendiente_verificacion`, `verificado` o `no_verificado` | pendiente_verificacion |

**Categorías válidas:** mecanica, gnc, scanner, neumaticos, electrica, alineacion, optica, chapa_soldadura, pintura, escapes_frenos, repuestos, lubricentros, polarizados, tapiceria, seguridad_airbag, accesorios, personalizacion, aire_acondicionado, cascos, importadores, lavadero, grua, papeles_vtv, asesoria_legal, gestoria_aseguradoras

Cada fila necesita nombre, categoría válida, vehículos, zona y al menos un teléfono (`whatsapp` o `phone`), además de fuente, ID de fuente, URL, fecha y estado. Un número público no se convierte automáticamente en WhatsApp. La dirección es opcional. OSM sigue cargándose por separado mediante su ruta de importación y su `osmId`.

Guardá como **CSV (delimitado por comas)**.

## 2. Probar sin guardar nada
```
cd backend
python import_negocios.py negocios.csv
```
Muestra los conteos de filas correctas y rechazadas por categoría y todas las causas de rechazo. Este modo no conecta con MongoDB ni guarda datos.

La muestra `negocios_muestra_publicos.csv` contiene fichas de directorio para practicar. Todas están marcadas `pendiente_verificacion`; la presencia en un directorio no confirma que el comercio siga abierto ni que su teléfono esté vigente.

## 3. Cargar de verdad
Necesita el archivo `backend/.env` con `MONGO_URL` y `DB_NAME` (los mismos del servidor).
```
python import_negocios.py negocios.csv --guardar
```
- Los negocios quedan **pendientes**: los revisás y aprobás en el panel admin.
- `--aprobar` solo permite publicar filas con `estado=verificado`; los demás valores no se publican.
- Si lo corrés dos veces, **no duplica** las fichas con la misma combinación de `source` + `source_id`; también conserva la comprobación anterior por nombre y WhatsApp. El importador OSM mantiene la deduplicación por `osmId`.
