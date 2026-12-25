# Marco de despliegue

## Activo: panel en Streamlit Community Cloud, actualizado por GitHub Actions

**Dirección.** <https://portafolio-inversiones.streamlit.app/> (acceso público, sin cuenta; verificado el 22 de diciembre
de 2026).

**Contenido publicado.** El panel completo (`app/streamlit_app.py`, rama `main`), sin la pestaña «Preguntas», que requiere
el modelo local. Es independiente del equipo local.

**Actualización diaria** (`.github/workflows/panel-publicado.yml`). De lunes a viernes a las 23:30 UTC, con un
respaldo a las 03:15 UTC (GitHub puede retrasar o descartar ejecuciones programadas), en los servidores de GitHub, el
flujo:
1. actualiza los datos;
2. reestima sólo los mercados activos; el resto conserva todos los resultados de su evaluación y actualiza sus
   carteras vigentes. Una vez por semana ISO y por mercado, en la primera ejecución de la semana, realiza la
   evaluación por etapas;
3. recalcula la combinación por plazo de referencia con Cetesdirecto y la tarifa de GBM+ (E32d, ≈20 segundos); en
   la sección «Inversión por metas», la combinación se calcula en el panel con los costos que captura el usuario (§38);
4. publica en la rama `datos-publicados` sólo lo que lee el panel: los resultados de sus mercados (con el seguimiento
   en tiempo real ya calculado), las series macrofinancieras y los precios de los instrumentos de los mercados con
   pronósticos o carteras vigentes, divididos en partes menores a 100 MB.

Detalles del flujo:
- El estado (`data/` y `artifacts/`) se conserva entre ejecuciones en la caché de Actions. La primera ejecución
  parte de la publicación `semilla-datos`.
- Credenciales: secretos `BANXICO_TOKEN`, `SEC_USER_AGENT` y `FRED_API_KEY` (gratuita, configurada el 22-dic-2026)
  del repositorio. Con la clave, las series de FRED se obtienen de su API oficial, porque el punto CSV público rechazó
  (403) y después dejó sin respuesta las consultas desde GitHub (ejecuciones del 21 y 22 de diciembre de 2026). Si la
  API falla, se intenta el CSV y, en último caso, el panel usa la última copia disponible de esas series.
- Ejecución manual: pestaña «Actions» de GitHub, luego «Versión publicada del panel» y luego «Run workflow». La
  casilla «Incluir la evaluación por etapas pendiente de la semana» permite omitirla (≈20 minutos en lugar de hasta
  ≈2.5 horas).

**Variantes del universo** (`.github/workflows/variantes-e37.yml`). Los sábados (EE. UU.) y domingos (México) a
las 14:00 UTC, evalúa los 13 mercados del grupo «Variantes del universo (E37)», una vez por semana ISO y por mercado,
con la misma caché y la misma publicación que la actualización diaria (grupo de concurrencia `panel-publicado`, por lo
que las dos no se ejecutan a la vez). El domingo recalcula además la neutralidad sectorial (E37c), los instrumentos
nuevos en la inversión por metas (E37e) y el resumen que lee la pestaña «Variantes del universo». En el equipo local
se tardó de 2.5 a 19 minutos por mercado (§46). Ejecución manual: «Actions», luego «Variantes del universo (E37)» y
«Run workflow», con el grupo `us` o `mx`.

**Lectura en la nube** (`stockcast.publication`). Al iniciar, el panel descarga la rama `datos-publicados` y vuelve a
revisarla cada hora. Las listas de índices se leen de la copia, sin descargarlas (`STOCKCAST_OFFLINE`), y los
titulares se consultan en vivo.

| Archivo | Función |
|---|---|
| `.github/workflows/panel-publicado.yml` | Actualización diaria y publicación de la copia |
| `.github/workflows/variantes-e37.yml` | Evaluación semanal de las variantes del universo (E37) |
| `app/requirements.txt` | Dependencias en la nube (las de `pyproject.toml`, sin PyTorch) |
| `src/stockcast/publication.py` | Construcción de la copia (`build`) y descarga en la nube (`ensure`) |

**Publicación en Streamlit.**
1. En share.streamlit.io, elegir «Create app» y luego «Deploy a public app from GitHub».
2. Configurar:
   - repositorio `Portafolio-Acciones-LSTMs`;
   - rama `main`;
   - archivo principal `app/streamlit_app.py`;
   - en «Advanced settings», Python 3.12.
3. No se requieren secretos.

**Memoria.** Con los 8 mercados abiertos en un mismo proceso, el panel llegó a 2.4 GB (prueba del 20 de diciembre de
2026), por debajo del límite de Streamlit Community Cloud (≈2.7 GB).

**Prueba local de la versión publicada.** En una copia del repositorio sin `data/` (por ejemplo, un `git worktree`),
ejecutar `streamlit run app/streamlit_app.py`. En el repositorio de trabajo, `STOCKCAST_PUBLIC=1` muestra la versión
publicada con los datos locales, sin sustituirlos.

## Preparado, **inactivo**: panel completo y estimación diaria

Alternativas a la versión publicada, para operar el sistema completo en un servidor propio. Ninguno se ejecuta
automáticamente.

| Archivo | Función | Costo |
|---|---|---|
| `Dockerfile` | Imagen única (flujo de estimación y panel) para cualquier servidor | — |
| `docker-compose.yml` | Panel continuo y ejecución diaria en un servidor privado virtual u Oracle Always Free | US$0–6/mes |
| `crontab.example` | Programación con cron, alternativa al temporizador de systemd (`scripts/stockcast.timer`) en equipos sin systemd | US$0 |

## Procedimiento sugerido

1. **Verificación local de la imagen**:
   ```bash
   docker build -f deploy/Dockerfile -t stockcast .
   docker run -p 8501:8501 -v $PWD/data:/app/data -v $PWD/artifacts:/app/artifacts stockcast
   ```
2. **Servidor único** (alternativa a la versión publicada): `docker compose -f deploy/docker-compose.yml up -d` en Oracle
   Cloud Always Free o un servidor de ~US$5 mensuales, con acceso privado mediante Tailscale o Cloudflare Tunnel.

## Consideraciones

- **Yahoo Finance** puede bloquear direcciones IP de proveedores de nube. En la primera ejecución en GitHub Actions
  (21 de diciembre de 2026) la descarga se completó en 8.5 minutos. Ante un bloqueo futuro, la versión publicada
  conserva la última copia y la alternativa es el servidor privado.
- **Repositorio público con Actions**: minutos ilimitados; los repositorios privados tienen una cuota mensual gratuita.
- **Streamlit Community Cloud** publica la aplicación; con repositorio privado es posible restringir el acceso.
- **Credenciales** (`BANXICO_TOKEN`, `ALPACA_API_KEY`): en los gestores de secretos de GitHub o Streamlit, nunca en el
  repositorio.
