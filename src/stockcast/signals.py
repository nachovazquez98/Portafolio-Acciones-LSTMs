"""Señales COMPRA / VENTA EN CORTO / NEUTRAL y órdenes para un intermediario.

La señal es *relativa* (ordenamiento entre emisoras en una misma fecha), no absoluta: la validación muestra
capacidad de ordenamiento (IC > 0), no de pronóstico del nivel de precio. La cartera es larga en el quintil
superior y corta en el inferior, que es la construcción evaluada en la simulación long-short.

Órdenes: `stockcast orders` genera un CSV. Con `--submit` se envían a Alpaca (acciones de EE. UU.; cuenta de
simulación gratuita, sin capital real). Ninguna orden se envía sin esa opción explícita.
"""
from __future__ import annotations

import logging
import os

import numpy as np
import pandas as pd
import requests


log = logging.getLogger(__name__)
ALPACA_PAPER = "https://paper-api.alpaca.markets"


def prob_up_vec(qvals: np.ndarray, quantiles: list[float]) -> np.ndarray:
    """P(retorno > 0) por interpolación lineal de la función de distribución entre cuantiles. qvals: (n, len(quantiles))."""
    qs = np.asarray(quantiles, dtype=float)
    x = np.sort(np.asarray(qvals, dtype=float), axis=1)
    cdf0 = np.full(len(x), np.nan)
    cdf0[0 <= x[:, 0]] = qs[0] / 2                      # 0 por debajo del cuantil inferior
    cdf0[0 > x[:, -1]] = 1 - (1 - qs[-1]) / 2            # 0 por encima del cuantil superior
    for i in range(len(qs) - 1):
        lo, hi = x[:, i], x[:, i + 1]
        m = np.isnan(cdf0) & (lo <= 0) & (0 < hi)
        cdf0[m] = qs[i] + (qs[i + 1] - qs[i]) * (0 - lo[m]) / (hi[m] - lo[m])
    return 1 - np.nan_to_num(cdf0, nan=0.5)


def add_signals(fc: pd.DataFrame, quantiles: list[float], quantile_cut: float = 0.2,
                long_only: bool = False) -> pd.DataFrame:
    fc = fc.copy()
    fc["prob_up"] = prob_up_vec(fc[[f"ret_q{q}" for q in quantiles]].to_numpy(), quantiles)
    pct = fc.groupby("horizon")["ret_q0.5"].rank(pct=True)
    fc["rank_pct"] = pct
    fc["signal"] = np.select([pct > 1 - quantile_cut, pct <= quantile_cut], ["COMPRA", "VENTA EN CORTO"], "NEUTRAL")
    if long_only:  # p. ej., CETES: sólo posiciones largas, sin venta en corto
        fc.loc[fc["signal"] == "VENTA EN CORTO", "signal"] = "NEUTRAL"
    if "evidence" in fc:  # horizonte sin evidencia fuera de muestra -> sin señal
        fc.loc[fc["evidence"] == "ninguna", "signal"] = "SIN SEÑAL"
    elif "validated" in fc:
        fc.loc[~fc["validated"].astype(bool), "signal"] = "SIN SEÑAL"
    from stockcast.data.universe import exchange_of
    ex = fc["ticker"].map(exchange_of)
    fc["exchange"], fc["country"] = ex.str[0], ex.str[1]
    return fc


def build_orders(market_key: str, capital: float, horizon: int, top_k: int, allow_short: bool = True) -> pd.DataFrame:
    from stockcast import pipeline  # evita una importación circular
    fc = pd.read_parquet(pipeline.artifacts_dir(market_key) / "forecasts.parquet")
    f = fc[fc["horizon"] == horizon].sort_values("ret_q0.5")
    ev = f["evidence"].iloc[0] if "evidence" in f and len(f) else ("fuerte" if f.get("validated", pd.Series([True])).any() else "ninguna")
    from stockcast import experiments
    status = experiments.get(market_key)["status"]
    if status != "activo":
        raise SystemExit(f"'{market_key}' está en estado «{experiments.STATUS_LABEL.get(status, status)}»: los pronósticos "
                         "son informativos y no se generan órdenes hasta que la evidencia se sostenga (3 de 4 semanas).")
    if ev == "ninguna":
        raise SystemExit(f"El horizonte de {horizon} días de '{market_key}' carece de evidencia: "
                         "no se generan órdenes. Véase `stockcast compare`.")
    if ev == "moderada":
        log.warning("Evidencia moderada en %s a %d días: ordenamiento superior al azar, pero la rentabilidad no "
                    "supera la corrección por pruebas múltiples. Se recomienda exposición reducida o simulación.", market_key, horizon)
    # banda de no operación (backtest.construction = "banda"): se conservan las posiciones de la orden anterior
    # mientras sigan entre las top_k + banda, para reducir la rotación con la misma regla validada en la simulación
    from stockcast.evaluation import band_of
    band = band_of(top_k) or 0
    prev_path = pipeline.artifacts_dir(market_key) / f"orders_h{horizon}.csv"
    prev = pd.read_csv(prev_path) if band and prev_path.exists() else pd.DataFrame(columns=["ticker", "side"])
    ranked = list(f["ticker"])[::-1]                          # mejor primero
    pos = {t: i for i, t in enumerate(ranked)}

    def leg(side, order):
        held = [t for t in prev.loc[prev["side"] == side, "ticker"] if t in pos and
                (pos[t] < top_k + band if side == "buy" else pos[t] >= len(ranked) - top_k - band)]
        chosen = held + [t for t in order if t not in held][:top_k - len(held)]
        return f[f["ticker"].isin(chosen)]

    legs = [("buy", leg("buy", ranked))]
    if allow_short:
        legs.append(("sell_short", leg("sell_short", ranked[::-1])))
    notional = capital / (len(legs) * top_k)
    rows = []
    for side, df in legs:
        for _, r in df.iterrows():
            rows.append({"ticker": r["ticker"], "side": side, "notional": round(notional, 2),
                         # los criptoactivos admiten fracciones; las acciones, unidades enteras
                         "qty": round(notional / r["close"], 6) if r["ticker"].endswith("-USD")
                         else int(notional // r["close"]), "last_close": r["close"],
                         "expected_ret": r["ret_q0.5"], "p10": r["ret_q0.1"], "p90": r["ret_q0.9"],
                         "hold_until": r["target_date"]})
    return pd.DataFrame(rows)


def _alpaca(method: str, path: str, **kw):
    key, secret = os.environ.get("ALPACA_API_KEY"), os.environ.get("ALPACA_SECRET_KEY")
    if not key or not secret:
        raise RuntimeError("Se requieren ALPACA_API_KEY y ALPACA_SECRET_KEY (cuenta de simulación gratuita en alpaca.markets)")
    base = os.environ.get("ALPACA_BASE_URL", ALPACA_PAPER)
    r = requests.request(method, base + path, timeout=30,
                         headers={"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}, **kw)
    r.raise_for_status()
    return r.json()


def submit_alpaca(orders: pd.DataFrame) -> pd.DataFrame:
    """Envía órdenes a Alpaca (simulación por defecto). Verifica que el activo sea negociable y admita venta en corto."""
    results = []
    for _, o in orders.iterrows():
        sym = o["ticker"]
        status = ""
        try:
            asset = _alpaca("GET", f"/v2/assets/{sym}")
            if not asset.get("tradable"):
                status = "no operable en Alpaca"
            elif o["side"] == "sell_short" and not (asset.get("shortable") and asset.get("easy_to_borrow")):
                status = "no disponible para venta en corto"
            elif o["qty"] <= 0:
                status = "cantidad 0 (capital insuficiente)"
            else:
                side = "buy" if o["side"] == "buy" else "sell"
                res = _alpaca("POST", "/v2/orders", json={"symbol": sym, "qty": str(o["qty"]), "side": side,
                                                          "type": "market", "time_in_force": "day"})
                status = f"enviada ({res.get('id', '')[:8]})"
        except requests.HTTPError as e:
            status = f"error: {e.response.status_code} {e.response.text[:80]}"
        results.append(status)
        log.info("%s %s x%s -> %s", o["side"], sym, o["qty"], status)
    return orders.assign(status=results)


def orders_cli(market_key: str, capital: float, horizon: int, top_k: int, no_short: bool, submit: bool) -> pd.DataFrame:
    from stockcast import config, pipeline
    # mercados operados desde México: sin venta en corto (no verificada como disponible para personas físicas)
    orders = build_orders(market_key, capital, horizon, top_k,
                          allow_short=not (no_short or config.market(market_key).long_only))
    out = pipeline.artifacts_dir(market_key) / f"orders_h{horizon}.csv"
    orders.to_csv(out, index=False)
    log.info("Órdenes almacenadas en %s", out)
    if submit:
        us_only = orders[~orders["ticker"].str.contains(r"\.|-USD|\^", regex=True)]
        if len(us_only) < len(orders):
            log.warning("Alpaca sólo opera acciones de EE. UU.; se omiten %d órdenes", len(orders) - len(us_only))
        orders = submit_alpaca(us_only)
    return orders
