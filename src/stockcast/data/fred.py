"""Series de FRED mediante el punto de acceso CSV público (sin clave) y, como respaldo, la API oficial con la clave
gratuita `FRED_API_KEY` (el punto CSV rechaza algunas direcciones de proveedores de nube).

Indicadores de estrés financiero e incertidumbre, en la línea del mapa térmico de alertas tempranas
(Martínez Ledesma, Jiménez Preciado y Venegas Martínez, 2022) y del análisis de incertidumbre de política
económica (Venegas Martínez y Jiménez-Preciado, 2025).
"""
from __future__ import annotations

import io
import logging
import os

import pandas as pd
import requests

from stockcast import config

log = logging.getLogger(__name__)
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}"
API = "https://api.stlouisfed.org/fred/series/observations"
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) stockcast"}


def _download(sid: str, start: str) -> pd.Series:
    """Serie diaria de FRED: punto CSV público; si lo rechaza y existe FRED_API_KEY, API oficial."""
    try:
        r = requests.get(URL.format(sid=sid, start=start), headers=HEADERS, timeout=30)
        r.raise_for_status()
        s = pd.read_csv(io.StringIO(r.text), index_col=0, parse_dates=True, na_values=".").iloc[:, 0]
        return pd.to_numeric(s, errors="coerce")
    except (requests.RequestException, ValueError):
        key = os.environ.get("FRED_API_KEY")
        if not key:
            raise
    r = requests.get(API, params={"series_id": sid, "api_key": key, "file_type": "json",
                                  "observation_start": start}, timeout=30)
    r.raise_for_status()
    obs = pd.DataFrame(r.json()["observations"])
    return pd.to_numeric(obs["value"].replace(".", None), errors="coerce").set_axis(pd.to_datetime(obs["date"]))


def load_fred(series: dict[str, str] | None = None, refresh: bool = True, start: str = "1990-01-01",
              cache_name: str = "fred") -> pd.DataFrame:
    """Matriz diaria fecha × serie (último valor observado). `series` = {id_fred: descripción}."""
    series = series if series is not None else config.load().get("fred", {})
    cache = config.path("data") / f"{cache_name}.parquet"
    cached = pd.read_parquet(cache) if cache.exists() else pd.DataFrame()
    if refresh and series:
        cols = {}
        for sid in series:
            try:
                cols[sid] = _download(sid, start)
            except (requests.RequestException, ValueError, KeyError) as e:
                log.warning("FRED %s no disponible: %s", sid, str(e).split("api_key=")[0])
                if sid in cached:
                    cols[sid] = cached[sid]
        if cols:  # sólo las series configuradas (las retiradas, como el diferencial high yield, se eliminan)
            cached = pd.DataFrame(cols).sort_index()
            cached.to_parquet(cache)
    if cached.empty:
        return cached
    cached = cached[[c for c in series if c in cached.columns]] if series else cached
    idx = pd.date_range(cached.index.min(), pd.Timestamp.today().normalize(), freq="D")
    return cached.reindex(idx).ffill().rename_axis("date")
