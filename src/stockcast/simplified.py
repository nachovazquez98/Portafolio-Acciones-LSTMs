"""Cartera simplificada: k instrumentos por clase elegidos con una regla verificable (E25 y E26; PREREGISTRO §15–§17).

Regla de selección (punto en el tiempo; se repite al inicio de cada año calendario con datos anteriores a la fecha):
1. Vehículo diversificado primero (Acciones México: NAFTRAC y MEXTRAC; FIBRAs: FIBRATC14). Con `strict` (E26), los
   vehículos disponibles ocupan los primeros lugares con independencia de la permanencia.
2. Liquidez en México: monto operado mediano de 252 días en la BMV o en el SIC (cotización `.MX`); desempate por la
   liquidez del mercado de origen (Amihud, 2002).
3. Deuda gubernamental (sin volumen publicado): plazo más corto primero.
4. Permanencia: el elegido se conserva mientras siga entre los 2k primeros de su clase.

Compra con montos reales (§22): por monto en pesos en BBVA (ETF, acciones y FIBRAs), con mínimo supuesto de 100 pesos
por instrumento; deuda en Cetesdirecto en múltiplos del valor nominal (CETES 10 pesos; Bonos M 100 pesos; Udibonos
100 UDIS); el sobrante, en CETES 28. Con montos pequeños, el número de instrumentos por clase se limita al que el
mínimo de compra permite (E29).
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from stockcast import config

log = logging.getLogger(__name__)
MARKET = "cartera_total"
START = "2016-01-01"       # inicio del periodo principal de E25 (origen de la trayectoria de selección)
K_DEFAULT = 3              # menor k con equivalencia demostrada (E25, H1)
K_OPTIONS = (1, 2, 3)
SCHEMES = ("1/N", "tendencia")
STEP = 21
LIQ_WINDOW = 252
BAND = 0.02                # banda de tolerancia por instrumento (2 puntos)
GBM_BELOW = 0              # GBM+ ya no se recomienda: BBVA compra por monto en pesos (verificado el 1-dic-2026, §22)
MIN_ORDER = 100.0          # mínimo supuesto por instrumento: BBVA («desde $100») y Cetesdirecto («desde $100»), §22
AMOUNTS_SMALL = (1_000, 2_000, 5_000, 10_000, 25_000, 50_000)   # montos de uso de la herramienta (E29)
STRICT_VEHICLE = False     # regla del vehículo estricto (E26); se fija con el resultado de E26 (§17)
VEHICLES = {"Acciones México": ("NAFTRACISHRS.MX", "MEXTRAC09.MX"), "FIBRAs": ("FIBRATC14.MX",)}
# E27 (§18): vehículos del mismo índice. Sustitutos: misma exposición en pesos; variantes: con cobertura cambiaria.
INDEX_GROUPS = {"S&P 500": (("SPY", "CSPX.MX"), ("IVVPESOISHRS.MX",)),
                "S&P/BMV IPC": (("NAFTRACISHRS.MX", "MEXTRAC09.MX"),)}
ONE_PER_INDEX = False      # regla «un vehículo por índice» (E27): no adoptada (§19)
COST_CRITERION = "liquidez"  # entre sustitutos: "costo" (menor costo neto de 3 años) o "liquidez" (E27, H6: liquidez)
COST_WINDOW, COST_MIN_OBS = 756, 504
MIN_LIQ = 2e6              # monto operado mediano en México mínimo de un sustituto (filtro de E24)
K_RULE: int | float = 3    # E28: k fijo (int) o umbral τ del número dinámico por clase (float)
TE_WINDOW, TE_MIN_OBS = 36, 24
DEBT_ORDER = {"CETES": ("CETES28", "CETES91", "CETES182", "CETES364"),
              "Bonos M": ("BONOM3", "BONOM5", "BONOM10", "BONOM20", "BONOM30"),
              "Udibonos": ("UDIBONO3", "UDIBONO10", "UDIBONO20", "UDIBONO30")}
NOMINAL = {"CETES": 10.0, "Bonos M": 100.0, "Udibonos": 100.0}     # Udibonos: 100 UDIS por título
DEBT = {t for c in DEBT_ORDER.values() for t in c}


def rolling_liquidity(prices: pd.DataFrame, window: int = LIQ_WINDOW) -> pd.DataFrame:
    """Monto operado mediano de `window` días hábiles con datos anteriores a cada fecha; un día sin operación cuenta
    como cero (punto en el tiempo)."""
    dv = (prices.assign(dv=prices["close"] * prices["volume"])
          .pivot_table(index="date", columns="ticker", values="dv", aggfunc="last").sort_index())
    dv = dv.reindex(pd.bdate_range(dv.index.min(), dv.index.max())).fillna(0.0)
    return dv.rolling(window, min_periods=window // 2).median().shift(1)


def local_quotes(tickers) -> dict[str, str]:
    """Cotización local de cada instrumento: la propia en la BMV (`.MX`) o la del SIC (`<clave>.MX`)."""
    return {t: (t if t.endswith(".MX") else f"{t}.MX") for t in tickers if t not in DEBT}


def liquidity_key(m, refresh: bool = False):
    """Función fecha → clave de orden (liquidez en México, liquidez de origen) con datos anteriores a la fecha, y la
    liquidez local (para informar)."""
    from stockcast import pipeline
    from stockcast.data import market
    local = local_quotes(m.tickers)
    prices = pipeline.market_prices(m, refresh=False)
    liq_org = rolling_liquidity(prices[~prices["ticker"].isin(DEBT)])
    lp = market.load_prices(sorted(set(local.values())), refresh=refresh)
    liq_loc = rolling_liquidity(lp).rename(columns={v: k for k, v in local.items()})

    def _value(dct, d, t):
        v = dct.at[d, t] if (d is not None and t in dct.columns) else np.nan
        return -1.0 if pd.isna(v) else float(v)

    def key_of_date(d):
        dd = liq_loc.index[liq_loc.index <= d].max() if (liq_loc.index <= d).any() else None
        do = liq_org.index[liq_org.index <= d].max() if (liq_org.index <= d).any() else None
        return lambda t: (_value(liq_loc, dd, t), _value(liq_org, do, t))

    return key_of_date, liq_loc


def session_counts(score: pd.DataFrame) -> pd.Series:
    """Instrumentos con dato por fecha (fecha × instrumento), con cero en los días sin sesión bursátil: los índices de
    deuda de Banxico se extienden a todos los días hábiles, incluidos los feriados de la BMV (1 de enero, Viernes
    Santo), en los que ninguna otra clase cotiza y no puede rebalancearse (corrección del 1-dic-2026, §17)."""
    from stockcast.data.banxico import GOV
    counts = score.notna().sum(axis=1)
    market = [c for c in score.columns if c not in GOV]
    if market and len(market) < score.shape[1]:     # mercados mixtos; uno sólo de deuda (CETES) no cambia
        counts = counts.where(score[market].notna().sum(axis=1) > 0, 0)
    return counts


def class_order(members: list[str], cls: str, key) -> list[str]:
    """Orden de preferencia dentro de una clase: plazo en la deuda; vehículo diversificado y después `key` (mayor
    primero) en el resto."""
    if cls in DEBT_ORDER:
        return [t for t in DEBT_ORDER[cls] if t in members]
    veh = [t for t in VEHICLES.get(cls, ()) if t in members]
    rest = [t for t in members if t not in veh]
    return sorted(veh, key=key, reverse=True) + sorted(rest, key=key, reverse=True)


def availability(panel: pd.DataFrame) -> pd.DataFrame:
    """Instrumento disponible en una fecha: volatilidad de 63 días y tendencia de 200 días calculables."""
    return (panel["vol_63"].notna() & panel["sma200_ratio"].notna()).unstack("ticker", fill_value=False)


def annual_return(close: pd.DataFrame, d, members, window: int = COST_WINDOW, min_obs: int = COST_MIN_OBS) -> dict:
    """Rendimiento total anualizado en pesos de las `window` sesiones anteriores a `d` (media de rendimientos
    logarítmicos diarios × 252); None con menos de `min_obs` datos."""
    past = close.loc[close.index < d].tail(window)
    out = {}
    for t in members:
        r = np.log(past[t]).diff().dropna() if t in past else pd.Series(dtype=float)
        out[t] = float(r.mean() * 252) if len(r) >= min_obs else None
    return out


def one_per_index(close: pd.DataFrame, criterion: str = COST_CRITERION, record: list | None = None):
    """Regla de E27 (§18): función (fecha, disponibles, clave de liquidez) → vehículos excluidos ese año. Entre
    sustitutos gana el de menor costo neto (mayor rendimiento de 3 años) con liquidez mínima, o el más líquido si
    `criterion` es "liquidez" o falta historia; entre variantes de exposición cambiaria, el más líquido en México."""
    def fn(d, av, key):
        excl = set()
        for name, subgroups in INDEX_GROUPS.items():
            reps = []
            for sub in subgroups:
                m = [t for t in sub if t in av]
                if not m:
                    continue
                liq = max(m, key=key)
                ret = annual_return(close, d, m)
                ok = [t for t in m if ret[t] is not None and key(t)[0] >= MIN_LIQ]
                cost = max(ok, key=lambda t: ret[t]) if len(ok) >= 2 else None
                win = cost if (criterion == "costo" and cost is not None) else liq
                reps.append(win)
                excl |= set(m) - {win}
                if record is not None and len(m) >= 2:
                    record.append({"fecha": d, "indice": name, "miembros": m, "rend_3a": ret, "por_costo": cost,
                                   "por_liquidez": liq, "elegido": win})
            if len(reps) > 1:
                keep = max(reps, key=key)
                excl |= set(reps) - {keep}
        return excl
    return fn


def monthly_returns(close: pd.DataFrame) -> pd.DataFrame:
    return close.resample("ME").last().pct_change(fill_method=None)


def dynamic_k(monthly: pd.DataFrame, tau: float, window: int = TE_WINDOW, min_obs: int = TE_MIN_OBS):
    """Número dinámico por clase (E28, §18): menor k cuyo error de seguimiento ex ante (igual peso, covarianza de los
    `window` meses previos) frente a la clase completa es ≤ τ (Elton y Gruber, 1977)."""
    def fn(cls, order, d):
        past = monthly.loc[monthly.index < d].tail(window)
        valid = [t for t in order if t in past and past[t].notna().sum() >= min_obs]
        if len(valid) < 2:
            return 1
        S = past[valid].cov().to_numpy() * 12
        n = len(valid)
        wn = np.full(n, 1 / n)
        for k in range(1, n + 1):
            w = np.zeros(n)
            w[:k] = 1 / k
            dw = w - wn
            if np.sqrt(max(dw @ S @ dw, 0.0)) <= tau:
                return k
        return n
    return fn


def selection(panel: pd.DataFrame, grid: list, sectors: dict, k: int, key_of_date, strict: bool = False,
              avail: pd.DataFrame | None = None, exclude_fn=None, k_fn=None, ks_record: list | None = None) -> dict:
    """Instrumentos elegidos en cada fecha de la rejilla (k por clase). Cada clase se elige una vez al año, en su primera
    fecha de la rejilla con instrumentos disponibles. `strict` (E26): los vehículos disponibles ocupan los primeros
    lugares con independencia de la permanencia; la permanencia rige sólo para los demás. `exclude_fn` (E27): vehículos
    excluidos por duplicar un índice. `k_fn` (E28): número por clase (clase, orden, fecha) → k, en lugar de `k`."""
    A = (availability(panel) if avail is None else avail).reindex(index=grid, fill_value=False)
    chosen: dict[str, list[str]] = {}
    done: dict[str, int] = {}    # año de la última selección de cada clase (en su primera fecha con datos del año)
    rows = {}
    for d in grid:
        av = list(A.columns[A.loc[d].to_numpy(dtype=bool)])
        key, excl = None, None
        for cls in sorted({sectors.get(t) for t in av} - {None}):
            if done.get(cls) == d.year:
                continue
            done[cls] = d.year
            key = key or key_of_date(d)
            if exclude_fn is not None and excl is None:
                excl = exclude_fn(d, av, key)
            order = class_order([t for t in av if sectors.get(t) == cls and t not in (excl or ())], cls, key)
            kc = max(0, int(k_fn(cls, order, d))) if k_fn is not None else k
            if ks_record is not None:
                ks_record.append({"fecha": d, "clase": cls, "k": kc, "disponibles": len(order)})
            veh = [t for t in order if t in VEHICLES.get(cls, ())][:kc] if strict else []
            pool = [t for t in order if t not in veh]
            slots = kc - len(veh)
            keep = [t for t in chosen.get(cls, []) if t in pool[:2 * kc]][:slots]
            chosen[cls] = veh + keep + [t for t in pool if t not in keep][:slots - len(keep)]
        rows[d] = {t for v in chosen.values() for t in v if t in av}
    return rows


def class_caps(sectors: dict, amount: float, udi: float, min_order: float = MIN_ORDER) -> dict:
    """Máximo de instrumentos por clase con un monto (E29, §22): presupuesto igual por clase entre el mínimo de compra
    (el mayor entre `min_order` y el precio de un título de deuda)."""
    classes = sorted(set(sectors.values()))
    budget = amount / len(classes)
    return {c: int(budget // max(min_order, NOMINAL[c] * (udi if c == "Udibonos" else 1.0) if c in NOMINAL else 0.0))
            for c in classes}


def rule_kwargs(panel: pd.DataFrame, k_rule=None, one_index: bool | None = None, criterion: str | None = None,
                amount: float | None = None, sectors: dict | None = None, udi: float | None = None) -> dict:
    """Argumentos de `selection` de la regla vigente (E27 a E29): exclusión de duplicados, número por clase (fijo o
    dinámico) y, con `amount`, tope por clase según el mínimo de compra."""
    k_rule = K_RULE if k_rule is None else k_rule
    one_index = ONE_PER_INDEX if one_index is None else one_index
    close = panel["close"].unstack("ticker").sort_index()
    kw = {"exclude_fn": one_per_index(close, criterion or COST_CRITERION) if one_index else None}
    base = dynamic_k(monthly_returns(close), k_rule) if isinstance(k_rule, float) else None
    if amount is not None:
        caps = class_caps(sectors or config.market(MARKET).sectors, amount, udi or udi_value())
        kw["k_fn"] = lambda cls, order, d: min(base(cls, order, d) if base else int(k_rule), caps.get(cls, 0))
    elif base is not None:
        kw["k_fn"] = base
    return kw


def unit_price(t: str, cls: str | None, price: float, udi: float) -> float:
    if cls in NOMINAL:
        return NOMINAL[cls] * (udi if cls == "Udibonos" else 1.0)
    return float(price)


def buy(weights: pd.Series, prices: pd.Series, sectors: dict, amount: float, udi: float,
        fractional: set | None = None, min_order: float = 0.0) -> pd.DataFrame:
    """Compra de la cartera `weights` con `amount` pesos. `fractional`: instrumentos comprados por monto (None: todos
    salvo la deuda, como en BBVA, §22); los demás en títulos enteros (deuda en múltiplos del valor nominal). Una compra
    menor que `min_order` no se hace. El sobrante se invierte en CETES 28 (múltiplos de 10 pesos)."""
    if fractional is None:
        fractional = {t for t in weights.index if sectors.get(t) not in NOMINAL}
    rows = []
    for t, w in weights[weights > 0].items():
        cls = sectors.get(t)
        unit = unit_price(t, cls, prices.get(t, np.nan), udi)
        if not np.isfinite(unit) or unit <= 0:
            continue
        units = w * amount / unit if t in fractional else np.floor(w * amount / unit)
        if units * unit < min_order and t != "CETES28":
            units = 0.0
        rows.append({"activo": t, "clase": cls, "peso_objetivo": float(w), "precio_titulo": unit,
                     "titulos": float(units), "monto": float(units * unit), "fracciones": t in fractional})
    out = pd.DataFrame(rows)
    left = amount - (out["monto"].sum() if len(out) else 0.0)
    extra = np.floor(left / 10.0) * 10.0
    if extra > 0:
        if "CETES28" in set(out.get("activo", [])):
            i = out.index[out["activo"] == "CETES28"][0]
            out.loc[i, "monto"] += extra
            out.loc[i, "titulos"] += extra / 10.0
        else:
            out = pd.concat([out, pd.DataFrame([{"activo": "CETES28", "clase": "CETES", "peso_objetivo": 0.0,
                                                 "precio_titulo": 10.0, "titulos": extra / 10.0, "monto": extra,
                                                 "fracciones": False}])], ignore_index=True)
    out["peso_real"] = out["monto"] / amount
    out["desviacion"] = out["peso_real"] - out["peso_objetivo"]
    out.attrs["efectivo"] = float(left - extra)
    return out


def deviation(plan: pd.DataFrame) -> dict:
    """Desviación de la compra frente a la cartera objetivo (E25, H4)."""
    dev = plan["desviacion"]
    return {"desviacion_total": float(dev.abs().sum() / 2), "desviacion_maxima": float(dev.abs().max()),
            "fuera_de_banda": sorted(plan.loc[dev.abs() > BAND, "activo"].tolist()),
            "efectivo": plan.attrs.get("efectivo", 0.0),
            "a_cetes28_por_redondeo": float(plan.loc[plan["activo"] == "CETES28", "desviacion"].sum()),
            "instrumentos": int((plan["peso_objetivo"] > 0).sum())}


def platform(t: str, cls: str | None, amount: float, sic: set) -> str:
    """Plataforma recomendada (PREREGISTRO §22): BBVA por monto en pesos para ETF, acciones y FIBRAs; Cetesdirecto
    para la deuda gubernamental (por monto, desde 100 pesos)."""
    if cls in NOMINAL:
        return "Cetesdirecto"
    return "BBVA, por monto (SIC)" if t in sic else "BBVA, por monto (BMV)"


def current(panel: pd.DataFrame, market_key: str = MARKET, ks=K_OPTIONS, schemes=SCHEMES,
            strict: bool | None = None, refresh: bool = False, one_index: bool | None = None,
            amount: float | None = None, key=None) -> pd.DataFrame:
    """Cartera simplificada vigente (k × cartera × instrumento) con el último cierre común: selección del año en
    curso (trayectoria desde 2016) y pesos de igual peso por clase o de tendencia. Cada k es un número fijo por clase
    (int) o el umbral τ del número dinámico (float, E28); `one_index`: regla de E27 (por omisión, la vigente)."""
    from stockcast.research import target_weights
    m = config.market(market_key)
    strict = STRICT_VEHICLE if strict is None else strict
    sectors = m.sectors
    key_of_date, liq_loc = key or liquidity_key(m, refresh)
    avail = availability(panel)
    n_av = avail.sum(axis=1)
    d_last = n_av[n_av >= 0.9 * n_av.max()].index.max()   # último cierre común (la deuda se extiende a días recientes)
    counts = session_counts(panel["close"].unstack("ticker"))   # misma rejilla que E25: sesiones con ≥ 5 instrumentos
    grid = [d for d in list(counts[counts >= 5].index)[::STEP] if d >= pd.Timestamp(START)]
    grid = grid + ([d_last] if d_last not in grid else [])
    last = panel.xs(d_last, level="date")
    rows = []
    for k in ks:
        kw = rule_kwargs(panel, k_rule=k, one_index=one_index, amount=amount, sectors=sectors)
        cols = sorted(selection(panel, grid, sectors, k if isinstance(k, int) else 0, key_of_date, strict, avail,
                                **kw)[d_last])
        if not cols:
            continue
        excl = ()
        if "CETES28" not in cols:   # activo seguro de la tendencia, fuera de los presupuestos por clase (como en E25)
            cols, excl = cols + ["CETES28"], ("CETES28",)
        for s in schemes:
            w = target_weights(s, np.zeros(len(cols)), last["vol_63"].reindex(cols).to_numpy(),
                               last["sma200_ratio"].reindex(cols).to_numpy(), cols, safe="CETES28",
                               groups=np.array([sectors.get(t, "–") for t in cols]), exclude=excl)
            for t, x in zip(cols, w):
                if x > 1e-6:
                    lq = liq_loc[t].dropna() if t in liq_loc else pd.Series(dtype=float)
                    rows.append({"k": k, "cartera": s, "ticker": t, "clase": sectors.get(t), "peso": float(x),
                                 "precio": float(last["close"].get(t, np.nan)), "fecha": d_last,
                                 "liquidez_mexico": float(lq.iloc[-1]) if len(lq) else np.nan,
                                 "sic": t in set(m.fx_convert), "regla": "vehículo estricto" if strict else "E25"})
    return pd.DataFrame(rows)


def udi_value() -> float:
    """Último valor de la UDI publicado por Banxico (pesos por UDI)."""
    from stockcast.data import banxico
    raw = pd.read_parquet(config.path("data") / "banxico_gubernamentales.parquet")
    return float(raw[banxico.UDI].dropna().iloc[-1])


def universe_table(panel: pd.DataFrame, market_key: str = MARKET, refresh: bool = False) -> pd.DataFrame:
    """Todas las opciones de cada clase con el último cierre (pestaña «Mi cartera»): lugar en el orden de la regla,
    motivo, precio por título, compra mínima, liquidez en México y rendimiento de 12 meses en pesos."""
    m = config.market(market_key)
    key_of_date, liq_loc = liquidity_key(m, refresh)
    avail = availability(panel)
    n_av = avail.sum(axis=1)
    d_last = n_av[n_av >= 0.9 * n_av.max()].index.max()
    key = key_of_date(d_last)
    close = panel["close"].unstack("ticker").sort_index()
    udi = udi_value()
    rows = []
    for cls in sorted(set(m.sectors.values())):
        members = [t for t in m.tickers if m.sectors.get(t) == cls]
        live = [t for t in members if t in avail.columns and bool(avail.at[d_last, t])]
        order = class_order(live, cls, key) + [t for t in members if t not in live]
        for i, t in enumerate(order, 1):
            if t in DEBT:
                why = "plazo (el más corto primero)"
            elif t in VEHICLES.get(cls, ()):
                why = "vehículo diversificado de la clase"
            else:
                why = "liquidez en México"
            s = close[t].loc[:d_last].dropna() if t in close else pd.Series(dtype=float)
            lq = liq_loc[t].dropna() if t in liq_loc else pd.Series(dtype=float)
            px = float(s.iloc[-1]) if len(s) else np.nan
            unit = unit_price(t, cls, px, udi)
            rows.append({"clase": cls, "orden": i if t in live else None, "ticker": t, "motivo": why,
                         "disponible": t in live, "precio_titulo": unit,
                         "compra_minima": max(MIN_ORDER, unit) if cls in NOMINAL else MIN_ORDER,
                         "liquidez_mexico_mdp": float(lq.iloc[-1]) / 1e6 if len(lq) else np.nan,
                         "rendimiento_12m": float(s.iloc[-1] / s.iloc[-253] - 1) if len(s) > 253 else np.nan,
                         "fecha": d_last})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------------------------------
# Recomendación por monto y evidencia de una elección manual («Mi cartera»; E28 y E29, PREREGISTRO §19 y §23)
MANUAL_OPTIONS = (0.05, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 20, 30)


def config_label(cfg) -> str:
    return "según la clase (número dinámico)" if isinstance(cfg, float) else f"{cfg} por clase"


def _results(exp: str) -> dict:
    import json
    from stockcast import pipeline
    f = pipeline.artifacts_dir(MARKET) / f"research_{exp}.json"
    return json.loads(f.read_text()) if f.exists() else {}


def _grid(amount: float) -> int | None:
    """Monto de la malla de E29b (múltiplo de 1 mil inmediato inferior, hasta 50 mil)."""
    return None if amount < 1_000 else int(min(amount, 50_000) // 1_000 * 1_000)


def min_amount(cfg, scheme: str) -> int | None:
    """Monto mínimo con respaldo de una configuración (E29b, §24): desde él, todos los montos mayores cumplen."""
    return _results("E29b").get("minimo", {}).get(config_label(cfg), {}).get(scheme)


def recommended_minimum(scheme: str) -> int | None:
    """Monto mínimo recomendado del esquema (E29b): desde él siempre existe una configuración respaldada."""
    return _results("E29b").get("monto_minimo_recomendado", {}).get(scheme)


def evidence(cfg, scheme: str, amount: float) -> tuple[bool | None, str]:
    """¿La configuración es equivalente a la cartera completa con este monto y esquema? (resultado, explicación)."""
    e = _results("E29b")
    g = _grid(amount)
    if not e or g is None:
        return None, "Sin evaluación para este monto (la malla de E29b empieza en 1,000 pesos)."
    r = e["malla"][config_label(cfg)][str(g)]
    p = r["esquemas"][scheme]
    mn = min_amount(cfg, scheme)
    txt = (f"Con {g:,.0f} pesos (E29b): {r['instrumentos_medios']:.0f} instrumentos en promedio, rendimiento de "
           f"{p['rendimiento']:.1%} y peor caída de {p['caida']:.1%}; equivalencia {p['equivalencia']}, en "
           f"{p['fases']} de 21 fechas de rebalanceo, {p['desde_2000']:+.2%} anual frente a la completa desde 2000. ")
    txt += (f"Monto mínimo con respaldo para esta elección: {mn:,.0f} pesos." if mn else
            "Esta elección no tiene respaldo en ningún monto hasta 50 mil pesos.")
    return p["cumple"], txt


def recommend(scheme: str, amount: float) -> tuple[float | int | None, str]:
    """Configuración recomendada para el monto y el esquema (E29b): la de menos instrumentos equivalente a la cartera
    completa con ese monto, y el monto mínimo recomendado del esquema."""
    e = _results("E29b")
    if not e:
        return K_DEFAULT, "Sin resultados de E29b: se usa el valor predeterminado."
    g = _grid(amount)
    mn = recommended_minimum(scheme)
    floor = f"Monto mínimo recomendado con {scheme}: {mn:,.0f} pesos." if mn else ""
    if g is None:
        return None, f"El monto es menor que 1,000 pesos, el mínimo evaluado. {floor}"
    label = e["recomendado"][str(g)][scheme]
    other = [s for s in SCHEMES if s != scheme]
    if label is None:
        msg = f"Con este monto ninguna cartera de {scheme} es equivalente a la completa. {floor}"
        alt = [s for s in other if e["recomendado"][str(g)][s]]
        if alt:
            msg += f" Con «{alt[0]}» existe una cartera equivalente: {e['recomendado'][str(g)][alt[0]]}."
        return None, msg
    cfg = next(c for c in MANUAL_OPTIONS if config_label(c) == label)
    msg = f"Recomendado con {g:,.0f} pesos y {scheme} (E29b): {label}."
    if mn and amount < mn:
        msg += (f" Atención: {floor} Entre este monto y el mínimo hay montos sin respaldo, por lo que se recomienda "
                f"alcanzar {mn:,.0f} pesos.")
    return cfg, msg
