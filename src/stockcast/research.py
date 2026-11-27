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
"""
from __future__ import annotations

import json
import logging
from collections import deque

import numpy as np
import pandas as pd

from stockcast import config, evaluation, pipeline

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
    counts = score.notna().sum(axis=1)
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
    counts = score.notna().sum(axis=1)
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
