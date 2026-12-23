"""Rendimientos de CETES desde la API SIE de Banxico (requiere token gratuito).

Token: https://www.banxico.org.mx/SieAPIRest/service/v1/token, almacenado en la variable de entorno
BANXICO_TOKEN (p. ej., en ~/.config/stockcast.env, que lee el servicio de systemd).

Series (tasa de rendimiento de la subasta primaria, % anual):
  CETES: SF43936 28 días · SF43939 91 días · SF43942 182 días · SF43945 364 días
  Bonos M: SF43883 3 años · SF43886 5 · SF44071 10 · SF45384 20 · SF60696 30
  Udibonos (tasa real): SF61592 3 años · SF43924 10 · SF46958 20 · SF46961 30; valor de la UDI: SP68257
  Tipo de cambio FIX (pesos por dólar, fecha de determinación): SF43718

Al ser un CETE un bono cupón cero, el rendimiento de *mantener* un plazo m se aproxima diariamente con
  r_t = y_{t-1}·Δdías/360  −  D_m · (y_t − y_{t-1})        D_m = (m/360) / (1 + y·m/360)
(devengo más el efecto del cambio de tasa sobre el precio, con la duración modificada de un cupón cero). Se
obtiene así un índice de valor por plazo, tratado por el resto del sistema como cualquier otro activo.
"""
from __future__ import annotations

import logging
import os

import numpy as np
import pandas as pd
import requests

from stockcast import config

log = logging.getLogger(__name__)
API = "https://www.banxico.org.mx/SieAPIRest/service/v1/series/{ids}/datos/{start}/{end}"
CETES = {"CETES28": ("SF43936", 28), "CETES91": ("SF43939", 91), "CETES182": ("SF43942", 182),
         "CETES364": ("SF43945", 364)}
# Bonos M (tasa fija nominal) y Udibonos (tasa real, en UDIS): tasa de rendimiento de la subasta primaria por plazo,
# en años. Cupones cada 182 días, convención actual/360.
BONOS_M = {"BONOM3": ("SF43883", 3), "BONOM5": ("SF43886", 5), "BONOM10": ("SF44071", 10),
           "BONOM20": ("SF45384", 20), "BONOM30": ("SF60696", 30)}
UDIBONOS = {"UDIBONO3": ("SF61592", 3), "UDIBONO10": ("SF43924", 10), "UDIBONO20": ("SF46958", 20),
            "UDIBONO30": ("SF46961", 30)}
UDI = "SP68257"   # valor diario de la UDI (pesos por UDI)
FIX = "SF43718"   # tipo de cambio FIX, pesos por dólar (fecha de determinación)
GOV = {**{k: v[0] for k, v in CETES.items()}, **{k: v[0] for k, v in BONOS_M.items()},
       **{k: v[0] for k, v in UDIBONOS.items()}}


def token() -> str | None:
    return os.environ.get("BANXICO_TOKEN")


def _fetch(ids: list[str], start: str) -> pd.DataFrame:
    tok = token()
    if not tok:
        raise RuntimeError("Se requiere BANXICO_TOKEN (token gratuito: banxico.org.mx/SieAPIRest/service/v1/token)")
    url = API.format(ids=",".join(ids), start=start, end=pd.Timestamp.today().date().isoformat())
    r = requests.get(url, headers={"Bmx-Token": tok, "Accept": "application/json"}, timeout=60)
    r.raise_for_status()
    cols = {}
    for s in r.json()["bmx"]["series"]:
        d = pd.DataFrame(s.get("datos", []))
        if d.empty:
            continue
        idx = pd.to_datetime(d["fecha"], format="%d/%m/%Y")
        vals = pd.to_numeric(d["dato"].str.replace(",", ""), errors="coerce")
        cols[s["idSerie"]] = pd.Series(vals.to_numpy(), index=idx)
        log.info("Banxico %s: %s (%d datos)", s["idSerie"], s.get("titulo", "")[:60], len(d))
    return pd.DataFrame(cols).sort_index()


def holding_index(yields_pct: pd.Series, maturity_days: int) -> pd.Series:
    """Índice de rendimiento total de mantener un CETE de `maturity_days` días, a partir de su tasa anual (%)."""
    y = yields_pct.dropna() / 100
    days = y.index.to_series().diff().dt.days.fillna(0).to_numpy()
    dur = (maturity_days / 360) / (1 + y.shift(1) * maturity_days / 360)
    ret = (y.shift(1) * days / 360 - dur * y.diff()).fillna(0).to_numpy()
    return pd.Series(100 * np.cumprod(1 + ret), index=y.index)


def coupon_holding_index(yields_pct: pd.Series, years: int, period_days: int = 182) -> pd.Series:
    """Índice de rendimiento de plazo constante de un bono con cupón a la par (Bono M o Udibono, en su unidad).

    r_t = y_{t-1}·Δdías/360 − D_t·(y_t − y_{t-1}), con D la duración modificada anual de un bono a la par con cupones
    cada `period_days` días: D = (1/j)·[1 − (1 + j)^(−n)]·(period_days/360), j = y·period_days/360, n = años·360/period_days.
    Aproximación de primer orden, igual que la de los CETES (holding_index)."""
    y = yields_pct.dropna() / 100
    days = y.index.to_series().diff().dt.days.fillna(0).to_numpy()
    j = y.shift(1) * period_days / 360
    n = round(years * 360 / period_days)
    dur = (1 - (1 + j) ** (-n)) / j * (period_days / 360)
    ret = (y.shift(1) * days / 360 - dur * y.diff()).fillna(0).to_numpy()
    return pd.Series(100 * np.cumprod(1 + ret), index=y.index)


def _long_format(idx: pd.Series, name: str) -> pd.DataFrame:
    return pd.DataFrame({"date": idx.index, "ticker": name, "open": idx.values, "high": idx.values,
                         "low": idx.values, "close": idx.values, "volume": np.nan})


def government_prices(names: list[str], refresh: bool = True) -> pd.DataFrame:
    """Índices de rendimiento (formato largo de market.load_prices) de CETES, Bonos M y Udibonos, en pesos y en días
    hábiles. La tasa de cada subasta rige desde su fecha de liquidación hasta la siguiente subasta del mismo plazo."""
    cache = config.path("data") / "banxico_gubernamentales.parquet"
    ids = sorted(set(GOV.values()) | {UDI})
    if refresh or not cache.exists():
        raw = _fetch(ids, config.load().get("history_start", "2000-01-01"))
        raw.to_parquet(cache)
    raw = pd.read_parquet(cache)
    bdays = pd.bdate_range(raw.index.min(), pd.Timestamp.today().normalize())
    udi = raw[UDI].dropna().reindex(raw.index.union(bdays)).ffill().reindex(bdays) if UDI in raw else None
    frames = []
    for name in names:
        sid = GOV.get(name)
        if sid is None or sid not in raw:
            continue
        y = raw[sid].dropna()
        y = y.reindex(y.index.union(bdays)).ffill().reindex(bdays[bdays >= y.index.min()])
        if name in CETES:
            idx = holding_index(y, CETES[name][1])
        else:
            years = (BONOS_M.get(name) or UDIBONOS[name])[1]
            idx = coupon_holding_index(y, years)
            if name in UDIBONOS:
                if udi is None:
                    continue
                u = udi.reindex(idx.index)
                idx = (idx * u / u.dropna().iloc[0]).dropna()   # rendimiento real en UDIS × variación de la UDI
        frames.append(_long_format(idx, name))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def fix_rate(refresh: bool = True) -> pd.Series:
    """Tipo de cambio FIX de Banxico (pesos por dólar) por fecha de determinación, en días hábiles con dato."""
    cache = config.path("data") / "banxico_fix.parquet"
    if refresh or not cache.exists():
        raw = _fetch([FIX], config.load().get("history_start", "2000-01-01"))
        raw.to_parquet(cache)
    return pd.read_parquet(cache)[FIX].dropna().rename("FIX")


def cetes_prices(refresh: bool = True) -> pd.DataFrame:
    """Precios sintéticos (formato largo de market.load_prices) para cada plazo de CETES, en días hábiles."""
    cache = config.path("data") / "banxico_cetes.parquet"
    if refresh or not cache.exists():
        raw = _fetch([sid for sid, _ in CETES.values()], config.load().get("history_start", "2000-01-01"))
        raw.to_parquet(cache)
    raw = pd.read_parquet(cache)
    bdays = pd.bdate_range(raw.index.min(), pd.Timestamp.today().normalize())
    frames = []
    for name, (sid, m) in CETES.items():
        if sid not in raw:
            continue
        y = raw[sid].reindex(bdays).ffill()          # subasta semanal → tasa vigente en cada día hábil
        idx = holding_index(y, m)
        frames.append(pd.DataFrame({"date": idx.index, "ticker": name, "open": idx.values, "high": idx.values,
                                    "low": idx.values, "close": idx.values, "volume": np.nan}))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

