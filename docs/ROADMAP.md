# Hoja de ruta: despliegue y trabajo futuro

El sistema de trabajo opera en local: datos en `data/` (Parquet), modelos y resultados en `artifacts/`, ejecución
diaria mediante un temporizador de systemd y panel en `localhost:8501`. Desde diciembre de 2026, una versión publicada
se actualiza en GitHub Actions y se consulta en Streamlit Community Cloud (opción 1). Este documento describe las
alternativas de despliegue, ordenadas por costo.

> Las condiciones de los niveles gratuitos de cada proveedor cambian con frecuencia y deben verificarse antes de su uso.

## 1. Alternativas de despliegue

| Opción | Descripción | Costo |
|---|---|---|
| 0. Acceso remoto al equipo local | Tailscale (uso personal gratuito): acceso al panel desde otros dispositivos sin abrir puertos. | US$0 |
| 1. GitHub Actions + Streamlit Community Cloud (**activo desde diciembre de 2026**; `deploy/README.md`) | Ejecución programada del flujo de estimación en GitHub para los mercados del panel (minutos ilimitados en repositorios públicos); copia publicada en la rama `datos-publicados`; panel en Streamlit Community Cloud. Limitaciones: sin GPU, contenedores inactivos sin uso y posibles bloqueos de Yahoo Finance a direcciones de nube. | US$0 |
| 2. Máquina virtual gratuita | Oracle Cloud Always Free (ARM Ampere): réplica del entorno local (`make install && make schedule`), con acceso vía Tailscale o Cloudflare Tunnel. | US$0 |
| 3. Servidor privado virtual | Hetzner, Contabo o DigitalOcean; 2 vCPU y 4 GB de RAM son suficientes para los mercados activos. | ~US$4–6/mes |
| 4. Nube de gran escala | Justificable sólo para cómputo en GPU por demanda (instancias *spot*, Modal, RunPod) o para operación con capital real que exija alta disponibilidad. | Variable |

## 2. Preparación para la migración

- Configuración centralizada en `config/settings.yaml`; rutas parametrizables mediante `STOCKCAST_ROOT` y
  `STOCKCAST_CONFIG`.
- Almacenamiento en Parquet, transferible sin conversión a S3, R2 o B2 y consultable localmente con DuckDB.
- Comandos idempotentes (`stockcast evaluate`, `stockcast run`) invocables desde cualquier planificador (systemd,
  cron, GitHub Actions, Prefect).
- Archivos de despliegue en [`deploy/`](../deploy/README.md): flujo de GitHub Actions y dependencias de Streamlit
  Community Cloud (activos), y Dockerfile y docker-compose para un servidor propio (inactivos).

## 3. Universo global (implementado y desactivado)

`src/stockcast/data/universe.py` construye un universo de ~1,600 emisoras de 20 bolsas (S&P 500, Nikkei 225,
KOSPI 200, FTSE 100, DAX, CAC 40, NIFTY 50, entre otras). Se desactivó deliberadamente por tres razones: el costo
computacional (~3 millones de observaciones), la falta de variables completas en varias bolsas (banco central,
índice y divisa propios) y la ausencia de evidencia de una ventaja predictiva. Puede reactivarse declarando un
mercado con `universe: [...]` en la configuración; el criterio de evidencia determina si se mantiene.

## 4. Trabajo futuro

| Línea | Condición o requisito |
|---|---|
| Seguimiento en tiempo real con prueba de ruptura (implementada) | Confirmación estadística de un IC de 0.04 con 12 emisoras: ~350 semanas independientes |
| Operación simulada (*paper trading*) en Alpaca o Interactive Brokers | Previa a cualquier exposición con capital real |
| Sentimiento de noticias como predictor | Histórico propio de al menos 250 días distintos en los últimos 18 meses |
| Universo de la BMV con emisoras deslistadas (E5) | Fuente histórica de composición del mercado mexicano, no disponible gratuitamente |
| Validación prospectiva de la especificación principal de México | Histéresis de 3 de 4 semanas y seguimiento en tiempo real; probabilidad de sobreajuste de la familia: 0.73 (D4) |
| Dependencia del ciclo monetario (hipótesis registrada, D5) | Evaluación con datos posteriores al 27 de noviembre de 2026; Jensen, Mercer y Johnson (1996) |
| Compras y ventas de directivos, formulario 4 de la SEC (Cohen, Malloy y Pomorski, 2012) | Archivos trimestrales de la SEC de ~50 MB cada uno desde 2006; requiere un cargador propio |
| Fecha de anuncio de resultados (8-K) para la sorpresa de utilidades (E16) | La fecha del 10-Q/10-K llega semanas después del anuncio; el comunicado 8-K no está en XBRL |
| Tasa de CETES como tasa libre de riesgo en el Sharpe de México | Token de Banxico (ya disponible); implementada en E19 y E20 para las carteras en pesos |
| Validación prospectiva de los candidatos de plazo largo (E23) | México (combinación de plazos), multiactivo, países y cartera única en pesos, con comparación adicional frente a SPY y CETES 28 |
| Plazos largos en el flujo diario de estimación | Sólo si E23 se sostiene prospectivamente; requiere reestimar plazos de 3 a 24 meses en cada evaluación semanal |
| Venta en corto para personas físicas | Confirmación contractual con BBVA Trader o GBM+; mientras tanto, los mercados operados desde México son sólo de compra |
| Retención de ISR (10% sobre ganancias en BMV y SIC; retención sobre intereses de deuda) | Modelar el efecto fiscal del rebalanceo en la cartera única |
| Lectura del estado de cuenta en PDF (BBVA, GBM) para «Mi cartera» | Requiere un ejemplo del formato de cada plataforma |
| Precios diarios de Bonos M y Udibonos en mercado secundario | Vector de precios de PiP o Valmer (de pago); las tasas de subasta de Banxico subestiman la volatilidad entre subastas |
| Montos mínimos y títulos enteros en el rebalanceo | Implementados en la cartera simplificada (E25): títulos enteros en BBVA, deuda en múltiplos del valor nominal y fracciones en GBM+ para los ETF del SIC. Pendiente: la cartera completa y la confirmación del lote mínimo de cada plataforma |
| Disponibilidad por plataforma instrumento por instrumento | Sin fuente pública: confirmar en el buscador de BBVA Trader y GBM+ los 30 instrumentos de la cartera simplificada |
| Costos observados en el SIC | Varios ETF del SIC operan con poco volumen local; contrastar el supuesto de 10 a 25 pb con los diferenciales de la plataforma |
| Fondos de inversión de GBM y BBVA, TRACs de deuda | Sin serie pública gratuita de precios |
| Sorpresas de política monetaria (Kuttner, 2001; Bauer y Swanson, 2023) | La serie pública de la Reserva Federal de San Francisco termina el 13 de diciembre de 2023: no cubre el periodo de prueba ni permite pronosticar |
| Postura *hawkish/dovish* de comunicados de la Fed (Jiménez-Preciado et al., 2025) | Reconstrucción del histórico de comunicados desde 2013 |
| Modelos fundacionales de series de tiempo (Chronos, TimesFM) | La evidencia de 2026 muestra ganancias marginales frente a la caminata aleatoria |
| Estimación en GPU | Medido (noviembre de 2026, RTX 4060, LightGBM por OpenCL): 0.7 s en CPU frente a 2.0 s en GPU con 12 emisoras y 5.4 s frente a 4.9 s con 100 emisoras (660 mil observaciones). Sin ganancia relevante a esta escala; la paralelización en CPU por tareas resulta más eficaz |
| Registro de experimentos con MLflow local | Sólo si el número de especificaciones evaluadas crece de forma sustancial |
