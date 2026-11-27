"""Capitalización de mercado punto en el tiempo a partir de las acciones en circulación reportadas a la SEC.

Los precios del sistema (Yahoo Finance con `auto_adjust=True`) están ajustados por splits y dividendos, mientras que
la SEC reporta las acciones en circulación sin ajustar. Multiplicar ambas series subestima la capitalización histórica
de toda emisora con un split posterior (p. ej., Apple en 2010 aparecería con ~US$6 mil millones en lugar de ~US$190
mil millones), lo que sesga el ranking contra las emisoras de mayor crecimiento. Aquí ambas series se expresan en la
misma base:

    capitalización_t = precio ajustado sólo por splits_t × acciones reportadas × factor de splits posteriores al reporte

Además se descartan los reportes atípicos de XBRL (errores de escala de hasta 1,000 veces) mediante la razón frente a
la mediana móvil de la serie ajustada por splits.
"""
from __future__ import annotations

import logging
import time

import numpy as np
import pandas as pd
import yfinance as yf

from stockcast import config

log = logging.getLogger(__name__)
START = "2009-01-01"   # la información XBRL de la SEC comienza en 2009


def _cache():
    return config.path("data") / "prices_split_adjusted.parquet"


def _fetch(part: list[str]) -> list[pd.DataFrame]:
    """Una consulta por emisora: la descarga múltiple de yfinance falla de forma intermitente ante el límite de
    solicitudes de Yahoo, mientras que la consulta individual es estable."""
    frames = []
    for t in part:
        try:
            h = yf.Ticker(t).history(start=START, auto_adjust=False, actions=True)
        except Exception as e:   # noqa: BLE001
            log.debug("Yahoo %s: %s", t, e)
            continue
        if h is None or h.empty or "Close" not in h:
            continue
        d = pd.DataFrame({"close": h["Close"],
                          "split": h["Stock Splits"] if "Stock Splits" in h else 0.0}).dropna(subset=["close"])
        d = d.rename_axis("date").reset_index()
        d["date"] = pd.to_datetime(d["date"]).dt.tz_localize(None).dt.normalize()
        frames.append(d.assign(ticker=t))
        time.sleep(0.3)
    return frames


def load_split_data(tickers: list[str], refresh: bool = False, batch: int = 25) -> pd.DataFrame:
    """Precio de cierre ajustado sólo por splits y razón de split por fecha (date, ticker, close, split)."""
    cache = _cache()
    cached = pd.read_parquet(cache) if cache.exists() else pd.DataFrame(columns=["date", "ticker", "close", "split"])
    todo = sorted(set(tickers)) if refresh else sorted(set(tickers) - set(cached["ticker"]))
    if todo:
        frames = [] if refresh else [cached]
        for attempt in range(3):   # Yahoo Finance limita la tasa de solicitudes: lotes pequeños y reintentos
            got = set()
            for i in range(0, len(todo), batch):
                new = _fetch(todo[i:i + batch])
                frames += new
                got |= {f["ticker"].iloc[0] for f in new}
                log.info("Precios ajustados sólo por splits: %d/%d emisoras", i + len(todo[i:i + batch]), len(todo))
            todo = [t for t in todo if t not in got]
            if not todo:
                break
            log.info("Precios sin ajuste por dividendos: %d emisoras pendientes; reintento", len(todo))
            time.sleep(30)
        if todo:
            log.warning("Sin precios ajustados sólo por splits para %d emisoras: %s", len(todo), ", ".join(todo[:20]))
        cached = pd.concat([f for f in frames if not f.empty], ignore_index=True)
        cached.to_parquet(cache)
    return cached[cached["ticker"].isin(tickers)]


def _later_split_factor(split: pd.Series) -> pd.Series:
    """Producto de las razones de split posteriores a cada fecha (1 si no hay splits posteriores)."""
    f = split.replace(0, 1).fillna(1).astype(float)
    return f[::-1].cumprod()[::-1].shift(-1).fillna(1.0)


def market_cap(shares: pd.DataFrame, split_data: pd.DataFrame, index: pd.DatetimeIndex,
               outlier_ratio: float = 3.0) -> pd.DataFrame:
    """Matriz fecha × emisora de capitalización, con el último reporte presentado antes de cada fecha."""
    close = split_data.pivot_table(index="date", columns="ticker", values="close").sort_index()
    split = split_data.pivot_table(index="date", columns="ticker", values="split").sort_index()
    out = {}
    for t, s in shares.groupby("ticker"):
        if t not in close.columns:
            continue
        fac = _later_split_factor(split[t].dropna())
        s = s.sort_values("filed")
        # acciones en la base actual: reporte × splits posteriores a la fecha de presentación
        f_at = fac.reindex(fac.index.union(s["filed"])).bfill().fillna(1.0).reindex(s["filed"]).to_numpy()
        adj = pd.Series(s["shares"].to_numpy() * f_at, index=s["filed"].to_numpy())
        adj = adj[~adj.index.duplicated(keep="last")]
        med = adj.rolling(13, center=True, min_periods=1).median()   # resiste hasta 6 reportes erróneos seguidos
        adj = adj[(adj / med).between(1 / outlier_ratio, outlier_ratio)]
        idx = adj.index.union(close.index)
        sh = adj.reindex(idx).ffill().shift(1).reindex(close.index)
        # vigencia máxima del último reporte: 15 meses (evita arrastrar datos de emisoras que dejaron de reportar,
        # p. ej., Berkshire Hathaway, con acciones XBRL sólo de 2009 a 2011 y en unidades equivalentes a la clase A)
        last = pd.Series(adj.index, index=adj.index).reindex(idx).ffill().shift(1).reindex(close.index)
        age = (pd.Series(close.index, index=close.index) - last).dt.days
        sh = sh.where(age <= 456)
        out[t] = close[t] * sh
    cap = pd.DataFrame(out).reindex(index)
    return cap.replace([np.inf, -np.inf], np.nan)
