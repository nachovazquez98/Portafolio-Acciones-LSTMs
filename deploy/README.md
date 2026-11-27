# Marco de despliegue (preparado, **inactivo**)

El sistema opera en local. Estos archivos dejan preparada la migración a la nube sin modificar el código. Ninguno se
ejecuta automáticamente: la plantilla de GitHub Actions se mantiene fuera de `.github/workflows/` de forma deliberada.

| Archivo | Función | Costo |
|---|---|---|
| `Dockerfile` | Imagen única (pipeline y panel) para cualquier servidor | — |
| `docker-compose.yml` | Panel continuo y ejecución diaria en un servidor privado virtual u Oracle Always Free | US$0–6/mes |
| `github-actions/daily.yml` | Ejecución del pipeline en GitHub; resultados publicados en la rama `data` | US$0 |
| `streamlit-cloud/requirements.txt` | Panel en Streamlit Community Cloud | US$0 |
| `crontab.example` | Programación con cron, alternativa al temporizador de systemd (`scripts/stockcast.timer`) en equipos sin systemd | US$0 |

## Procedimiento sugerido

1. **Verificación local de la imagen**:
   ```bash
   docker build -f deploy/Dockerfile -t stockcast .
   docker run -p 8501:8501 -v $PWD/data:/app/data -v $PWD/artifacts:/app/artifacts stockcast
   ```
2. **Pipeline en GitHub Actions**: copiar `github-actions/daily.yml` a `.github/workflows/`. Los pronósticos se
   almacenan en la rama `data`.
3. **Panel en línea**: en share.streamlit.io, conectar el repositorio con el archivo `app/streamlit_app.py`. Requiere
   una adición menor de código (~20 líneas): descargar `artifacts/` desde la rama `data` al iniciar, cuando no exista
   localmente (p. ej., mediante `STOCKCAST_ARTIFACTS_BRANCH=data`).
4. **Servidor único** (alternativa a 2 y 3): `docker compose -f deploy/docker-compose.yml up -d` en Oracle Cloud
   Always Free o un servidor de ~US$5 mensuales, con acceso privado mediante Tailscale o Cloudflare Tunnel.

## Consideraciones

- **Yahoo Finance** puede bloquear direcciones IP de proveedores de nube, incluido GitHub Actions. En ese caso,
  ejecutar el pipeline en local y publicar sólo `artifacts/`, o utilizar el servidor privado.
- **Repositorio público con Actions**: minutos ilimitados; los repositorios privados tienen una cuota mensual gratuita.
- **Streamlit Community Cloud** publica la aplicación; con repositorio privado es posible restringir el acceso.
- **Credenciales** (`BANXICO_TOKEN`, `ALPACA_API_KEY`): en los gestores de secretos de GitHub o Streamlit, nunca en el
  repositorio.
