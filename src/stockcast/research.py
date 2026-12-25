"""Experimentos de investigación sobre los pronósticos fuera de muestra de la selección anidada.

Insumo: `artifacts/<mercado>/oos_nested.parquet` (generado por `stockcast compare`). Los diseños se fijaron antes de
observar resultados.

E8 · Descarte de emisoras con información pasada. En cada fecha t se calcula, por emisora, la tasa de acierto del
     signo de su posición relativa (pronóstico frente a realizado, ambos centrados en la mediana de la fecha) en los
     dos años previos, usando sólo pronósticos cuyo horizonte ya concluyó en t. Se conserva la mitad de emisoras con
     mejor historial (mínimo 126 observaciones) y se compara con el universo completo en las mismas fechas.
E9 · Cartera sólo larga. Compra de las top_k emisoras con carteras traslapadas, neta de costos sobre la rotación;
     rendimiento activo frente al promedio equiponderado del universo y frente al índice del mercado. Prueba de
     permutación: selección aleatoria de top_k emisoras en cada fecha con los mismos costos.
E18 · Cartera balanceada multiactivo en dólares: 1/N, paridad de riesgo, 60/40, tendencia y paridad de riesgo con
     inclinación del modelo; prueba de permutación de la inclinación y corrección de Holm sobre los horizontes.
E19 · La comparación de E18 en pesos, con CETES 28 de Banxico como activo seguro y tasa libre de riesgo.
E20 · Cartera única en pesos con todos los instrumentos comprables: presupuesto de riesgo por clase y rebalanceo
     mensual; insumo del módulo de rebalanceo (rebalance.py).
"""
from __future__ import annotations

import json
import logging
from collections import deque

import numpy as np
import pandas as pd

from stockcast import config, evaluation, pipeline
from stockcast.simplified import session_counts

log = logging.getLogger(__name__)
SKILL_WINDOW = 504      # dos años de días hábiles
SKILL_MIN_OBS = 126
PPY_W = 252 / 5          # periodos por año de las series semanales


def _inputs(market_key: str):
    cfg = config.load()
    mkt = config.market(market_key)
    oos = pd.read_parquet(pipeline.artifacts_dir(market_key) / "oos_nested.parquet")
    inputs = pipeline.load_inputs(market_key, refresh=False, with_news=False)
    panel = inputs["panel"]
    top_k = mkt.top_k or cfg["backtest"]["top_k"]
    cost = mkt.cost_bps if mkt.cost_bps is not None else cfg["backtest"]["cost_bps"]
    return cfg, mkt, oos, panel, inputs["macro_close"], top_k, cost


def _sharpe(r: pd.Series, ppy: float) -> float:
    r = r.dropna()
    return float(r.mean() / r.std() * np.sqrt(ppy)) if len(r) > 2 and r.std() > 0 else float("nan")


def past_skill(pred: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Tasa de acierto del signo relativo por emisora (fechas × emisoras), con sólo horizontes concluidos."""
    p = pred["q0.5"].unstack("ticker").sort_index()
    y = pred["y"].unstack("ticker").reindex_like(p)
    sp = np.sign(p.sub(p.median(axis=1), axis=0))
    sy = np.sign(y.sub(y.median(axis=1), axis=0))
    hit = (sp * sy).where(sp.notna() & sy.notna() & (sp != 0) & (sy != 0))
    hit = (hit > 0).astype(float).where(hit.notna())
    # el acierto del pronóstico emitido en d se conoce en d + h: desfase de h + 1 días hábiles
    return hit.shift(horizon + 1).rolling(SKILL_WINDOW, min_periods=SKILL_MIN_OBS).mean()


def e8(market_key: str, n_perm: int = 300) -> dict:
    cfg, mkt, oos, panel, _, top_k, cost = _inputs(market_key)
    y_step = panel["y_5"]
    borrow = cfg["backtest"]["borrow_bps_annual"]
    out = {"market": market_key, "experiment": "E8", "rows": []}
    for h, pred in oos.groupby("horizon"):
        pred = pred.drop(columns="horizon")
        skill = past_skill(pred, h)
        s = skill.stack().rename("skill")
        med = s.groupby(level="date").transform("median")
        keep = s[s >= med].index
        dates = s.index.get_level_values("date").unique()
        base = pred[pred.index.get_level_values("date").isin(dates)]
        filt = pred.loc[pred.index.intersection(keep)]
        res = {}
        for name, pr in (("universo completo", base), ("mitad con mejor historial", filt)):
            bt = evaluation.backtest(pr, h, top_k, cost, None, borrow, y_step=y_step)
            cpp = float(bt["costo_ls"].mean())
            rnd = evaluation.random_test(pr, h, top_k, cost, n_perm, y_step=y_step, borrow_bps_annual=borrow,
                                         cost_per_period=cpp)
            m = evaluation.metrics(pr, cfg["quantiles"])
            ppy = bt.attrs.get("periods_per_year", 252 / 5)
            res[name] = {"ic": m["ic"], "p_ic": rnd.get("p_value_ic"),
                         "sharpe_ls": _sharpe(bt["long_short"], ppy), "p_sharpe": rnd.get("p_value_sharpe"),
                         "emisoras_por_fecha": float(pr.groupby(level="date").size().mean()),
                         "desde": str(bt.index.min().date()), "hasta": str(bt.index.max().date()),
                         "semanas": int(len(bt))}
        out["rows"].append({"horizon": int(h), **{f"{k}": v for k, v in res.items()}})
        log.info("[%s] E8 h=%d completo: IC %.3f, Sharpe %.2f | filtrado: IC %.3f, Sharpe %.2f", market_key, h,
                 res["universo completo"]["ic"], res["universo completo"]["sharpe_ls"],
                 res["mitad con mejor historial"]["ic"], res["mitad con mejor historial"]["sharpe_ls"])
    _save(market_key, "E8", out)
    return out


def _long_only(pred: pd.DataFrame, y_step: pd.Series, horizon: int, top_k: int, cost_bps: float,
               index_ret: pd.Series | None, rng: np.random.Generator | None = None, step: int = 5) -> pd.DataFrame:
    """Cartera sólo larga traslapada: rendimiento neto y activo frente al universo y al índice.

    Con `rng`, las top_k emisoras se eligen al azar en cada fecha (distribución nula de la prueba de permutación).
    Implementación con arreglos: fechas × emisoras."""
    score = pred["q0.5"].unstack("ticker").sort_index()
    counts = session_counts(score)          # sin feriados con sólo deuda (simplified.session_counts)
    dates = list(counts[counts >= 2 * top_k].index)[::step]
    ret = np.expm1(y_step.dropna().unstack("ticker")).reindex(index=dates, columns=score.columns)
    has_ret = ret.notna().any(axis=1).to_numpy()
    S = score.reindex(dates).to_numpy()
    R = ret.to_numpy()
    n = max(horizon // step, 1)
    k = S.shape[1]
    live: deque = deque(maxlen=n)
    w_prev = np.zeros(k)
    c = cost_bps / 1e4
    rows = []
    for i, d in enumerate(dates):
        valid = np.flatnonzero(~np.isnan(S[i]))
        if rng is not None:
            picks = rng.choice(valid, top_k, replace=False)
        else:
            picks = valid[np.argsort(S[i, valid])[-top_k:]]
        live.append(picks)
        w = np.zeros(k)
        for L in live:
            np.add.at(w, L, 1.0 / (len(live) * top_k))
        turn = float(np.abs(w - w_prev).sum())
        w_prev = w
        if not has_ret[i]:
            continue
        r = float(np.nanmean([np.nanmean(R[i, L]) for L in live])) - turn * c
        ew = float(np.nanmean(R[i, valid]))
        row = {"date": d, "larga": r, "activo_universo": r - ew, "rotacion": turn}
        if index_ret is not None and d in index_ret.index:
            row["activo_indice"] = r - float(index_ret.loc[d])
        rows.append(row)
    return pd.DataFrame(rows).set_index("date") if rows else pd.DataFrame()


def e9(market_key: str, n_perm: int = 300, seed: int = 0) -> dict:
    cfg, mkt, oos, panel, macro_close, top_k, cost = _inputs(market_key)
    y_step = panel["y_5"]
    idx = macro_close[mkt.benchmark].dropna() if mkt.benchmark in macro_close else None
    index_ret = (idx.shift(-5) / idx - 1).dropna() if idx is not None else None
    ppy = 252 / 5
    rng = np.random.default_rng(seed)
    out = {"market": market_key, "experiment": "E9", "benchmark": mkt.benchmark, "rows": []}
    for h, pred in oos.groupby("horizon"):
        pred = pred.drop(columns="horizon")
        bt = _long_only(pred, y_step, h, top_k, cost, index_ret)
        stats = {k: _sharpe(bt[k], ppy) for k in ("larga", "activo_universo", "activo_indice") if k in bt}
        null = np.array([_sharpe(_long_only(pred, y_step, h, top_k, cost, None, rng)["activo_universo"], ppy)
                         for _ in range(n_perm)])
        p = float((1 + np.sum(null >= stats["activo_universo"])) / (n_perm + 1))
        row = {"horizon": int(h), "sharpe_larga": stats.get("larga"),
               "ir_frente_universo": stats.get("activo_universo"), "p_ir_universo": p,
               "ir_frente_indice": stats.get("activo_indice"),
               "activo_anual_universo": float(bt["activo_universo"].mean() * ppy),
               "activo_anual_indice": float(bt["activo_indice"].mean() * ppy) if "activo_indice" in bt else None,
               "rotacion": float(bt["rotacion"].mean()), "semanas": int(len(bt)),
               "desde": str(bt.index.min().date()), "hasta": str(bt.index.max().date())}
        out["rows"].append(row)
        log.info("[%s] E9 h=%d IR universo %.2f (p=%.3f), IR índice %s, activo anual %.1f%%", market_key, h,
                 row["ir_frente_universo"], p, row["ir_frente_indice"], 100 * row["activo_anual_universo"])
    _save(market_key, "E9", out)
    return out


def _save(market_key: str, exp: str, out: dict) -> None:
    """Resultado del experimento con la copia de datos usada (stockcast.snapshot): copia, huella y versión del código."""
    from stockcast import snapshot
    try:
        out["datos"] = snapshot.stamp(market_key)
    except Exception as e:   # la copia no debe impedir registrar el resultado
        log.warning("[%s] sin copia de datos para %s: %s", market_key, exp, e)
    (pipeline.artifacts_dir(market_key) / f"research_{exp}.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=str))


def e10(market_key: str, shifts: tuple[int, ...] = (0, 5, 10, 21, 42, 63)) -> dict:
    """E10 · Estabilidad: selección anidada reestimada con la muestra recortada al final en `shifts` días hábiles.

    Mide cuánto cambia el Sharpe neto sólo por la posición de los cortes de la validación, sin cambiar el método."""
    from stockcast import parallel
    from stockcast.features import feature_columns
    cfg = config.load()
    mkt = config.market(market_key)
    panel = pipeline.load_inputs(market_key, refresh=False, with_news=False)["panel"]
    feats = feature_columns(panel)
    q = cfg["quantiles"]
    top_k = mkt.top_k or cfg["backtest"]["top_k"]
    cost = mkt.cost_bps if mkt.cost_bps is not None else cfg["backtest"]["cost_bps"]
    borrow = cfg["backtest"]["borrow_bps_annual"]
    dates = panel.index.get_level_values("date").unique().sort_values()
    eligible = cfg["gate"]["engines"]

    def task(t):
        shift, h = t
        end = dates[-1 - shift]
        pn = panel[panel.index.get_level_values("date") <= end]
        oos = {}
        for eng in ("ridge", "lightgbm"):
            oos[eng] = evaluation.oos_predictions(pn, feats, h, eng, q, pipeline._model_params(eng),
                                                  cfg["model"]["cv_splits"])
        qc = [f"q{x}" for x in q]
        ens = oos["lightgbm"].copy()
        ens[qc] = (oos["lightgbm"][qc] + oos["ridge"].loc[ens.index, qc]) / 2
        oos["ensemble"] = ens
        nested, _, _ = evaluation.nested_selection({e: oos[e] for e in eligible if e in oos})
        bt = evaluation.backtest(nested, h, top_k, cost, None, borrow, y_step=pn["y_5"])
        m = evaluation.metrics(nested, q)
        return {"recorte_dias": shift, "fin": str(end.date()), "horizon": h, "ic": m["ic"],
                "sharpe_ls": _sharpe(bt["long_short"], bt.attrs.get("periods_per_year", 50.4))}

    tasks = [(s, h) for s in shifts for h in cfg["compare"]["horizons"]]
    rows = parallel.map_tasks(task, tasks)
    df = pd.DataFrame(rows)
    summ = df.groupby("horizon")["sharpe_ls"].agg(["min", "median", "max", "std"]).round(3)
    out = {"market": market_key, "experiment": "E10", "rows": rows, "resumen": summ.reset_index().to_dict("records")}
    log.info("[%s] E10 estabilidad del Sharpe por recorte de la muestra:\n%s", market_key, summ.to_string())
    _save(market_key, "E10", out)
    return out


def e13(market_key: str, sizes: tuple = (12, 20, 30, None)) -> dict:
    """E13 · Elección anidada del número de emisoras por liquidez.

    Para cada tamaño N (las N de mayor monto operado en cada fecha; None = todas las candidatas) se obtienen los
    pronósticos de la selección anidada de especificaciones. Después, en cada bloque de la validación se elige el N
    con mayor IC promedio en los bloques anteriores (misma regla que la selección de especificación), de modo que la
    «mejor combinación» se determina sin información posterior. Cuenta len(sizes) × horizontes pruebas."""
    from stockcast import parallel
    from stockcast.features import feature_columns
    cfg = config.load()
    mkt = config.market(market_key)
    q = cfg["quantiles"]
    top_k = mkt.top_k or cfg["backtest"]["top_k"]
    cost = mkt.cost_bps if mkt.cost_bps is not None else cfg["backtest"]["cost_bps"]
    borrow = cfg["backtest"]["borrow_bps_annual"]
    eligible = cfg["gate"]["engines"]
    panels = {n: pipeline.load_inputs(market_key, refresh=False, with_news=False,
                                      overrides={"pit_top_n": n})["panel"] for n in sizes}

    def task(t):
        n, h = t
        pn = panels[n]
        feats = feature_columns(pn)
        oos = {e: evaluation.oos_predictions(pn, feats, h, e, q, pipeline._model_params(e), cfg["model"]["cv_splits"])
               for e in ("ridge", "lightgbm")}
        qc = [f"q{x}" for x in q]
        ens = oos["lightgbm"].copy()
        ens[qc] = (oos["lightgbm"][qc] + oos["ridge"].loc[ens.index, qc]) / 2
        oos["ensemble"] = ens
        nested, _, _ = evaluation.nested_selection({e: oos[e] for e in eligible if e in oos})
        return n, h, nested

    res = parallel.map_tasks(task, [(n, h) for n in sizes for h in cfg["compare"]["horizons"]])
    by_h: dict = {}
    for n, h, nested in res:
        by_h.setdefault(h, {})[n if n is not None else "todas"] = nested
    out = {"market": market_key, "experiment": "E13", "sizes": [n if n is not None else "todas" for n in sizes],
           "rows": []}
    def k_of(n):   # emisoras por pata: 20% del universo (quintiles), mínimo 3, sin exceder el del mercado
        return top_k if n == "todas" else min(top_k, max(3, round(0.2 * n)))

    for h, preds in sorted(by_h.items()):
        y_step = panels[sizes[-1]]["y_5"]
        row = {"horizon": int(h)}
        for n, p in preds.items():
            bt = evaluation.backtest(p, h, k_of(n), cost, None, borrow, y_step=y_step)
            row[f"sharpe_N{n}"] = _sharpe(bt["long_short"], bt.attrs.get("periods_per_year", 50.4))
        chosen, choices, final = evaluation.nested_selection(preds)
        k_min = min(k_of(n) for n in preds)    # cartera común: la del universo más pequeño
        bt = evaluation.backtest(chosen, h, k_min, cost, None, borrow, y_step=y_step)
        cpp = float(bt["costo_ls"].mean())
        rnd = evaluation.random_test(chosen, h, k_min, cost, cfg["compare"]["permutations"], y_step=y_step,
                                     borrow_bps_annual=borrow, cost_per_period=cpp)
        m = evaluation.metrics(chosen, q)
        row.update({"sharpe_anidado": _sharpe(bt["long_short"], bt.attrs.get("periods_per_year", 50.4)),
                    "p_sharpe": rnd.get("p_value_sharpe"), "ic": m["ic"], "p_ic": rnd.get("p_value_ic"),
                    "elecciones": choices, "N_final": final})
        out["rows"].append(row)
        log.info("[%s] E13 h=%d %s", market_key, h, {k: (round(v, 2) if isinstance(v, float) else v)
                                                      for k, v in row.items() if k != "elecciones"})
    _save(market_key, "E13", out)
    return out


def _band_ls(pred: pd.DataFrame, y_step: pd.Series, top_k: int, band: int, cost_bps: float, borrow_bps: float,
             step: int = 5) -> pd.DataFrame:
    """Long-short semanal con banda de no operación (Gârleanu y Pedersen, 2013, en versión de rangos).

    Una emisora entra a la pata larga si está entre las top_k y permanece mientras siga entre las top_k + band
    (simétrico en la pata corta). Con band = 0 se reduce al rebalanceo completo."""
    score = pred["q0.5"].unstack("ticker").sort_index()
    counts = session_counts(score)          # sin feriados con sólo deuda (simplified.session_counts)
    dates = list(counts[counts >= 2 * (top_k + band)].index)[::step]
    R = np.expm1(y_step.dropna().unstack("ticker")).reindex(index=dates, columns=score.columns).to_numpy()
    S = score.reindex(dates).to_numpy()
    k = S.shape[1]
    long_set: list[int] = []
    short_set: list[int] = []
    wl_prev, ws_prev = np.zeros(k), np.zeros(k)
    c = cost_bps / 1e4
    borrow = borrow_bps / 1e4 * step / 252
    rows = []
    for i, d in enumerate(dates):
        valid = np.flatnonzero(~np.isnan(S[i]))
        order = valid[np.argsort(-S[i, valid])]                 # mejor primero
        rank = {j: r for r, j in enumerate(order)}
        keep_l = [j for j in long_set if j in rank and rank[j] < top_k + band]
        keep_s = [j for j in short_set if j in rank and rank[j] >= len(order) - top_k - band]
        long_set = keep_l + [j for j in order if j not in keep_l][:top_k - len(keep_l)]
        short_set = keep_s + [j for j in order[::-1] if j not in keep_s][:top_k - len(keep_s)]
        wl, ws = np.zeros(k), np.zeros(k)
        wl[long_set] = 1 / top_k
        ws[short_set] = 1 / top_k
        tl, ts = np.abs(wl - wl_prev).sum(), np.abs(ws - ws_prev).sum()
        wl_prev, ws_prev = wl, ws
        if np.all(np.isnan(R[i])):
            continue
        gross = 0.5 * (np.nanmean(R[i, long_set]) - np.nanmean(R[i, short_set]))
        rows.append({"date": d, "long_short": gross - 0.5 * (tl + ts) * c - 0.5 * borrow, "rotacion": 0.5 * (tl + ts)})
    return pd.DataFrame(rows).set_index("date") if rows else pd.DataFrame()


def e14(market_key: str, n_perm: int = 300, seed: int = 0) -> dict:
    """E14 · Cartera con banda de no operación (band = top_k, fijado antes de la estimación) frente al rebalanceo
    completo semanal, con los mismos pronósticos. Prueba de permutación: señales reasignadas al azar entre emisoras
    en cada fecha, misma construcción y mismos costos."""
    cfg, mkt, oos, panel, _, top_k, cost = _inputs(market_key)
    borrow = cfg["backtest"]["borrow_bps_annual"]
    y_step = panel["y_5"]
    rng = np.random.default_rng(seed)
    out = {"market": market_key, "experiment": "E14", "banda": top_k, "rows": []}
    for h, pred in oos.groupby("horizon"):
        pred = pred.drop(columns="horizon")
        base = _band_ls(pred, y_step, top_k, 0, cost, borrow)
        band = _band_ls(pred, y_step, top_k, top_k, cost, borrow)
        sr_band = _sharpe(band["long_short"], PPY_W)
        null = []
        for _ in range(n_perm):
            p = pred.copy()
            p["q0.5"] = p.groupby(level="date")["q0.5"].transform(lambda s: rng.permutation(s.to_numpy()))
            null.append(_sharpe(_band_ls(p, y_step, top_k, top_k, cost, borrow)["long_short"], PPY_W))
        pval = float((1 + np.sum(np.array(null) >= sr_band)) / (n_perm + 1))
        row = {"horizon": int(h), "sharpe_rebalanceo_completo": _sharpe(base["long_short"], PPY_W),
               "rotacion_completo": float(base["rotacion"].mean()), "sharpe_banda": sr_band,
               "rotacion_banda": float(band["rotacion"].mean()), "p_sharpe_banda": pval, "semanas": int(len(band))}
        out["rows"].append(row)
        log.info("[%s] E14 h=%d completo %.2f (rotación %.2f) → banda %.2f (rotación %.2f, p=%.3f)", market_key, h,
                 row["sharpe_rebalanceo_completo"], row["rotacion_completo"], sr_band, row["rotacion_banda"], pval)
    _save(market_key, "E14", out)
    return out


def e15(market_key: str) -> dict:
    """E15 · Objetivo de ordenamiento directo (LambdaRank) con los hiperparámetros de LightGBM del proyecto, frente a
    la selección anidada vigente. Misma validación, cartera, costos y prueba de permutación (3 pruebas por mercado)."""
    from stockcast import parallel
    from stockcast.features import feature_columns
    cfg, mkt, oos_base, panel, _, top_k, cost = _inputs(market_key)
    borrow = cfg["backtest"]["borrow_bps_annual"]
    q = cfg["quantiles"]
    feats = feature_columns(panel)
    params = pipeline._model_params("lightgbm")

    def task(h):
        return h, evaluation.oos_predictions(panel, feats, h, "lgbm_rank", q, params, cfg["model"]["cv_splits"])

    out = {"market": market_key, "experiment": "E15", "rows": []}
    for h, oos in parallel.map_tasks(task, cfg["compare"]["horizons"]):
        res = {}
        base = oos_base[oos_base["horizon"] == h].drop(columns="horizon")
        for name, pr in (("anidada vigente", base), ("lambdarank", oos)):
            bt = evaluation.backtest(pr, h, top_k, cost, None, borrow, y_step=panel["y_5"])
            cpp = float(bt["costo_ls"].mean())
            rnd = evaluation.random_test(pr, h, top_k, cost, cfg["compare"]["permutations"], y_step=panel["y_5"],
                                         borrow_bps_annual=borrow, cost_per_period=cpp)
            m = evaluation.metrics(pr, q)
            res[name] = {"ic": m["ic"], "p_ic": rnd.get("p_value_ic"), "sharpe_ls": _sharpe(bt["long_short"], PPY_W),
                         "p_sharpe": rnd.get("p_value_sharpe"), "desde": str(bt.index.min().date())}
        out["rows"].append({"horizon": int(h), **res})
        log.info("[%s] E15 h=%d vigente: IC %.3f, Sharpe %.2f | LambdaRank: IC %.3f, Sharpe %.2f (p=%s)", market_key, h,
                 res["anidada vigente"]["ic"], res["anidada vigente"]["sharpe_ls"], res["lambdarank"]["ic"],
                 res["lambdarank"]["sharpe_ls"], res["lambdarank"]["p_sharpe"])
    _save(market_key, "E15", out)
    return out


# --- E18 y E19: cartera balanceada multiactivo (diseño del 28 de noviembre de 2026, docs/PREREGISTRO.md) ---
ALLOC_LAMBDA = 0.5      # intensidad de la inclinación del modelo sobre la paridad de riesgo, fijada ex ante
SCHEMES = ("1/N", "paridad de riesgo", "60/40", "tendencia", "modelo")
SAFE = "__seguro__"     # columna del activo seguro externo (CETES 28 en E19)
# E22: proporción de deuda de los perfiles de BBVA Invest (PDF con datos al 2 de octubre de 2026)
PROFILES = {"perfil tradicional (BBVA)": 1.0, "perfil conservador (BBVA)": 0.85, "perfil moderado (BBVA)": 0.69,
            "perfil agresivo (BBVA)": 0.54}
DEBT_CLASSES = {"CETES", "Bonos M", "Udibonos", "Bonos globales", "Crédito global", "Bonos gubernamentales", "Crédito"}
BBVA_REPORTED = {"perfil tradicional (BBVA)": (0.0404, 0.1066), "perfil conservador (BBVA)": (0.0586, 0.1459),
                 "perfil moderado (BBVA)": (0.0688, 0.1640), "perfil agresivo (BBVA)": (0.0786, 0.1817)}
BBVA_DATE = "2026-10-02"


def _period_return(series: pd.Series, dates: list, lag: int | None = None) -> np.ndarray:
    """Rendimiento de una serie de precios entre cada fecha de la rejilla y la siguiente (último valor observado),
    medido con el mismo retraso de ejecución que los demás activos (`execution_lag` días hábiles)."""
    lag = int(config.load().get("execution_lag", 0)) if lag is None else lag
    s = series.dropna().sort_index()
    shifted = pd.DatetimeIndex(dates) + pd.offsets.BDay(lag) if lag else pd.DatetimeIndex(dates)
    lv = s.reindex(s.index.union(shifted)).ffill().reindex(shifted).to_numpy()
    out = np.full(len(dates), np.nan)
    out[:-1] = lv[1:] / lv[:-1] - 1
    return out


def target_weights(scheme: str, S: np.ndarray, V: np.ndarray, T: np.ndarray, cols: list[str], lam: float = ALLOC_LAMBDA,
                   rng: np.random.Generator | None = None, safe: str | None = "SHY", groups: np.ndarray | None = None,
                   exclude: tuple = (), pair: tuple[str, str] = ("SPY", "IEF")) -> np.ndarray:
    """Pesos objetivo de una fecha (sólo largos, suman 1). S: pronóstico mediano; V: volatilidad de 63 días; T: precio
    frente a su media de 200 días. `safe`: activo que recibe la parte sin tendencia (columna de `cols`).

    `groups` (clase de cada activo): 1/N y paridad de riesgo con igual presupuesto por clase (inverso de la volatilidad
    dentro de cada clase). `exclude`: activos fuera de los presupuestos (p. ej., el activo seguro). `pair`: 60/40."""
    w = np.zeros(len(cols))
    keep = np.array([c != SAFE and c not in exclude for c in cols])
    valid = np.flatnonzero(~np.isnan(S) & ~np.isnan(V) & (V > 0) & keep)
    if len(valid) == 0:
        return w
    rp, eq = np.zeros(len(cols)), np.zeros(len(cols))
    if groups is None:
        rp[valid] = (1 / V[valid]) / np.sum(1 / V[valid])
        eq[valid] = 1 / len(valid)
    else:
        classes = sorted(set(groups[valid]))
        for g in classes:
            m = valid[groups[valid] == g]
            rp[m] = (1 / V[m]) / np.sum(1 / V[m]) / len(classes)
            eq[m] = 1 / (len(m) * len(classes))
    if scheme == "1/N":
        w = eq
    elif scheme == "paridad de riesgo":
        w = rp
    elif scheme == "60/40":
        i, j = cols.index(pair[0]), cols.index(pair[1])
        if i in valid and j in valid:
            w[i], w[j] = 0.6, 0.4
    elif scheme == "tendencia":   # Faber (2007): sin tendencia, al activo seguro
        w = rp.copy()
        fail = valid[~(T[valid] > 0)]
        moved = w[fail].sum()
        w[fail] = 0
        w[cols.index(safe)] += moved
    elif scheme in PROFILES:   # E22: proporción deuda/renta variable de BBVA Invest, igual riesgo por clase en cada parte
        debt = PROFILES[scheme]
        if debt >= 1.0 and safe in cols:
            w[cols.index(safe)] = 1.0           # tradicional: fondo de liquidez → CETES 28
            return w
        G = groups if groups is not None else np.array(["–"] * len(cols))
        for share, is_debt in ((debt, True), (1 - debt, False)):
            part = valid[np.array([(G[j] in DEBT_CLASSES) == is_debt for j in valid], dtype=bool)]
            classes = sorted(set(G[part]))
            for g in classes:
                m = part[G[part] == g]
                w[m] = share * (1 / V[m]) / np.sum(1 / V[m]) / len(classes)
        if w.sum() > 0:
            w = w / w.sum()
    elif scheme == "modelo":
        u = np.zeros(len(cols))
        order = valid[np.argsort(S[valid] / V[valid])]
        u[order] = np.arange(len(order)) / max(len(order) - 1, 1)
        if rng is not None:
            u[valid] = rng.permutation(u[valid])
        w = rp * (1 + lam * (2 * u - 1))
        w = w / w.sum()
    return w


def alloc_backtest(pred: pd.DataFrame, panel: pd.DataFrame, horizon: int, schemes=SCHEMES, cost_bps: float = 5,
                   fx: pd.Series | None = None, safe_price: pd.Series | None = None, rng=None, step: int = 5,
                   min_assets: int = 5, safe: str | None = None, groups: dict | None = None, exclude: tuple = (),
                   pair: tuple[str, str] = ("SPY", "IEF"), class_costs: dict | None = None,
                   dates: list | None = None) -> pd.DataFrame:
    """Rendimiento neto por periodo de rebalanceo (`step` días hábiles) de cada esquema, con carteras traslapadas al
    horizonte del pronóstico.

    `fx` (pesos por dólar): convierte los rendimientos a pesos. `safe_price`: índice del activo seguro externo
    (CETES 28), que sustituye a SHY en la cartera de tendencia; `safe`: activo seguro dentro del universo."""
    score = pred["q0.5"].unstack("ticker").sort_index()
    cols = list(score.columns) + ([SAFE] if safe_price is not None else [])
    counts = session_counts(score)          # sin feriados de la BMV con sólo deuda de Banxico (§17)
    dates = list(counts[counts >= min_assets].index)[::step] if dates is None else list(dates)   # rejilla común (E25)
    S = score.reindex(index=dates, columns=cols).to_numpy()
    V = panel["vol_63"].unstack("ticker").reindex(index=dates, columns=cols).to_numpy()
    T = panel["sma200_ratio"].unstack("ticker").reindex(index=dates, columns=cols).to_numpy()
    R = np.expm1(panel[f"y_{step}"].unstack("ticker")).reindex(index=dates, columns=cols).to_numpy()
    if fx is not None:
        R = (1 + R) * (1 + _period_return(fx, dates))[:, None] - 1
    if safe_price is not None:
        R[:, cols.index(SAFE)] = _period_return(safe_price, dates)
    safe = safe or (SAFE if safe_price is not None else "SHY")
    G = np.array([(groups or {}).get(c, "–") for c in cols]) if groups else None
    n = max(horizon // step, 1)
    # costo por activo: el de su clase si se especifica (p. ej., deuda en Cetesdirecto), si no, el del mercado
    c = np.array([(class_costs or {}).get((groups or {}).get(col, ""), cost_bps) for col in cols]) / 1e4
    out = {}
    for sch in schemes:
        live: deque = deque(maxlen=n)
        w_prev = np.zeros(len(cols))
        rets = []
        for i in range(len(dates)):
            live.append(target_weights(sch, S[i], V[i], T[i], cols, rng=rng if sch == "modelo" else None, safe=safe,
                                       groups=G, exclude=exclude, pair=pair))
            w = np.mean(live, axis=0)
            dw = np.abs(w - w_prev)
            w_prev = w
            held = w > 0
            if not held.any() or np.isnan(R[i, held]).all():
                rets.append(np.nan)
                continue
            rets.append(float(np.nansum(w[held] * R[i, held])) - float(np.sum(dw * c)))
        out[sch] = rets
    return pd.DataFrame(out, index=pd.DatetimeIndex(dates, name="date")).dropna(how="all")


def _perf(r: pd.Series, rf: pd.Series, ppy: float) -> dict:
    r = r.dropna()
    ex = (r - rf.reindex(r.index)).dropna()     # sin tasa libre de riesgo en la fecha: el periodo no cuenta
    eq = (1 + r).cumprod()
    return {"rendimiento_anual": float(eq.iloc[-1] ** (ppy / len(r)) - 1), "volatilidad": float(r.std() * np.sqrt(ppy)),
            # sin riesgo frente a la tasa libre de riesgo (p. ej., la propia cartera de CETES 28) el Sharpe no está definido
            "sharpe": _sharpe(ex, ppy) if ex.std() * np.sqrt(ppy) >= 1e-3 else float("nan"),
            "caida_maxima": float((eq / eq.cummax() - 1).min())}


def _holm(p: list[float]) -> list[float]:
    order = np.argsort(p)
    m, adj, run = len(p), [0.0] * len(p), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * p[i]))
        adj[i] = run
    return adj


def _allocation(market_key: str, exp: str, investor: str, n_perm: int = 300, seed: int = 0) -> dict:
    from stockcast.data import fred, market
    cfg, mkt, oos, panel, _, _, cost = _inputs(market_key)
    rng = np.random.default_rng(seed)
    fx = safe_price = None
    if investor == "MXN":
        from stockcast.data import banxico
        fx = market.close_matrix(market.load_prices(["MXN=X"], refresh=False))["MXN=X"]
        cet = banxico.cetes_prices(refresh=False)
        safe_price = cet[cet["ticker"] == "CETES28"].set_index("date")["close"]
    else:
        rf_rate = fred.load_fred(series={"DGS3MO": ""}, refresh=False, cache_name=f"fred_{market_key}")["DGS3MO"]
    out = {"market": market_key, "experiment": exp, "moneda": investor, "lambda": ALLOC_LAMBDA, "rows": []}
    for h, pred in oos.groupby("horizon"):
        pred = pred.drop(columns="horizon")
        bt = alloc_backtest(pred, panel, h, cost_bps=cost, fx=fx, safe_price=safe_price)
        if investor == "MXN":
            rf = pd.Series(_period_return(safe_price, list(bt.index)), index=bt.index)
        else:
            rf = (rf_rate.reindex(rf_rate.index.union(bt.index)).ffill().reindex(bt.index) / 100 * 5 / 252)
        perf = {s: _perf(bt[s], rf, PPY_W) for s in SCHEMES}
        active = bt["modelo"] - bt["paridad de riesgo"]
        ir = _sharpe(active, PPY_W)
        null = []
        for _ in range(n_perm):
            nb = alloc_backtest(pred, panel, h, schemes=("modelo",), cost_bps=cost, fx=fx, safe_price=safe_price,
                                rng=rng)
            null.append(_sharpe(nb["modelo"] - bt["paridad de riesgo"].reindex(nb.index), PPY_W))
        p = float((1 + np.sum(np.array(null) >= ir)) / (n_perm + 1))
        row = {"horizon": int(h), "carteras": perf, "ir_modelo_vs_paridad": ir, "p_ir": p,
               "activo_anual": float(active.mean() * PPY_W),
               "ir_modelo_vs_1N": _sharpe(bt["modelo"] - bt["1/N"], PPY_W),
               "semanas": int(len(bt)), "desde": str(bt.index.min().date()), "hasta": str(bt.index.max().date())}
        out["rows"].append(row)
        log.info("[%s] %s h=%d Sharpe: %s | IR modelo vs paridad %.2f (p=%.3f)", market_key, exp, h,
                 {s: round(v["sharpe"], 2) for s, v in perf.items()}, ir, p)
    adj = _holm([r["p_ir"] for r in out["rows"]])
    for r, a in zip(out["rows"], adj):
        r["p_ir_holm"] = a
    out["decision"] = ("candidata para seguimiento prospectivo" if any(r["ir_modelo_vs_paridad"] > 0 and r["p_ir_holm"] < 0.05
                                                                       for r in out["rows"]) else "no adoptada")
    _save(market_key, exp, out)
    return out


def _daily_nav(scheme: str, pred: pd.DataFrame, panel: pd.DataFrame, dates: list, kw: dict) -> pd.Series:
    """Valor diario de una cartera rebalanceada en `dates` (base 1): los pesos objetivo de cada fecha se operan al
    cierre de la sesión siguiente (retraso de ejecución) y se mantienen, con su deriva por precios, hasta el siguiente
    rebalanceo; el costo se cobra sobre el cambio de pesos. Para medir rendimientos entre fechas exactas (E22)."""
    lag = int(config.load().get("execution_lag", 0))
    score = pred["q0.5"].unstack("ticker")
    cols = list(score.columns)
    C = panel["close"].unstack("ticker").reindex(columns=cols).sort_index().ffill()
    S = score.reindex(index=dates, columns=cols).to_numpy()
    V = panel["vol_63"].unstack("ticker").reindex(index=dates, columns=cols).to_numpy()
    T = panel["sma200_ratio"].unstack("ticker").reindex(index=dates, columns=cols).to_numpy()
    groups = kw.get("groups") or {}
    G = np.array([groups.get(c, "–") for c in cols]) if groups else None
    cc = np.array([(kw.get("class_costs") or {}).get(groups.get(c, ""), kw.get("cost_bps", 0)) for c in cols]) / 1e4
    days = C.index
    exec_pos = [min(days.searchsorted(d) + lag, len(days) - 1) for d in dates]
    nav = pd.Series(np.nan, index=days)
    value, w_prev = 1.0, np.zeros(len(cols))
    for i, d in enumerate(dates):
        w = target_weights(scheme, S[i], V[i], T[i], cols, safe=kw.get("safe"), groups=G,
                           exclude=kw.get("exclude", ()), pair=kw.get("pair", ("SPY", "IEF")))
        start = exec_pos[i]
        stop = exec_pos[i + 1] if i + 1 < len(dates) else len(days) - 1
        value *= 1 - float(np.sum(np.abs(w - w_prev) * cc))
        px = C.iloc[start:stop + 1].to_numpy()
        rel = np.where(np.isfinite(px / px[0]), px / px[0], 1.0)
        held = rel @ w + (1 - w.sum())
        nav.iloc[start:stop + 1] = value * held
        value = float(nav.iloc[stop])
        drift = w * rel[-1]
        w_prev = drift / drift.sum() if drift.sum() > 0 else w
    return nav.dropna()


def e18(market_key: str = "multiactivo") -> dict:
    """E18 · Cartera balanceada en dólares: 1/N, paridad de riesgo, 60/40, tendencia y paridad con inclinación."""
    return _allocation(market_key, "E18", "USD")


def e19(market_key: str = "multiactivo") -> dict:
    """E19 · La misma comparación en pesos, con CETES 28 (Banxico) como activo seguro y tasa libre de riesgo."""
    return _allocation(market_key, "E19", "MXN")


E20_SPEC = {"safe": "CETES28", "exclude": ("CETES28",), "pair": ("NAFTRACISHRS.MX", "BONOM10"), "horizon": 21,
            "step": 21}


def e20(market_key: str = "cartera_mx", n_perm: int = 300, seed: int = 0) -> dict:
    """E20 · Cartera única en pesos: presupuesto de riesgo por clase, rebalanceo mensual, CETES 28 como activo seguro y
    tasa libre de riesgo, 60/40 local (NAFTRAC y Bono M a 10 años). Decisión sólo a 1 mes (subastas de deuda)."""
    cfg, mkt, oos, panel, _, _, cost = _inputs(market_key)
    sp = E20_SPEC
    h, step = sp["horizon"], sp["step"]
    ppy = 252 / step
    pred = oos[oos["horizon"] == h].drop(columns="horizon")
    kw = dict(cost_bps=cost, step=step, safe=sp["safe"], groups=mkt.sectors, exclude=sp["exclude"], pair=sp["pair"],
              class_costs=mkt.cost_bps_by_class)
    bt = alloc_backtest(pred, panel, h, schemes=SCHEMES + tuple(PROFILES), **kw)
    close = panel["close"].unstack("ticker")[sp["safe"]]
    rf = pd.Series(_period_return(close, list(bt.index)), index=bt.index)
    perf = {s_: _perf(bt[s_], rf, ppy) for s_ in SCHEMES + tuple(PROFILES)}
    # E22: rendimiento acumulado a 12 y 24 meses a la fecha del PDF de BBVA Invest, frente al publicado por BBVA, con el
    # valor diario de la cartera en las fechas exactas de la ventana (corrección del 1-dic-2026: la suma de periodos
    # mensuales abarcaba 13 periodos, unos 384 días, y rebasaba la fecha de corte; PREREGISTRO §17)
    lim = pd.Timestamp(BBVA_DATE)
    comp, windows = {}, {}
    for prof, (r12, r24) in BBVA_REPORTED.items():
        nav = _daily_nav(prof, pred, panel, list(bt.index), kw)
        acc = {}
        for m_ in (12, 24):
            a, b = nav.index[nav.index <= lim - pd.DateOffset(months=m_)].max(), nav.index[nav.index <= lim].max()
            acc[m_] = float(nav[b] / nav[a] - 1)
            windows[m_] = {"desde": str(a.date()), "hasta": str(b.date())}
        comp[prof] = {"reconstruido_12m": acc[12], "bbva_12m": r12, "reconstruido_24m": acc[24], "bbva_24m": r24}
    active = bt["modelo"] - bt["paridad de riesgo"]
    ir = _sharpe(active, ppy)
    rng = np.random.default_rng(seed)
    null = [_sharpe(alloc_backtest(pred, panel, h, schemes=("modelo",), rng=rng, **kw)["modelo"]
                    - bt["paridad de riesgo"], ppy) for _ in range(n_perm)]
    p = float((1 + np.sum(np.array(null) >= ir)) / (n_perm + 1))
    row = {"horizon": int(h), "carteras": perf, "ir_modelo_vs_paridad": ir, "p_ir": p, "p_ir_holm": p,
           "activo_anual": float(active.mean() * ppy), "ir_modelo_vs_1N": _sharpe(bt["modelo"] - bt["1/N"], ppy),
           "semanas": int(len(bt)), "periodos": "mensuales", "desde": str(bt.index.min().date()),
           "hasta": str(bt.index.max().date()), "comparacion_bbva": comp, "fecha_bbva": str(lim.date()),
           "ventanas_bbva": windows}
    out = {"market": market_key, "experiment": "E20", "moneda": "MXN", "lambda": ALLOC_LAMBDA, "rows": [row],
           "decision": "candidata para seguimiento prospectivo" if ir > 0 and p < 0.05 else "no adoptada"}
    log.info("[%s] E20 Sharpe: %s | IR modelo vs paridad %.2f (p=%.3f)", market_key,
             {k: round(v["sharpe"], 2) for k, v in perf.items()}, ir, p)
    _save(market_key, "E20", out)
    return out


def current_allocation(panel: pd.DataFrame, forecasts: pd.DataFrame, market_key: str | None = None) -> pd.DataFrame:
    """Composición vigente de las cinco carteras balanceadas con el último cierre (horizonte × cartera × activo).

    Usa el pronóstico mediano vigente de cada horizonte y la volatilidad de 63 días y la tendencia de 200 días del
    último dato de cada activo. Sin carteras traslapadas: es la cartera objetivo de la fecha. Con E20 en el mercado,
    aplica su especificación (presupuesto por clase, CETES 28 como activo seguro, 60/40 local). Sin pronósticos
    (mercado sin reestimación), se omite la cartera «modelo» y el resto se registra en el horizonte de la simulación."""
    mkt = config.market(market_key) if market_key else None
    spec = E20_SPEC if mkt is not None and "E20" in mkt.allocation else {}
    last = panel.groupby(level="ticker").tail(1).reset_index(level="date", drop=True)
    rows = []
    groups = list(forecasts.groupby("horizon")) if not forecasts.empty else \
        [(config.load()["backtest"]["horizon"], None)]
    for h, f in groups:
        if f is None:
            cols = sorted(last.index)
            S = np.zeros(len(cols))
        else:
            f = f.set_index("ticker")
            cols = sorted(set(f.index) & set(last.index))
            S = np.log1p(f.loc[cols, "ret_q0.5"].to_numpy(dtype=float))
        V = last.loc[cols, "vol_63"].to_numpy(dtype=float)
        T = last.loc[cols, "sma200_ratio"].to_numpy(dtype=float)
        G = np.array([mkt.sectors.get(c, "–") for c in cols]) if spec else None
        safe = spec.get("safe") or ("SHY" if "SHY" in cols else None)
        for sch in SCHEMES + (tuple(PROFILES) if spec else ()):
            if f is None and sch == "modelo":
                continue
            w = target_weights(sch, S, V, T, cols, safe=safe, groups=G, exclude=spec.get("exclude", ()),
                               pair=spec.get("pair", ("SPY", "IEF")))
            rows += [{"horizon": int(h), "cartera": sch, "ticker": t, "peso": float(x)} for t, x in zip(cols, w) if x > 0]
    return pd.DataFrame(rows)


# --- E23: plazos largos y combinación de plazos (diseño del 28 de noviembre de 2026, docs/PREREGISTRO.md §10) ---
LONG_HORIZONS = (63, 126, 189, 252, 504)
COMBO_HORIZONS = (5, 10, 21, 63, 126, 252)


def _add_long_targets(market_key: str, panel: pd.DataFrame, horizons, lag: int) -> pd.DataFrame:
    """Añade y_<h> (rendimiento ejecutable de t + lag a t + lag + h) para plazos que no están en el panel."""
    mkt = config.market(market_key)
    px = pipeline.market_prices(mkt, refresh=False)
    close = (px[px["ticker"].isin(mkt.tickers)].pivot_table(index="date", columns="ticker", values="close")
             .sort_index().ffill(limit=5))
    logc = np.log(close)
    out = panel.copy()
    for h in horizons:
        y = (logc.shift(-h - lag) - logc.shift(-lag)).stack().rename(f"y_{h}")
        out[f"y_{h}"] = y.reindex(out.index).astype("float32").to_numpy()
    return out


def e23(market_key: str, n_perm: int = 300, seed: int = 0) -> dict:
    """E23 · Plazos de 3 a 24 meses y combinación de plazos, con cartera sólo de compra y rebalanceo mensual."""
    from stockcast import parallel
    from stockcast.features import feature_columns
    cfg, mkt, oos_short, panel, _, top_k, cost = _inputs(market_key)
    lag = int(cfg.get("execution_lag", 0))
    q = cfg["quantiles"]
    panel = _add_long_targets(market_key, panel, LONG_HORIZONS, lag)
    feats = feature_columns(panel)
    eligible = cfg["gate"]["engines"]

    def task(h):   # en procesos hijos: LightGBM no se inicializa en el proceso principal
        o = {e: evaluation.oos_predictions(panel, feats, h, e, q, pipeline._model_params(e), cfg["model"]["cv_splits"])
             for e in ("ridge", "lightgbm")}
        qc = [f"q{x}" for x in q]
        ens = o["lightgbm"].copy()
        ens[qc] = (o["lightgbm"][qc] + o["ridge"].loc[ens.index, qc]) / 2
        o["ensemble"] = ens
        nested, _, _ = evaluation.nested_selection({e: o[e] for e in eligible if e in o})
        return h, nested

    preds = dict(parallel.map_tasks(task, LONG_HORIZONS))
    for h, g in oos_short.groupby("horizon"):
        preds[int(h)] = g.drop(columns="horizon")
    y_m = panel["y_21"]                       # rendimiento mensual ejecutable: base de las carteras
    ppy = 12.0
    rng = np.random.default_rng(seed)
    borrow = cfg["backtest"]["borrow_bps_annual"]

    def evaluate(name, pred, horizon):
        bt = _long_only(pred, y_m, horizon, top_k, cost, None, step=21)
        if bt.empty:
            return None
        ir = _sharpe(bt["activo_universo"], ppy)
        null = np.array([_sharpe(_long_only(pred, y_m, horizon, top_k, cost, None, rng, step=21)["activo_universo"], ppy)
                         for _ in range(n_perm)])
        ls = evaluation.backtest(pred, horizon, top_k, cost, None, borrow, y_step=y_m, step=21)
        m = evaluation.metrics(pred, q) if "y" in pred else {}
        eq = (1 + bt["larga"]).cumprod()
        return {"senal": name, "horizon": int(horizon), "ic": m.get("ic"), "sharpe_larga": _sharpe(bt["larga"], ppy),
                "rendimiento_anual": float(eq.iloc[-1] ** (ppy / len(eq)) - 1),
                "caida_maxima": float((eq / eq.cummax() - 1).min()),
                "ir_frente_universo": ir, "p_ir": float((1 + np.sum(null >= ir)) / (n_perm + 1)),
                "activo_anual": float(bt["activo_universo"].mean() * ppy),
                "sharpe_long_short": _sharpe(ls["long_short"], ppy) if "long_short" in ls else None,
                "meses": int(len(bt)), "desde": str(bt.index.min().date()), "hasta": str(bt.index.max().date())}

    rows = [evaluate(f"plazo de {h} días", preds[h], h) for h in LONG_HORIZONS]
    # combinación: promedio del percentil del pronóstico en cada plazo, con igual peso; se mantiene un mes
    ranks = [preds[h]["q0.5"].groupby(level="date").rank(pct=True).rename(h) for h in COMBO_HORIZONS if h in preds]
    combo = pd.concat(ranks, axis=1).dropna()
    cpred = pd.DataFrame({"q0.5": combo.mean(axis=1)})
    cpred["y"] = y_m.reindex(cpred.index)       # rendimiento realizado a un mes (plazo de tenencia de la combinación)
    for x in q:                                 # sólo el valor central ordena; el intervalo no aplica a la combinación
        cpred[f"q{x}"] = cpred["q0.5"]
    rows.append(evaluate("combinación de plazos", cpred, 21))
    rows = [r for r in rows if r]
    adj = _holm([r["p_ir"] for r in rows])
    for r, a in zip(rows, adj):
        r["p_ir_holm"] = a
        r["decision"] = "candidata" if r["ir_frente_universo"] > 0 and a < 0.05 else "no adoptada"
        log.info("[%s] E23 %-22s IC %s | sólo compra: Sharpe %.2f, IR %.2f (p Holm %.3f) | L-S %s", market_key,
                 r["senal"], None if r["ic"] is None else round(r["ic"], 3), r["sharpe_larga"], r["ir_frente_universo"],
                 a, None if r["sharpe_long_short"] is None else round(r["sharpe_long_short"], 2))
    out = {"market": market_key, "experiment": "E23", "rows": rows}
    _save(market_key, "E23", out)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# E25 · Cartera simplificada por clase, liquidez y plataforma (docs/PREREGISTRO.md §15); E26 · vehículo estricto (§16)
E25_SPEC = {"market": "cartera_total", "ks": (1, 2, 3), "schemes": ("1/N", "tendencia"),
            "compare": ("perfil moderado (BBVA)",), "horizon": 21, "step": 21, "block": 6, "n_boot": 5000,
            "n_rand": 300, "margin_ret": -0.01, "margin_dd": -0.02, "amounts": (50_000, 200_000, 1_000_000),
            "benchmarks": ("SPY", "NAFTRACISHRS.MX", "CETES28"), "start": "2016-01-01"}


def _stationary_boot_mean(x: np.ndarray, n_boot: int, block: float, rng) -> np.ndarray:
    """Medias de remuestreo estacionario por bloques (Politis y Romano, 1994) con longitud media `block`."""
    return x[_stationary_boot_idx(len(x), n_boot, block, rng)].mean(axis=1)


def _stationary_boot_idx(n: int, n_boot: int, block: float, rng) -> np.ndarray:
    pos = np.arange(n)
    starts = rng.integers(n, size=(n_boot, n))
    new = rng.random((n_boot, n)) < 1 / block
    new[:, 0] = True
    last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
    return (np.take_along_axis(starts, last, axis=1) + pos - last) % n


def _simple_context(refresh: bool) -> dict:
    """Insumos comunes de E25 y E26: panel de la cartera total, rejillas (principal desde 2016 y completa), cartera
    completa de referencia, tasa libre de riesgo y clave de liquidez."""
    from stockcast import simplified
    from stockcast.data import market
    sp = E25_SPEC
    mk = sp["market"]
    m = config.market(mk)
    if refresh:   # instrumentos del universo y cotizaciones locales del SIC
        market.load_prices(sorted(set(simplified.local_quotes(m.tickers).values())), refresh=True)
    panel = pipeline.load_inputs(mk, refresh=False, with_news=False)["panel"]
    key_of_date, liq_loc = simplified.liquidity_key(m, refresh=False)
    h, step = sp["horizon"], sp["step"]
    cost = m.cost_bps if m.cost_bps is not None else config.load()["backtest"]["cost_bps"]
    pred_full = pd.DataFrame({"q0.5": 0.0}, index=panel.index)
    counts = simplified.session_counts(pred_full["q0.5"].unstack("ticker"))
    grid_all = list(counts[counts >= 5].index)[::step]
    grid = [d for d in grid_all if d >= pd.Timestamp(sp["start"])]
    base = dict(cost_bps=cost, step=step, safe="CETES28", groups=m.sectors, pair=("NAFTRACISHRS.MX", "BONOM10"),
                class_costs=m.cost_bps_by_class)
    close = panel["close"].unstack("ticker")
    ctx = {"m": m, "mk": mk, "panel": panel, "sectors": m.sectors, "key": key_of_date, "liq_loc": liq_loc,
           "h": h, "ppy": 252 / step, "close": close, "avail": simplified.availability(panel), "base": base,
           "pred_full": pred_full, "sessions": list(counts[counts >= 5].index)}
    for name, g, schemes in (("main", grid, sp["schemes"] + sp["compare"]), ("all", grid_all, sp["schemes"])):
        kw = {**base, "dates": g}
        full = alloc_backtest(pred_full, panel, h, schemes=schemes, exclude=("CETES28",), **kw)
        rf = pd.Series(_period_return(close["CETES28"], list(full.index)), index=full.index)
        ctx[name] = {"grid": g, "kw": kw, "full": full, "rf": rf}
    return ctx


def _simple_run(ctx: dict, period: str, sel_rows: dict, schemes) -> pd.DataFrame:
    """Backtest de una selección (fecha → instrumentos); CETES 28, activo seguro de la tendencia, se añade fuera de
    los presupuestos por clase si la selección no lo incluye (como en la cartera completa)."""
    p = ctx[period]
    excl = ()
    if not any("CETES28" in v for v in sel_rows.values()):
        sel_rows, excl = {d: set(v) | {"CETES28"} for d, v in sel_rows.items()}, ("CETES28",)
    idx = pd.MultiIndex.from_tuples([(d, t) for d in p["grid"] for t in sorted(sel_rows.get(d, ()))],
                                    names=["date", "ticker"])
    return alloc_backtest(pd.DataFrame({"q0.5": 0.0}, index=idx), ctx["panel"], ctx["h"], schemes=schemes,
                          exclude=excl, **p["kw"])


def _compare_full(ctx: dict, period: str, bt: pd.DataFrame, s: str, rng) -> dict:
    """Simplificada frente a completa: diferencia de rendimiento con IC al 90% (remuestreo estacionario), caída y
    error de seguimiento."""
    sp, p, ppy = E25_SPEC, ctx[period], ctx["ppy"]
    a, b = bt[s].reindex(p["full"].index), p["full"][s]
    diff = (a - b).dropna().to_numpy()
    boot = _stationary_boot_mean(diff, sp["n_boot"], sp["block"], rng) * ppy
    pa, pb = _perf(a, p["rf"], ppy), _perf(b, p["rf"], ppy)
    lo, hi = np.quantile(boot, [0.05, 0.95])
    d_ret = pa["rendimiento_anual"] - pb["rendimiento_anual"]
    d_dd = pa["caida_maxima"] - pb["caida_maxima"]
    return {"cartera": s, "simplificada": pa, "completa": pb, "diferencia_rendimiento": d_ret,
            "diferencia_media_anual": float(diff.mean() * ppy), "ic90": [float(lo), float(hi)],
            "diferencia_caida": d_dd,
            "p_diferencia": float(np.mean(np.abs(boot - boot.mean()) >= abs(diff.mean() * ppy))),
            "seguimiento": float((a - b).std() * np.sqrt(ppy)),
            "equivalencia": ("demostrada" if lo > sp["margin_ret"] and d_dd >= sp["margin_dd"] else
                             "puntual" if d_ret >= sp["margin_ret"] and d_dd >= sp["margin_dd"] else "no")}


def e25(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E25 · Cartera simplificada: k instrumentos por clase (vehículo diversificado, liquidez en México, plazo) frente
    a la cartera completa; regla de liquidez frente a selecciones al azar; montos reales y fracciones (§15)."""
    from stockcast import simplified
    sp = E25_SPEC
    ctx = _simple_context(refresh)
    mk, panel, sectors, ppy = ctx["mk"], ctx["panel"], ctx["sectors"], ctx["ppy"]
    main = ctx["main"]
    full, rf, close = main["full"], main["rf"], ctx["close"]
    schemes = sp["schemes"] + sp["compare"]
    rng = np.random.default_rng(seed)
    out = {"market": mk, "experiment": "E25", "universo": len(ctx["m"].tickers),
           "desde": str(full.index.min().date()), "hasta": str(full.index.max().date()), "meses": int(len(full)),
           "completa": {s: _perf(full[s], rf, ppy) for s in schemes}, "h1": [], "h2": [],
           "referencias": {t: _perf(pd.Series(_period_return(close[t], list(full.index)), index=full.index), rf, ppy)
                           for t in sp["benchmarks"] if t in close}}
    strict = False   # regla de E25; la regla vigente del panel (E26) está en simplified.STRICT_VEHICLE
    pvals = []
    for k in sp["ks"]:
        sel = simplified.selection(panel, main["grid"], sectors, k, ctx["key"], strict, ctx["avail"])
        bt = _simple_run(ctx, "main", sel, schemes)
        for s in schemes:
            row = {"k": k, **_compare_full(ctx, "main", bt, s, rng),
                   "instrumentos_medios": float(np.mean([len(v) for v in sel.values()]))}
            if s in sp["schemes"]:
                pvals.append(row["p_diferencia"])
            else:
                row.pop("equivalencia")
            out["h1"].append(row)
            log.info("[E25] k=%d %-24s %.2f%% vs %.2f%% (IC90 %.2f a %.2f pp) caída %.1f%% vs %.1f%% → %s", k, s,
                     100 * row["simplificada"]["rendimiento_anual"], 100 * row["completa"]["rendimiento_anual"],
                     100 * row["ic90"][0], 100 * row["ic90"][1], 100 * row["simplificada"]["caida_maxima"],
                     100 * row["completa"]["caida_maxima"], row.get("equivalencia", "comparación"))
    tested = [r for r in out["h1"] if "equivalencia" in r]
    for r, a in zip(tested, _holm(pvals)):
        r["p_holm"] = a
    # sensibilidad: historia completa del panel (mismas reglas)
    allp = ctx["all"]
    out["sensibilidad"] = {"desde": str(allp["full"].index.min().date()), "meses": int(len(allp["full"])), "rows": []}
    for k in sp["ks"]:
        sel = simplified.selection(panel, allp["grid"], sectors, k, ctx["key"], strict, ctx["avail"])
        bt = _simple_run(ctx, "all", sel, sp["schemes"])
        out["sensibilidad"]["rows"] += [{"k": k, **_compare_full(ctx, "all", bt, s, rng)} for s in sp["schemes"]]
    # sensibilidad a la fase de la rejilla mensual (azar del calendario de rebalanceo; Hoffstein, Faber y Braun, 2020):
    # las 21 rejillas posibles del periodo principal, con k = 3
    out["fases"] = []
    for off in range(sp["step"]):
        g = [d for d in ctx["sessions"][off::sp["step"]] if d >= pd.Timestamp(sp["start"])]
        kw_ = {**ctx["base"], "dates": g}
        full_ = alloc_backtest(ctx["pred_full"], panel, ctx["h"], schemes=sp["schemes"], exclude=("CETES28",), **kw_)
        ctx["fase"] = {"grid": g, "kw": kw_, "full": full_,
                       "rf": pd.Series(_period_return(close["CETES28"], list(full_.index)), index=full_.index)}
        sel = simplified.selection(panel, g, sectors, 3, ctx["key"], strict, ctx["avail"])
        bt = _simple_run(ctx, "fase", sel, sp["schemes"])
        for s in sp["schemes"]:
            c = _compare_full(ctx, "fase", bt, s, rng)
            out["fases"].append({"fase": off, "cartera": s, "completa": c["completa"]["rendimiento_anual"],
                                 "simplificada": c["simplificada"]["rendimiento_anual"],
                                 "caida_completa": c["completa"]["caida_maxima"],
                                 "caida_simplificada": c["simplificada"]["caida_maxima"],
                                 "diferencia_rendimiento": c["diferencia_rendimiento"], "ic90": c["ic90"],
                                 "diferencia_caida": c["diferencia_caida"], "equivalencia": c["equivalencia"]})
    ctx.pop("fase")
    # H2: regla completa frente a 300 órdenes al azar (k = 1), con el mismo calendario y la misma permanencia
    perf1 = {r["cartera"]: r["simplificada"] for r in out["h1"] if r["k"] == 1}
    null = {s: [] for s in sp["schemes"]}
    tickers = sorted(sectors)
    for _ in range(sp["n_rand"]):
        rank = dict(zip(tickers, rng.permutation(len(tickers))))
        # clases renombradas: sin prioridad de vehículo ni de plazo, sólo el orden al azar
        sel = simplified.selection(panel, main["grid"], {t: sectors[t] + " " for t in tickers}, 1,
                                   lambda d: (lambda t: rank[t]), avail=ctx["avail"])
        bt = _simple_run(ctx, "main", sel, sp["schemes"])
        for s in sp["schemes"]:
            null[s].append(_perf(bt[s].reindex(full.index), rf, ppy))
    for s in sp["schemes"]:
        sh = np.array([x["sharpe"] for x in null[s]])
        rr = np.array([x["rendimiento_anual"] for x in null[s]])
        out["h2"].append({"cartera": s, "sharpe_regla": perf1[s]["sharpe"], "sharpe_azar_mediana": float(np.median(sh)),
                          "percentil_sharpe": float(np.mean(sh < perf1[s]["sharpe"])),
                          "rendimiento_regla": perf1[s]["rendimiento_anual"],
                          "rendimiento_azar_mediana": float(np.median(rr)),
                          "percentil_rendimiento": float(np.mean(rr < perf1[s]["rendimiento_anual"])),
                          "decision": "regla adoptada" if perf1[s]["sharpe"] > np.median(sh) else "regla no superior"})
        log.info("[E25] H2 %s: Sharpe regla %.2f vs azar mediana %.2f (percentil %.0f%%)", s, perf1[s]["sharpe"],
                 np.median(sh), 100 * out["h2"][-1]["percentil_sharpe"])
    # decisión H1: menor k con equivalencia demostrada en ambas carteras; si no, menor con equivalencia puntual
    eq = {k: {r["equivalencia"] for r in tested if r["k"] == k} for k in sp["ks"]}
    k_dem = [k for k in sp["ks"] if eq[k] == {"demostrada"}]
    k_pun = [k for k in sp["ks"] if eq[k] <= {"demostrada", "puntual"}]
    out["k_elegido"] = k_dem[0] if k_dem else (k_pun[0] if k_pun else None)
    out["evidencia_h1"] = "demostrada" if k_dem else ("débil (puntual)" if k_pun else "sin equivalencia")
    # H4: cartera vigente con montos reales, títulos enteros (BBVA) y fracciones en ETF del SIC (GBM+)
    k_use = out["k_elegido"] or sp["ks"][-1]
    cur = simplified.current(panel, mk, ks=(k_use,), schemes=sp["schemes"], strict=strict)
    udi = simplified.udi_value()
    out["vigente"] = {"fecha": str(pd.Timestamp(cur["fecha"].iloc[0]).date()), "k": k_use, "carteras": {}}
    for s, c in cur.groupby("cartera"):
        ws, px = c.set_index("ticker")["peso"], c.set_index("ticker")["precio"]
        sic = set(c.loc[c["sic"], "ticker"])
        sim = {str(amt): {"BBVA (títulos enteros)": simplified.deviation(simplified.buy(ws, px, sectors, amt, udi,
                                                                                         set())),
                          "GBM+ (fracciones en ETF del SIC)":
                              simplified.deviation(simplified.buy(ws, px, sectors, amt, udi, sic))}
               for amt in sp["amounts"]}
        out["vigente"]["carteras"][s] = {
            "pesos": {r.ticker: {"peso": r.peso, "clase": r.clase, "precio": r.precio,
                                 "liquidez_mexico_mdp": r.liquidez_mexico / 1e6}
                      for r in c.sort_values("peso", ascending=False).itertuples()},
            "montos": sim}
    out["monto_minimo_bbva"] = {
        s: min([int(a) for a, v in c["montos"].items() if not v["BBVA (títulos enteros)"]["fuera_de_banda"]],
               default=None) for s, c in out["vigente"]["carteras"].items()}
    _save(mk, "E25", out)
    return out


def e26(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E26 · Prioridad estricta del vehículo diversificado frente a la regla de E25 (§16): riesgo propio de la clase
    Acciones México (H5a), equivalencia con la cartera completa (H5b) y error de seguimiento (H5c)."""
    from stockcast import simplified
    sp = E25_SPEC
    ctx = _simple_context(refresh)
    mk, panel, sectors, ppy = ctx["mk"], ctx["panel"], ctx["sectors"], ctx["ppy"]
    cls = "Acciones México"
    R = np.expm1(panel[f"y_{sp['step']}"].unstack("ticker"))
    rng = np.random.default_rng(seed)
    out = {"market": mk, "experiment": "E26", "clase": cls, "principal": [], "sensibilidad": []}
    for period, key in (("main", "principal"), ("all", "sensibilidad")):
        p = ctx[period]
        for k in sp["ks"]:
            sels = {rule: simplified.selection(panel, p["grid"], sectors, k, ctx["key"], rule == "estricta",
                                               ctx["avail"]) for rule in ("E25", "estricta")}
            bts = {rule: _simple_run(ctx, period, sel, sp["schemes"]) for rule, sel in sels.items()}
            sleeve = {}
            for rule, sel in sels.items():   # rendimiento mensual de la clase: igual peso entre sus elegidos
                r = pd.Series({d: R.loc[d, [t for t in sel[d] if sectors.get(t) == cls]].mean()
                               for d in p["grid"] if d in R.index}).dropna()
                sleeve[rule] = r
            vol = {rule: float(r.std() * np.sqrt(ppy)) for rule, r in sleeve.items()}
            members = {rule: sorted({t for d in p["grid"] for t in sel[d] if sectors.get(t) == cls})
                       for rule, sel in sels.items()}
            last = {rule: sorted(t for t in sel[p["grid"][-1]] if sectors.get(t) == cls) for rule, sel in sels.items()}
            for s in sp["schemes"]:
                cmp = {rule: _compare_full(ctx, period, bt, s, rng) for rule, bt in bts.items()}
                # H5c: diferencia del error de seguimiento entre reglas (estricta − E25), remuestreo pareado
                full = p["full"][s]
                da = (bts["estricta"][s].reindex(full.index) - full).to_numpy()
                db = (bts["E25"][s].reindex(full.index) - full).to_numpy()
                ok = ~np.isnan(da) & ~np.isnan(db)
                idx = _stationary_boot_idx(int(ok.sum()), sp["n_boot"], sp["block"], rng)
                te = (da[ok][idx].std(axis=1) - db[ok][idx].std(axis=1)) * np.sqrt(ppy)
                row = {"k": k, "cartera": s,
                       "volatilidad_clase": vol, "h5a": vol["estricta"] < vol["E25"],
                       "equivalencia": {r: c["equivalencia"] for r, c in cmp.items()},
                       "h5b": cmp["estricta"]["equivalencia"] == "demostrada",
                       "rendimiento": {r: c["simplificada"]["rendimiento_anual"] for r, c in cmp.items()},
                       "caida": {r: c["simplificada"]["caida_maxima"] for r, c in cmp.items()},
                       "ic90_frente_completa": {r: c["ic90"] for r, c in cmp.items()},
                       "seguimiento": {r: c["seguimiento"] for r, c in cmp.items()},
                       "dif_seguimiento_ic90": [float(x) for x in np.quantile(te, [0.05, 0.95])],
                       "completa": cmp["E25"]["completa"]["rendimiento_anual"],
                       "instrumentos_clase": members, "clase_al_final": last}
                out[key].append(row)
                log.info("[E26] %s k=%d %-10s vol. clase %.1f%% (E25) → %.1f%% (estricta); rend. %.2f%% → %.2f%%; "
                         "seguimiento %.2f → %.2f; equivalencia %s → %s", key, k, s, 100 * vol["E25"],
                         100 * vol["estricta"], 100 * row["rendimiento"]["E25"], 100 * row["rendimiento"]["estricta"],
                         100 * row["seguimiento"]["E25"], 100 * row["seguimiento"]["estricta"],
                         row["equivalencia"]["E25"], row["equivalencia"]["estricta"])
    k3 = [r for r in out["principal"] if r["k"] == 3]
    out["adoptada"] = bool(k3) and all(r["h5a"] and r["h5b"] for r in k3)
    out["decision"] = ("regla del vehículo estricto adoptada" if out["adoptada"] else
                       "se conserva la regla de E25")
    log.info("[E26] decisión: %s", out["decision"])
    _save(mk, "E26", out)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# E27 · Un solo vehículo por índice; E28 · número de instrumentos por clase, fijo o dinámico (docs/PREREGISTRO.md §18)
E28_FIXED = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 20, 30)
E28_TAU = 0.05                  # umbral principal del número dinámico (error de seguimiento ex ante por clase)
E28_TAU_SENS = (0.025, 0.10)    # sensibilidad (descriptiva)
E28_AMOUNTS = (50_000, 200_000, 1_000_000, 2_000_000)
E28_MIN_SEARCH = (50_000, 100_000, 200_000, 500_000, 1_000_000, 2_000_000, 5_000_000)
MIN_PHASES = 14


def _phase_contexts(ctx: dict) -> list[str]:
    """Las 21 rejillas posibles del periodo principal con su cartera completa (Hoffstein, Faber y Braun, 2020)."""
    sp, names = E25_SPEC, []
    for off in range(sp["step"]):
        g = [d for d in ctx["sessions"][off::sp["step"]] if d >= pd.Timestamp(sp["start"])]
        kw_ = {**ctx["base"], "dates": g}
        full_ = alloc_backtest(ctx["pred_full"], ctx["panel"], ctx["h"], schemes=sp["schemes"], exclude=("CETES28",),
                               **kw_)
        name = f"fase{off}"
        ctx[name] = {"grid": g, "kw": kw_, "full": full_,
                     "rf": pd.Series(_period_return(ctx["close"]["CETES28"], list(full_.index)), index=full_.index)}
        names.append(name)
    return names


def _index_of(t: str) -> str:
    from stockcast import simplified
    for name, subs in simplified.INDEX_GROUPS.items():
        if any(t in s for s in subs):
            return name
    return t


def e27(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E27 · Un solo vehículo por índice (§18). Nivel individual (H6): ¿el costo neto de 3 años anticipa el siguiente
    año frente al vehículo más líquido? Nivel de grupo (H7): diversificación, equivalencia, fases y seguimiento."""
    from stockcast import simplified
    sp = E25_SPEC
    ctx = _simple_context(refresh)
    mk, panel, sectors, ppy, close = ctx["mk"], ctx["panel"], ctx["sectors"], ctx["ppy"], ctx["close"]
    rng = np.random.default_rng(seed)
    out = {"market": mk, "experiment": "E27", "grupos": {k: [list(s) for s in v] for k, v in
                                                          simplified.INDEX_GROUPS.items()}, "h6": [], "h7": []}
    # H6: costo neto pasado frente al vehículo más líquido, rendimiento de los 12 meses siguientes (historia completa)
    rec: list = []
    simplified.selection(panel, ctx["all"]["grid"], sectors, 3, ctx["key"], False, ctx["avail"],
                         exclude_fn=simplified.one_per_index(close, "costo", rec))
    sessions = close.index
    seen = set()
    for r in rec:
        if r["por_costo"] is None or (r["fecha"].year, r["indice"], tuple(r["miembros"])) in seen:
            continue
        seen.add((r["fecha"].year, r["indice"], tuple(r["miembros"])))
        i0 = sessions.searchsorted(r["fecha"]) + 1          # ejecución al día siguiente
        i1 = i0 + 252
        if i1 >= len(sessions):
            continue
        fwd = {t: float(close[t].iloc[i1] / close[t].iloc[i0] - 1) for t in r["miembros"]
               if pd.notna(close[t].iloc[i0]) and pd.notna(close[t].iloc[i1])}
        if r["por_costo"] not in fwd or r["por_liquidez"] not in fwd:
            continue
        out["h6"].append({"año": r["fecha"].year, "indice": r["indice"], "miembros": r["miembros"],
                          "rend_3a": r["rend_3a"], "por_costo": r["por_costo"], "por_liquidez": r["por_liquidez"],
                          "siguiente_12m": fwd,
                          "costo_menos_liquidez": fwd[r["por_costo"]] - fwd[r["por_liquidez"]],
                          "costo_menos_promedio": fwd[r["por_costo"]] - float(np.mean(list(fwd.values())))})
    differ = [x["costo_menos_liquidez"] for x in out["h6"] if x["por_costo"] != x["por_liquidez"]]
    out["h6_resumen"] = {"observaciones": len(out["h6"]), "difieren": len(differ),
                         "media_costo_menos_liquidez": float(np.mean(differ)) if differ else None,
                         "favorables": int(sum(x > 0 for x in differ)),
                         "media_costo_menos_promedio": float(np.mean([x["costo_menos_promedio"] for x in out["h6"]]))
                         if out["h6"] else None}
    crit = "costo" if not differ or np.mean(differ) >= 0 else "liquidez"
    out["criterio"] = crit
    log.info("[E27] H6: %d observaciones, %d con distinto elegido, media costo − liquidez %s → criterio %s",
             len(out["h6"]), len(differ), out["h6_resumen"]["media_costo_menos_liquidez"], crit)
    # H7: regla «un vehículo por índice» frente a E25
    R = np.expm1(panel[f"y_{sp['step']}"].unstack("ticker"))
    excl = simplified.one_per_index(close, crit)
    groups_cls = ("Acciones globales", "Acciones México")
    for period, label in (("main", "principal"), ("all", "sensibilidad")):
        p = ctx[period]
        for k in sp["ks"]:
            sels = {"E25": simplified.selection(panel, p["grid"], sectors, k, ctx["key"], False, ctx["avail"]),
                    "un vehículo por índice": simplified.selection(panel, p["grid"], sectors, k, ctx["key"], False,
                                                                   ctx["avail"], exclude_fn=excl)}
            bts = {rule: _simple_run(ctx, period, sel, sp["schemes"]) for rule, sel in sels.items()}
            div = {}
            for rule, sel in sels.items():
                div[rule] = {}
                for cls in groups_cls:
                    rr = pd.Series({d: R.loc[d, [t for t in sel[d] if sectors.get(t) == cls]].mean()
                                    for d in p["grid"] if d in R.index}).dropna()
                    idx = [len({_index_of(t) for t in sel[d] if sectors.get(t) == cls}) for d in p["grid"]]
                    n = [len([t for t in sel[d] if sectors.get(t) == cls]) for d in p["grid"]]
                    div[rule][cls] = {"volatilidad": float(rr.std() * np.sqrt(ppy)),
                                      "indices_distintos_medios": float(np.mean(idx)),
                                      "instrumentos_medios": float(np.mean(n)),
                                      "al_final": sorted(t for t in sel[p["grid"][-1]] if sectors.get(t) == cls)}
            for s in sp["schemes"]:
                cmp = {rule: _compare_full(ctx, period, bt, s, rng) for rule, bt in bts.items()}
                full = p["full"][s]
                da = (bts["un vehículo por índice"][s].reindex(full.index) - full).to_numpy()
                db = (bts["E25"][s].reindex(full.index) - full).to_numpy()
                ok = ~np.isnan(da) & ~np.isnan(db)
                idx = _stationary_boot_idx(int(ok.sum()), sp["n_boot"], sp["block"], rng)
                te = (da[ok][idx].std(axis=1) - db[ok][idx].std(axis=1)) * np.sqrt(ppy)
                row = {"periodo": label, "k": k, "cartera": s, "diversificacion": div,
                       "equivalencia": {r: c["equivalencia"] for r, c in cmp.items()},
                       "rendimiento": {r: c["simplificada"]["rendimiento_anual"] for r, c in cmp.items()},
                       "caida": {r: c["simplificada"]["caida_maxima"] for r, c in cmp.items()},
                       "ic90_frente_completa": {r: c["ic90"] for r, c in cmp.items()},
                       "seguimiento": {r: c["seguimiento"] for r, c in cmp.items()},
                       "dif_seguimiento_ic90": [float(x) for x in np.quantile(te, [0.05, 0.95])],
                       "completa": cmp["E25"]["completa"]["rendimiento_anual"],
                       "caida_completa": cmp["E25"]["completa"]["caida_maxima"]}
                out["h7"].append(row)
                log.info("[E27] %s k=%d %-10s rend. %.2f%% → %.2f%% (completa %.2f%%); caída %.1f%% → %.1f%%; "
                         "IC90 %s; equivalencia %s → %s", label, k, s, 100 * row["rendimiento"]["E25"],
                         100 * row["rendimiento"]["un vehículo por índice"], 100 * row["completa"],
                         100 * row["caida"]["E25"], 100 * row["caida"]["un vehículo por índice"],
                         np.round(100 * np.array(row["ic90_frente_completa"]["un vehículo por índice"]), 2),
                         row["equivalencia"]["E25"], row["equivalencia"]["un vehículo por índice"])
    # H7c: fases, k = 3
    out["fases"] = []
    for name in _phase_contexts(ctx):
        sel = simplified.selection(panel, ctx[name]["grid"], sectors, 3, ctx["key"], False, ctx["avail"],
                                   exclude_fn=excl)
        bt = _simple_run(ctx, name, sel, sp["schemes"])
        for s in sp["schemes"]:
            c = _compare_full(ctx, name, bt, s, rng)
            out["fases"].append({"fase": int(name[4:]), "cartera": s, "completa": c["completa"]["rendimiento_anual"],
                                 "simplificada": c["simplificada"]["rendimiento_anual"],
                                 "diferencia_rendimiento": c["diferencia_rendimiento"], "ic90": c["ic90"],
                                 "diferencia_caida": c["diferencia_caida"], "equivalencia": c["equivalencia"]})
    out["fases_equivalentes"] = {s: int(sum(f["equivalencia"] == "demostrada" for f in out["fases"]
                                            if f["cartera"] == s)) for s in sp["schemes"]}
    k3 = [r for r in out["h7"] if r["periodo"] == "principal" and r["k"] == 3]
    h7b = all(r["equivalencia"]["un vehículo por índice"] == "demostrada" for r in k3)
    h7c = all(v >= MIN_PHASES for v in out["fases_equivalentes"].values())
    out["h7b"], out["h7c"] = h7b, h7c
    out["adoptada"] = bool(h7b and h7c)
    out["decision"] = "regla «un vehículo por índice» adoptada" if out["adoptada"] else "se conserva la regla de E25"
    log.info("[E27] fases equivalentes %s; H7b %s, H7c %s → %s", out["fases_equivalentes"], h7b, h7c, out["decision"])
    _save(mk, "E27", out)
    return out


def e28(market_key: str | None = None, refresh: bool = False, seed: int = 0, one_index: bool | None = None,
        criterion: str | None = None) -> dict:
    """E28 · Número de instrumentos por clase (§18): k fijo de 1 a 30 y número dinámico por clase (error de seguimiento
    ex ante ≤ τ; Elton y Gruber, 1977), con la regla de selección del resultado de E27."""
    from stockcast import simplified
    sp = E25_SPEC
    ctx = _simple_context(refresh)
    mk, panel, sectors = ctx["mk"], ctx["panel"], ctx["sectors"]
    one_index = simplified.ONE_PER_INDEX if one_index is None else one_index
    criterion = criterion or simplified.COST_CRITERION
    rng = np.random.default_rng(seed)
    phases = _phase_contexts(ctx)
    cands = [("fijo", k) for k in E28_FIXED] + [("dinámico", t) for t in (E28_TAU,) + E28_TAU_SENS]
    out = {"market": mk, "experiment": "E28", "regla_e27": {"un_vehiculo_por_indice": one_index,
                                                             "criterio": criterion},
           "tau_principal": E28_TAU, "candidatos": []}
    udi = simplified.udi_value()
    for kind, val in cands:
        kw = simplified.rule_kwargs(panel, k_rule=val if kind == "dinámico" else int(val), one_index=one_index,
                                    criterion=criterion)
        k_int = int(val) if kind == "fijo" else 0
        row = {"tipo": kind, "valor": val, "etiqueta": f"k = {val}" if kind == "fijo" else f"dinámico τ = {val:.1%}",
               "principal": {}, "sensibilidad": {}, "fases_equivalentes": {}}
        krec: list = []
        sel = simplified.selection(panel, ctx["main"]["grid"], sectors, k_int, ctx["key"], False, ctx["avail"],
                                   ks_record=krec, **kw)
        row["instrumentos_medios"] = float(np.mean([len(v) for v in sel.values()]))
        row["instrumentos_al_final"] = len(sel[ctx["main"]["grid"][-1]])
        if krec:
            kr = pd.DataFrame(krec).drop_duplicates(["clase", "fecha"])
            row["k_por_clase"] = {c: {"medio": float(g["k"].mean()), "min": int(g["k"].min()),
                                      "max": int(g["k"].max()), "disponibles": float(g["disponibles"].mean()),
                                      "ultimo": int(g.sort_values("fecha")["k"].iloc[-1])}
                                  for c, g in kr.groupby("clase")}
        bt = _simple_run(ctx, "main", sel, sp["schemes"])
        for s in sp["schemes"]:
            c = _compare_full(ctx, "main", bt, s, rng)
            row["principal"][s] = {"rendimiento": c["simplificada"]["rendimiento_anual"],
                                   "caida": c["simplificada"]["caida_maxima"],
                                   "volatilidad": c["simplificada"]["volatilidad"],
                                   "completa": c["completa"]["rendimiento_anual"],
                                   "caida_completa": c["completa"]["caida_maxima"],
                                   "diferencia": c["diferencia_rendimiento"], "ic90": c["ic90"],
                                   "diferencia_caida": c["diferencia_caida"], "seguimiento": c["seguimiento"],
                                   "equivalencia": c["equivalencia"]}
        sel_all = simplified.selection(panel, ctx["all"]["grid"], sectors, k_int, ctx["key"], False, ctx["avail"],
                                       **kw)
        bt_all = _simple_run(ctx, "all", sel_all, sp["schemes"])
        for s in sp["schemes"]:
            c = _compare_full(ctx, "all", bt_all, s, rng)
            row["sensibilidad"][s] = {"rendimiento": c["simplificada"]["rendimiento_anual"],
                                      "completa": c["completa"]["rendimiento_anual"],
                                      "diferencia": c["diferencia_rendimiento"], "equivalencia": c["equivalencia"]}
        cnt = {s: 0 for s in sp["schemes"]}
        for name in phases:
            sel_p = simplified.selection(panel, ctx[name]["grid"], sectors, k_int, ctx["key"], False, ctx["avail"],
                                         **kw)
            bt_p = _simple_run(ctx, name, sel_p, sp["schemes"])
            for s in sp["schemes"]:
                cnt[s] += _compare_full(ctx, name, bt_p, s, rng)["equivalencia"] == "demostrada"
        row["fases_equivalentes"] = cnt
        # (d) compra con montos reales, cartera vigente
        cur = simplified.current(panel, mk, ks=(val if kind == "dinámico" else int(val),), schemes=sp["schemes"],
                                 strict=False, one_index=one_index)
        row["montos"], row["monto_minimo_bbva"] = {}, {}
        for s, cc in cur.groupby("cartera"):
            ws, px = cc.set_index("ticker")["peso"], cc.set_index("ticker")["precio"]
            sic = set(cc.loc[cc["sic"], "ticker"])
            row["montos"][s] = {str(a): {"BBVA": simplified.deviation(simplified.buy(ws, px, sectors, a, udi, set())),
                                         "GBM+": simplified.deviation(simplified.buy(ws, px, sectors, a, udi, sic))}
                                for a in E28_AMOUNTS}
            row["monto_minimo_bbva"][s] = next(
                (a for a in E28_MIN_SEARCH
                 if not simplified.deviation(simplified.buy(ws, px, sectors, a, udi, set()))["fuera_de_banda"]), None)
            row.setdefault("vigente", {})[s] = sorted(ws.index)
        row["a"] = all(row["principal"][s]["equivalencia"] == "demostrada" for s in sp["schemes"])
        row["b"] = all(v >= MIN_PHASES for v in cnt.values())
        row["c"] = all(row["sensibilidad"][s]["diferencia"] >= sp["margin_ret"] for s in sp["schemes"])
        row["cumple"] = bool(row["a"] and row["b"] and row["c"])
        out["candidatos"].append(row)
        log.info("[E28] %-18s instr. %.1f | 1/N %.2f%% (IC90 %.2f a %.2f) %s | tend. %.2f%% %s | fases %s | "
                 "desde 2000 %.2f / %.2f | mínimo BBVA %s → %s", row["etiqueta"], row["instrumentos_medios"],
                 100 * row["principal"]["1/N"]["rendimiento"], 100 * row["principal"]["1/N"]["ic90"][0],
                 100 * row["principal"]["1/N"]["ic90"][1], row["principal"]["1/N"]["equivalencia"],
                 100 * row["principal"]["tendencia"]["rendimiento"], row["principal"]["tendencia"]["equivalencia"],
                 cnt, 100 * row["sensibilidad"]["1/N"]["diferencia"], 100 * row["sensibilidad"]["tendencia"]["diferencia"],
                 row["monto_minimo_bbva"], "cumple" if row["cumple"] else "no cumple")
    elig = [r for r in out["candidatos"] if r["cumple"] and (r["tipo"] == "fijo" or r["valor"] == E28_TAU)]
    if elig:
        best = min(elig, key=lambda r: (round(r["instrumentos_medios"], 1),
                                        np.mean([r["principal"][s]["seguimiento"] for s in sp["schemes"]])))
        out["recomendado"] = {"tipo": best["tipo"], "valor": best["valor"], "etiqueta": best["etiqueta"]}
    else:
        out["recomendado"] = {"tipo": "fijo", "valor": 3, "etiqueta": "k = 3 (ningún candidato cumple)"}
    log.info("[E28] recomendado: %s", out["recomendado"]["etiqueta"])
    _save(mk, "E28", out)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# E29 · Cartera simplificada con montos de hasta 50 mil pesos (docs/PREREGISTRO.md §22)
E29_CANDIDATES = (("dinámico", 0.05), ("fijo", 1), ("fijo", 2), ("fijo", 3))


def e29(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E29 · Con poco dinero, el mínimo por compra (100 pesos; Udibonos, un título) limita los instrumentos por clase.
    Para cada monto y candidato: equivalencia con la cartera completa, fases, historia desde 2000 y desviación de la
    compra vigente por monto en BBVA y Cetesdirecto (§22)."""
    from stockcast import simplified
    sp = E25_SPEC
    ctx = _simple_context(refresh)
    mk, panel, sectors = ctx["mk"], ctx["panel"], ctx["sectors"]
    rng = np.random.default_rng(seed)
    udi = simplified.udi_value()
    phases = _phase_contexts(ctx)
    out = {"market": mk, "experiment": "E29", "udi": udi, "minimo_por_compra": simplified.MIN_ORDER,
           "montos": {}}
    for amount in simplified.AMOUNTS_SMALL:
        caps = simplified.class_caps(sectors, amount, udi)
        rows = []
        for kind, val in E29_CANDIDATES:
            kw = simplified.rule_kwargs(panel, k_rule=val, one_index=False, amount=amount, sectors=sectors, udi=udi)
            row = {"tipo": kind, "valor": val,
                   "etiqueta": f"k = {val}" if kind == "fijo" else f"dinámico τ = {val:.0%}", "principal": {},
                   "sensibilidad": {}, "fases_equivalentes": {}}
            sel = simplified.selection(panel, ctx["main"]["grid"], sectors, 0, ctx["key"], False, ctx["avail"], **kw)
            row["instrumentos_medios"] = float(np.mean([len(v) for v in sel.values()]))
            bt = _simple_run(ctx, "main", sel, sp["schemes"])
            sel_all = simplified.selection(panel, ctx["all"]["grid"], sectors, 0, ctx["key"], False, ctx["avail"],
                                           **kw)
            bt_all = _simple_run(ctx, "all", sel_all, sp["schemes"])
            for s in sp["schemes"]:
                c = _compare_full(ctx, "main", bt, s, rng)
                row["principal"][s] = {"rendimiento": c["simplificada"]["rendimiento_anual"],
                                       "caida": c["simplificada"]["caida_maxima"],
                                       "diferencia": c["diferencia_rendimiento"], "ic90": c["ic90"],
                                       "diferencia_caida": c["diferencia_caida"], "seguimiento": c["seguimiento"],
                                       "equivalencia": c["equivalencia"]}
                ca = _compare_full(ctx, "all", bt_all, s, rng)
                row["sensibilidad"][s] = {"diferencia": ca["diferencia_rendimiento"],
                                          "equivalencia": ca["equivalencia"]}
            cnt = {s: 0 for s in sp["schemes"]}
            for name in phases:
                sel_p = simplified.selection(panel, ctx[name]["grid"], sectors, 0, ctx["key"], False, ctx["avail"],
                                             **kw)
                bt_p = _simple_run(ctx, name, sel_p, sp["schemes"])
                for s in sp["schemes"]:
                    cnt[s] += _compare_full(ctx, name, bt_p, s, rng)["equivalencia"] == "demostrada"
            row["fases_equivalentes"] = cnt
            row["cumple"] = {s: bool(row["principal"][s]["equivalencia"] == "demostrada" and cnt[s] >= MIN_PHASES
                                     and row["sensibilidad"][s]["diferencia"] >= sp["margin_ret"])
                             for s in sp["schemes"]}
            cur = simplified.current(panel, mk, ks=(val,), schemes=sp["schemes"], strict=False, one_index=False,
                                     amount=amount)
            row["compra"], row["vigente"] = {}, {}
            for s, cc in cur.groupby("cartera"):
                ws, px = cc.set_index("ticker")["peso"], cc.set_index("ticker")["precio"]
                row["compra"][s] = simplified.deviation(simplified.buy(ws, px, sectors, amount, udi,
                                                                       min_order=simplified.MIN_ORDER))
                row["vigente"][s] = sorted(ws.index)
            rows.append(row)
            log.info("[E29] %6d %-14s instr. %.1f | 1/N %.2f%% %s fases %d desde 2000 %.2f | tend. %.2f%% %s fases %d "
                     "desde 2000 %.2f | desviación compra %.1f%% / %.1f%%", amount, row["etiqueta"],
                     row["instrumentos_medios"], 100 * row["principal"]["1/N"]["rendimiento"],
                     row["principal"]["1/N"]["equivalencia"], cnt["1/N"], 100 * row["sensibilidad"]["1/N"]["diferencia"],
                     100 * row["principal"]["tendencia"]["rendimiento"], row["principal"]["tendencia"]["equivalencia"],
                     cnt["tendencia"], 100 * row["sensibilidad"]["tendencia"]["diferencia"],
                     100 * row["compra"].get("1/N", {}).get("desviacion_total", np.nan),
                     100 * row["compra"].get("tendencia", {}).get("desviacion_total", np.nan))
        rec = {}
        for s in sp["schemes"]:
            ok = [r for r in rows if r["cumple"][s]]
            if ok:
                best = min(ok, key=lambda r: (round(r["instrumentos_medios"], 1), r["tipo"] != "dinámico"))
                rec[s] = best["etiqueta"]
            else:
                rec[s] = None
        out["montos"][str(amount)] = {"tope_por_clase": caps, "candidatos": rows, "recomendado": rec}
        log.info("[E29] %6d recomendado: %s", amount, rec)
    for s in sp["schemes"]:
        ok = [int(a) for a, v in out["montos"].items() if v["recomendado"][s]]
        out.setdefault("monto_minimo_equivalente", {})[s] = min(ok) if ok else None
    _save(mk, "E29", out)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# E29b · Monto mínimo recomendado: malla de 1 a 50 mil pesos (docs/PREREGISTRO.md §24)
E29B_AMOUNTS = tuple(range(1_000, 50_001, 1_000))


def _min_robust(passes: dict) -> int | None:
    """Menor monto desde el cual todos los montos mayores de la malla cumplen."""
    best = None
    for a in sorted(passes, reverse=True):
        if not passes[a]:
            break
        best = a
    return best


def e29b(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E29b · Monto mínimo con respaldo de cada configuración y monto mínimo recomendado por esquema (§24)."""
    import zlib
    from stockcast import parallel, simplified
    sp = E25_SPEC
    ctx = _simple_context(refresh)
    panel, sectors = ctx["panel"], ctx["sectors"]
    udi = simplified.udi_value()
    phases = _phase_contexts(ctx)
    size = pd.Series(sectors).value_counts().to_dict()
    configs = simplified.MANUAL_OPTIONS
    rep, task_of = {}, {}
    for cfg in configs:
        for a in E29B_AMOUNTS:
            caps = simplified.class_caps(sectors, a, udi)
            eff = tuple(sorted((c, min(v, size[c] if isinstance(cfg, float) else cfg)) for c, v in caps.items()))
            rep.setdefault((cfg, eff), a)
            task_of[(cfg, a)] = (cfg, eff)
    tasks = [(cfg, a) for (cfg, eff), a in rep.items()]
    log.info("[E29b] %d estimaciones distintas para %d configuraciones × %d montos", len(tasks), len(configs),
             len(E29B_AMOUNTS))

    def run(task):
        cfg, a = task
        rng = np.random.default_rng(seed + zlib.crc32(f"{cfg}-{a}".encode()))
        kw = simplified.rule_kwargs(panel, k_rule=cfg, one_index=False, amount=a, sectors=sectors, udi=udi)
        sel = simplified.selection(panel, ctx["main"]["grid"], sectors, 0, ctx["key"], False, ctx["avail"], **kw)
        bt = _simple_run(ctx, "main", sel, sp["schemes"])
        sel_all = simplified.selection(panel, ctx["all"]["grid"], sectors, 0, ctx["key"], False, ctx["avail"], **kw)
        bt_all = _simple_run(ctx, "all", sel_all, sp["schemes"])
        row = {"instrumentos_medios": float(np.mean([len(v) for v in sel.values()])), "esquemas": {}}
        cnt = {s: 0 for s in sp["schemes"]}
        for name in phases:
            sel_p = simplified.selection(panel, ctx[name]["grid"], sectors, 0, ctx["key"], False, ctx["avail"], **kw)
            bt_p = _simple_run(ctx, name, sel_p, sp["schemes"])
            for s in sp["schemes"]:
                cnt[s] += _compare_full(ctx, name, bt_p, s, rng)["equivalencia"] == "demostrada"
        for s in sp["schemes"]:
            c = _compare_full(ctx, "main", bt, s, rng)
            ca = _compare_full(ctx, "all", bt_all, s, rng)
            ok = (c["equivalencia"] == "demostrada" and cnt[s] >= MIN_PHASES
                  and ca["diferencia_rendimiento"] >= sp["margin_ret"])
            row["esquemas"][s] = {"rendimiento": c["simplificada"]["rendimiento_anual"],
                                  "caida": c["simplificada"]["caida_maxima"], "equivalencia": c["equivalencia"],
                                  "ic90": c["ic90"], "fases": cnt[s], "desde_2000": ca["diferencia_rendimiento"],
                                  "cumple": bool(ok)}
        return row

    results = dict(zip(rep.keys(), parallel.map_tasks(run, tasks)))
    out = {"market": ctx["mk"], "experiment": "E29b", "udi": udi, "montos": list(E29B_AMOUNTS),
           "estimaciones": len(tasks), "malla": {}, "minimo": {}, "recomendado": {}, "monto_minimo_recomendado": {}}
    for cfg in configs:
        lab = simplified.config_label(cfg)
        out["malla"][lab] = {str(a): results[task_of[(cfg, a)]] for a in E29B_AMOUNTS}
        out["minimo"][lab] = {s: _min_robust({a: out["malla"][lab][str(a)]["esquemas"][s]["cumple"]
                                               for a in E29B_AMOUNTS}) for s in sp["schemes"]}
    for a in E29B_AMOUNTS:
        out["recomendado"][str(a)] = {}
        for s in sp["schemes"]:
            ok = [(out["malla"][simplified.config_label(c)][str(a)]["instrumentos_medios"], not isinstance(c, float), c)
                  for c in configs if out["malla"][simplified.config_label(c)][str(a)]["esquemas"][s]["cumple"]]
            out["recomendado"][str(a)][s] = simplified.config_label(min(ok)[2]) if ok else None
    for s in sp["schemes"]:
        out["monto_minimo_recomendado"][s] = _min_robust({a: out["recomendado"][str(a)][s] is not None
                                                          for a in E29B_AMOUNTS})
    log.info("[E29b] monto mínimo recomendado: %s", out["monto_minimo_recomendado"])
    for lab, v in out["minimo"].items():
        log.info("[E29b] %-36s mínimo con respaldo: %s", lab, v)
    _save(ctx["mk"], "E29b", out)
    return out


def _plazos_grid(inp: dict, fund_cost: dict | None = None, retention: float | None = None, isr: float | None = None,
                 start: str | None = None, us_gap: float = 0.0) -> dict:
    """E30 sobre una variante: métricas de los 11 candidatos y elección por plazo (§26)."""
    from stockcast import plazos as P
    gross = inp["gross"].copy()
    if us_gap:   # corrección del índice construido de EE. UU. antes de la cotización de IVVPESO (§27)
        first = pd.Timestamp(inp["validation"]["desde"])
        r = gross["Acciones EE. UU."].pct_change().fillna(0.0)
        r[r.index < first] -= us_gap / 252
        lvl = (1 + r).cumprod()
        gross["Acciones EE. UU."] = lvl / lvl.loc[first] * gross["Acciones EE. UU."].loc[first]
    net = P.net_index(gross, fund_cost=fund_cost, retention=P.RETENTION if retention is None else retention)
    q = P.quincenas(net.index, start or P.START)
    prices, udi = net.loc[q].to_numpy(), inp["udi"].loc[q].to_numpy()
    years = len(q) / 24
    out = {}
    for h in P.HORIZONS:
        rows = []
        for e in P.EQUITY_SHARES:
            sim = P.simulate(prices, udi, h, P.weights(h, e), isr=P.ISR_GAIN if isr is None else isr)
            rows.append({"acciones": e, **P.summarize(sim, h, years)})
        out[str(h)] = {"candidatos": rows, "eleccion": P.choose(rows), "clase": P.class_of(h)}
    return out


def e30(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E30 · Plazo y combinación dentro de BBVA con aportación quincenal (§26); sensibilidades descriptivas."""
    from stockcast import plazos as P
    from stockcast.data import banxico, market
    inp = P.load_inputs()
    net = P.net_index(inp["gross"])
    last = net.index[-1]
    prev = net.index[net.index <= last - pd.Timedelta(days=365)][-1]
    fondos = {}
    for b in P.FUND_COST:
        lv = net[b]
        row = {"12m": float(lv.loc[last] / lv.loc[prev] - 1)}
        for y in ("2023", "2024", "2025"):
            yr = lv.loc[y]
            row[y] = float(yr.iloc[-1] / lv.loc[:str(int(y) - 1)].iloc[-1] - 1)
        fondos[b] = {"equivalente": row, "publicado": P.PUBLISHED.get(b, {})}
    v = inp["validation"]
    gap = v["rend_anual_construido"] - v["rend_anual_ivvpeso"]
    out = {"market": P.MARKET, "experiment": "E30", "inicio": P.START, "fin": str(last.date()),
           "validacion": {"eeuu": v, "fondos": fondos},
           "variantes": {}}
    variants = {"principal": {}, "costo_fondos_1.7": {"fund_cost": {b: P.FUND_COST_SENS for b in P.FUND_COST}},
                "desde_2010": {"start": "2010-01-01"}, "sin_isr": {"retention": 0.0, "isr": 0.0},
                "eeuu_corregido": {"us_gap": gap}}
    for name, kw in variants.items():
        out["variantes"][name] = _plazos_grid(inp, **kw)
    # Udibono a 3 años (más cercano al fondo UDI; datos desde 2008), añadido tras la validación (§27)
    u3 = market.close_matrix(banxico.government_prices(["UDIBONO3"], refresh=False))["UDIBONO3"]
    g3 = inp["gross"].copy()
    g3["Udibonos"] = u3.reindex(u3.index.union(g3.index)).ffill().reindex(g3.index)
    g3 = g3.dropna()
    out["variantes"]["udibono_3"] = _plazos_grid({**inp, "gross": g3}, start=str((g3.index[0] + pd.Timedelta(days=40)).date()))
    for h, r in out["variantes"]["principal"].items():
        c = r["eleccion"]
        log.info("[E30] %2s meses (%s): acciones %3.0f%% · gana a la inflación %.0f%% · peor %.1f%% · mediana %.1f%%%s",
                 h, r["clase"], 100 * c["acciones"], 100 * c["gana_inflacion"], 100 * c["peor_real"],
                 100 * c["mediana_real"], "" if c["siempre_gano"] else " · ninguno ganó siempre")
    _save(P.MARKET, "E30", out)
    return out


def e31(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E31 · Monto quincenal mínimo con títulos enteros, mínimos de BBVA Trader y custodia (§26)."""
    from stockcast import plazos as P
    path = pipeline.artifacts_dir(P.MARKET) / "research_E30.json"
    e30_out = json.loads(path.read_text())["variantes"]["principal"]
    inp = P.load_inputs()
    net = P.net_index(inp["gross"])
    net_fund = P.net_index(inp["gross"], equity_fund=True)
    q = P.quincenas(net.index)
    udi = inp["udi"].loc[q].to_numpy()
    today = float(inp["udi"].iloc[-1])
    titles = np.zeros((len(q), len(P.BLOCKS)))
    titles[:, list(P.TRADER_IDX)] = inp["titles"].loc[q].to_numpy()
    years = len(q) / 24
    scen = {"sin_custodia": dict(prices=net.loc[q].to_numpy(), custody=False, discrete=True),
            "con_custodia": dict(prices=net.loc[q].to_numpy(), custody=True, discrete=True),
            "con_custodia_fondos_rv": dict(prices=net_fund.loc[q].to_numpy(), custody=False, discrete=False,
                                           commission=0.0)}
    out = {"market": P.MARKET, "experiment": "E31", "montos": list(P.AMOUNTS), "udi_hoy": today, "plazos": {}}
    for h in P.HORIZONS:
        ch = e30_out[str(h)]["eleccion"]
        w = P.weights(h, ch["acciones"])
        res = {"acciones": ch["acciones"], "siempre_gano_e30": ch["siempre_gano"], "escenarios": {}}
        for name, kw in scen.items():
            grid = {}
            for a in P.AMOUNTS:
                sim = P.simulate(kw["prices"], udi, h, w, amount=a, titles=titles, udi_today=today,
                                 custody=kw["custody"], discrete=kw["discrete"],
                                 commission=kw.get("commission", P.COMMISSION))
                s = P.summarize(sim, h, years)
                s["cumple"] = bool(s["desviacion_media"] <= P.BAND and (not ch["siempre_gano"] or s["peor_real"] >= 0))
                grid[str(a)] = s
            passes = {a: grid[str(a)]["cumple"] for a in P.AMOUNTS}
            res["escenarios"][name] = {"malla": grid, "monto_minimo": _min_robust(passes)}
        out["plazos"][str(h)] = res
        log.info("[E31] %2s meses (acciones %3.0f%%): monto mínimo %s", h, 100 * ch["acciones"],
                 {k: v["monto_minimo"] for k, v in res["escenarios"].items()})
    _save(P.MARKET, "E31", out)
    return out


def _us_corrected(inp: dict, gap: float) -> pd.DataFrame:
    """Índices brutos con el índice construido de EE. UU. corregido por su sobrestimación (§27)."""
    gross = inp["gross"].copy()
    first = pd.Timestamp(inp["validation"]["desde"])
    r = gross["Acciones EE. UU."].pct_change().fillna(0.0)
    r[r.index < first] -= gap / 252
    lvl = (1 + r).cumprod()
    gross["Acciones EE. UU."] = lvl / lvl.loc[first] * gross["Acciones EE. UU."].loc[first]
    return gross


def _e32a(gross: pd.DataFrame, direct: pd.DataFrame, udi_s: pd.Series, key: str) -> dict:
    """E32a sobre una variante: candidatos en toda la muestra, selección antes de 2015 y prueba desde 2015 (§28),
    con Cetesdirecto y, como comparación, con los fondos de deuda de BBVA de §26."""
    from stockcast import plazos as P
    q = P.quincenas(gross.index)
    udi = udi_s.loc[q].to_numpy()
    years = len(q) / 24
    split = pd.Timestamp(P.SPLIT)
    bbva = P.net_index(gross).loc[q].to_numpy()
    out = {}
    for h in P.HORIZONS:
        prices = P.direct_net(direct, gross, h).loc[q].to_numpy()
        res = {"clase": P.class_of(h), "cete": P.cetes_for(h)}
        for name, px, wfn, tr in (("cetesdirecto", prices, P.direct_weights, P.DIRECT_TRADER),
                                  ("fondos_bbva", bbva, P.weights, None)):
            full, train, test, sims = [], [], [], []
            for e in P.EQUITY_SHARES:
                sim = P.simulate(px, udi, h, wfn(h, e), trader=tr)
                st, en = q[sim["start"]], q[sim["start"] + 2 * h]
                m_tr, m_te = np.asarray(en < split), np.asarray(st >= split)
                full.append({"acciones": e, **P.summarize(sim, h, years)})
                train.append({"acciones": e, **P.summarize(sim, h, years, m_tr)})
                test.append({"acciones": e, **P.summarize(sim, h, years, m_te)})
                sims.append((sim["real"], m_te))
            sel = P.kataoka(train, key)
            i = P.EQUITY_SHARES.index(sel["acciones"])
            real, m_te = sims[i]
            res[name] = {"eleccion_total": P.kataoka(full, key), "eleccion_seleccion": sel,
                         "prueba_eleccion": test[i], "prueba_solo_deuda": test[0],
                         "excedencia_prueba": float(np.mean(real[m_te] < sel[key])) if m_te.any() else None,
                         "candidatos_total": full}
        out[str(h)] = res
    return out


def e32(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E32 · Deuda en Cetesdirecto, pérdida tolerable estimada (Kataoka, 1963) y monto por quincena (§28)."""
    from stockcast import plazos as P
    inp = P.load_inputs()
    gross = inp["gross"]
    direct = P.load_direct(gross.index)
    v = inp["validation"]
    gap = v["rend_anual_construido"] - v["rend_anual_ivvpeso"]
    out = {"market": P.MARKET, "experiment": "E32", "inicio": P.START, "fin": str(gross.index[-1].date()),
           "corte": P.SPLIT, "variantes": {
               "principal": _e32a(gross, direct, inp["udi"], "cuantil_5"),
               "alfa_10": _e32a(gross, direct, inp["udi"], "cuantil_10"),
               "eeuu_corregido": _e32a(_us_corrected(inp, gap), direct, inp["udi"], "cuantil_5")}}
    for h, r in out["variantes"]["principal"].items():
        c, t, b = r["cetesdirecto"]["eleccion_total"], r["cetesdirecto"], r["fondos_bbva"]
        log.info("[E32a] %2s meses: acciones %3.0f%% · cuantil 5%% %.1f%% · mediana %.1f%% · gana %.0f%% | prueba: "
                 "acciones %3.0f%% · excedencia %.0f%% · mediana %.1f%% (fondos BBVA %.1f%%)", h, 100 * c["acciones"],
                 100 * c["cuantil_5"], 100 * c["mediana_real"], 100 * c["gana_inflacion"],
                 100 * t["eleccion_seleccion"]["acciones"], 100 * (t["excedencia_prueba"] or 0),
                 100 * t["prueba_eleccion"]["mediana_real"], 100 * b["prueba_eleccion"]["mediana_real"])
    # E32b · monto por quincena con fricciones; BBVA Trader en el peor escenario de custodia (maximin)
    q = P.quincenas(gross.index)
    udi = inp["udi"].loc[q].to_numpy()
    today = float(inp["udi"].iloc[-1])
    years = len(q) / 24
    titles = np.zeros((len(q), len(P.DIRECT)))
    titles[:, list(P.DIRECT_TRADER)] = inp["titles"].loc[q].to_numpy()
    out["montos"] = {}
    for h in P.HORIZONS:
        out["montos"][str(h)] = _amount_grid(P.direct_net(direct, gross, h).loc[q].to_numpy(),
                                             P.direct_net(direct, gross, h, equity_fund=True).loc[q].to_numpy(),
                                             P.direct_weights, P.DIRECT_TRADER, titles, udi, today, years, h)
        log.info("[E32b] %2s meses: monto mínimo para ganar %s (sin custodia: %s)", h,
                 out["montos"][str(h)]["monto_minimo"], out["montos"][str(h)]["monto_minimo_sin_custodia"])
    _save(P.MARKET, "E32", out)
    return out


def _amount_grid(px_tr: np.ndarray, px_fd: np.ndarray, wfn, trader: tuple, titles: np.ndarray, udi: np.ndarray,
                 today: float, years: float, h: int) -> dict:
    """E32b/E32c en un plazo: por monto, elección de Kataoka entre porcentaje en acciones × vehículo, con BBVA Trader
    en el peor escenario de custodia (maximin) y, aparte, sin custodia; monto mínimo para ganar (§28 y §30)."""
    from stockcast import plazos as P
    grid = {}
    for a in P.AMOUNTS:
        robust, free = [], []
        for e in P.EQUITY_SHARES:
            w = wfn(h, e)
            kw = dict(amount=a, titles=titles, udi_today=today, trader=trader)
            s0 = P.summarize(P.simulate(px_tr, udi, h, w, custody=False, **kw), h, years)
            s1 = P.summarize(P.simulate(px_tr, udi, h, w, custody=True, **kw), h, years)
            fd = P.summarize(P.simulate(px_fd, udi, h, w, discrete=False, commission=0.0, **kw), h, years)
            worst = {"cuantil_5": min(s0["cuantil_5"], s1["cuantil_5"]),
                     "mediana_real": min(s0["mediana_real"], s1["mediana_real"]),
                     "gana_inflacion": min(s0["gana_inflacion"], s1["gana_inflacion"])}
            robust += [{"acciones": e, "vehiculo": "BBVA Trader", **worst, "sin_custodia": s0},
                       {"acciones": e, "vehiculo": "fondos de renta variable", **{k: fd[k] for k in worst}}]
            free += [{"acciones": e, "vehiculo": "BBVA Trader", **s0},
                     {"acciones": e, "vehiculo": "fondos de renta variable", **fd}]
        grid[str(a)] = {"eleccion": P.kataoka(robust), "si_no_hay_custodia": P.kataoka(free)}
    passes = {a: grid[str(a)]["eleccion"]["mediana_real"] >= 0 for a in P.AMOUNTS}
    passes_free = {a: grid[str(a)]["si_no_hay_custodia"]["mediana_real"] >= 0 for a in P.AMOUNTS}
    return {"malla": grid, "monto_minimo": _min_robust(passes), "monto_minimo_sin_custodia": _min_robust(passes_free)}


def e32d(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E32d · Deuda en Cetesdirecto y renta variable en GBM+ (Trading México) por monto (§32): condiciones de fuentes
    oficiales, sin BBVA Trader. Informa la elección de Kataoka y la alternativa de sólo deuda (sin intermediario)."""
    from stockcast import plazos as P
    inp = P.load_inputs()
    gross = inp["gross"]
    direct = P.load_direct(gross.index)
    q = P.quincenas(gross.index)
    udi = inp["udi"].loc[q].to_numpy()
    today = float(inp["udi"].iloc[-1])
    years = len(q) / 24
    titles = np.zeros((len(q), len(P.DIRECT)))
    titles[:, list(P.DIRECT_TRADER)] = inp["titles"].loc[q].to_numpy()
    out = {"market": P.MARKET, "experiment": "E32d", "inicio": P.START, "fin": str(gross.index[-1].date()),
           "plataformas": {"deuda": "Cetesdirecto", "renta_variable": "GBM+ (Trading México)",
                           "comision": P.GBM_COMMISSION}, "montos": {}}
    for h in P.HORIZONS:
        px = P.direct_net(direct, gross, h).loc[q].to_numpy()
        grid = {}
        for a in P.AMOUNTS:
            rows = []
            for e in P.EQUITY_SHARES:
                s = P.summarize(P.simulate(px, udi, h, P.direct_weights(h, e), amount=a, titles=titles,
                                           udi_today=today, trader=P.DIRECT_TRADER, custody=False,
                                           commission=P.GBM_COMMISSION, first=0.0, min_order=0.0), h, years)
                rows.append({"acciones": e, "vehiculo": "GBM+", **s})
            grid[str(a)] = {"eleccion": P.kataoka(rows), "solo_deuda": rows[0]}
        passes = {a: grid[str(a)]["eleccion"]["mediana_real"] >= 0 for a in P.AMOUNTS}
        passes_debt = {a: grid[str(a)]["solo_deuda"]["mediana_real"] >= 0 for a in P.AMOUNTS}
        out["montos"][str(h)] = {"malla": grid, "monto_minimo": _min_robust(passes),
                                 "monto_minimo_solo_deuda": _min_robust(passes_debt)}
        c = grid["1000"]["eleccion"]
        log.info("[E32d] %2s meses, 1,000 por quincena: acciones %3.0f%% · cuantil 5%% %.1f%% · mediana %.1f%% · "
                 "monto mínimo %s (sólo deuda: %s)", h, 100 * c["acciones"], 100 * c["cuantil_5"],
                 100 * c["mediana_real"], out["montos"][str(h)]["monto_minimo"],
                 out["montos"][str(h)]["monto_minimo_solo_deuda"])
    _save(P.MARKET, "E32d", out)
    return out


def _kataoka_sleeve(rows: list[dict]) -> dict:
    """Kataoka con los desempates de §34: mayor mediana, menor porcentaje en renta variable y canasta con menos
    instrumentos."""
    from stockcast import plazos as P
    return max(rows, key=lambda r: (round(r["cuantil_5"], 6), round(r["mediana_real"], 6), -r["acciones"],
                                    -len(P.SLEEVES[r["canasta"]])))


def _sleeve_inputs() -> dict:
    """Insumos comunes de E32e y E32f (parte 2): canastas G0–G2 sobre DIRECT_EXT desde E32E_START."""
    from stockcast import plazos as P
    inp = P.load_inputs()
    gross = inp["gross"]
    sic = P.load_sic(gross.index)
    q = P.quincenas(gross.index, P.E32E_START)
    n_eq = len(P.DIRECT_EXT)
    titles = np.zeros((len(q), n_eq))
    titles[:, list(P.DIRECT_TRADER)] = inp["titles"].loc[q].to_numpy()
    titles[:, len(P.DIRECT):] = sic.loc[q].to_numpy()
    return {"gross": gross, "direct": P.load_direct(gross.index), "sic": sic, "q": q,
            "udi": inp["udi"].loc[q].to_numpy(), "today": float(inp["udi"].iloc[-1]), "titles": titles,
            "trader": tuple(range(P.DIRECT_TRADER[0], n_eq))}


def _sleeve_grid(S: dict, h: int, accumulate: bool = False) -> dict:
    """Malla de montos de E32e para el plazo `h`: elección de Kataoka con toda la muestra, selección previa a 2015 y
    su resultado desde 2015, también restringidas a G0 (§34). Con `accumulate`, regla de compra de §36."""
    from stockcast import plazos as P
    q, years, split = S["q"], len(S["q"]) / 24, pd.Timestamp(P.SPLIT)
    px = P.direct_ext_net(S["direct"], S["gross"], S["sic"], h).loc[q].to_numpy()
    cands = [("G0", 0.0)] + [(g, e) for g in P.SLEEVES for e in P.EQUITY_SHARES if e > 0]
    g0 = [i for i, (g, _) in enumerate(cands) if g == "G0"]
    idx = (lambda r: next(i for i, c in enumerate(cands) if c == (r["canasta"], r["acciones"])))
    grid = {}
    for a in P.AMOUNTS:
        full, train, test = [], [], []
        for g, e in cands:
            sim = P.simulate(px, S["udi"], h, P.sleeve_weights(h, e, g), amount=a, titles=S["titles"],
                             udi_today=S["today"], trader=S["trader"], custody=False, commission=P.GBM_COMMISSION,
                             first=0.0, min_order=0.0, accumulate=accumulate)
            st, en = q[sim["start"]], q[sim["start"] + 2 * h]
            row = {"canasta": g, "acciones": e, "vehiculo": "GBM+"}
            full.append({**row, **P.summarize(sim, h, years)})
            train.append({**row, **P.summarize(sim, h, years, np.asarray(en < split))})
            test.append({**row, **P.summarize(sim, h, years, np.asarray(st >= split))})
        sel = _kataoka_sleeve([r for r in train if r["ventanas"]]) if any(r["ventanas"] for r in train) else None
        sel0 = _kataoka_sleeve([train[i] for i in g0 if train[i]["ventanas"]]) if sel else None
        grid[str(a)] = {"eleccion": _kataoka_sleeve(full), "eleccion_g0": _kataoka_sleeve([full[i] for i in g0]),
                        "solo_deuda": full[0], "seleccion": sel, "seleccion_g0": sel0,
                        "prueba_seleccion": test[idx(sel)] if sel else None,
                        "prueba_seleccion_g0": test[idx(sel0)] if sel0 else None}
    return grid


def _sleeve_adoption(c: dict) -> bool:
    """Condiciones 1–3 de §34 para una celda de la malla (1,000 pesos)."""
    return bool(c["eleccion"]["canasta"] != "G0" and c["seleccion"] is not None and c["seleccion"]["canasta"] != "G0"
                and c["prueba_seleccion"]["ventanas"] and c["prueba_seleccion_g0"]["ventanas"]
                and c["prueba_seleccion"]["cuantil_5"] >= c["prueba_seleccion_g0"]["cuantil_5"]
                and c["prueba_seleccion"]["mediana_real"] >= c["prueba_seleccion_g0"]["mediana_real"])


def _log_sleeve(exp: str, h: int, c: dict, ok: bool) -> None:
    e, e0 = c["eleccion"], c["eleccion_g0"]
    log.info("[%s] %2s meses, 1,000: %s %3.0f%% (q5 %.1f%%, med %.1f%%, desv %.0f) | G0 %3.0f%% (q5 %.1f%%, med %.1f%%) "
             "| selección previa a 2015: %s %s | adopción: %s", exp, h, e["canasta"], 100 * e["acciones"],
             100 * e["cuantil_5"], 100 * e["mediana_real"], 100 * e["desviacion_media"], 100 * e0["acciones"],
             100 * e0["cuantil_5"], 100 * e0["mediana_real"], c["seleccion"]["canasta"] if c["seleccion"] else "—",
             f"{100 * c['seleccion']['acciones']:.0f}%" if c["seleccion"] else "", ok)


def e32e(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E32e · Canastas de renta variable ampliadas con ETF del SIC (EFA, EEM, VNQ) en GBM+ (§34): elección de Kataoka
    por plazo y monto, validación antes y después de 2015 y regla de adopción frente a E32d."""
    from stockcast import plazos as P
    S = _sleeve_inputs()
    out = {"market": P.MARKET, "experiment": "E32e", "inicio": P.E32E_START, "fin": str(S["gross"].index[-1].date()),
           "corte": P.SPLIT, "canastas": {g: list(m) for g, m in P.SLEEVES.items()},
           "plataformas": {"deuda": "Cetesdirecto", "renta_variable": "GBM+ (Trading México)",
                           "comision": P.GBM_COMMISSION}, "montos": {}, "adopcion": {}}
    for h in P.HORIZONS:
        grid = _sleeve_grid(S, h)
        ok = _sleeve_adoption(grid["1000"])
        out["montos"][str(h)] = {"malla": grid}
        out["adopcion"][str(h)] = ok
        _log_sleeve("E32e", h, grid["1000"], ok)
    _save(P.MARKET, "E32e", out)
    return out


def e32f(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E32f · Regla de compra con acumulación para títulos de precio alto (§36). Parte 1: renta variable de E32d bajo
    la regla vigente y la regla con acumulación (saldo al 0% y, como sensibilidad, a CETES 28). Parte 2: canastas de
    E32e con la regla con acumulación y las condiciones 1–5 de adopción."""
    from stockcast import plazos as P
    inp = P.load_inputs()
    gross = inp["gross"]
    direct = P.load_direct(gross.index)
    q = P.quincenas(gross.index)
    udi = inp["udi"].loc[q].to_numpy()
    today = float(inp["udi"].iloc[-1])
    years = len(q) / 24
    titles = np.zeros((len(q), len(P.DIRECT)))
    titles[:, list(P.DIRECT_TRADER)] = inp["titles"].loc[q].to_numpy()
    c28 = (1 + direct["CETES28"].pct_change().fillna(0.0) - P.RETENTION / 252).cumprod().loc[q].to_numpy()
    rules = {"vigente": {}, "acumulacion": {"accumulate": True},
             "acumulacion_cetes": {"accumulate": True, "pool_index": c28}}
    out = {"market": P.MARKET, "experiment": "E32f", "inicio": P.START, "fin": str(gross.index[-1].date()),
           "banda": P.BAND, "resolucion": 0.001, "parte1": {}, "parte2": {}, "adopcion_parte2": {}}
    within = {r: 0 for r in rules}
    worst_gap = (0.0, None)
    for h in P.HORIZONS:
        px = P.direct_net(direct, gross, h).loc[q].to_numpy()
        grid = {}
        for a in P.AMOUNTS:
            cell = {}
            for r, kw in rules.items():
                rows = []
                for e in P.EQUITY_SHARES:
                    s = P.summarize(P.simulate(px, udi, h, P.direct_weights(h, e), amount=a, titles=titles,
                                               udi_today=today, trader=P.DIRECT_TRADER, custody=False,
                                               commission=P.GBM_COMMISSION, first=0.0, min_order=0.0, **kw), h, years)
                    rows.append({"acciones": e, "vehiculo": "GBM+", **s})
                cell[r] = P.kataoka(rows)
                within[r] += cell[r]["desviacion_media"] <= P.BAND
            gap = cell["vigente"]["cuantil_5"] - cell["acumulacion"]["cuantil_5"]
            if gap > worst_gap[0]:
                worst_gap = (gap, f"{h} meses, {a} pesos")
            grid[str(a)] = cell
        out["parte1"][str(h)] = grid
        v, c = grid["1000"]["vigente"], grid["1000"]["acumulacion"]
        v1, c1 = grid["100"]["vigente"], grid["100"]["acumulacion"]
        log.info("[E32f-1] %2s meses | 1,000: vigente %3.0f%% q5 %.2f%% · acumulación %3.0f%% q5 %.2f%% | 100: vigente "
                 "%3.0f%% q5 %.2f%% desv %.0f · acumulación %3.0f%% q5 %.2f%% desv %.0f", h, 100 * v["acciones"],
                 100 * v["cuantil_5"], 100 * c["acciones"], 100 * c["cuantil_5"], 100 * v1["acciones"],
                 100 * v1["cuantil_5"], 100 * v1["desviacion_media"], 100 * c1["acciones"], 100 * c1["cuantil_5"],
                 100 * c1["desviacion_media"])
    n_cells = len(P.HORIZONS) * len(P.AMOUNTS)
    out["seguimiento"] = {r: int(n) for r, n in within.items()} | {"celdas": n_cells}
    out["mayor_desventaja_q5"] = {"puntos": 100 * worst_gap[0], "celda": worst_gap[1]}
    out["adopcion_parte1"] = bool(within["acumulacion"] > within["vigente"] and worst_gap[0] <= out["resolucion"])
    log.info("[E32f-1] celdas dentro de la banda: vigente %d, acumulación %d, acumulación con CETES %d (de %d); mayor "
             "desventaja en el cuantil 5%%: %.3f puntos (%s); adopción: %s", within["vigente"], within["acumulacion"],
             within["acumulacion_cetes"], n_cells, 100 * worst_gap[0], worst_gap[1], out["adopcion_parte1"])
    S = _sleeve_inputs()
    for h in P.HORIZONS:
        grid = _sleeve_grid(S, h, accumulate=True)
        c = grid["1000"]
        ok = (_sleeve_adoption(c) and c["eleccion"]["desviacion_media"] <= P.BAND
              and c["prueba_seleccion"]["cuantil_5"] - c["prueba_seleccion_g0"]["cuantil_5"] >= out["resolucion"])
        out["parte2"][str(h)] = {"malla": grid}
        out["adopcion_parte2"][str(h)] = bool(ok)
        _log_sleeve("E32f-2", h, c, ok)
    _save(P.MARKET, "E32f", out)
    return out


def e32c(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E32c · Opción «todo en BBVA» por monto: deuda en fondos de BBVA (§26) con el diseño de E32b (§30)."""
    from stockcast import plazos as P
    inp = P.load_inputs()
    gross = inp["gross"]
    q = P.quincenas(gross.index)
    udi = inp["udi"].loc[q].to_numpy()
    today = float(inp["udi"].iloc[-1])
    years = len(q) / 24
    titles = np.zeros((len(q), len(P.BLOCKS)))
    titles[:, list(P.TRADER_IDX)] = inp["titles"].loc[q].to_numpy()
    px_tr = P.net_index(gross).loc[q].to_numpy()
    px_fd = P.net_index(gross, equity_fund=True).loc[q].to_numpy()
    out = {"market": P.MARKET, "experiment": "E32c", "inicio": P.START, "fin": str(gross.index[-1].date()),
           "montos": {}}
    for h in P.HORIZONS:
        out["montos"][str(h)] = _amount_grid(px_tr, px_fd, P.weights, P.TRADER_IDX, titles, udi, today, years, h)
        m = out["montos"][str(h)]
        log.info("[E32c] %2s meses: monto mínimo para ganar %s (sin custodia: %s)", h, m["monto_minimo"],
                 m["monto_minimo_sin_custodia"])
    _save(P.MARKET, "E32c", out)
    return out


def _usd_inputs() -> dict:
    """Insumos de E34 (§39): deuda de Cetesdirecto, renta variable de E32d y dólar al FIX, desde START."""
    from stockcast import plazos as P
    inp = P.load_inputs()
    gross = inp["gross"]
    q = P.quincenas(gross.index)
    titles = np.zeros((len(q), len(P.DIRECT_USD)))
    titles[:, list(P.DIRECT_TRADER)] = inp["titles"].loc[q].to_numpy()
    return {"gross": gross, "direct": P.load_direct(gross.index), "fix": P.load_fix(gross.index), "q": q,
            "udi": inp["udi"].loc[q].to_numpy(), "today": float(inp["udi"].iloc[-1]), "titles": titles}


def _kataoka_usd(rows: list[dict]) -> dict:
    """Kataoka con los desempates de §39: mayor mediana, menor porcentaje en renta variable y en dólares."""
    return max(rows, key=lambda r: (round(r["cuantil_5"], 6), round(r["mediana_real"], 6), -r["acciones"],
                                    -r["dolares"]))


def _usd_cell(S: dict, px: np.ndarray, h: int, amount: float, fx_cost: float, fx_tax: float) -> dict:
    """Una celda de E34: los 66 candidatos con toda la muestra, antes de 2015 y desde 2015; elección, selección y su
    prueba, también restringidas a d = 0 (§39)."""
    from stockcast import plazos as P
    q, years, split = S["q"], len(S["q"]) / 24, pd.Timestamp(P.SPLIT)
    cands = [(e, d) for e in P.EQUITY_SHARES for d in P.USD_SHARES if e + d <= 1 + 1e-9]
    full, train, test = [], [], []
    for e, d in cands:
        sim = P.simulate(px, S["udi"], h, P.usd_weights(h, e, d), amount=amount, titles=S["titles"],
                         udi_today=S["today"], trader=P.DIRECT_TRADER, custody=False, commission=P.GBM_COMMISSION,
                         first=0.0, min_order=0.0, fx=P.USD_IDX, fx_cost=fx_cost, fx_tax=fx_tax)
        st, en = q[sim["start"]], q[sim["start"] + 2 * h]
        row = {"acciones": e, "dolares": d}
        full.append({**row, **P.summarize(sim, h, years)})
        train.append({**row, **P.summarize(sim, h, years, np.asarray(en < split))})
        test.append({**row, **P.summarize(sim, h, years, np.asarray(st >= split))})
    no_usd = [i for i, (_, d) in enumerate(cands) if d == 0]
    pos = {c: i for i, c in enumerate(cands)}
    sel = _kataoka_usd([r for r in train if r["ventanas"]]) if any(r["ventanas"] for r in train) else None
    sel0 = _kataoka_usd([train[i] for i in no_usd if train[i]["ventanas"]]) if sel else None
    return {"eleccion": _kataoka_usd(full), "eleccion_sin_dolares": _kataoka_usd([full[i] for i in no_usd]),
            "solo_dolares": full[pos[(0.0, 1.0)]], "solo_deuda": full[pos[(0.0, 0.0)]],
            "seleccion": sel, "seleccion_sin_dolares": sel0,
            "prueba_seleccion": test[pos[(sel["acciones"], sel["dolares"])]] if sel else None,
            "prueba_seleccion_sin_dolares": test[pos[(sel0["acciones"], sel0["dolares"])]] if sel0 else None}


def _usd_conditions(c: dict) -> dict:
    """Condiciones 1–4 de §39 para una celda."""
    t, t0 = c["prueba_seleccion"], c["prueba_seleccion_sin_dolares"]
    ok_test = bool(t and t0 and t["ventanas"] and t0["ventanas"])
    return {"1_eleccion_con_dolares": bool(c["eleccion"]["dolares"] > 0),
            "2_seleccion_con_dolares": bool(c["seleccion"] is not None and c["seleccion"]["dolares"] > 0),
            "3_prueba_no_inferior": bool(ok_test and t["cuantil_5"] >= t0["cuantil_5"]
                                         and t["mediana_real"] >= t0["mediana_real"]),
            "4_mejora_material": bool(ok_test and t["cuantil_5"] - t0["cuantil_5"] >= 0.001 - 1e-12)}


def e34(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E34 · Dólar sin rendimiento como instrumento candidato (§39). Etapa 1: sin diferencial ni ISR, malla completa
    de montos y condiciones 1–4 con 1,000 pesos. Etapa 2: diferenciales de USD_SPREADS e ISR de USD_TAXES en los
    plazos que cumplen las condiciones 1 y 2 en la etapa 1."""
    from stockcast import plazos as P
    S = _usd_inputs()
    gross, fix = S["gross"], S["fix"]
    m = pd.concat([fix.resample("ME").last().pct_change().rename("fix"),
                   gross["Acciones México"].resample("ME").last().pct_change().rename("naftrac")], axis=1).dropna()
    m = m.loc[P.START:]
    out = {"market": P.MARKET, "experiment": "E34", "inicio": P.START, "fin": str(gross.index[-1].date()),
           "corte": P.SPLIT, "fix": {"serie": "SF43718", "inicio": str(fix.dropna().index[0].date()),
                                      "ultimo": float(fix.iloc[-1])},
           "correlacion_mensual_fix_naftrac": float(m["fix"].corr(m["naftrac"])), "meses_correlacion": len(m),
           "plataformas": {"deuda": "Cetesdirecto", "renta_variable": "GBM+ (Trading México)",
                           "comision": P.GBM_COMMISSION}, "etapa1": {}, "etapa2": {}, "adopcion": {}}
    log.info("[E34] correlación mensual FIX–NAFTRAC %.2f (%d meses)", out["correlacion_mensual_fix_naftrac"], len(m))
    for h in P.HORIZONS:
        px = P.usd_net(S["direct"], gross, fix, h).loc[S["q"]].to_numpy()
        grid = {str(a): _usd_cell(S, px, h, a, 0.0, 0.0) for a in P.AMOUNTS}
        cond = _usd_conditions(grid["1000"])
        out["etapa1"][str(h)] = {"malla": grid, "condiciones": cond}
        c = grid["1000"]
        log.info("[E34] %2s meses, etapa 1: elección %3.0f%% RV + %3.0f%% USD (q5 %.2f%%, med %.2f%%) | sin USD %3.0f%% "
                 "(q5 %.2f%%, med %.2f%%) | sólo USD q5 %.1f%% med %.1f%% | condiciones %s", h,
                 100 * c["eleccion"]["acciones"], 100 * c["eleccion"]["dolares"], 100 * c["eleccion"]["cuantil_5"],
                 100 * c["eleccion"]["mediana_real"], 100 * c["eleccion_sin_dolares"]["acciones"],
                 100 * c["eleccion_sin_dolares"]["cuantil_5"], 100 * c["eleccion_sin_dolares"]["mediana_real"],
                 100 * c["solo_dolares"]["cuantil_5"], 100 * c["solo_dolares"]["mediana_real"],
                 "".join("1" if v else "0" for v in cond.values()))
        best = None
        if cond["1_eleccion_con_dolares"] and cond["2_seleccion_con_dolares"]:
            stage2 = {}
            for s in P.USD_SPREADS:
                for tau in P.USD_TAXES:
                    cell = _usd_cell(S, px, h, 1000, s / 2, tau)
                    stage2[f"{s}|{tau}"] = {"celda": cell, "condiciones": _usd_conditions(cell)}
            out["etapa2"][str(h)] = stage2
            ok = [s for s in P.USD_SPREADS
                  if all(all(stage2[f"{s}|{tau}"]["condiciones"].values()) for tau in P.USD_TAXES)]
            best = max(ok) if ok else None
            log.info("[E34] %2s meses, etapa 2: diferencial máximo con adopción en ambos escenarios de ISR: %s", h, best)
        out["adopcion"][str(h)] = {"adopta": best is not None, "diferencial_maximo": best}
    _save(P.MARKET, "E34", out)
    return out


def _e35_universe() -> dict:
    """Instrumentos de E35 (§41): precios por día hábil (SIC en pesos al FIX), clase, inicio y pruebas (instrumentos
    individuales y canastas B1–B7)."""
    from stockcast import config as C, plazos as P
    from stockcast.data import market
    inp = P.load_inputs()
    gross = inp["gross"]
    mk = C.market("cartera_total")
    skip = {P.SOURCE["Acciones México"], P.SOURCE["Acciones EE. UU."]}
    tickers = [t for t in mk.tickers if not t.startswith(("CETES", "BONOM", "UDIBONO")) and t not in skip]
    raw = market.close_matrix(market.load_prices(tickers, refresh=False))
    raw = raw.reindex(raw.index.union(gross.index)).ffill().reindex(gross.index)
    fix = P.load_fix(gross.index)
    sic = set(mk.fx_convert)
    px = pd.DataFrame({t: raw[t] * fix if t in sic else raw[t] for t in tickers if t in raw})
    first = {t: px[t].first_valid_index() for t in px}
    cls = {t: mk.sectors.get(t, "Otro") for t in px}
    before = pd.Timestamp(P.E35_BASKET_BEFORE)
    tests = {t: {"miembros": (t,), "informativa": cls[t] == "Acciones México" and not t.startswith("MEXTRAC")}
             for t in px if first[t] is not None}
    for name, members in P.E35_BASKETS.items():
        if members is None:
            want = "Acciones por país" if name.startswith("B6") else "Acciones México"
            members = tuple(t for t in px if cls[t] == want and first[t] is not None and first[t] < before
                            and not t.startswith("MEXTRAC"))
        tests[name] = {"miembros": members, "informativa": name.startswith("B7")}
    return {"inp": inp, "gross": gross, "px": px, "first": first, "clase": cls, "tests": tests,
            "direct": P.load_direct(gross.index), "udi_daily": inp["udi"]}


def _block_boot_p(a: np.ndarray, b: np.ndarray, L: int, B: int = 10_000, seed: int = 0) -> float:
    """Valor p de H1: cuantil 5% de `a` > cuantil 5% de `b`, con remuestreo circular por bloques pareado (Politis y
    Romano, 1992) de longitud `L` sobre las ventanas ordenadas por fecha de inicio (§41)."""
    from stockcast import plazos as P
    n = len(a)
    L = max(1, min(L, n))
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(n / L))
    st = rng.integers(0, n, size=(B, nb))
    idx = ((st[:, :, None] + np.arange(L)[None, None, :]).reshape(B, -1)[:, :n]) % n
    d = np.quantile(a[idx], P.ALPHA, axis=1) - np.quantile(b[idx], P.ALPHA, axis=1)
    return float((1 + np.sum(d <= 0)) / (B + 1))


def _kataoka_x(rows: list[dict]) -> dict:
    """Kataoka con los desempates de §41: mayor mediana, menor porcentaje en renta variable y menor en X."""
    return max(rows, key=lambda r: (round(r["cuantil_5"], 6), round(r["mediana_real"], 6), -r["acciones"], -r["x"]))


def _e35_cell(base: np.ndarray, xp: np.ndarray, udi: np.ndarray, q: pd.DatetimeIndex, h: int, today: float,
              taxes: np.ndarray) -> dict:
    """Una prueba de E35 en un plazo y un escenario fiscal: 66 candidatos, elección, selección previa a 2015 y su
    resultado desde 2015, también restringidos a X = 0, con los rendimientos por ventana para el remuestreo."""
    from stockcast import plazos as P
    px = np.column_stack([base, xp])
    nx = xp.shape[1]
    trader = tuple(P.DIRECT_TRADER) + tuple(range(base.shape[1], base.shape[1] + nx))
    isr = np.concatenate([[P.ISR_GAIN, P.ISR_GAIN], taxes])
    years, split = len(q) / 24, pd.Timestamp(P.SPLIT)
    cands = [(e, x) for e in P.EQUITY_SHARES for x in P.EQUITY_SHARES if e + x <= 1 + 1e-9]
    full, train, test, reals = [], [], [], []
    tr_mask = te_mask = None
    for e, x in cands:
        w = np.concatenate([P.direct_weights(h, e), np.full(nx, x / nx)])
        n_debt = 3 if h >= P.DIRECT_BONDS_FROM else 1
        w[:n_debt] = (1 - e - x) / n_debt
        sim = P.simulate(px, udi, h, w, amount=1000, udi_today=today, trader=trader, custody=False,
                         commission=P.GBM_COMMISSION, discrete=False, first=0.0, min_order=0.0, isr=isr)
        if tr_mask is None:
            st_, en_ = q[sim["start"]], q[sim["start"] + 2 * h]
            tr_mask, te_mask = np.asarray(en_ < split), np.asarray(st_ >= split)
        row = {"acciones": e, "x": x}
        full.append({**row, **P.summarize(sim, h, years)})
        train.append({**row, **P.summarize(sim, h, years, tr_mask)})
        test.append({**row, **P.summarize(sim, h, years, te_mask)})
        reals.append(sim["real"][te_mask])
    return _x_decision(cands, full, train, test, reals, int(tr_mask.sum()), int(te_mask.sum()), h)


def _x_decision(cands: list, full: list, train: list, test: list, reals: list, n_train: int, n_test: int,
                h: int) -> dict:
    """Elección, selección previa a 2015, resultado desde 2015 y condiciones 1–5 de §41 (con su aclaración) para una
    malla de candidatos (e, x) en la que x = 0 identifica a los candidatos sin X (E35 y E36)."""
    from stockcast import plazos as P
    pos = {c: i for i, c in enumerate(cands)}
    no_x = [i for i, (_, x) in enumerate(cands) if x == 0]
    out = {"ventanas_previas": n_train, "ventanas_prueba": n_test}
    if out["ventanas_previas"] < P.E35_MIN_WINDOWS or out["ventanas_prueba"] < P.E35_MIN_WINDOWS:
        return {**out, "elegible": False}
    sel, sel0 = _kataoka_x(train), _kataoka_x([train[i] for i in no_x])
    i_s, i_0 = pos[(sel["acciones"], sel["x"])], pos[(sel0["acciones"], sel0["x"])]
    ch, ch0 = _kataoka_x(full), _kataoka_x([full[i] for i in no_x])
    t, t0 = test[i_s], test[i_0]
    cond = {"1": bool(ch["x"] > 0), "2": bool(sel["x"] > 0),
            "3": bool(t["cuantil_5"] >= t0["cuantil_5"] and t["mediana_real"] >= t0["mediana_real"]),
            "4": bool(t["cuantil_5"] - t0["cuantil_5"] >= 0.001 - 1e-12)}
    boot_ok = out["ventanas_prueba"] >= 3 * 2 * h      # aclaración de §41: al menos tres ventanas sin traslape
    p = _block_boot_p(reals[i_s], reals[i_0], 2 * h) if all(cond.values()) and boot_ok else 1.0
    return {**out, "elegible": True, "remuestreo_evaluable": boot_ok, "eleccion": ch, "eleccion_sin_x": ch0,
            "seleccion": sel, "seleccion_sin_x": sel0, "prueba": t, "prueba_sin_x": t0, "condiciones": cond, "p": p}


def _zero_real_drift(series: pd.Series, udi: pd.Series) -> pd.Series:
    """Precio ajustado para que el rendimiento real promedio sea cero en su muestra (condición 6 de §41)."""
    s = series.dropna()
    r = np.log(s / udi.reindex(s.index))
    days = (s.index - s.index[0]).days.to_numpy()
    g = (r.iloc[-1] - r.iloc[0]) / days[-1]
    return series * pd.Series(np.exp(-g * days), index=s.index).reindex(series.index)


def _e35_test(name: str, spec: dict, U: dict) -> dict:
    """Prueba completa de un instrumento o canasta en los diez plazos y en sus escenarios fiscales (§41)."""
    from stockcast import plazos as P
    members = spec["miembros"]
    gross, px, udi_d = U["gross"], U["px"], U["udi_daily"]
    start = max(U["first"][m] for m in members) + pd.Timedelta(days=31)
    q_all = P.quincenas(gross.index)
    q = q_all[q_all >= start]
    udi = udi_d.loc[q].to_numpy()
    today = float(udi_d.iloc[-1])
    non_eq = bool(spec.get("no_accionario")) or any(m in P.E35_NON_EQUITY for m in members)
    scen = P.E35_TAXES if non_eq else (P.ISR_GAIN,)
    real = all(m in P.E35_REAL for m in members)
    xp = px[list(members)].loc[q].to_numpy()
    xz = (pd.DataFrame({m: _zero_real_drift(px[m], udi_d) for m in members}).loc[q].to_numpy() if real else None)
    out = {"miembros": list(members), "inicio": str(q[0].date()) if len(q) else None, "informativa": spec["informativa"],
           "no_accionario": non_eq, "plazos": {}}
    for h in P.HORIZONS:
        base = P.direct_net(U["direct"], gross, h).loc[q].to_numpy()
        res = {}
        for tau in scen:
            taxes = np.array([tau if (spec.get("no_accionario") or m in P.E35_NON_EQUITY) else P.ISR_GAIN
                              for m in members])
            res[str(tau)] = _e35_cell(base, xp, udi, q, h, today, taxes)
            if real and res[str(tau)].get("elegible"):
                z = _e35_cell(base, xz, udi, q, h, today, taxes)
                res[str(tau)]["condicion_6"] = bool(z["eleccion"]["x"] > 0)
        out["plazos"][str(h)] = res
    return out


def e35(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E35 · Todos los ETF y acciones comprables como candidatos sobre E32d (§41): pruebas por instrumento y por
    canasta, condiciones 1–6 y corrección de Holm por plazo."""
    from joblib import Parallel, delayed
    from stockcast import plazos as P
    U = _e35_universe()
    names = list(U["tests"])
    log.info("[E35] %d pruebas (%d canastas)", len(names), sum(n.startswith("B") and " " in n for n in names))
    res = Parallel(n_jobs=8, verbose=0)(delayed(_e35_test)(n, U["tests"][n], U) for n in names)
    tests = dict(zip(names, res))
    out = {"market": P.MARKET, "experiment": "E35", "inicio": P.START, "fin": str(U["gross"].index[-1].date()),
           "corte": P.SPLIT, "pruebas": tests, "adopcion": {}}
    for h in P.HORIZONS:
        fam = []
        for n, t in tests.items():
            cells = t["plazos"][str(h)]
            if not all(c.get("elegible") for c in cells.values()):
                continue
            p = max(c["p"] for c in cells.values())
            fam.append((n, p))
        m = len(fam)
        order = sorted(range(m), key=lambda i: fam[i][1])
        adj, run = {}, 0.0
        for k, i in enumerate(order):
            run = max(run, min(1.0, (m - k) * fam[i][1]))
            adj[fam[i][0]] = run
        adopted = []
        for n, p in fam:
            cells = tests[n]["plazos"][str(h)]
            ok = all(all(c["condiciones"].values()) and c.get("condicion_6", True) for c in cells.values())
            for c in cells.values():
                c["p_holm"] = adj[n]
            if ok and adj[n] <= 0.05 and not tests[n]["informativa"]:
                adopted.append(n)
        out["adopcion"][str(h)] = {"elegibles": m, "adoptados": adopted,
                                   "cumplen_1_a_4": [n for n, _ in fam if all(
                                       all(c["condiciones"].values()) for c in tests[n]["plazos"][str(h)].values())]}
        log.info("[E35] %2s meses: %d pruebas elegibles; cumplen 1–4: %s; adoptados: %s", h, m,
                 out["adopcion"][str(h)]["cumplen_1_a_4"] or "ninguna", adopted or "ninguno")
    _save(P.MARKET, "E35", out)
    return out


E36_INVERSE = ("SH", "PSQ", "DOG")


def _e36a(base: np.ndarray, sig: np.ndarray, udi: np.ndarray, q: pd.DatetimeIndex, h: int, today: float) -> dict:
    """E36a en un plazo (§43): renta variable con y sin regla de tendencia; x = 1 identifica la regla."""
    from stockcast import plazos as P
    years, split = len(q) / 24, pd.Timestamp(P.SPLIT)
    allon = np.ones_like(sig)
    cands = [(0.0, 0)] + [(e, r) for e in P.EQUITY_SHARES if e > 0 for r in (0, 1)]
    full, train, test, reals = [], [], [], []
    tr_mask = te_mask = None
    for e, r in cands:
        sim = P.simulate_trend(base, udi, h, P.direct_weights(h, e), sig if r else allon, 1000, today,
                               P.DIRECT_TRADER)
        if tr_mask is None:
            st_, en_ = q[sim["start"]], q[sim["start"] + 2 * h]
            tr_mask, te_mask = np.asarray(en_ < split), np.asarray(st_ >= split)
        row = {"acciones": e, "x": r}
        full.append({**row, **P.summarize(sim, h, years)})
        train.append({**row, **P.summarize(sim, h, years, tr_mask)})
        test.append({**row, **P.summarize(sim, h, years, te_mask)})
        reals.append(sim["real"][te_mask])
    return _x_decision(cands, full, train, test, reals, int(tr_mask.sum()), int(te_mask.sum()), h)


def e36(market_key: str | None = None, refresh: bool = False, seed: int = 0) -> dict:
    """E36 · Protección ante caídas sin venta en corto (§43): regla de tendencia sobre la renta variable de E32d
    (E36a) y ETF inversos SH, PSQ y DOG como candidatos (E36b), con la corrección de Holm por plazo."""
    from stockcast import plazos as P
    from stockcast.data import market
    inp = P.load_inputs()
    gross = inp["gross"]
    direct = P.load_direct(gross.index)
    q = P.quincenas(gross.index)
    udi_d = inp["udi"]
    today = float(udi_d.iloc[-1])
    sig = np.ones((len(q), len(P.DIRECT)), bool)
    for b in P.TRADER:
        sig[:, P.DIRECT.index(b)] = P.trend_signal(gross[b], q)
    fix = P.load_fix(gross.index)
    raw = market.close_matrix(market.load_prices(list(E36_INVERSE), refresh=False))
    raw = raw.reindex(raw.index.union(gross.index)).ffill().reindex(gross.index)
    px = pd.DataFrame({t: raw[t] * fix for t in E36_INVERSE})
    U = {"gross": gross, "px": px, "first": {t: px[t].first_valid_index() for t in px}, "direct": direct,
         "udi_daily": udi_d}
    out = {"market": P.MARKET, "experiment": "E36", "inicio": P.START, "fin": str(gross.index[-1].date()),
           "corte": P.SPLIT, "senal_vigente": {b: bool(P.trend_signal(gross[b], gross.index[-1:] + pd.Timedelta(days=1))[0])
                                              for b in P.TRADER},
           "meses_fuera": {b: float((~sig[:, P.DIRECT.index(b)]).mean()) for b in P.TRADER},
           "tendencia": {}, "inversos": {}, "adopcion": {}}
    udi = udi_d.loc[q].to_numpy()
    for h in P.HORIZONS:
        base = P.direct_net(direct, gross, h).loc[q].to_numpy()
        out["tendencia"][str(h)] = _e36a(base, sig, udi, q, h, today)
    for t in E36_INVERSE:
        out["inversos"][t] = _e35_test(t, {"miembros": (t,), "informativa": False, "no_accionario": True}, U)
    for h in P.HORIZONS:
        fam = {}
        a = out["tendencia"][str(h)]
        if a.get("elegible"):
            fam["E36a"] = ({"0.1": a}, a["p"])
        for t in E36_INVERSE:
            cells = out["inversos"][t]["plazos"][str(h)]
            if all(c.get("elegible") for c in cells.values()):
                fam[t] = (cells, max(c["p"] for c in cells.values()))
        names = list(fam)
        order = sorted(names, key=lambda n: fam[n][1])
        adj, run, m = {}, 0.0, len(names)
        for k_, n in enumerate(order):
            run = max(run, min(1.0, (m - k_) * fam[n][1]))
            adj[n] = run
        adopted, c14 = [], []
        for n in names:
            cells = fam[n][0]
            ok14 = all(all(c["condiciones"].values()) for c in cells.values())
            for c in cells.values():
                c["p_holm"] = adj[n]
            if ok14:
                c14.append(n)
            if ok14 and adj[n] <= 0.05:
                adopted.append(n)
        out["adopcion"][str(h)] = {"elegibles": m, "cumplen_1_a_4": c14, "adoptados": adopted}
        log.info("[E36] %2s meses: tendencia elección %s%% RV %s (q5 %.2f%% vs %.2f%% sin regla) | cumplen 1–4: %s | "
                 "adoptados: %s", h, int(100 * a["eleccion"]["acciones"]) if a.get("elegible") else "–",
                 ("con regla" if a.get("elegible") and a["eleccion"]["x"] else "sin regla"),
                 100 * a["eleccion"]["cuantil_5"] if a.get("elegible") else float("nan"),
                 100 * a["eleccion_sin_x"]["cuantil_5"] if a.get("elegible") else float("nan"),
                 c14 or "ninguna", adopted or "ninguno")
    _save(P.MARKET, "E36", out)
    return out


# ---------------- E37 · universos alternativos y todos los instrumentos (PREREGISTRO §45) ----------------
E37A = ("us_cap25", "us_cap50", "us_cap100", "us_todo12", "us_todo25", "us_todo50", "us_todo100")
E37B = ("mx_amp10", "mx_amp20", "mx_amp30", "mx_amp_todas", "mx_amp20_todo")
E37D = "todos_instrumentos"
E37_MARKETS = E37A + E37B + (E37D,)
E37_BASE = ("mx", "us")
E37E_NON_EQUITY = ("SHV", "IEI", "TLH", "DIABLOI10.MX")   # dos escenarios fiscales (§45), como los ETF inversos de E36b
E37E_ETF = ("XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC", "SHV", "IEI", "TLH")


def _sector_neutral(pred: pd.DataFrame, sectors: dict) -> pd.DataFrame:
    """E37c: a cada cuantil pronosticado se le resta, en cada fecha, la mediana de la mediana pronosticada de su
    sector; el orden resultante compara emisoras dentro de cada sector (los intervalos conservan su ancho)."""
    t = pred.index.get_level_values("ticker")
    sec = pd.Index(t).map(lambda x: sectors.get(x, "Otro"))
    d = pred.index.get_level_values("date")
    med = pred["q0.5"].groupby([d, sec]).transform("median")
    out = pred.copy()
    qc = [c for c in pred.columns if c.startswith("q")]
    out[qc] = pred[qc].sub(med.to_numpy(), axis=0)
    return out


def _signal_eval(pred: pd.DataFrame, h: int, market_key: str, mkt, cfg: dict, y_step: pd.Series, top_k: int,
                 cost: float, seed: int = 0) -> dict:
    """Métricas y pruebas de permutación de la comparación (compare.run) para la selección anidada y condiciones 1 a
    3 del criterio de evidencia (gate.decide), sin Deflated Sharpe."""
    g, cc, bt_cfg = cfg["gate"], cfg["compare"], cfg["backtest"]
    borrow = bt_cfg["borrow_bps_annual"]
    m = evaluation.metrics(pred, cfg["quantiles"])
    band = evaluation.band_of(top_k)
    bt_df = evaluation.backtest(pred, h, top_k, cost, None, borrow, y_step=y_step, band=band)
    bt = evaluation.summarize_backtest(bt_df, h)
    cpp = float(bt_df["costo_ls"].mean()) if "costo_ls" in bt_df else None
    rnd = evaluation.random_test(pred, h, top_k, cost, cc["permutations"], y_step=y_step, borrow_bps_annual=borrow,
                                 cost_per_period=cpp)
    if band is not None:
        rnd.update(evaluation.band_random_test(pred, top_k, band, y_step, cpp, borrow, cc["permutations"]))
    out = {"ic": float(m["ic"]), "p_ic": rnd.get("p_value_ic"),
           "sharpe_long_short": bt.get("long_short", {}).get("sharpe"), "p_sharpe": rnd.get("p_value_sharpe")}
    core = market_key in g["core_markets"]
    max_p = g["max_p_sharpe"] if core else g.get("candidate_max_p_sharpe", g["max_p_sharpe"])
    orders = bool(out["p_ic"] is not None and out["p_ic"] < g["max_p_ic"] and out["ic"] >= g.get("min_ic", 0))
    if mkt.long_only:
        rng = np.random.default_rng(seed)
        lb = _long_only(pred, y_step, h, top_k, cost, None)
        ir = _sharpe(lb["activo_universo"], PPY_W) if not lb.empty else float("nan")
        null = np.array([_sharpe(_long_only(pred, y_step, h, top_k, cost, None, rng)["activo_universo"], PPY_W)
                         for _ in range(cc["permutations"])])
        p_ir = float((1 + np.sum(null >= ir)) / (len(null) + 1))
        out.update({"ir_long_only": ir, "p_ir_long_only": p_ir})
        ok = orders and ir == ir and ir >= g["min_sharpe_ls"] and p_ir < max_p
        out["medida"] = ir
    else:
        s = out["sharpe_long_short"]
        ok = orders and s is not None and s == s and s >= g["min_sharpe_ls"] and out["p_sharpe"] < max_p
        out["medida"] = s
    out["evidencia"] = bool(ok)
    return out


def e37c(market_key: str | None = None, seed: int = 0) -> dict:
    """E37c · Neutralidad sectorial sobre los pronósticos de la selección anidada de «México», «EE. UU.» y de las
    variantes de E37a y E37b (§45): misma comparación y regla de adopción fijada de antemano."""
    from stockcast import parallel
    cfg = config.load()
    out = {"experiment": "E37c", "mercados": {}}
    for mk in E37_BASE + E37A + E37B:
        f = pipeline.artifacts_dir(mk) / "oos_nested.parquet"
        if not f.exists():
            out["mercados"][mk] = {"evaluado": False, "motivo": "sin pronósticos de la comparación completa (prueba "
                                                                  "preliminar no superada)"}
            log.info("[E37c] %s sin pronósticos de la comparación completa", mk)
            continue
        _, mkt, oos, panel, _, top_k, cost = _inputs(mk)
        y_step = panel["y_5"]
        preds = {int(h): g.drop(columns="horizon") for h, g in oos.groupby("horizon")}

        def task(t):
            h, var = t
            p = preds[h] if var == "vigente" else _sector_neutral(preds[h], mkt.sectors)
            return h, var, _signal_eval(p, h, mk, mkt, cfg, y_step, top_k, cost, seed)

        res = parallel.map_tasks(task, [(h, v) for h in sorted(preds) for v in ("vigente", "neutral")])
        rows = {}
        for h, var, r in res:
            rows.setdefault(str(h), {})[var] = r
        with_ev = [h for h, r in rows.items() if r["vigente"]["evidencia"]]
        if with_ev:
            adopt = all(rows[h]["neutral"]["evidencia"] and rows[h]["neutral"]["medida"] > rows[h]["vigente"]["medida"]
                        for h in with_ev)
        else:
            adopt = any(r["neutral"]["evidencia"] for r in rows.values())
        out["mercados"][mk] = {"evaluado": True, "solo_compra": bool(mkt.long_only), "horizontes": rows,
                               "adoptada": bool(adopt)}
        log.info("[E37c] %s: %s | adoptada: %s", mk, {h: (round(r["vigente"]["medida"] or 0, 2),
                                                       round(r["neutral"]["medida"] or 0, 2),
                                                       r["vigente"]["evidencia"], r["neutral"]["evidencia"])
                                                   for h, r in rows.items()}, adopt)
    _save("cartera_total", "E37c", out)
    return out


def e37e(market_key: str | None = None, seed: int = 0) -> dict:
    """E37e · Instrumentos nuevos de E37d como candidatos de la inversión por metas, con el procedimiento de E35
    (§41) y la corrección de Holm por plazo (§45)."""
    from joblib import Parallel, delayed
    from stockcast import plazos as P
    from stockcast.data import market
    inp = P.load_inputs()
    gross = inp["gross"]
    mk_all, mk_ct = config.market(E37D), config.market("cartera_total")
    new = [t for t in mk_all.tickers if t not in set(mk_ct.tickers) and t != "BTC-USD"]
    raw = market.close_matrix(market.load_prices(new, refresh=False))
    raw = raw.reindex(raw.index.union(gross.index)).ffill().reindex(gross.index)
    fix = P.load_fix(gross.index)
    usd = set(mk_all.fx_convert)
    px = pd.DataFrame({t: raw[t] * fix if t in usd else raw[t] for t in new if t in raw})
    U = {"gross": gross, "px": px, "first": {t: px[t].first_valid_index() for t in px},
         "direct": P.load_direct(gross.index), "udi_daily": inp["udi"]}
    tests = {t: {"miembros": (t,), "informativa": mk_all.sectors.get(t) == "Acciones México",
                 "no_accionario": t in E37E_NON_EQUITY} for t in px if U["first"][t] is not None}
    names = list(tests)
    log.info("[E37e] %d instrumentos nuevos", len(names))
    res = Parallel(n_jobs=8, verbose=0)(delayed(_e35_test)(n, tests[n], U) for n in names)
    tests = dict(zip(names, res))
    out = {"market": P.MARKET, "experiment": "E37e", "fin": str(gross.index[-1].date()), "corte": P.SPLIT,
           "pruebas": tests, "adopcion": {}}
    for h in P.HORIZONS:
        fam = [(n, max(c["p"] for c in t["plazos"][str(h)].values())) for n, t in tests.items()
               if all(c.get("elegible") for c in t["plazos"][str(h)].values())]
        m = len(fam)
        adj, run = {}, 0.0
        for k, i in enumerate(sorted(range(m), key=lambda i: fam[i][1])):
            run = max(run, min(1.0, (m - k) * fam[i][1]))
            adj[fam[i][0]] = run
        c14 = [n for n, _ in fam if all(all(c["condiciones"].values()) for c in tests[n]["plazos"][str(h)].values())]
        adopted = [n for n, _ in fam if n in c14 and adj[n] <= 0.05 and not tests[n]["informativa"]
                   and all(c.get("condicion_6", True) for c in tests[n]["plazos"][str(h)].values())]
        for n, _ in fam:
            for c in tests[n]["plazos"][str(h)].values():
                c["p_holm"] = adj[n]
        out["adopcion"][str(h)] = {"elegibles": m, "cumplen_1_a_4": c14, "adoptados": adopted}
        log.info("[E37e] %2s meses: %d elegibles; cumplen 1–4: %s; adoptados: %s", h, m, c14 or "ninguno",
                 adopted or "ninguno")
    _save(P.MARKET, "E37e", out)
    return out


def e37(market_key: str | None = None) -> dict:
    """E37 · Resumen para el panel (§45): estado y evidencia por horizonte de cada variante frente a «México» y
    «EE. UU.», neutralidad sectorial (E37c), carteras de 3 a 24 meses de todos los instrumentos (E23 sobre E37d) e
    instrumentos nuevos en la inversión por metas (E37e)."""
    from stockcast import experiments, gate
    out = {"experiment": "E37", "generado": pd.Timestamp.now().isoformat(timespec="seconds"), "mercados": {}}
    for mk in E37_BASE + E37_MARKETS:
        m = config.market(mk)
        d = gate.decide(mk)
        e = experiments.get(mk)
        out["mercados"][mk] = {"nombre": m.name, "estado": e.get("status"), "motivo": e.get("reason"),
                               "etapa": e.get("stage"), "actualizado": e.get("updated"),
                               "solo_compra": bool(m.long_only), "emisoras_por_pata": m.top_k,
                               "horizontes": {str(h): {k: v.get(k) for k in ("evidence", "ic", "p_value_ic",
                                                                             "sharpe_long_short", "p_value_sharpe",
                                                                             "ir_long_only", "p_value_ir_long_only",
                                                                             "dsr", "n_trials")}
                                              for h, v in d.get("horizons", {}).items()}}
    root = pipeline.artifacts_dir("cartera_total")
    for k, f in (("E37c", root / "research_E37c.json"), ("E37e", root / "research_E37e.json"),
                 ("E23_todos", pipeline.artifacts_dir(E37D) / "research_E23.json")):
        out[k] = json.loads(f.read_text()) if f.exists() else None
    if out["E37e"]:   # sólo el resumen de adopción (las celdas completas permanecen en research_E37e.json)
        out["E37e"] = {"adopcion": out["E37e"]["adopcion"], "instrumentos": sorted(out["E37e"]["pruebas"])}
    _save("cartera_total", "E37", out)
    return out
