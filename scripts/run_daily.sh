#!/usr/bin/env bash
# Ejecución diaria local: actualización de datos, reestimación y pronóstico de los mercados activos.
# Invocado por el temporizador de systemd o por cron. Bitácoras en logs/.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p logs
LOG="logs/run_$(date +%F).log"
# Diario: actualización de datos y reestimación de los mercados activos, sólo en horizontes con evidencia.
# Lunes: además, evaluación por etapas (preliminar → completa), que descarta los mercados sin evidencia.
.venv/bin/stockcast data >>"$LOG" 2>&1
if [[ "$(date +%u)" == "1" ]]; then
  .venv/bin/stockcast evaluate --market all >>"$LOG" 2>&1
fi
.venv/bin/stockcast news --market all >>"$LOG" 2>&1   # histórico de titulares (contexto y futura variable explicativa)
.venv/bin/stockcast run --market all --no-eval --offline --no-news >>"$LOG" 2>&1
find logs -name 'run_*.log' -mtime +30 -delete
