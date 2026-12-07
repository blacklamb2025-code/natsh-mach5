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

Opcionales: `ACCESS_TOKEN_MINUTES` (30) y `REFRESH_TOKEN_DAYS` (7).
La app usa cookies seguras `SameSite=Lax`; para que el login funcione, el frontend
y la API deben compartir el mismo sitio (por ejemplo, `automotoslaplata.com` y
`api.automotoslaplata.com`). No uses el dominio `onrender.com` para la API si el
frontend está en otro sitio, porque el navegador bloquearía esas cookies.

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
