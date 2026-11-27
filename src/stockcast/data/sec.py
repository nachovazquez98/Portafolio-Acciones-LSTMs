"""Fundamentales punto en el tiempo desde la API XBRL de la SEC (companyfacts), de acceso gratuito.

Cada dato de los estados financieros anuales (formulario 10-K) se asigna a su **fecha de presentación** (`filed`),
no al cierre del ejercicio, de modo que en cada fecha sólo se emplea información pública en ese momento.

Se construyen los cocientes de ventaja competitiva de Jiménez-Preciado, Venegas-Martínez y Ramírez-García (2022):
deuda de largo plazo / utilidad neta y depreciación y amortización / utilidad bruta.

La SEC exige identificar al solicitante en el encabezado User-Agent (nombre y correo de contacto):
variable de entorno SEC_USER_AGENT, p. ej. en ~/.config/stockcast.env. Sin ella, el módulo no descarga datos.
https://www.sec.gov/os/accessing-edgar-data
"""
from __future__ import annotations

import json
import logging
import os
import time

import numpy as np
import pandas as pd
import requests

from stockcast import config

log = logging.getLogger(__name__)
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
# conceptos US-GAAP en orden de preferencia
CONCEPTS = {
    "ltd": ["LongTermDebtNoncurrent", "LongTermDebt"],
    "ni": ["NetIncomeLoss"],
    "da": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet"],
    "gp": ["GrossProfit"],
}


def user_agent() -> str | None:
    return os.environ.get("SEC_USER_AGENT")


def _get(url: str) -> dict:
    ua = user_agent()
    if not ua:
        raise RuntimeError("Se requiere SEC_USER_AGENT (nombre y correo de contacto; política de acceso de la SEC)")
    r = requests.get(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip"}, timeout=60)
    r.raise_for_status()
    time.sleep(0.15)   # la SEC limita a 10 solicitudes por segundo
    return r.json()


def _cik_map() -> dict[str, int]:
    cache = config.path("data") / "sec_tickers.json"
    if not cache.exists():
        raw = _get(TICKERS_URL)
        cache.write_text(json.dumps({v["ticker"].upper(): int(v["cik_str"]) for v in raw.values()}))
    return json.loads(cache.read_text())


def _annual(facts: dict, names: list[str]) -> pd.DataFrame:
    """Valores anuales (10-K, ejercicio completo) del primer concepto disponible: columnas end, filed, val."""
    gaap = facts.get("facts", {}).get("us-gaap", {})
    for name in names:
        units = gaap.get(name, {}).get("units", {}).get("USD")
        if not units:
            continue
        d = pd.DataFrame(units)
        d = d[d["form"].isin(["10-K", "10-K/A"]) & (d.get("fp") == "FY")]
        if "start" in d:   # conceptos de flujo: sólo periodos de ~12 meses
            span = (pd.to_datetime(d["end"]) - pd.to_datetime(d["start"])).dt.days
            d = d[span.isna() | span.between(330, 400)]
        if d.empty:
            continue
        d = d.assign(end=pd.to_datetime(d["end"]), filed=pd.to_datetime(d["filed"]))
        # por ejercicio, la primera presentación (las reexpresiones posteriores no estaban disponibles antes)
        return d.sort_values("filed").drop_duplicates("end")[["end", "filed", "val"]]
    return pd.DataFrame(columns=["end", "filed", "val"])


def ratios(ticker: str) -> pd.DataFrame:
    """Serie por fecha de presentación con los cocientes de una emisora (vacía si no reporta a la SEC)."""
    cik = _cik_map().get(ticker.upper().replace("-", "."), _cik_map().get(ticker.upper()))
    if cik is None:
        return pd.DataFrame()
    facts = _get(FACTS_URL.format(cik=cik))
    parts = {k: _annual(facts, v) for k, v in CONCEPTS.items()}
    if parts["ni"].empty:
        return pd.DataFrame()
    # en cada fecha de presentación, el último ejercicio conocido de cada concepto
    dates = sorted(set().union(*[set(p["filed"]) for p in parts.values() if not p.empty]))
    rows = []
    for d in dates:
        v = {}
        for k, p in parts.items():
            known = p[p["filed"] <= d]
            v[k] = float(known.sort_values("end")["val"].iloc[-1]) if not known.empty else np.nan
        rows.append({"filed": d, "fa_debt_ni": v["ltd"] / v["ni"] if v["ni"] and v["ni"] > 0 else np.nan,
                     "fa_da_gp": v["da"] / v["gp"] if v["gp"] and v["gp"] > 0 else np.nan,
                     "fa_ni_neg": float(v["ni"] <= 0) if np.isfinite(v["ni"]) else np.nan})
    return pd.DataFrame(rows).set_index("filed")


def load_fundamentals(tickers: list[str], refresh: bool = False) -> pd.DataFrame:
    """Panel diario (date, ticker) con los cocientes vigentes en cada fecha (último valor presentado)."""
    cache = config.path("data") / "sec_fundamentals.parquet"
    cached = pd.read_parquet(cache) if cache.exists() else pd.DataFrame()
    have = set(cached["ticker"]) if not cached.empty else set()
    todo = [t for t in tickers if refresh or t not in have]
    if todo and user_agent():
        frames = [cached[~cached["ticker"].isin(todo)]] if not cached.empty else []
        for t in todo:
            try:
                r = ratios(t)
                if not r.empty:
                    frames.append(r.reset_index().assign(ticker=t))
            except Exception as e:   # emisoras sin XBRL (p. ej., criptoactivos o emisoras extranjeras)
                log.warning("SEC %s no disponible: %s", t, e)
        cached = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        if not cached.empty:
            cached.to_parquet(cache)
    elif todo:
        log.warning("Sin SEC_USER_AGENT: no se descargan fundamentales para %d emisoras", len(todo))
    return cached[cached["ticker"].isin(tickers)] if not cached.empty else cached


def earnings_surprises(ticker: str) -> pd.DataFrame:
    """Sorpresa de utilidades estandarizada (SUE) por fecha de presentación (Bernard y Thomas, 1989).

    Utilidad por acción básica trimestral de los reportes 10-Q y 10-K (el cuarto trimestre se obtiene como el
    ejercicio menos los tres trimestres previos), en su primera versión presentada. Sorpresa: cambio frente al mismo
    trimestre del año anterior (caminata aleatoria estacional), dividido entre la desviación estándar de los ocho
    cambios anteriores. Las cifras se expresan en la base de acciones actual con el historial de splits, de modo que
    un split no aparece como sorpresa."""
    cik = cik_of(ticker)
    if cik is None:
        return pd.DataFrame()
    facts = _get(FACTS_URL.format(cik=cik)).get("facts", {}).get("us-gaap", {})
    units = facts.get("EarningsPerShareBasic", {}).get("units", {}).get("USD/shares")
    if not units:
        return pd.DataFrame()
    d = pd.DataFrame(units)
    d = d[d["form"].isin(["10-Q", "10-K"]) & d["start"].notna()].copy()
    d["start"], d["end"], d["filed"] = (pd.to_datetime(d[c]) for c in ("start", "end", "filed"))
    d["dur"] = (d["end"] - d["start"]).dt.days
    d = d.sort_values("filed")
    q = d[d["dur"].between(80, 100)].drop_duplicates("end", keep="first")[["end", "filed", "val"]]
    fy = d[d["dur"].between(350, 380)].drop_duplicates("end", keep="first")
    q4 = []
    for _, r in fy.iterrows():
        prev = q[(q["end"] > r["end"] - pd.Timedelta(days=370)) & (q["end"] < r["end"] - pd.Timedelta(days=20))]
        if len(prev) == 3:
            q4.append({"end": r["end"], "filed": r["filed"], "val": r["val"] - prev["val"].sum()})
    q = pd.concat([q, pd.DataFrame(q4)], ignore_index=True).sort_values("end").drop_duplicates("end")
    try:   # base de acciones actual
        from stockcast.data import capitalization
        sd = capitalization.load_split_data([ticker])
        if not sd.empty:
            fac = capitalization._later_split_factor(sd.set_index("date")["split"].sort_index())
            f_at = fac.reindex(fac.index.union(q["filed"])).bfill().fillna(1.0).reindex(q["filed"]).to_numpy()
            q["val"] = q["val"].to_numpy() / f_at
    except Exception as e:   # noqa: BLE001
        log.debug("Splits de %s no disponibles: %s", ticker, e)
    q = q.reset_index(drop=True)
    # cambio frente al trimestre del año anterior: el registro con fecha de cierre ~1 año antes
    prev = pd.merge_asof(q.assign(key=q["end"] - pd.Timedelta(days=365)).sort_values("key"),
                         q.rename(columns={"end": "key", "val": "val_prev"})[["key", "val_prev"]].sort_values("key"),
                         on="key", direction="nearest", tolerance=pd.Timedelta(days=20)).sort_values("end")
    chg = prev["val"] - prev["val_prev"]
    sd8 = chg.shift(1).rolling(8, min_periods=4).std()
    out = pd.DataFrame({"filed": prev["filed"].to_numpy(), "er_sue": (chg / sd8).clip(-10, 10).to_numpy()})
    return out.dropna().sort_values("filed").reset_index(drop=True)


def load_earnings(tickers: list[str], refresh: bool = False) -> pd.DataFrame:
    """Sorpresas de utilidades (filed, ticker, er_sue) con caché local."""
    cache = config.path("data") / "sec_earnings.parquet"
    cached = pd.read_parquet(cache) if cache.exists() else pd.DataFrame(columns=["filed", "ticker", "er_sue"])
    todo = [t for t in tickers if refresh or t not in set(cached["ticker"])]
    if todo and user_agent():
        frames = [cached[~cached["ticker"].isin(todo)]]
        for t in todo:
            try:
                e = earnings_surprises(t)
                if not e.empty:
                    frames.append(e.assign(ticker=t))
            except Exception as ex:   # noqa: BLE001
                log.warning("SEC %s sin utilidades: %s", t, ex)
        cached = pd.concat(frames, ignore_index=True)
        cached.to_parquet(cache)
    return cached[cached["ticker"].isin(tickers)]


# Emisoras reorganizadas en una nueva sociedad controladora: la SEC asigna un CIK nuevo y el mapeo de tickers sólo
# conoce el vigente, por lo que la historia previa se pierde. CIK predecesores verificados con el nombre de la
# entidad en companyfacts (Google Inc., Exxon Mobil Corporation, Walt Disney Co, Medtronic Inc, BlackRock Finance,
# Cigna Corp, Avago Technologies y Broadcom Ltd, Eaton Corp, Apache Corp).
PREDECESSOR_CIK: dict[str, list[int]] = {
    "GOOGL": [1288776], "GOOG": [1288776], "XOM": [34088], "DIS": [1001039], "MDT": [64670],
    "BLK": [1364742], "CI": [701221], "AVGO": [1441634, 1649338], "ETN": [31277], "APA": [6769],
}


def _shares_cik(cik) -> pd.DataFrame:
    """Acciones en circulación de un CIK por fecha de presentación.

    Prioridad: portada (dei), balance (us-gaap CommonStockSharesOutstanding) y, en su defecto, promedio ponderado de
    acciones del estado de resultados. La API companyfacts omite los datos reportados por clase de acción (p. ej.,
    Meta, Visa, Mastercard o Nike), mientras que el promedio ponderado se reporta como total y cubre esos casos."""
    facts = _get(FACTS_URL.format(cik=cik)).get("facts", {})
    frames = []
    for prio, (ns, name) in enumerate((("dei", "EntityCommonStockSharesOutstanding"),
                                       ("us-gaap", "CommonStockSharesOutstanding"),
                                       ("us-gaap", "WeightedAverageNumberOfSharesOutstandingBasic"))):
        units = facts.get(ns, {}).get(name, {}).get("units", {}).get("shares")
        if not units:
            continue
        d = pd.DataFrame(units)
        d = d[d["form"].isin(["10-K", "10-Q", "10-K/A", "10-Q/A"])]
        if d.empty:
            continue
        d = d.assign(filed=pd.to_datetime(d["filed"]), end=pd.to_datetime(d["end"]))
        if "start" in d:   # concepto de flujo: el periodo más corto (trimestre) de cada fecha de cierre
            d = d.assign(start=pd.to_datetime(d["start"])).sort_values("start").drop_duplicates(
                ["filed", "end"], keep="last")
        else:              # concepto de saldo: varias series (p. ej., clases A y C) se suman por fecha de reporte
            d = d.groupby(["filed", "end"], as_index=False)["val"].sum()
        d = d.sort_values(["filed", "end"]).drop_duplicates("filed", keep="last")
        frames.append(d[["filed", "val"]].assign(prio=prio))
    if not frames:
        return pd.DataFrame(columns=["filed", "shares"])
    d = pd.concat(frames).sort_values(["filed", "prio"]).drop_duplicates("filed", keep="first")
    return d[["filed", "val"]].rename(columns={"val": "shares"})


def _get_text(url: str) -> str:
    ua = user_agent()
    if not ua:
        raise RuntimeError("Se requiere SEC_USER_AGENT (nombre y correo de contacto; política de acceso de la SEC)")
    r = requests.get(url, headers={"User-Agent": ua, "Accept-Encoding": "gzip"}, timeout=60)
    r.raise_for_status()
    time.sleep(0.15)
    return r.text


# Emisoras que reportan las acciones de portada sólo por clase (dato dimensional, omitido por companyfacts).
# Ponderación a la serie cotizada en la base anterior a cada split (el ajuste por splits posteriores se aplica en
# data/capitalization.py), con vigencia por fecha de presentación:
# - Berkshire Hathaway: una acción A = 30 acciones B hasta el split 50:1 de la clase B (21 de enero de 2010) y
#   1,500 desde entonces.
# - Visa, base «como convertida» a clase A: antes del split 4:1 de la clase A (19 de marzo de 2015), clase B ≈ 0.42 y
#   clase C = 1; después, clase B ≈ 1.6 (tasa de conversión publicada entre 1.52 y 1.68; error < 2% sobre el total)
#   y clase C = 4.
CLASS_WEIGHTS: dict[str, list[tuple[str, dict[str, float]]]] = {
    "BRK-B": [("1900-01-01", {"A": 30.0, "B": 1.0}), ("2010-01-21", {"A": 1500.0, "B": 1.0})],
    "V": [("1900-01-01", {"A": 1.0, "B": 0.42, "C": 1.0}), ("2015-03-19", {"A": 1.0, "B": 1.6, "C": 4.0})],
}


def _class_weights(ticker: str, filed: pd.Timestamp) -> dict[str, float]:
    w = {}
    for start, weights in CLASS_WEIGHTS[ticker.upper()]:
        if filed >= pd.Timestamp(start):
            w = weights
    return w


def _filings(cik: int) -> pd.DataFrame:
    """Presentaciones 10-K y 10-Q de un CIK (número de acceso, fecha y documento principal)."""
    sub = _get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    frames = [pd.DataFrame(sub["filings"]["recent"])]
    for f in sub["filings"].get("files", []):
        frames.append(pd.DataFrame(_get(f"https://data.sec.gov/submissions/{f['name']}")))
    d = pd.concat(frames, ignore_index=True)
    return d[d["form"].isin(["10-K", "10-Q"])][["accessionNumber", "filingDate", "primaryDocument", "form"]]


def _cover_shares_by_class(cik: int, acc: str, primary: str) -> dict[str, float]:
    """Acciones de portada por clase (A, B, C) de una presentación, desde su instancia XBRL o iXBRL."""
    import re
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}"
    idx = _get(f"{base}/index.json")["directory"]["item"]
    names = [i["name"] for i in idx]
    inst = [n for n in names if n.endswith("_htm.xml")] or [
        n for n in names if n.endswith(".xml") and not re.search(r"(_cal|_def|_lab|_pre|FilingSummary)", n)]
    text = _get_text(f"{base}/{inst[0]}") if inst else _get_text(f"{base}/{primary}")
    ctx = {}
    for cid, body in re.findall(r'<(?:xbrli:)?context[^>]*id="([^"]+)"[^>]*>(.*?)</(?:xbrli:)?context>', text, re.S):
        m = re.search(r'StatementClassOfStockAxis"?\s*>\s*[^<:]*:([^<]+)<', body)
        ctx[cid] = m.group(1) if m else None
    facts = re.findall(r'<dei:EntityCommonStockSharesOutstanding([^>]*)>([^<]+)<', text)          # XBRL
    facts += re.findall(r'<ix:nonFraction([^>]*name="dei:EntityCommonStockSharesOutstanding"[^>]*)>([^<]+)<',
                        text)                                                                         # iXBRL
    out: dict[str, float] = {}
    for attrs, val in facts:
        cref = re.search(r'contextRef="([^"]+)"', attrs)
        if not cref or not val.strip():
            continue
        member = ctx.get(cref.group(1)) or ""
        cls = next((c for c in ("A", "B", "C") if re.search(rf"Class{c}", member, re.I)), None)
        if cls is None:
            continue
        scale = re.search(r'scale="(-?\d+)"', attrs)
        v = float(val.replace(",", "").strip()) * (10 ** int(scale.group(1)) if scale else 1)
        out[cls] = out.get(cls, 0.0) + v
    return out


def class_weighted_shares(ticker: str) -> pd.DataFrame:
    """Acciones en circulación equivalentes a la serie cotizada, para emisoras que sólo reportan por clase."""
    cik = cik_of(ticker)
    rows = []
    for _, f in _filings(cik).iterrows():
        try:
            by = _cover_shares_by_class(cik, f["accessionNumber"], f["primaryDocument"])
        except Exception as e:   # noqa: BLE001
            log.debug("SEC %s %s: %s", ticker, f["accessionNumber"], e)
            continue
        if by:
            filed = pd.Timestamp(f["filingDate"])
            w = _class_weights(ticker, filed)
            rows.append({"filed": filed, "shares": sum(v * w.get(c, 0.0) for c, v in by.items())})
    return pd.DataFrame(rows).sort_values("filed").reset_index(drop=True) if rows else pd.DataFrame()


def shares_outstanding(ticker: str) -> pd.DataFrame:
    """Acciones en circulación reportadas en cada 10-K/10-Q, por fecha de presentación, incluida la historia de los
    CIK predecesores; ante traslape prevalece el CIK vigente."""
    if ticker.upper() in CLASS_WEIGHTS:
        return class_weighted_shares(ticker)
    key = ticker.upper().replace("-", ".")
    cik = _cik_map().get(key, _cik_map().get(ticker.upper()))
    ciks = PREDECESSOR_CIK.get(ticker.upper(), []) + ([cik] if cik is not None else [])
    frames = []
    for c in ciks:
        d = _shares_cik(c)
        if not d.empty:
            frames.append(d)
    if not frames:
        return pd.DataFrame()
    d = pd.concat(frames)   # orden: predecesores primero, CIK vigente al final
    return d.drop_duplicates("filed", keep="last").sort_values("filed").reset_index(drop=True)


def cik_of(ticker: str):
    return _cik_map().get(ticker.upper().replace("-", "."), _cik_map().get(ticker.upper()))


def load_shares(tickers: list[str]) -> pd.DataFrame:
    """Acciones en circulación punto en el tiempo (filed, ticker, shares), con caché local."""
    cache = config.path("data") / "sec_shares.parquet"
    cached = pd.read_parquet(cache) if cache.exists() else pd.DataFrame(columns=["filed", "ticker", "shares"])
    todo = [t for t in tickers if t not in set(cached["ticker"])]
    if todo and user_agent():
        frames = [cached]
        for i, t in enumerate(todo):
            try:
                s = shares_outstanding(t)
                if not s.empty:
                    frames.append(s.assign(ticker=t))
            except Exception as e:
                log.warning("SEC %s no disponible: %s", t, e)
            if i % 50 == 49:
                log.info("SEC: acciones en circulación de %d/%d emisoras", i + 1, len(todo))
        cached = pd.concat(frames, ignore_index=True)
        cached.to_parquet(cache)
    elif todo:
        log.warning("Sin SEC_USER_AGENT: no se descargan acciones en circulación de %d emisoras", len(todo))
    return cached[cached["ticker"].isin(tickers)]
