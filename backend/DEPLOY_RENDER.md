# Desplegar el backend en Render

En Render, crea un servicio **Web Service** conectado al repositorio `natsh-mach5`:

- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn server:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/api/health`

Configura estas variables en **Render > Environment**:

| Variable | Valor |
|---|---|
| `MONGO_URL` | URI de conexión de MongoDB Atlas |
| `DB_NAME` | Nombre de la base de datos, por ejemplo `automotos` |
| `JWT_SECRET` | Secreto largo, aleatorio y exclusivo para producción |
| `ADMIN_EMAIL` | Correo para iniciar sesión como administradora |
| `ADMIN_PASSWORD` | Contraseña fuerte y exclusiva para la cuenta admin |
| `ENV` | `production` |
| `CORS_ORIGINS` | Origen exacto del frontend, sin `/` al final |

Opcionales: `ACCESS_TOKEN_MINUTES` (30), `REFRESH_TOKEN_DAYS` (7) y
`SEED_CLEANUP` (por defecto `0`; no se borran negocios de ejemplo al arrancar).
Configura `SEED_CLEANUP=1` solo si querés ejecutar explícitamente esa limpieza
única por nombre.

La app usa cookies de autenticación `Secure; SameSite=None` para permitir que el
frontend y la API estén en sitios distintos. El frontend debe enviar solicitudes
con credenciales y `CORS_ORIGINS` debe contener su origen exacto. Algunos
navegadores pueden restringir cookies de terceros; un dominio propio compartido
entre frontend y API es más confiable.

`seed_admin()` crea el usuario si no existe. Si `ADMIN_PASSWORD` cambia respecto
de la contraseña guardada, actualiza el hash del admin en el siguiente arranque;
mantén esa variable estable salvo que quieras rotar la contraseña.

En Atlas crea un usuario de base de datos con acceso solo a `DB_NAME` y habilita
el acceso de red necesario para Render. No publiques credenciales en el código:
los valores reales van en el panel de Render o en un `backend/.env` local, que
está excluido de Git. El archivo `.env.example` contiene solo marcadores.

Para probar el CSV sin conectarse ni guardar datos:

```text
cd backend
python import_negocios.py negocios_modelo.csv
```

Para importar de verdad, completa `MONGO_URL` y `DB_NAME` en `backend/.env` y
ejecuta `python import_negocios.py negocios.csv --guardar`. Sin `--aprobar`, los
negocios quedan pendientes de revisión.
