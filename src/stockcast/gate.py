"""Criterio de evidencia por horizonte, a partir de los resultados de `stockcast compare`.

Niveles (umbrales fijados antes de observar resultados):
  fuerte   = condiciones 1–3 y Deflated Sharpe ≥ min_dsr
  moderada = condiciones 1–3 con Deflated Sharpe inferior al umbral
  ninguna  = incumple alguna condición: el horizonte no emite señales
Condiciones, fuera de muestra:
  1. ordenamiento superior al azar        (p-valor del IC < max_p_ic e IC ≥ min_ic)
  2. cartera long-short rentable          (Sharpe ≥ min_sharpe_ls)
  3. rentabilidad estadísticamente significativa (p-valor del Sharpe < max_p_sharpe; umbral más estricto
                                          para mercados candidatos)
Se evalúa la *selección anidada* (la especificación de cada bloque se elige sólo con bloques anteriores) y el
Deflated Sharpe corrige por el número de especificaciones evaluadas (Bailey y López de Prado, 2014). La
especificación en uso es la que la regla anidada elige con todos los bloques. Un mercado candidato sin
horizontes con evidencia no se ejecuta ni emite señales.
"""
from __future__ import annotations

import json

import pandas as pd

from stockcast import config, pipeline


def decide(market_key: str) -> dict:
    g = config.load()["gate"]
    path = pipeline.artifacts_dir(market_key) / "comparison.json"
    if not path.exists():
        return {"evaluated": False, "active": market_key in g["core_markets"], "horizons": {}}
    df = pd.DataFrame(json.loads(path.read_text()))
    df = df[df["engine"].isin(g["engines"])]
    max_p_sharpe = g["max_p_sharpe"] if market_key in g["core_markets"] else g.get("candidate_max_p_sharpe",
                                                                                     g["max_p_sharpe"])
    ok = df[(df["p_value_ic"] < g["max_p_ic"]) & (df["ic"] >= g.get("min_ic", 0))
            & (df["sharpe_long_short"] >= g["min_sharpe_ls"])
            & (df["p_value_sharpe"] < max_p_sharpe)]
    horizons = {}
    full = pd.DataFrame(json.loads(path.read_text()))
    nested_rows = full[full["engine"] == "nested"].set_index("horizon") if "engine" in full else pd.DataFrame()
    long_only = config.market(market_key).long_only
    for h, grp in df.groupby("horizon"):
        if h in nested_rows.index:
            # Se evalúa el procedimiento de selección anidada; la evidencia fuerte exige además Deflated Sharpe
            # ≥ min_dsr (corrección por todas las especificaciones evaluadas en el mercado).
            nr = nested_rows.loc[h]
            dsr = nr.get("dsr")
            orders_ok = bool(nr["p_value_ic"] < g["max_p_ic"] and nr["ic"] >= g.get("min_ic", 0))
            if long_only:
                # sin venta en corto: la cartera operable es la sólo de compra; su razón de información frente al
                # universo sustituye al Sharpe long-short. Sin Deflated Sharpe propio, el nivel máximo es moderado.
                ir, p_ir = nr.get("ir_long_only"), nr.get("p_value_ir_long_only")
                beats_random = bool(orders_ok and ir is not None and ir == ir and ir >= g["min_sharpe_ls"]
                                    and p_ir is not None and p_ir < max_p_sharpe)
                strong = False
            else:
                beats_random = bool(orders_ok and nr["sharpe_long_short"] >= g["min_sharpe_ls"]
                                    and nr["p_value_sharpe"] < max_p_sharpe)
                strong = beats_random and dsr is not None and dsr == dsr and dsr >= g.get("min_dsr", 0)
            evidence = "fuerte" if strong else "moderada" if beats_random else "ninguna"
            horizons[int(h)] = {"engine": nr["final_engine"], "validated": strong, "evidence": evidence,
                                "method": "nested",
                                "ic": float(nr["ic"]), "p_value_ic": float(nr["p_value_ic"]),
                                "sharpe_long_short": float(nr["sharpe_long_short"]),
                                "p_value_sharpe": float(nr["p_value_sharpe"]),
                                "dsr": None if dsr is None or dsr != dsr else float(dsr),
                                "n_trials": int(nr.get("n_trials", 0) or 0),
                                "construccion": "sólo compra" if long_only else "long-short",
                                "ir_long_only": None if nr.get("ir_long_only") is None else float(nr["ir_long_only"]),
                                "p_value_ir_long_only": None if nr.get("p_value_ir_long_only") is None
                                else float(nr["p_value_ir_long_only"])}
            continue
        passing = ok[ok["horizon"] == h]  # formato previo (sin selección anidada)
        best = (passing if not passing.empty else grp).sort_values("sharpe_long_short", ascending=False).iloc[0]
        horizons[int(h)] = {"engine": best["engine"], "validated": not passing.empty, "method": "best",
                            "evidence": "moderada" if not passing.empty else "ninguna",
                            "ic": float(best["ic"]), "p_value_ic": float(best["p_value_ic"]),
                            "sharpe_long_short": float(best["sharpe_long_short"]),
                            "p_value_sharpe": float(best["p_value_sharpe"])}
    # un mercado candidato se activa con al menos un horizonte con evidencia moderada o fuerte
    any_ok = any(v.get("evidence", "ninguna") != "ninguna" for v in horizons.values())
    return {"evaluated": True, "active": market_key in g["core_markets"] or any_ok, "horizons": horizons}


def active_markets() -> list[str]:
    """Mercados de la ejecución diaria: los activos según el criterio de evidencia, que se reestiman, y los
    principales, los del panel (gate.panel_markets) y las referencias, que en otro estado sólo actualizan su ficha y
    sus carteras vigentes (pipeline.run)."""
    from stockcast import experiments
    core = config.load()["gate"]["core_markets"] + config.load()["gate"].get("panel_markets", [])
    out = []
    for mk in config.markets():
        status = experiments.get(mk)["status"]
        if mk in core or status == "referencia" or (status == "activo" and decide(mk)["active"]):
            out.append(mk)
    return out
