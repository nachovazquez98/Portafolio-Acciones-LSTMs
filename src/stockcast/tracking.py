"""Seguimiento en tiempo real (*forward test*): desempeño realizado de los pronósticos emitidos.

Cada ejecución almacena sus pronósticos en artifacts/<mercado>/forecast_history.parquet, que se contrastan con
los precios observados al llegar la fecha objetivo. Es la evaluación más estricta disponible, pues no admite
ninguna selección de especificación ni de periodo posterior al resultado (McLean y Pontiff, 2016, documentan la
caída del desempeño tras la publicación de una anomalía).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from stockcast import config, pipeline
from stockcast.data import market


def realized(market_key: str) -> pd.DataFrame:
    """Pronósticos vencidos con su retorno realizado."""
    path = pipeline.artifacts_dir(market_key) / "forecast_history.parquet"
    if not path.exists():
        return pd.DataFrame()
    fh = pd.read_parquet(path)
    if fh.empty:
        return fh
    m = config.market(market_key)
    if m.requires == "banxico" or m.fx_convert:   # deuda de Banxico y ETF del SIC en pesos, como en la estimación
        prices = pipeline.market_prices(m, refresh=False)
        prices = prices[prices["ticker"].isin(set(fh["ticker"]))]
    else:
        prices = market.load_prices(sorted(fh["ticker"].unique()), refresh=False)
    close = market.close_matrix(prices)
    last_day = close.index.max()
    fh = fh[pd.to_datetime(fh["target_date"]) <= last_day].copy()
    if fh.empty:
        return fh
    fh["as_of"] = pd.to_datetime(fh["as_of"])
    fh["target_date"] = pd.to_datetime(fh["target_date"])

    def px(row, col):
        s = close.get(row["ticker"])
        return s.asof(row[col]) if s is not None else np.nan

    fh["close_target"] = fh.apply(px, axis=1, col="target_date")
    if "entry_date" in fh:   # rendimiento ejecutable: desde el cierre de la sesión siguiente a la señal
        fh["entry_date"] = pd.to_datetime(fh["entry_date"])
        entry = fh.apply(px, axis=1, col="entry_date")
        fh["close_entry"] = entry.where(fh["entry_date"].notna(), fh["close"])
    else:
        fh["close_entry"] = fh["close"]
    fh["ret_real"] = fh["close_target"] / fh["close_entry"] - 1
    return fh.dropna(subset=["ret_real"])


def _independent_dates(g: pd.DataFrame) -> list:
    """Fechas de pronóstico no traslapadas: cada una posterior a la fecha objetivo de la anterior."""
    keep, last_target = [], None
    for as_of, day in g.groupby("as_of"):
        if last_target is None or as_of >= last_target:
            keep.append(as_of)
            last_target = day["target_date"].max()
    return keep


def break_test(ics: list[float], ic_expected: float, n_stocks: float, k: float = 0.5, h: float = 5.0) -> dict:
    """Prueba de ruptura sobre el IC realizado en fechas no traslapadas.

    Bajo la hipótesis de que el IC verdadero es el histórico, el IC de una fecha tiene media `ic_expected` y
    desviación ≈ 1/√(n−1) (correlación de rangos con n emisoras). Se reportan (i) el estadístico z de la media
    y (ii) una CUSUM unilateral inferior (Page, 1954) sobre x_t = (IC_t − IC_esperado)/σ, con holgura k y
    umbral h (k = 0.5, h = 5: longitud media de corrida bajo control ≈ 900 observaciones): S_t = min(0, S_{t−1} +
    x_t + k); alarma si S_t < −h. Detecta deterioros sostenidos; con pocas
    observaciones no permite confirmar el IC histórico (potencia insuficiente)."""
    x = np.asarray([v for v in ics if np.isfinite(v)])
    n = len(x)
    sigma = 1 / np.sqrt(max(n_stocks - 1, 1))
    if n == 0:
        return {"obs_independientes": 0, "z": np.nan, "cusum_min": np.nan, "diagnostico": "sin datos"}
    z = (x.mean() - ic_expected) / (sigma / np.sqrt(n))
    s, s_min = 0.0, 0.0
    for v in (x - ic_expected) / sigma:
        s = min(0.0, s + v + k)
        s_min = min(s_min, s)
    if s_min < -h:
        diag = "ruptura: deterioro sostenido del IC"
    elif n < 8:
        diag = "insuficiente (menos de 8 observaciones independientes)"
    else:
        diag = "consistente con la evidencia histórica"
    return {"obs_independientes": n, "z": float(z), "cusum_min": float(s_min), "diagnostico": diag}


def summary(market_key: str, expected_ic: dict[int, float] | None = None) -> pd.DataFrame:
    """Por horizonte: pronósticos vencidos, IC y rendimiento long-short realizados (quintil superior − inferior),
    cobertura del intervalo y prueba de ruptura frente al IC histórico (`expected_ic`, por horizonte)."""
    r = realized(market_key)
    if r.empty:
        return pd.DataFrame()
    rows = []
    for h, g in r.groupby("horizon"):
        ics, ls = {}, []
        for as_of, day in g.groupby("as_of"):
            if len(day) < 5 or day["ret_q0.5"].nunique() < 2:
                continue
            ics[as_of] = day["ret_q0.5"].corr(day["ret_real"], method="spearman")
            q = day["ret_q0.5"].rank(pct=True)
            ls.append(0.5 * (day.loc[q > 0.8, "ret_real"].mean() - day.loc[q <= 0.2, "ret_real"].mean()))
        inside = ((g["ret_real"] >= g["ret_q0.1"]) & (g["ret_real"] <= g["ret_q0.9"])).mean()
        indep = [ics[d] for d in _independent_dates(g) if d in ics]
        bt = break_test(indep, (expected_ic or {}).get(int(h), 0.0), g.groupby("as_of").size().mean())
        rows.append({"horizon": int(h), "fechas": g["as_of"].nunique(), "pronosticos": len(g),
                     "ic_real": float(np.nanmean(list(ics.values()))) if ics else np.nan,
                     "long_short_real": float(np.nanmean(ls)) if ls else np.nan,
                     "cobertura_real": float(inside), **bt})
    return pd.DataFrame(rows)
