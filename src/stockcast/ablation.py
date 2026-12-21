"""Contribución marginal por familia de variables (análisis de ablación).

  stockcast ablation --market us

Para cada horizonte se reestima la especificación seleccionada excluyendo una familia de variables a la vez y
se mide, fuera de muestra, la variación del IC y del Sharpe long-short. Una familia cuya exclusión no deteriora
ninguna de las dos métricas carece de contribución marginal: añade varianza y costo computacional. Resultado en
artifacts/<mercado>/ablation.json y en la pestaña "Validación empírica" del panel.
"""
from __future__ import annotations

import json
import logging

import numpy as np
import pandas as pd

from stockcast import config, evaluation, gate, pipeline
from stockcast.features import feature_columns

log = logging.getLogger(__name__)

GROUPS = {
    "tecnicos": "Técnicos de la emisora (momentum, volatilidad, RSI, MACD, volumen)",
    "macro": "Mercado y macro (índices, VIX, tasa a 10 años, dólar, petróleo)",
    "bancos_centrales": "Tasas de bancos centrales (BIS)",
    "fred": "Estrés e incertidumbre (FRED: EPU, diferencial Baa, curva, tasa real)",
    "noticias": "Sentimiento de prensa",
    "fundamentales": "Fundamentales punto en el tiempo (SEC: ventaja competitiva)",
    "resultados": "Sorpresa de utilidades y días desde el reporte (SEC)",
    "liquidez": "Liquidez y volumen (monto operado, Amihud, rotación, diferencial de Corwin y Schultz)",
    "area_propia": "Banco central y divisa del área del activo (ciclo de tasas, diferencial frente a la Fed, divisa)",
}


def group_of(col: str) -> str:
    if col.startswith("cb_"):
        return "bancos_centrales"
    if col.startswith("m_"):
        return "macro"
    if col.startswith("f_"):
        return "fred"
    if col.startswith("news_"):
        return "noticias"
    if col.startswith("fa_"):
        return "fundamentales"
    if col.startswith("lq_"):
        return "liquidez"
    if col.startswith("er_"):
        return "resultados"
    if col.startswith("oa_"):
        return "area_propia"
    return "tecnicos"


def run(market_key: str, horizons: list[int] | None = None) -> pd.DataFrame:
    cfg = config.load()
    q = cfg["quantiles"]
    inputs = pipeline.load_inputs(market_key, refresh=False, with_news=True)
    panel, mkt = inputs["panel"], inputs["market"]
    feats = feature_columns(panel)
    present = sorted({group_of(c) for c in feats})
    decision = gate.decide(market_key)
    horizons = horizons or cfg["horizons"]
    top_k = mkt.top_k or cfg["backtest"]["top_k"]
    cost = mkt.cost_bps if mkt.cost_bps is not None else cfg["backtest"]["cost_bps"]
    tasks = []
    for h in horizons:
        eng = decision["horizons"].get(h, {}).get("engine", cfg["model"]["engine"])
        variants = {"todas": feats}
        variants.update({f"sin_{g}": [c for c in feats if group_of(c) != g] for g in present if g != "tecnicos"})
        variants["solo_tecnicos"] = [c for c in feats if group_of(c) == "tecnicos"]
        tasks += [(h, eng, name, cols) for name, cols in variants.items()]

    def one_variant(task):
        """Reestimación con una familia excluida; tarea independiente, ejecutable en paralelo."""
        h, eng, name, cols = task
        oos = evaluation.oos_predictions(panel, cols, h, eng, q, pipeline._model_params(eng),
                                         cfg["model"]["cv_splits"])
        m = evaluation.metrics(oos, q)
        bt = evaluation.summarize_backtest(
            evaluation.backtest(oos, h, top_k, cost, None, cfg["backtest"]["borrow_bps_annual"]), h)
        row = {"market": market_key, "horizon": h, "engine": eng, "variant": name, "n_features": len(cols),
               "ic": m["ic"], "sharpe_long_short": bt.get("long_short", {}).get("sharpe", np.nan)}
        log.info("[%s] h=%d %-22s n=%3d ic=%.3f sharpeLS=%.2f", market_key, h, name, len(cols),
                 m["ic"], row["sharpe_long_short"])
        return row

    from stockcast import parallel
    df = pd.DataFrame(parallel.map_tasks(one_variant, tasks))
    base = df[df["variant"] == "todas"].set_index("horizon")[["ic", "sharpe_long_short"]]
    df["delta_ic"] = df["ic"] - df["horizon"].map(base["ic"])
    df["delta_sharpe"] = df["sharpe_long_short"] - df["horizon"].map(base["sharpe_long_short"])
    contrib = contribution(df)
    # medida descriptiva: la exclusión automática de familias se retiró por ser una selección no anidada
    out = {"rows": df.to_dict("records"), "groups_present": present,
           "contribution": contrib.reset_index().to_dict("records")}
    (pipeline.artifacts_dir(market_key) / "ablation.json").write_text(json.dumps(out, indent=2, default=str))
    return df


def contribution(df: pd.DataFrame) -> pd.DataFrame:
    """Contribución de cada familia: deterioro del IC y del Sharpe al excluirla (promedio entre horizontes).
    Positiva: la familia contiene información; nula o negativa: sin contribución marginal."""
    sub = df[df["variant"].str.startswith("sin_")].copy()
    sub["grupo"] = sub["variant"].str.removeprefix("sin_")
    return (sub.groupby("grupo")[["delta_ic", "delta_sharpe"]].mean() * -1).rename(
        columns={"delta_ic": "aporte_ic", "delta_sharpe": "aporte_sharpe"})
