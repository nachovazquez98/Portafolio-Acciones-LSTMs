"""Inversión quincenal por plazo dentro de BBVA (E30 y E31; PREREGISTRO §26).

Bloques (índices diarios en pesos): fondo de liquidez (CETES 28), fondo de Udibonos (Udibono a 10 años) y fondo de
deuda de largo plazo (Bono M a 10 años), cada uno neto de su costo anual y de la retención de ISR; NAFTRAC e IVVPESO
en BBVA Trader, con comisión por compra y venta e ISR de 10% sobre la ganancia al vender. Antes de que IVVPESO
cotizara (19 de mayo de 2015) se usa SPY en dólares más el diferencial de tasas (paridad cubierta) menos su comisión.

Simulación: una aportación por quincena se destina a los bloques por debajo de su peso objetivo, en proporción a
su faltante (rebalanceo con flujo); no hay ventas antes del final del plazo. El resultado real compara el valor
final con las aportaciones actualizadas por la UDI.
"""
from __future__ import annotations

import logging
import re

import numpy as np
import pandas as pd

from stockcast import config

log = logging.getLogger(__name__)
MARKET = "cartera_total"
BLOCKS = ("Liquidez", "Bonos M corto", "Udibonos", "Deuda largo plazo", "Acciones México", "Acciones EE. UU.")
SOURCE = {"Liquidez": "CETES28", "Bonos M corto": "BONOM3", "Udibonos": "UDIBONO10",
          "Deuda largo plazo": {"BONOM10": 0.53, "UDIBONO10": 0.47},
          "Acciones México": "NAFTRACISHRS.MX", "Acciones EE. UU.": "IVVPESOISHRS.MX"}
EQUITY_NAME = {"Acciones México": "NAFTRAC", "Acciones EE. UU.": "IVVPESO"}   # nombre en la bolsa mexicana
VEHICLE = {"Liquidez": "fondo de liquidez (GUB C hasta 3 meses; LIQ B desde 3 meses)",
           "Bonos M corto": "fondo de deuda de plazo (PZO B)", "Udibonos": "fondo de Udibonos (UDI C)",
           "Deuda largo plazo": "fondo de deuda de largo plazo (GLP C)", "Acciones México": f"{EQUITY_NAME['Acciones México']} en BBVA Trader",
           "Acciones EE. UU.": f"{EQUITY_NAME['Acciones EE. UU.']} en BBVA Trader"}
TRADER = ("Acciones México", "Acciones EE. UU.")
TRADER_IDX = tuple(BLOCKS.index(b) for b in TRADER)


def equity_names() -> str:
    """Instrumentos de renta variable vigentes, enumerados para el texto del panel (p. ej., «NAFTRAC e IVVPESO»);
    los textos se derivan de esta definición para que reflejen cualquier cambio de instrumentos."""
    names = [EQUITY_NAME[b] for b in TRADER]
    if len(names) == 1:
        return names[0]
    conj = "e" if re.match(r"h?i(?![aeiou])", names[-1], re.I) else "y"
    return f"{', '.join(names[:-1])} {conj} {names[-1]}"
# rendimientos publicados en las fichas (serie para montos pequeños), para la validación descriptiva
PUBLISHED = {"Liquidez": {"12m": 0.0427, "2023": 0.0995, "2024": 0.0934, "2025": 0.0659},
             "Bonos M corto": {"12m": 0.0695, "2023": 0.0736, "2024": 0.0647, "2025": 0.1008},
             "Udibonos": {"12m": 0.0643},
             "Deuda largo plazo": {"12m": 0.0368, "2023": 0.0653, "2024": -0.0784, "2025": 0.1897}}
FUND_COST = {"Liquidez": 0.0172, "Bonos M corto": 0.0207, "Udibonos": 0.026, "Deuda largo plazo": 0.0259}   # fichas
FUND_COST_SENS = 0.017
EQUITY_FUND_COST = 0.026          # vehículo alternativo de acciones (fondos de renta variable) en E31
RETENTION = 0.009                 # retención de ISR 2026 sobre el capital (LIF 2026)
COMMISSION = 0.0023 * 1.16        # BBVA Trader, 0.23% + IVA, por compra y por venta
ISR_GAIN = 0.10                   # ganancia en bolsa (art. 129 LISR)
IVV_FEE = 0.0049
IVV_START = "2015-05-19"
START = "2004-01-01"
HORIZONS = (1, 3, 6, 9, 12, 18, 24, 36, 48, 60)
CLASSES = {"corto": (1, 3, 6, 9, 12), "mediano": (18, 24, 36), "largo": (48, 60)}
PERMANENCE = {"Liquidez": 0, "Bonos M corto": 12, "Udibonos": 12, "Deuda largo plazo": 36}   # meses mínimos
EQUITY_SHARES = tuple(round(0.1 * i, 1) for i in range(11))
AMOUNTS = tuple(range(100, 1_001, 100)) + tuple(range(1_500, 5_001, 500)) + tuple(range(6_000, 10_001, 1_000))
MIN_ORDER, FIRST_TRADER, CUSTODY = 100.0, 3_000.0, 200.0 * 1.16   # pesos de hoy; custodia mensual
BAND = 0.02
UDI_ID, CETES28_RATE, US3M = "SP68257", "SF43936", "DGS3MO"
# E32 (§28): deuda en Cetesdirecto, regla de Kataoka y validación fuera de muestra
DIRECT = ("CETES", "Bonos M 3 años", "Udibonos 3 años", "Acciones México", "Acciones EE. UU.")
DIRECT_TRADER = (3, 4)
CETES_TERM = ((12, "CETES364"), (6, "CETES182"), (3, "CETES91"), (1, "CETES28"))   # (meses mínimos, CETE)
DIRECT_BONDS_FROM = 36            # duración ≈ 2.7 años (Redington, 1952)
ALPHA, ALPHA_SENS = 0.05, 0.10
SPLIT = "2015-01-01"
# E32d (§32): renta variable en GBM+ (Trading México): corretaje de hasta 0.25% + IVA por compra y por venta, sin
# custodia ni primera compra mínima (GBM, Guía de Servicios de Inversión, septiembre de 2026, pp. 17–18)
GBM_COMMISSION = 0.0025 * 1.16
# E32e (§34): ETF del SIC referenciados a acciones, comprables en GBM+ con la misma tarifa
SIC_EXTRA = {"Desarrollados (EFA)": "EFA", "Emergentes (EEM)": "EEM", "Bienes raíces EE. UU. (VNQ)": "VNQ"}
DIRECT_EXT = DIRECT + tuple(SIC_EXTRA)
SLEEVES = {"G0": ("Acciones México", "Acciones EE. UU."),
           "G1": ("Acciones México", "Acciones EE. UU.", "Desarrollados (EFA)", "Emergentes (EEM)"),
           "G2": ("Acciones México", "Acciones EE. UU.", "Desarrollados (EFA)", "Emergentes (EEM)",
                  "Bienes raíces EE. UU. (VNQ)")}
E32E_START = "2005-01-01"
FX_TICKER = "MXN=X"
# E34 (§39): dólares sin rendimiento al tipo de cambio FIX, con diferencial de ida y vuelta e ISR sobre la ganancia
USD = "Dólares"
DIRECT_USD = DIRECT + (USD,)
USD_IDX = (len(DIRECT),)
USD_SHARES = EQUITY_SHARES
USD_SPREADS = (0.005, 0.01, 0.02, 0.04)        # etapa 2: diferencial de ida y vuelta
USD_TAXES = (0.0, 0.35)                        # ISR: exención del art. 93 o tasa máxima del art. 152
# E35 (§41): todos los ETF y acciones comprables como candidatos sobre E32d
E35_NON_EQUITY = ("GLD", "SLV", "COMT", "SHY", "IEF", "TLT", "TIP", "BWX", "LQD", "MBB", "HYG", "EMB")
E35_REAL = ("GLD", "SLV", "COMT")                # condición 6: rendimiento real ajustado a cero (Erb y Harvey, 2013)
E35_TAXES = (0.10, 0.35)                         # ETF sin tratamiento fiscal confirmado: art. 129 o tasa máxima
E35_BASKETS = {"B1 Metales preciosos": ("GLD", "SLV"),
               "B2 Bonos del Tesoro de EE. UU.": ("SHY", "IEF", "TLT"),
               "B3 Bonos indexados e internacionales": ("TIP", "BWX"),
               "B4 Crédito": ("LQD", "MBB", "HYG", "EMB"),
               "B5 Acciones globales": ("SPY", "IWM", "EFA", "EEM"),
               "B6 Acciones por país": None,     # ETF de países con precios desde antes de 2008
               "B7 Emisoras del IPC": None}      # emisoras con precios desde antes de 2008 (sólo informativa)
E35_BASKET_BEFORE = "2008-01-01"
E35_MIN_WINDOWS = 24


def debt_blocks(h: int) -> tuple[str, ...]:
    """Fondos de deuda elegibles por permanencia en un plazo de `h` meses (§26)."""
    return tuple(b for b, m in PERMANENCE.items() if m <= h)


def weights(h: int, equity: float) -> np.ndarray:
    """Pesos objetivo de un candidato: acciones por mitades (NAFTRAC, IVVPESO) y deuda en partes iguales entre los
    fondos elegibles."""
    debt = debt_blocks(h)
    w = {b: (1 - equity) / len(debt) for b in debt}
    w.update({b: equity / 2 for b in TRADER})
    return np.array([w.get(b, 0.0) for b in BLOCKS])


def quincenas(index: pd.DatetimeIndex, start: str = START) -> pd.DatetimeIndex:
    """Primer día hábil con dato a partir de los días 1 y 16 de cada mes."""
    idx = index[index >= pd.Timestamp(start)]
    s = pd.Series(idx, index=idx)
    key = idx.year * 100 + idx.month + np.where(idx.day >= 16, 0.5, 0.0)
    return pd.DatetimeIndex(s.groupby(key).first().to_numpy())


def _rate(series: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    s = series.dropna()
    return s.reindex(s.index.union(index)).ffill().reindex(index)


def load_inputs() -> dict:
    """Índices brutos de los bloques (precios originales de Yahoo y de Banxico, no el panel de variables, que omite
    días), precio por título de los bloques de BBVA Trader, UDI y validación del índice construido de EE. UU. frente
    a IVVPESO."""
    from stockcast.data import banxico, market
    d = config.path("data")
    gov = pd.read_parquet(d / "banxico_gubernamentales.parquet")
    fred = pd.read_parquet(d / "fred_bonos_us.parquet")
    etf = market.close_matrix(market.load_prices(["SPY", SOURCE["Acciones México"], SOURCE["Acciones EE. UU."]],
                                                 refresh=False))
    debt = market.close_matrix(banxico.government_prices(["CETES28", "BONOM3", "BONOM10", "UDIBONO10"],
                                                         refresh=False))
    idx = pd.bdate_range(pd.Timestamp(START) - pd.Timedelta(days=40), min(etf.index.max(), debt.index.max()))
    gross = pd.concat([debt, etf], axis=1)
    gross = gross.reindex(gross.index.union(idx)).ffill().reindex(idx)
    # EE. UU. con cobertura: SPY en dólares + (CETES 28 − Tesoro a 3 meses) − comisión, por día hábil
    carry = (_rate(gov[CETES28_RATE], idx) - _rate(fred[US3M], idx)) / 100 / 252
    proxy = (1 + gross["SPY"].pct_change().fillna(0) + carry.fillna(0) - IVV_FEE / 252).cumprod()
    ivv = gross[SOURCE["Acciones EE. UU."]]
    first = ivv.first_valid_index()
    built = ivv.copy()
    built.loc[:first] = proxy.loc[:first] / proxy.loc[first] * ivv.loc[first]
    a, b = ivv.loc[first:].resample("ME").last().pct_change(), proxy.loc[first:].resample("ME").last().pct_change()
    ok = a.notna() & b.notna()
    validation = {"correlacion_mensual": float(np.corrcoef(a[ok], b[ok])[0, 1]),
                  "seguimiento_anual": float((a[ok] - b[ok]).std() * np.sqrt(12)),
                  "rend_anual_ivvpeso": float((1 + a[ok]).prod() ** (12 / ok.sum()) - 1),
                  "rend_anual_construido": float((1 + b[ok]).prod() ** (12 / ok.sum()) - 1),
                  "desde": str(first.date())}
    out = pd.DataFrame({blk: gross[SOURCE[blk]] for blk in BLOCKS if isinstance(SOURCE[blk], str)})
    mix = sum(wt * gross[t].pct_change() for t, wt in SOURCE["Deuda largo plazo"].items())   # mezcla diaria de GLP
    out["Deuda largo plazo"] = (1 + mix.fillna(0.0)).cumprod()
    out = out[list(BLOCKS)]
    out["Acciones EE. UU."] = built
    out = out.dropna()
    titles = out[list(TRADER)].copy()     # precio por título (con dividendos reinvertidos; aproximación)
    udi = _rate(gov[UDI_ID], out.index)
    return {"gross": out, "titles": titles, "udi": udi, "validation": validation}


def net_index(gross: pd.DataFrame, fund_cost: dict | None = None, retention: float = RETENTION,
              equity_fund: bool = False) -> pd.DataFrame:
    """Índices netos de costo: los fondos descuentan su costo anual y la retención por día hábil; con `equity_fund`,
    las acciones se representan con fondos de renta variable (mismo índice menos su costo)."""
    fund_cost = fund_cost or FUND_COST
    r = gross.pct_change().fillna(0.0)
    for b, c in fund_cost.items():
        r[b] = r[b] - (c + retention) / 252
    if equity_fund:
        for b in TRADER:
            r[b] = r[b] - EQUITY_FUND_COST / 252
    return (1 + r).cumprod()


def simulate(prices: np.ndarray, udi: np.ndarray, h: int, w: np.ndarray, amount: float | None = None,
             titles: np.ndarray | None = None, udi_today: float | None = None, custody: bool = False,
             trader: tuple[int, ...] | None = None, isr: float = ISR_GAIN, commission: float = COMMISSION,
             discrete: bool = True, first: float = FIRST_TRADER, min_order: float = MIN_ORDER,
             accumulate: bool = False, pool_index: np.ndarray | None = None, min_fee: float = 0.0,
             monthly_fee: float = 0.0, fractions: bool = False, fx: tuple[int, ...] = (), fx_cost: float = 0.0,
             fx_tax: float = 0.0) -> dict:
    """Simula todas las ventanas de `h` meses con aportación quincenal.

    prices: niveles de los bloques en cada quincena (n × 5); udi: UDI en cada quincena. Sin `amount` (E30) la
    aportación es de una unidad real y la compra es continua. Con `amount` (E31, pesos de hoy) se aplican títulos
    enteros en BBVA Trader (`titles`, precio por título), el mínimo por orden, la primera compra y, con `custody`, el
    cobro mensual mientras haya posición en BBVA Trader; con `discrete=False` (fondos de renta variable) la compra de
    acciones es continua. `first` y `min_order`: primera compra y orden mínima de la plataforma de acciones (BBVA
    Trader por omisión; E32d, GBM+: sin ellas). Con `accumulate` (E32f, §36), la parte de renta variable se acumula
    en un saldo hasta reunir un título del instrumento con mayor déficit; el saldo rinde según `pool_index` (nivel
    por quincena; sin él, 0% nominal). Plataforma configurable (§38): `min_fee`, comisión mínima por operación (compra
    y venta); `monthly_fee`, cuota mensual mientras haya posición en renta variable (sustituye a la custodia de BBVA
    Trader); `fractions`, compra en fracciones de título. Montos en pesos de hoy, con IVA, actualizados por la UDI.
    Dólares (E34, §39): bloques `fx` comprados en cualquier monto con costo `fx_cost` (mitad del diferencial de ida y
    vuelta) en cada compra y en la venta final, e ISR `fx_tax` sobre la ganancia nominal de la venta, sin acreditar
    pérdidas.
    Devuelve, por ventana, el resultado real, la pérdida nominal y la desviación máxima de pesos al final.
    """
    n_q, nb = prices.shape
    k = 2 * h
    starts = np.arange(n_q - k)
    nw = len(starts)
    tr = np.zeros(nb, bool)
    tr[list(TRADER_IDX if trader is None else trader)] = True
    ntr = int(tr.sum())
    amt = amount if amount else 1.0
    base = udi_today if udi_today else 1.0
    units = np.zeros((nw, nb))
    basis = np.zeros((nw, nb))
    paid = np.zeros(nw)
    reserve = np.zeros(nw)          # destinado a BBVA Trader que espera la primera compra (en el fondo de liquidez)
    started = np.zeros(nw, bool)
    fxm = np.zeros(nb, bool)
    fxm[list(fx)] = True
    if (fxm & tr).any():
        raise ValueError("los bloques en dólares no pueden ser de la plataforma de renta variable")
    if accumulate:
        if fx:
            raise ValueError("accumulate no admite bloques en dólares")
        if not (amount and discrete) or first or min_order or custody or min_fee or monthly_fee or fractions:
            raise ValueError("accumulate requiere monto y compra discreta, sin primera compra, orden mínima, custodia, "
                             "comisión mínima, cuota mensual ni fracciones")
        return _simulate_accumulate(prices, udi, h, w, amt, titles, base, tr, isr, commission, pool_index)
    fee_month = CUSTODY if custody else monthly_fee
    for j in range(k):
        t = starts + j
        p = prices[t]
        scale = udi[t] / base
        c = amt * scale
        paid += c
        if fee_month and amount:
            c = c - np.where((units[:, tr].sum(1) > 0) & (j % 2 == 0), fee_month * scale, 0.0)
        value = units * p
        total = value.sum(1) + c
        deficit = np.maximum(w * total[:, None] - value, 0.0)
        ds = deficit.sum(1, keepdims=True)
        alloc = np.where(ds > 0, deficit / np.where(ds > 0, ds, 1.0), w) * c[:, None]
        neg = c < 0                   # el cobro excede la aportación: se retira del fondo de liquidez
        alloc[neg] = 0.0
        alloc[neg, 0] = c[neg]
        a_tr = alloc[:, tr]
        if amount and discrete:       # compra discreta en BBVA Trader
            to_tr = a_tr.sum(1)
            share = np.where(to_tr[:, None] > 0, a_tr / np.where(to_tr > 0, to_tr, 1.0)[:, None], 1.0 / ntr)
            spend = np.where(started[:, None], a_tr, 0.0)
            pot = reserve + to_tr
            first_buy = ~started & (pot >= first * scale)
            hold = ~started & ~first_buy
            to_liq = np.where(hold, to_tr, 0.0)
            reserve = np.where(hold, pot, reserve)
            spend[first_buy] = pot[first_buy, None] * share[first_buy]
            units[first_buy, 0] -= reserve[first_buy] / p[first_buy, 0]
            reserve[first_buy] = 0.0
            started |= first_buy
            small = spend < min_order * scale[:, None]
            to_liq += np.where(small, spend, 0.0).sum(1)
            spend[small] = 0.0
            ttl = titles[t][:, tr]
            if min_fee or fractions:
                mf = min_fee * scale[:, None]
                net = np.maximum(np.minimum(spend * (1 - commission), spend - mf), 0.0)
                n_tit = net / ttl if fractions else np.floor(net / ttl)
                bought = n_tit * ttl
                cost = np.where(n_tit > 0, np.maximum(bought / (1 - commission), bought + mf), 0.0)
            else:
                n_tit = np.floor(spend * (1 - commission) / ttl)
                cost = n_tit * ttl / (1 - commission)
            to_liq += (spend - cost).sum(1)
            units[:, tr] += n_tit * ttl / p[:, tr]
            basis[:, tr] += cost
            alloc[:, 0] += to_liq
        else:
            units[:, tr] += a_tr * (1 - commission) / p[:, tr]
            basis[:, tr] += a_tr
        alloc[:, tr] = 0.0
        if fx:
            basis[:, fxm] += alloc[:, fxm]
            alloc[:, fxm] *= 1 - fx_cost
        units[:, ~tr] += alloc[:, ~tr] / p[:, ~tr]
    p_end = prices[starts + k]
    value = units * p_end
    if min_fee:                       # venta: comisión porcentual o mínima, la mayor, por instrumento con posición
        v = value[:, tr]
        gross_tr = v - np.where(v > 0, np.maximum(v * commission, min_fee * udi[starts + k, None] / base), 0.0)
    else:
        gross_tr = value[:, tr] * (1 - commission)
    tax = isr * np.maximum(gross_tr - basis[:, tr], 0.0)
    final = value[:, ~tr & ~fxm].sum(1) + (gross_tr - tax).sum(1)
    if fx:
        v = value[:, fxm] * (1 - fx_cost)
        final = final + (v - fx_tax * np.maximum(v - basis[:, fxm], 0.0)).sum(1)
    real_paid = k * amt * udi[starts + k] / base      # aportaciones actualizadas por la UDI a la fecha final
    tot = value.sum(1, keepdims=True)
    wt = value / np.where(tot > 0, tot, 1.0)
    return {"real": final / real_paid - 1, "nominal_loss": final < paid, "deviation": np.abs(wt - w).max(1),
            "start": starts}


def simulate_trend(prices: np.ndarray, udi: np.ndarray, h: int, w: np.ndarray, signal: np.ndarray, amount: float,
                   udi_today: float, trader: tuple[int, ...], commission: float = GBM_COMMISSION,
                   isr: float = ISR_GAIN) -> dict:
    """E36a (§43): aportación quincenal con regla de tendencia sobre los bloques de renta variable `trader`.

    signal: booleano (n_q × nb); False en un bloque de renta variable vende su posición (comisión e ISR sobre la
    ganancia neta de pérdidas acumuladas) y destina el importe y la aportación de ese bloque al bloque 0 (CETES); al
    volver a True se compra el bloque hasta su peso con el saldo de CETES. Compra en fracciones. Con la señal siempre
    en True, es la variante sin regla con el mismo tratamiento fiscal."""
    n_q, nb = prices.shape
    k = 2 * h
    starts = np.arange(n_q - k)
    nw = len(starts)
    tr = np.zeros(nb, bool)
    tr[list(trader)] = True
    units = np.zeros((nw, nb))
    basis = np.zeros((nw, nb))
    carry = np.zeros(nw)               # pérdidas realizadas pendientes de disminuir
    paid = np.zeros(nw)
    on = np.ones((nw, nb), bool)

    def _tax(gain):
        nonlocal carry
        net = gain - carry
        carry = np.maximum(-net, 0.0)
        return isr * np.maximum(net, 0.0)

    for j in range(k):
        t = starts + j
        p = prices[t]
        scale = udi[t] / udi_today
        c = amount * scale
        paid += c
        sig = signal[t]
        off_now = tr[None, :] & on & ~sig
        if off_now.any():
            proceeds = np.where(off_now, units * p * (1 - commission), 0.0)
            gain = np.where(off_now, proceeds - basis, 0.0).sum(1)
            cash = proceeds.sum(1) - _tax(gain)
            units[off_now] = 0.0
            basis[off_now] = 0.0
            units[:, 0] += cash / p[:, 0]
            on &= ~off_now
        on_now = tr[None, :] & ~on & sig
        if on_now.any():
            v = units * p
            need = np.where(on_now, np.maximum(w[None, :] * v.sum(1)[:, None] - v, 0.0), 0.0)
            avail = units[:, 0] * p[:, 0]
            frac = np.minimum(1.0, avail / np.maximum(need.sum(1), 1e-12))
            spend = need * frac[:, None]
            units[:, 0] -= spend.sum(1) / p[:, 0]
            units += spend * (1 - commission) / p
            basis += spend
            on |= on_now
        w_eff = np.broadcast_to(w, (nw, nb)).copy()
        idle = tr[None, :] & ~on
        w_eff[:, 0] += np.where(idle, w_eff, 0.0).sum(1)
        w_eff[idle] = 0.0
        value = units * p
        total = value.sum(1) + c
        deficit = np.maximum(w_eff * total[:, None] - value, 0.0)
        ds = deficit.sum(1, keepdims=True)
        alloc = np.where(ds > 0, deficit / np.where(ds > 0, ds, 1.0), w_eff) * c[:, None]
        units[:, tr] += alloc[:, tr] * (1 - commission) / p[:, tr]
        basis[:, tr] += alloc[:, tr]
        units[:, ~tr] += alloc[:, ~tr] / p[:, ~tr]
    value = units * prices[starts + k]
    gross_tr = value[:, tr] * (1 - commission)
    final = value[:, ~tr].sum(1) + gross_tr.sum(1) - _tax((gross_tr - basis[:, tr]).sum(1))
    real_paid = k * amount * udi[starts + k] / udi_today
    return {"real": final / real_paid - 1, "nominal_loss": final < paid, "deviation": np.zeros(nw), "start": starts}


def trend_signal(level: pd.Series, dates: pd.DatetimeIndex, months: int = 10) -> np.ndarray:
    """Señal de tendencia de §43 en cada fecha de `dates`: cierre mensual ≥ promedio de los últimos `months` cierres
    mensuales, con el último mes cerrado antes del día previo a la fecha (sin información futura)."""
    m = level.dropna().resample("ME").last()
    sig = (m >= m.rolling(months).mean()) | m.rolling(months).mean().isna()
    look = sig.reindex(sig.index.union(dates - pd.Timedelta(days=1))).ffill()
    return look.reindex(dates - pd.Timedelta(days=1)).fillna(True).to_numpy(bool)


def _simulate_accumulate(prices: np.ndarray, udi: np.ndarray, h: int, w: np.ndarray, amt: float, titles: np.ndarray,
                         base: float, tr: np.ndarray, isr: float, commission: float,
                         pool_index: np.ndarray | None) -> dict:
    """Regla de compra con acumulación (E32f, §36), vectorizada sobre las ventanas."""
    n_q, nb = prices.shape
    k = 2 * h
    starts = np.arange(n_q - k)
    nw = len(starts)
    tr_idx = np.flatnonzero(tr)
    ntr = len(tr_idx)
    w_tr = w[tr]
    rows = np.arange(nw)
    units = np.zeros((nw, nb))
    basis = np.zeros((nw, nb))
    paid = np.zeros(nw)
    pool = np.zeros(nw)
    for j in range(k):
        t = starts + j
        if pool_index is not None and j > 0:
            pool *= pool_index[t] / pool_index[t - 1]
        p = prices[t]
        c = amt * udi[t] / base
        paid += c
        value = units * p
        total = value.sum(1) + pool + c
        d = np.maximum(w * total[:, None] - value, 0.0)          # 1. déficit de cada bloque de deuda
        d[:, tr] = 0.0
        d_eq = np.maximum(w_tr.sum() * total - value[:, tr].sum(1) - pool, 0.0)   # renta variable en conjunto
        ds = d.sum(1) + d_eq
        has = ds > 0
        f_debt = np.where(has[:, None], d / np.where(has, ds, 1.0)[:, None], np.where(tr, 0.0, w))
        f_eq = np.where(has, d_eq / np.where(has, ds, 1.0), w_tr.sum())
        units[:, ~tr] += (f_debt[:, ~tr] * c[:, None]) / p[:, ~tr]
        pool += f_eq * c                                          # 2. saldo acumulado
        ttl = titles[t][:, tr]
        val_tr = units[:, tr] * p[:, tr]
        active = np.ones(nw, bool)
        done = np.zeros((nw, ntr), bool)
        for _ in range(ntr):                                      # 3. mayor déficit primero
            dd = np.where(done, -np.inf, w_tr * total[:, None] - val_tr)
            i = dd.argmax(1)
            di, pi = dd[rows, i], ttl[rows, i]
            afford = np.floor(pool * (1 - commission) / pi)
            active &= (di > 0) & (afford >= 1)                    # 4. sin alcance: se espera
            n = np.where(active, np.minimum(afford, np.maximum(np.ceil(np.maximum(di, 0.0) / pi), 1.0)), 0.0)
            cost = n * pi / (1 - commission)
            pool -= cost
            col = tr_idx[i]
            units[rows, col] += n * pi / p[rows, col]
            basis[rows, col] += cost
            val_tr[rows, i] += n * pi
            done[rows, i] = True
    p_end = prices[starts + k]
    if pool_index is not None:
        pool *= pool_index[starts + k] / pool_index[starts + k - 1]
    value = units * p_end
    gross_tr = value[:, tr] * (1 - commission)
    tax = isr * np.maximum(gross_tr - basis[:, tr], 0.0)
    final = value[:, ~tr].sum(1) + (gross_tr - tax).sum(1) + pool
    real_paid = k * amt * udi[starts + k] / base
    eff = value.copy()
    eff[:, 0] += pool                                             # el saldo cuenta como efectivo
    tot = eff.sum(1, keepdims=True)
    wt = eff / np.where(tot > 0, tot, 1.0)
    return {"real": final / real_paid - 1, "nominal_loss": final < paid, "deviation": np.abs(wt - w).max(1),
            "start": starts, "saldo_final": pool / np.where(tot[:, 0] > 0, tot[:, 0], 1.0)}


def summarize(sim: dict, h: int, n_years: float, mask: np.ndarray | None = None) -> dict:
    """Métricas de las ventanas (todas, o las de `mask`)."""
    m = np.ones(len(sim["real"]), bool) if mask is None else mask
    r = sim["real"][m]
    if not len(r):
        return {"ventanas": 0}
    return {"gana_inflacion": float(np.mean(r >= 0)), "peor_real": float(r.min()), "mediana_real": float(np.median(r)),
            "cuantil_5": float(np.quantile(r, ALPHA)), "cuantil_10": float(np.quantile(r, ALPHA_SENS)),
            "perdida_nominal": float(np.mean(sim["nominal_loss"][m])), "ventanas": int(len(r)),
            "independientes": round(n_years * 12 / h, 1), "desviacion_media": float(np.mean(sim["deviation"][m]))}


def choose(rows: list[dict]) -> dict:
    """Regla de §26: entre los candidatos que nunca perdieron frente a la inflación, el de mayor mediana real; si
    ninguno, el de mayor proporción de ventanas que ganan (empate: mayor mediana)."""
    safe = [r for r in rows if r["peor_real"] >= 0]
    if safe:
        return {**max(safe, key=lambda r: r["mediana_real"]), "siempre_gano": True}
    return {**max(rows, key=lambda r: (r["gana_inflacion"], r["mediana_real"])), "siempre_gano": False}


def kataoka(rows: list[dict], key: str = "cuantil_5") -> dict:
    """Seguridad primero de Kataoka (1963), §28: mayor cuantil inferior del resultado real; empate, mayor mediana;
    si persiste, menor porcentaje en acciones. Valores iguales hasta 1e-6 son empate (aclaración de §28)."""
    return max(rows, key=lambda r: (round(r[key], 6), round(r["mediana_real"], 6), -r["acciones"]))


def cetes_for(h: int) -> str:
    """CETE de plazo más largo que no supera la meta (§28)."""
    return next(t for m, t in CETES_TERM if h >= m)


def direct_weights(h: int, equity: float) -> np.ndarray:
    """Pesos sobre DIRECT: deuda en partes iguales entre CETES y, desde 36 meses, Bonos M y Udibonos a 3 años."""
    n_debt = 3 if h >= DIRECT_BONDS_FROM else 1
    w = np.zeros(len(DIRECT))
    w[:n_debt] = (1 - equity) / n_debt
    w[list(DIRECT_TRADER)] = equity / 2
    return w


def load_direct(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Índices brutos de deuda en Cetesdirecto (CETES de 28 a 364 días, Bono M y Udibono a 3 años) en `index`. Antes
    de que exista el Udibono a 3 años (octubre de 2007) su bloque usa el rendimiento del Bono M a 3 años."""
    from stockcast.data import banxico, market
    names = [t for _, t in CETES_TERM] + ["BONOM3", "UDIBONO3"]
    raw = market.close_matrix(banxico.government_prices(names, refresh=False))
    raw = raw.reindex(raw.index.union(index)).ffill().reindex(index)
    r = raw.pct_change()
    udi = r["UDIBONO3"].where(raw["UDIBONO3"].shift(1).notna(), r["BONOM3"])
    out = raw[[t for _, t in CETES_TERM]].copy()
    out["Bonos M 3 años"] = raw["BONOM3"]
    out["Udibonos 3 años"] = (1 + udi.fillna(0.0)).cumprod()
    return out


def direct_net(direct: pd.DataFrame, equity: pd.DataFrame, h: int, retention: float = RETENTION,
               equity_fund: bool = False) -> pd.DataFrame:
    """Índices netos sobre DIRECT para el plazo `h`: deuda menos la retención; acciones como en `net_index`."""
    debt = pd.DataFrame({"CETES": direct[cetes_for(h)], "Bonos M 3 años": direct["Bonos M 3 años"],
                         "Udibonos 3 años": direct["Udibonos 3 años"]})
    r = debt.pct_change().fillna(0.0) - retention / 252
    re = equity[list(TRADER)].pct_change().fillna(0.0)
    if equity_fund:
        re = re - EQUITY_FUND_COST / 252
    return (1 + pd.concat([r, re], axis=1)).cumprod()[list(DIRECT)]


def load_sic(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Precio en pesos de los ETF de SIC_EXTRA en `index`: cierre ajustado en dólares por el tipo de cambio del mismo
    día (aproximación del precio en el SIC; §34)."""
    from stockcast.data import market
    px = market.close_matrix(market.load_prices(list(SIC_EXTRA.values()) + [FX_TICKER], refresh=False))
    px = px.reindex(px.index.union(index)).ffill().reindex(index)
    return pd.DataFrame({blk: px[t] * px[FX_TICKER] for blk, t in SIC_EXTRA.items()})


def direct_ext_net(direct: pd.DataFrame, equity: pd.DataFrame, sic: pd.DataFrame, h: int) -> pd.DataFrame:
    """Índices netos sobre DIRECT_EXT: los de `direct_net` más los ETF del SIC (sin retención; la comisión y el ISR
    se aplican en la simulación)."""
    base = direct_net(direct, equity, h)
    extra = (1 + sic.pct_change().fillna(0.0)).cumprod()
    return pd.concat([base, extra], axis=1)[list(DIRECT_EXT)]


def load_fix(index: pd.DatetimeIndex) -> pd.Series:
    """Tipo de cambio FIX (pesos por dólar) en `index`, con el último valor disponible (§39)."""
    from stockcast.data import banxico
    return _rate(banxico.fix_rate(refresh=False), index)


def usd_net(direct: pd.DataFrame, equity: pd.DataFrame, fix: pd.Series, h: int) -> pd.DataFrame:
    """Índices sobre DIRECT_USD: los de `direct_net` más el dólar sin rendimiento (el diferencial y el ISR se aplican
    en la simulación)."""
    base = direct_net(direct, equity, h)
    return pd.concat([base, (fix / fix.dropna().iloc[0]).rename(USD)], axis=1)[list(DIRECT_USD)]


def usd_weights(h: int, equity: float, usd: float) -> np.ndarray:
    """Pesos sobre DIRECT_USD: renta variable como en `direct_weights`, dólares `usd` y el resto en deuda (§39)."""
    n_debt = 3 if h >= DIRECT_BONDS_FROM else 1
    w = np.zeros(len(DIRECT_USD))
    w[:n_debt] = (1 - equity - usd) / n_debt
    w[list(DIRECT_TRADER)] = equity / 2
    w[USD_IDX[0]] = usd
    return w


def sleeve_weights(h: int, equity: float, sleeve: str) -> np.ndarray:
    """Pesos sobre DIRECT_EXT: deuda como en `direct_weights` y renta variable en partes iguales entre los
    instrumentos de la canasta (§34)."""
    n_debt = 3 if h >= DIRECT_BONDS_FROM else 1
    w = np.zeros(len(DIRECT_EXT))
    w[:n_debt] = (1 - equity) / n_debt
    members = SLEEVES[sleeve]
    for b in members:
        w[DIRECT_EXT.index(b)] = equity / len(members)
    return w


def class_of(h: int) -> str:
    return next(c for c, hs in CLASSES.items() if h in hs)


def horizon_for(months: float) -> int | None:
    """Plazo evaluado inmediato inferior (o igual) al del usuario."""
    ok = [h for h in HORIZONS if h <= months]
    return ok[-1] if ok else None


# Recomendación del panel («Mi cartera», modo por plazo; E32, PREREGISTRO §28–§29)
CUSTODY_OPTIONS = ("Sin confirmar (escenario más desfavorable)", "Con cobro", "Sin cobro")
RESERVE = "Reserva para la primera compra en BBVA Trader"


def load_exp(exp: str = "E32") -> dict | None:
    """Resultado guardado de E32 o E32c (artifacts/cartera_total/research_<exp>.json) o None."""
    import json
    from stockcast import pipeline
    f = pipeline.artifacts_dir(MARKET) / f"research_{exp}.json"
    return json.loads(f.read_text()) if f.exists() else None


OPTION_NAMES = {"A": "Opción A · deuda en Cetesdirecto y renta variable en BBVA",
                "B": "Opción B · todos los instrumentos en BBVA (fondos de deuda de BBVA)",
                "C": "Cetesdirecto y la plataforma de renta variable elegida",
                "D": "Sólo Cetesdirecto (deuda gubernamental, sin intermediario)"}
OPTION_EXP = {"A": "E32", "B": "E32c", "C": "E32d", "D": "E32d"}
PUBLIC_OPTIONS = ("C", "D")      # versión publicada: Cetesdirecto y la plataforma configurable (§32, §38)
NOMINAL_DEBT = {"CETES": 10.0, "Bono M": 100.0, "Udibono": 100.0}   # valor nominal por título (Udibono: en UDIS)


def option_spec(option: str) -> dict:
    """Bloques, posiciones de BBVA Trader y pesos de cada opción (A: E32b; B: E32c)."""
    if option == "B":
        return {"blocks": BLOCKS, "trader": TRADER_IDX, "weights": weights}
    return {"blocks": DIRECT, "trader": DIRECT_TRADER, "weights": direct_weights}


def instruments(h: int, vehicle: str | None, option: str = "A") -> list[str]:
    """Nombre de cada bloque de la opción para el plazo `h` y el vehículo de acciones."""
    fund = vehicle == "fondos de renta variable"
    equity = ["Fondo de renta variable de BBVA, acciones de México" if fund else "NAFTRAC (BBVA Trader)",
              "Fondo de renta variable de BBVA, acciones de EE. UU." if fund else "IVVPESO (BBVA Trader)"]
    if option in ("C", "D"):
        equity = ["NAFTRAC (GBM+)", "IVVPESO (GBM+)"]
    if option == "B":
        return ["Fondo de liquidez de BBVA (" + ("GUB C" if h < 3 else "LIQ B") + ")",
                "Fondo de deuda de plazo de BBVA (PZO B)", "Fondo de Udibonos de BBVA (UDI C)",
                "Fondo de deuda de largo plazo de BBVA (GLP C)"] + equity
    return [f"{cetes_for(h).replace('CETES', 'CETES a ')} días (Cetesdirecto)", "Bono M a 3 años (Cetesdirecto)",
            "Udibono a 3 años (Cetesdirecto)"] + equity


def recommend(src: dict, months: int, amount: float, custody: str, option: str = "A") -> dict:
    """Combinación de E32b (opción A) o E32c (opción B) para el plazo y la aportación quincenal (monto de la malla
    inmediato inferior; el menor si la aportación está por debajo). `src` contiene «montos» (resultado del
    experimento o la opción del plan publicable). Con custodia desconocida o confirmada se usa la elección maximin;
    sin custodia, la elección sin ese cobro."""
    h = horizon_for(months) or HORIZONS[0]
    m = src["montos"][str(h)]
    grid = sorted(int(a) for a in m["malla"])
    a = max([g for g in grid if g <= amount] or [grid[0]])
    free = custody == CUSTODY_OPTIONS[2]
    cell = m["malla"][str(a)]
    if option == "D":            # E32d: alternativa de sólo deuda en Cetesdirecto
        c, minimum = cell["solo_deuda"], m.get("monto_minimo_solo_deuda")
    elif option == "C":          # E32d: Cetesdirecto y GBM+, sin custodia
        c, minimum = cell["eleccion"], m.get("monto_minimo")
    else:
        c = cell["si_no_hay_custodia" if free else "eleccion"]
        minimum = m["monto_minimo_sin_custodia" if free else "monto_minimo"]
    vehicle = c["vehiculo"] if c["acciones"] > 0 else None
    return {"plazo": h, "clase": class_of(h), "monto_malla": a, "tope_malla": a == grid[-1] and amount > a,
            "eleccion": c, "vehiculo": vehicle, "opcion": option,
            "pesos": option_spec(option)["weights"](h, c["acciones"]), "instrumentos": instruments(h, vehicle, option),
            "monto_minimo": minimum}


# Plataforma de renta variable configurable (§38): costos capturados por el usuario. Los valores iniciales son de
# ejemplo; coinciden con la tarifa máxima publicada por GBM+ (§32), la única plataforma de renta variable con costos
# confirmados en documentos oficiales en este proyecto.
IVA = 0.16                        # art. 1 de la Ley del IVA
PLATFORM_EXAMPLE = {"nombre": "Plataforma de ejemplo", "comision": 0.25, "iva_incluido": False,
                    "comision_minima": 0.0, "cuota_mensual": 0.0, "orden_minima": 0.0, "primera_compra": 0.0,
                    "fracciones": False}


def platform_costs(spec: dict) -> dict:
    """Parámetros de `simulate` para la plataforma `spec` (campos de PLATFORM_EXAMPLE): comisión porcentual y montos
    con IVA (se suma 16% si la plataforma los expresa sin IVA)."""
    f = 1.0 if spec.get("iva_incluido") else 1.0 + IVA
    return {"commission": float(spec["comision"]) / 100 * f, "min_fee": float(spec["comision_minima"]) * f,
            "monthly_fee": float(spec["cuota_mensual"]) * f, "min_order": float(spec["orden_minima"]),
            "first": float(spec["primera_compra"]), "fractions": bool(spec["fracciones"])}


def platform_inputs() -> dict:
    """Insumos de la recomendación en vivo (§38): índices netos sobre DIRECT por plazo, UDI y precio por título."""
    inp = load_inputs()
    gross = inp["gross"]
    direct = load_direct(gross.index)
    q = quincenas(gross.index)
    titles = np.zeros((len(q), len(DIRECT)))
    titles[:, list(DIRECT_TRADER)] = inp["titles"].loc[q].to_numpy()
    return {"px": {h: direct_net(direct, gross, h).loc[q].to_numpy() for h in HORIZONS},
            "udi": inp["udi"].loc[q].to_numpy(), "today": float(inp["udi"].iloc[-1]), "years": len(q) / 24,
            "titles": titles, "inicio": str(q[0].date()), "fin": str(gross.index[-1].date())}


def platform_names(h: int, name: str) -> list[str]:
    """Instrumentos de la opción con plataforma configurable: deuda en Cetesdirecto y renta variable en `name`."""
    return instruments(h, None, "D")[:3] + [f"{EQUITY_NAME[b]} ({name})" for b in TRADER]


def recommend_platform(S: dict, months: int, amount: float, spec: dict, debt_only: bool = False) -> dict:
    """Recomendación en vivo (§38): elección de Kataoka entre 0 y 100% de renta variable para el plazo y la
    aportación exacta, con los costos de la plataforma `spec`; con `debt_only`, sólo Cetesdirecto. Con los valores
    de GBM+ reproduce E32d en cada celda de su malla."""
    h = horizon_for(months) or HORIZONS[0]
    costs = platform_costs(spec)
    rows = []
    for e in ((0.0,) if debt_only else EQUITY_SHARES):
        sim = simulate(S["px"][h], S["udi"], h, direct_weights(h, e), amount=amount, titles=S["titles"],
                       udi_today=S["today"], trader=DIRECT_TRADER, custody=False, **costs)
        rows.append({"acciones": e, "vehiculo": spec["nombre"], **summarize(sim, h, S["years"])})
    c = kataoka(rows)
    return {"plazo": h, "clase": class_of(h), "monto_malla": amount, "tope_malla": False, "eleccion": c,
            "vehiculo": spec["nombre"] if c["acciones"] > 0 else None, "opcion": "D" if debt_only else "C",
            "pesos": direct_weights(h, c["acciones"]), "instrumentos": platform_names(h, spec["nombre"]),
            "monto_minimo": None, "solo_deuda": rows[0]}


# Archivo de «Mi cartera»: aportación, metas, plataforma y tenencias, guardado en el dispositivo del usuario
CARTERA_FORMAT = "stockcast-mi-cartera"
PF_RANGES = {"comision": (0.0, 5.0), "comision_minima": (0.0, 10_000.0), "cuota_mensual": (0.0, 10_000.0),
             "orden_minima": (0.0, 100_000.0), "primera_compra": (0.0, 1_000_000.0)}


def instrument_family(name: str) -> str:
    """Instrumento sin plataforma ni plazo del CETE, para reconocer una tenencia guardada aunque cambien el nombre de
    la plataforma o el horizonte de la meta."""
    if name.startswith("CETES"):
        return "CETES"
    if name.startswith("Reserva"):
        return "Reserva"
    return name.split(" (")[0]


def cartera_file(total: float, option: str, metas: dict, platform: dict | None, holdings: list[dict],
                 saved_at: str) -> dict:
    """Contenido del archivo de la cartera (JSON)."""
    return {"formato": CARTERA_FORMAT, "version": 1, "guardado": saved_at, "aportacion": float(total),
            "opcion": option, "metas": metas, "plataforma": platform,
            "tenencias": [{"Meta": str(h["Meta"]), "Instrumento": str(h["Instrumento"]),
                           "Monto actual": float(h["Monto actual"])} for h in holdings]}


def parse_cartera(raw: bytes, name: str, options: list[str]) -> tuple[dict, dict, list[str]]:
    """Lee el archivo de la cartera (JSON de este panel) o el registro anterior (CSV con Meta, Instrumento y Monto
    actual). Devuelve los valores de los controles del panel (claves de st.session_state), las tenencias por
    (meta, familia de instrumento) y las notas sobre los valores omitidos por estar fuera de rango."""
    import io
    import json
    state, hold, notes = {}, {}, []
    if name.lower().endswith(".csv"):
        prev = pd.read_csv(io.BytesIO(raw))
        if not {"Meta", "Instrumento", "Monto actual"} <= set(prev.columns):
            return {}, {}, ["El archivo CSV no contiene las columnas Meta, Instrumento y Monto actual."]
        rows = prev.to_dict("records")
    else:
        d = json.loads(raw.decode("utf-8"))
        if not isinstance(d, dict) or d.get("formato") != CARTERA_FORMAT:
            return {}, {}, ["El archivo no corresponde a una cartera guardada en este panel."]
        num = (lambda v, lo, hi: isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi)
        skipped = []
        a = d.get("aportacion")
        if num(a, 100.0, 1_000_000.0):
            state["meta_total"] = float(a)
        elif a is not None:
            skipped.append("aportación")
        if d.get("opcion") in options:
            state["meta_opt"] = d["opcion"]
        elif d.get("opcion") is not None:
            skipped.append("opción de inversión (no disponible en esta versión)")
        for cls, m in (d.get("metas") or {}).items():
            if cls not in CLASSES or not isinstance(m, dict):
                continue
            if m.get("horizonte") in CLASSES[cls]:
                state[f"meta_h_{cls}"] = int(m["horizonte"])
            else:
                skipped.append(f"horizonte de la meta de {cls} plazo")
            if num(m.get("porcentaje"), 0.0, 100.0):
                state[f"meta_s_{cls}"] = float(m["porcentaje"])
            else:
                skipped.append(f"porcentaje de la meta de {cls} plazo")
        pf = d.get("plataforma")
        if isinstance(pf, dict):
            if isinstance(pf.get("nombre"), str):
                state["pf_nombre"] = pf["nombre"][:40]
            for k in ("iva_incluido", "fracciones"):
                if isinstance(pf.get(k), bool):
                    state[f"pf_{k}"] = pf[k]
            for k, (lo, hi) in PF_RANGES.items():
                if num(pf.get(k), lo, hi):
                    state[f"pf_{k}"] = float(pf[k])
                elif k in pf:
                    skipped.append(f"costo «{k}» de la plataforma")
        rows = d.get("tenencias") or []
        if skipped:
            notes.append("Se omitieron valores fuera de rango o no disponibles: " + "; ".join(skipped) + ".")
    bad = 0
    for r in rows:
        try:
            v = float(r["Monto actual"])
            key = (str(r["Meta"]), instrument_family(str(r["Instrumento"])))
        except (KeyError, TypeError, ValueError):
            bad += 1
            continue
        if np.isfinite(v) and v >= 0:
            hold[key] = hold.get(key, 0.0) + v
        else:
            bad += 1
    if bad:
        notes.append("Se omitió 1 tenencia sin monto válido." if bad == 1 else
                     f"Se omitieron {bad} tenencias sin monto válido.")
    return state, hold, notes


def unit_prices(names: list[str], udi: float, closes: dict[str, float]) -> np.ndarray:
    """Precio por título de cada instrumento: deuda al valor nominal (CETE 10 pesos, Bono M 100 pesos, Udibono
    100 UDIS; guía de cetesdirecto) y ETF al último cierre (`closes`, por nombre de instrumento)."""
    out = []
    for n in names:
        debt = next((k for k in NOMINAL_DEBT if n.startswith(k)), None)
        if debt:
            out.append(NOMINAL_DEBT[debt] * (udi if debt == "Udibono" else 1.0))
        else:
            out.append(float(closes.get(n, np.nan)))
    return np.array(out)


def whole_titles(alloc: np.ndarray, unit: np.ndarray, commission: np.ndarray, min_fee: np.ndarray | float = 0.0,
                 fractions: np.ndarray | bool = False) -> dict:
    """Compra en títulos completos: cada instrumento compra los títulos que alcanza (con su comisión y, en su caso,
    la comisión mínima por operación, `min_fee`); lo que no alcanza un título pasa a CETES (primer instrumento) y el
    resto menor a un CETE queda sin invertir. Con `fractions` (por instrumento), la compra admite fracciones."""
    alloc = np.asarray(alloc, float)
    commission = np.broadcast_to(np.asarray(commission, float), alloc.shape)
    mf = np.broadcast_to(np.asarray(min_fee, float), alloc.shape)
    frac = np.broadcast_to(np.asarray(fractions, bool), alloc.shape)
    ok = np.isfinite(unit) & (unit > 0)
    safe = np.where(ok, unit, 1.0)
    raw = np.maximum(np.minimum(alloc / (safe * (1 + commission)), (alloc - mf) / safe), 0.0)
    n = np.where(ok, np.where(frac, raw, np.floor(raw + 1e-9)), 0.0)
    fee = np.where(n > 0, np.maximum(n * safe * commission, mf), 0.0)
    cost = n * safe + fee
    rest = float(alloc.sum() - cost.sum())
    extra = np.floor(rest / unit[0] + 1e-9)
    n[0] += extra
    cost[0] += extra * unit[0]
    return {"titulos": n, "monto": n * safe, "comision": fee, "sin_invertir": rest - extra * unit[0]}


def _deficit_alloc(contribution: float, holdings: np.ndarray, w: np.ndarray, exempt: tuple = (),
                   minimums: dict | None = None) -> np.ndarray:
    """Regla de la simulación: la aportación va a los bloques por debajo de su peso objetivo, en proporción a su
    faltante; órdenes menores a 100 pesos pasan al primer bloque (CETES o fondo de liquidez), salvo en `exempt`
    (plataformas sin orden mínima, como GBM+, que compran títulos completos). `minimums` (bloque → monto) sustituye
    ese mínimo en los bloques indicados (orden mínima de la plataforma configurable, §38)."""
    total = holdings.sum() + contribution
    deficit = np.maximum(w * total - holdings, 0.0)
    alloc = deficit / deficit.sum() * contribution if deficit.sum() > 0 else w * contribution
    idx = np.arange(len(w))
    floor = np.where(np.isin(idx, list(exempt)), 0.0, MIN_ORDER)
    for i, m in (minimums or {}).items():
        floor[i] = m
    small = (alloc < floor) & (idx > 0)
    alloc[0] += alloc[small].sum()
    alloc[small] = 0.0
    return alloc


def plan_quincena(buckets: list[dict], reserve: float = 0.0, started: bool = False, first: float = FIRST_TRADER,
                  platform: str = "BBVA Trader", reserve_place: str = "BBVA (cuenta o fondo de liquidez)") -> dict:
    """Compra de la quincena para varias metas que comparten una cuenta de BBVA Trader (o de la plataforma
    configurable, `platform`, con su primera compra mínima `first`; §38).

    buckets: dicts con «aportacion», «tenencias» (montos actuales por bloque), «pesos», «trader» (posiciones de BBVA
    Trader) y «usa_trader»; opcionales «sin_minimo» y «minimos» (véase _deficit_alloc). Mientras la cuenta no tenga
    la primera compra (`started`), la parte de acciones de todas las metas se aparta (`a_reserva`, en
    `reserve_place`) hasta sumar `first`; entonces se compra con la reserva más la parte de la quincena, repartido
    entre metas en proporción a su parte de acciones."""
    allocs = [_deficit_alloc(b["aportacion"], np.asarray(b["tenencias"], float) + 0.0, np.asarray(b["pesos"]),
                             tuple(b.get("sin_minimo", ())), b.get("minimos")) for b in buckets]
    tr_parts = [a[list(b["trader"])].sum() if b["usa_trader"] else 0.0 for a, b in zip(allocs, buckets)]
    new_reserve, used, set_aside, note = reserve, 0.0, 0.0, ""
    if any(b["usa_trader"] for b in buckets) and not started:
        pot = reserve + sum(tr_parts)
        if pot < first:
            for a, b in zip(allocs, buckets):
                if b["usa_trader"]:
                    a[list(b["trader"])] = 0.0
            new_reserve, set_aside = pot, sum(tr_parts)
            note = (f"La parte de renta variable ({set_aside:,.0f} pesos) se reserva en {reserve_place} hasta reunir la "
                    f"primera compra de {first:,.0f} pesos en {platform}; reserva acumulada: {pot:,.0f} pesos.")
        elif sum(tr_parts) > 0:
            for a, b, t in zip(allocs, buckets, tr_parts):
                if b["usa_trader"] and t > 0:
                    idx = list(b["trader"])
                    a[idx] *= (t + reserve * t / sum(tr_parts)) / t
            new_reserve, used = 0.0, reserve
            note = (f"Primera compra en {platform}: se usan los {reserve:,.0f} pesos de la reserva más la parte de "
                    "renta variable de esta quincena.")
    return {"compras": allocs, "reserva": new_reserve, "reserva_usada": used, "a_reserva": set_aside, "nota": note}


def allocate(contribution: float, holdings: np.ndarray, w: np.ndarray, trader: bool, reserve: float = 0.0,
             trader_idx: tuple[int, ...] = DIRECT_TRADER) -> dict:
    """Compra de la quincena para una sola meta (véase plan_quincena)."""
    holdings = np.asarray(holdings, float)
    out = plan_quincena([{"aportacion": contribution, "tenencias": holdings, "pesos": w, "trader": trader_idx,
                          "usa_trader": trader}], reserve, started=bool(holdings[list(trader_idx)].sum() > 0))
    return {"compra": out["compras"][0], "reserva": out["reserva"], "reserva_usada": out["reserva_usada"],
            "a_reserva": out["a_reserva"], "nota": out["nota"]}
