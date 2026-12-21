"""Rebalanceo de la cartera del usuario hacia una cartera objetivo (E20; docs/PREREGISTRO.md §5).

  stockcast rebalance --cartera mi_cartera.csv --esquema "paridad de riesgo"

Entrada: archivo CSV con las columnas `activo` (clave del universo de `cartera_mx`, p. ej., CETES28, BONOM10,
FUNO11.MX, SPY, o cualquier acción de la BMV con sufijo .MX) y `monto` (valor actual en pesos). Opcional:
`efectivo` como activo para el saldo disponible.

Procedimiento:
1. Pesos actuales por activo. Las acciones de la BMV fuera del universo se agrupan en la clase «Acciones México» y
   su valor se descuenta del objetivo de NAFTRAC (misma clase); los activos sin clase conocida se mantienen y no
   participan en el rebalanceo.
2. Pesos objetivo: composición vigente de la cartera elegida (artifacts/cartera_mx/allocation_current.parquet).
3. Banda de tolerancia: sólo se opera un activo si su peso difiere del objetivo en más de `banda` (2 puntos
   porcentuales; Donohue y Yip, 2003; Masters, 2003). El saldo neto de las operaciones se compensa con CETES 28.
4. Costo estimado sobre el monto operado: el de la clase de activo (deuda en Cetesdirecto) o el del mercado
   (BMV y SIC: comisión de la plataforma con IVA más diferencial).
5. Plataforma (PREREGISTRO §22): BBVA, por monto en pesos, para ETF, acciones y FIBRAs; Cetesdirecto para la deuda
   gubernamental (desde 100 pesos).

Cartera simplificada (`k` instrumentos por clase; E25 a E29): objetivos de artifacts/cartera_total/
allocation_simplified.parquet y operaciones en títulos (fracciones de título en BBVA; múltiplos del valor nominal en
la deuda).

Resultado informativo: no envía órdenes.
"""
from __future__ import annotations

import pandas as pd

import numpy as np

from stockcast import config, pipeline, simplified

MARKET = "cartera_total"   # todos los instrumentos comprables (E24)
SAFE = "CETES28"
MX_CLASS = "Acciones México"


def simplified_targets(scheme: str, k: int, market_key: str = MARKET) -> pd.DataFrame:
    """Cartera simplificada vigente (ticker, peso, clase, precio, sic) con k instrumentos por clase."""
    f = pipeline.artifacts_dir(market_key) / "allocation_simplified.parquet"
    if not f.exists():
        raise FileNotFoundError(f"Sin cartera simplificada vigente: ejecutar `stockcast run --market {market_key}`")
    cur = pd.read_parquet(f)
    t = cur[(cur["cartera"] == scheme) & (cur["k"] == k)]
    if t.empty:
        raise ValueError(f"Cartera simplificada desconocida: {scheme}, k = {k}. Opciones: "
                         f"{sorted(cur['cartera'].unique())}, k = {sorted(cur['k'].unique())}")
    return t.set_index("ticker")


def targets(scheme: str, horizon: int = 21, market_key: str = MARKET, k: int | None = None) -> pd.Series:
    if k:
        return simplified_targets(scheme, k, market_key)["peso"]
    f = pipeline.artifacts_dir(market_key) / "allocation_current.parquet"
    if not f.exists():
        raise FileNotFoundError(f"Sin composición vigente: ejecutar `stockcast run --market {market_key}`")
    cur = pd.read_parquet(f)
    hs = sorted(cur["horizon"].unique())
    h = horizon if horizon in hs else hs[-1]
    t = cur[(cur["cartera"] == scheme) & (cur["horizon"] == h)].set_index("ticker")["peso"]
    if t.empty:
        raise ValueError(f"Cartera desconocida: {scheme}. Opciones: {sorted(cur['cartera'].unique())}")
    return t


def bbva_funds() -> dict:
    """Fondos de BBVA con su desglose por clase de activo (config/bbva_fondos.yaml, transcrito de sus fichas PDF)."""
    import yaml
    f = config.ROOT / "config" / "bbva_fondos.yaml"
    return yaml.safe_load(f.read_text(encoding="utf-8")).get("fondos", {}) if f.exists() else {}


def plan(holdings: pd.DataFrame, scheme: str = "paridad de riesgo", band: float = 0.02, horizon: int = 21,
         market_key: str = MARKET, k: int | None = None, target: pd.DataFrame | None = None,
         label: str | None = None) -> tuple[pd.DataFrame, dict]:
    """Operaciones para llevar `holdings` (activo, monto) a la cartera `scheme`. Devuelve (tabla, resumen).

    Las tenencias fuera del universo se conservan y cuentan dentro de su clase: acciones de la BMV en «Acciones
    México» y fondos de BBVA según su desglose por clase. Su valor se descuenta del objetivo de los instrumentos del
    universo de esa clase; la exposición sin clase equivalente (p. ej., retorno absoluto) reduce proporcionalmente
    todos los objetivos."""
    m = config.market(market_key)
    funds = bbva_funds()
    h = holdings.copy()
    h["activo"] = h["activo"].astype(str).str.strip()
    h.loc[h["activo"].str.lower() == "efectivo", "activo"] = SAFE      # saldo disponible: se trata como CETES 28
    h = h.groupby("activo", as_index=False)["monto"].sum()
    universe = set(m.tickers)
    h["clase"] = h["activo"].map(m.sectors)
    is_fund = h["activo"].isin(funds.keys())
    other_mx = h["clase"].isna() & h["activo"].str.endswith(".MX") & ~is_fund
    h.loc[other_mx, "clase"] = MX_CLASS
    h.loc[is_fund, "clase"] = "Fondo BBVA"
    fixed = h[h["clase"].isna()]                                          # sin clase: se mantienen
    h = h[h["clase"].notna()]
    total = float(h["monto"].sum())
    if total <= 0:
        raise ValueError("La cartera no tiene valor en activos del universo")
    w_tgt = target["peso"] if target is not None else targets(scheme, horizon, market_key, k)
    # exposición que se conserva, por clase: acciones individuales de la BMV y desglose de los fondos de BBVA
    expo: dict[str, float] = {}
    for _, r in h[other_mx.reindex(h.index, fill_value=False)].iterrows():
        expo[MX_CLASS] = expo.get(MX_CLASS, 0.0) + r["monto"]
    for _, r in h[h["clase"] == "Fondo BBVA"].iterrows():
        for cls, share in funds[r["activo"]]["clases"].items():
            expo[cls] = expo.get(cls, 0.0) + r["monto"] * share
    classes = {m.sectors.get(a) for a in w_tgt.index}
    out_share = sum(v for c, v in expo.items() if c not in classes) / total     # sin equivalente en el universo
    scale = max(1.0 - out_share, 0.0)
    class_tgt = w_tgt.groupby(w_tgt.index.map(lambda a: m.sectors.get(a))).sum()
    rows = []
    assets = sorted(universe | set(h["activo"]))
    cur = h.set_index("activo")["monto"]
    for a in assets:
        value = float(cur.get(a, 0.0))
        if a in universe:
            c = m.sectors.get(a)
            tc = float(class_tgt.get(c, 0.0)) * scale
            target_w = float(w_tgt.get(a, 0.0)) * scale
            if tc > 0 and c in expo:   # la exposición conservada cubre parte del objetivo de la clase
                target_w *= max(1.0 - expo[c] / total / tc, 0.0)
            clase = c
        else:
            target_w = value / total                                        # acción o fondo: se conserva
            clase = "Fondo BBVA" if a in funds else MX_CLASS
        if value == 0 and target_w == 0:
            continue
        rows.append({"activo": a, "clase": clase, "monto_actual": value,
                     "peso_actual": value / total, "peso_objetivo": target_w})
    t = pd.DataFrame(rows)
    t["diferencia"] = t["peso_objetivo"] - t["peso_actual"]
    trade = t["diferencia"].abs() > band
    t["monto_operacion"] = (t["diferencia"] * total).where(trade, 0.0)
    # el saldo neto de las operaciones se compensa con CETES 28 (liquidez en Cetesdirecto)
    net = float(t["monto_operacion"].sum())
    if SAFE not in set(t["activo"]):
        t = pd.concat([t, pd.DataFrame([{"activo": SAFE, "clase": m.sectors.get(SAFE, "CETES"), "monto_actual": 0.0,
                                         "peso_actual": 0.0, "peso_objetivo": float(w_tgt.get(SAFE, 0.0)),
                                         "diferencia": 0.0, "monto_operacion": 0.0}])], ignore_index=True)
    t.loc[t["activo"] == SAFE, "monto_operacion"] -= net
    t["operacion"] = t["monto_operacion"].map(lambda x: "Comprar" if x > 1e-6 else "Vender" if x < -1e-6 else "Mantener")
    t["monto_final"] = t["monto_actual"] + t["monto_operacion"]
    t["peso_final"] = t["monto_final"] / total
    sic = set(m.fx_convert)
    if target is not None or k:
        px = target["precio"] if target is not None else simplified_targets(scheme, k, market_key)["precio"]
        t = _units(t, px, total, sic)
    t["costo_estimado"] = t["monto_operacion"].abs() * t["clase"].map(
        lambda c: m.cost_bps_by_class.get(c, m.cost_bps or 0) / 1e4)
    t["donde_comprar"] = [simplified.platform(a, c, total, sic) if a in universe else
                          m.venue.get(c, m.venue.get("todos", "")) for a, c in zip(t["activo"], t["clase"])]
    t.loc[t["operacion"] == "Vender", "donde_comprar"] = "Plataforma donde se tiene la posición"
    t.loc[t["clase"] == "Fondo BBVA", "donde_comprar"] = "BBVA (fondo de inversión); se conserva y cuenta por clase"
    t = t.sort_values(["clase", "activo"]).reset_index(drop=True)
    summary = {"cartera": f"{scheme}, {label}" if label else (scheme if not k else f"{scheme}, {k} por clase"), "valor_total": total, "monto_operado": float(t["monto_operacion"].abs().sum()),
               "costo_estimado": float(t["costo_estimado"].sum()), "operaciones": int((t["operacion"] != "Mantener").sum()),
               "banda": band, "fuera_del_universo": fixed.to_dict("records"),
               "exposicion_conservada": {c: v / total for c, v in expo.items()}}
    return t, summary


def _units(t: pd.DataFrame, prices: pd.Series, total: float, sic: set) -> pd.DataFrame:
    """Operaciones en títulos: por monto en pesos en BBVA (ETF, acciones y FIBRAs, fracciones de título; §22) y deuda
    en Cetesdirecto en múltiplos del valor nominal. El redondeo se compensa con CETES 28 (múltiplos de 10)."""
    udi = simplified.udi_value()
    frac = {a for a, c in zip(t["activo"], t["clase"]) if c not in simplified.NOMINAL}
    unit = [simplified.unit_price(a, c, prices.get(a, np.nan), udi) for a, c in zip(t["activo"], t["clase"])]
    t["precio_titulo"] = unit
    raw = t["monto_operacion"] / t["precio_titulo"]
    t["titulos"] = np.where(t["activo"].isin(frac), raw, np.trunc(raw))
    known = np.isfinite(t["precio_titulo"])        # sin precio: instrumento fuera de la selección (venta completa)
    t["titulos"] = t["titulos"].where(known)
    exact = (t["titulos"] * t["precio_titulo"]).where(known, t["monto_operacion"])
    is_safe = t["activo"] == SAFE
    t.loc[~is_safe, "monto_operacion"] = exact[~is_safe]
    rest = -float(t.loc[~is_safe, "monto_operacion"].sum())
    t.loc[is_safe, "monto_operacion"] = np.trunc(rest / 10.0) * 10.0
    t.loc[is_safe, "titulos"] = t.loc[is_safe, "monto_operacion"] / 10.0
    t["operacion"] = t["monto_operacion"].map(lambda x: "Comprar" if x > 1e-6 else "Vender" if x < -1e-6 else "Mantener")
    t["monto_final"] = t["monto_actual"] + t["monto_operacion"]
    t["peso_final"] = t["monto_final"] / total
    return t


def purchase_check(scheme: str, k: int | None, amount: float, market_key: str = MARKET,
                   target: pd.DataFrame | None = None) -> dict:
    """Desviación de una compra nueva de la cartera simplificada con `amount` pesos: por monto en BBVA (deuda en
    títulos de Cetesdirecto) con el mínimo de 100 pesos por instrumento (§22)."""
    tg = target if target is not None else simplified_targets(scheme, k, market_key)
    sectors = config.market(market_key).sectors
    udi = simplified.udi_value()
    return {"BBVA por monto y Cetesdirecto": simplified.deviation(
        simplified.buy(tg["peso"], tg["precio"], sectors, amount, udi, min_order=simplified.MIN_ORDER))}
