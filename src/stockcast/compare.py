"""Comparación de especificaciones fuera de muestra y contraste frente al azar.

  stockcast compare --market us

Para cada especificación y horizonte: métricas walk-forward, simulación de carteras (larga y long-short) y prueba
de permutación frente a la hipótesis nula de ordenamiento aleatorio. Resultado en
artifacts/<mercado>/comparison.json y en la pestaña "Validación empírica" del panel.
"""
from __future__ import annotations

import json
import logging
import time

import numpy as np
import pandas as pd

from stockcast import config, evaluation, parallel, pipeline
from stockcast.features import feature_columns

log = logging.getLogger(__name__)


def run(market_key: str, refresh: bool = False, engines: list[str] | None = None) -> pd.DataFrame:
    cfg = config.load()
    cc = cfg["compare"]
    engines = engines or cc["engines"]
    q = cfg["quantiles"]
    bt_cfg = cfg["backtest"]
    inputs = pipeline.load_inputs(market_key, refresh=refresh, with_news=False)
    panel, mkt = inputs["panel"], inputs["market"]
    feats = feature_columns(panel)
    rows, ls_series, ppy, nested_bt, nested_oos = [], {}, {}, {}, {}
    top_k = mkt.top_k or bt_cfg["top_k"]
    cost = mkt.cost_bps if mkt.cost_bps is not None else bt_cfg["cost_bps"]
    # retorno a 5 días por emisora: base de las carteras traslapadas (Jegadeesh y Titman, 1993)
    y_step = panel["y_5"] if bt_cfg.get("overlapping", False) and "y_5" in panel else None

    def evaluate(oos, h, eng, secs, acc, extra=None):
        rows, ls_series, ppy, nested_bt = acc["rows"], acc["ls"], acc["ppy"], acc["nested"]
        m = evaluation.metrics(oos, q)
        band = evaluation.band_of(top_k)
        bt_df = evaluation.backtest(oos, h, top_k, cost, None, bt_cfg["borrow_bps_annual"], y_step=y_step, band=band)
        bt = evaluation.summarize_backtest(bt_df, h)
        cpp = float(bt_df["costo_ls"].mean()) if "costo_ls" in bt_df else None
        rnd = (evaluation.random_test(oos, h, top_k, cost, cc["permutations"], y_step=y_step,
                                      borrow_bps_annual=bt_cfg["borrow_bps_annual"], cost_per_period=cpp)
               if eng != "naive" else {})
        if band is not None and eng != "naive" and y_step is not None:
            # el IC y el acierto se contrastan igual; el Sharpe, con la misma construcción con banda
            rnd.update(evaluation.band_random_test(oos, top_k, band, y_step, cpp, bt_cfg["borrow_bps_annual"],
                                                   cc["permutations"]))
        if eng == "nested" and not bt_df.empty:
            nested_bt[h] = bt_df          # trayectoria de la especificación en uso (selección anidada), para el panel
        lo = {}
        if eng == "nested" and mkt.long_only and y_step is not None:
            # cartera operable sin venta en corto: compra de las top_k frente al promedio del universo, misma prueba
            # de permutación con selección al azar y mismos costos (Israel y Moskowitz, 2013)
            from stockcast import research
            rng = np.random.default_rng(0)
            lb = research._long_only(oos, y_step, h, top_k, cost, None)
            if not lb.empty:
                ir = research._sharpe(lb["activo_universo"], research.PPY_W)
                null = np.array([research._sharpe(research._long_only(oos, y_step, h, top_k, cost, None, rng)
                                                  ["activo_universo"], research.PPY_W) for _ in range(cc["permutations"])])
                lo = {"sharpe_long_only": research._sharpe(lb["larga"], research.PPY_W), "ir_long_only": ir,
                      "p_value_ir_long_only": float((1 + np.sum(null >= ir)) / (len(null) + 1))}
        if "long_short" in bt_df:
            ls_series[(h, eng)] = bt_df["long_short"]
            ppy[(h, eng)] = bt_df.attrs.get("periods_per_year", 252 / h)
        row = {
            "market": market_key, "horizon": h, "engine": eng, "seconds": round(secs, 1),
            "mae": m["mae"], "skill_vs_naive": m["skill_vs_naive"], "hit_rate": m["hit_rate"],
            "hit_always_up": m["hit_always_up"],
            "p_value_hit": rnd.get("p_value_hit"), "ic": m["ic"], "ic_random_p95": rnd.get("ic_random_p95"),
            "p_value_ic": rnd.get("p_value_ic"), "coverage": m["coverage"],
            "brier": m["brier"], "brier_base": m["brier_base"],
            "sharpe_long": bt.get("estrategia", {}).get("sharpe"),
            "sharpe_long_short": bt.get("long_short", {}).get("sharpe"),
            "sharpe_ls_random_p95": rnd.get("sharpe_random_p95"),
            "p_value_sharpe": rnd.get("p_value_sharpe"),
            "sharpe_equal_weight": bt.get("equiponderado", {}).get("sharpe"),
            # rotación media por periodo (1 = renovación total de la cartera); determina el peso de los costos
            "turnover": float(bt_df["rotacion"].mean()) if "rotacion" in bt_df else None,
            **lo,
            **(extra or {}),
        }
        rows.append(row)
        log.info("[%s] h=%d %-9s %5.0fs  hit=%.3f ic=%.3f (p=%s) sharpeLS=%s", market_key, h, eng, secs,
                 row["hit_rate"], row["ic"], row["p_value_ic"], row["sharpe_long_short"])

    eligible = config.load()["gate"]["engines"]

    def one_horizon(h):
        """Todas las especificaciones de un horizonte; tarea independiente, ejecutable en paralelo."""
        acc = {"rows": [], "ls": {}, "ppy": {}, "nested": {}, "oos": {}}
        oos_by_engine = {}
        computed = {}
        for eng in engines:
            t0 = time.time()
            if eng == "ensemble" and {"lightgbm", "ridge"} <= computed.keys():
                # el ensamble es el promedio exacto de LightGBM y Ridge (ambos deterministas): se reutilizan
                # sus predicciones en lugar de reestimarlos (~1/3 menos tiempo de cómputo)
                a, b = computed["lightgbm"], computed["ridge"]
                qc = [f"q{x}" for x in q]
                oos = a.copy()
                oos[qc] = (a[qc] + b.loc[a.index, qc]) / 2
            else:
                oos = evaluation.oos_predictions(panel, feats, h, eng, q, pipeline._model_params(eng),
                                                 cfg["model"]["cv_splits"])
            computed[eng] = oos
            evaluate(oos, h, eng, time.time() - t0, acc)
            if eng in eligible:
                oos_by_engine[eng] = oos
        if len(oos_by_engine) >= 1:
            # Selección anidada: la especificación de cada bloque se elige sólo con bloques anteriores
            nested, choices, final = evaluation.nested_selection(oos_by_engine)
            if not nested.empty:
                evaluate(nested, h, "nested", 0.0, acc,
                         {"nested_choices": choices, "final_engine": final})
                acc["oos"][h] = nested
        return acc

    for acc in parallel.map_tasks(one_horizon, cc["horizons"]):
        rows += acc["rows"]
        ls_series.update(acc["ls"])
        ppy.update(acc["ppy"])
        nested_bt.update(acc["nested"])
        nested_oos.update(acc.get("oos", {}))

    # Deflated Sharpe: corrige por las especificaciones entre las que se elige (elegibles × horizontes). Los
    # Sharpe de las pruebas se expresan en la frecuencia de la serie evaluada (Bailey y López de Prado, 2014).
    trials_ann = [r["sharpe_long_short"] for r in rows
                  if r["engine"] in eligible and r["sharpe_long_short"] is not None and np.isfinite(r["sharpe_long_short"])]
    # Familia de pruebas: los mercados que comparten emisoras (p. ej., variantes del universo de EE. UU.) suman sus
    # especificaciones evaluadas, pues la elección entre ellos también es una selección (Harvey, Liu y Zhu, 2016).
    if mkt.trial_family:
        for other in config.markets():
            if other == market_key or config.load()["markets"][other].get("trial_family") != mkt.trial_family:
                continue
            f_other = pipeline.artifacts_dir(other) / "comparison.json"
            if f_other.exists():
                prev_o = pd.DataFrame(json.loads(f_other.read_text()))
                trials_ann += [s for s in prev_o.loc[prev_o["engine"].isin(eligible), "sharpe_long_short"]
                               if s is not None and np.isfinite(s)]
    for r in rows:
        key = (r["horizon"], r["engine"])
        s = ls_series.get(key)
        if s is None or r["engine"] == "naive":
            r["dsr"] = None
        else:
            f = np.sqrt(ppy[key])
            r["dsr"] = evaluation.deflated_sharpe(s, np.asarray(trials_ann) / f)
        r["n_trials"] = len(trials_ann)

    if nested_bt:
        nb = pd.concat([b.drop(columns=["picks", "shorts"], errors="ignore").assign(horizon=h, ppy=b.attrs.get("periods_per_year", 252 / h))
                        for h, b in nested_bt.items()])
        nb.attrs = {}
        nb.to_parquet(pipeline.artifacts_dir(market_key) / "backtest_nested.parquet")
    if ls_series:
        # series long-short netas de todas las especificaciones y horizontes evaluados: insumo de las pruebas de
        # pruebas múltiples (SPA, Romano-Wolf) y de la probabilidad de sobreajuste (diagnostics.py)
        tl = pd.DataFrame({f"{h}|{e}": s for (h, e), s in ls_series.items()}).sort_index()
        tl.to_parquet(pipeline.artifacts_dir(market_key) / "trials_ls.parquet")
    if nested_oos:
        # pronósticos fuera de muestra de la selección anidada, insumo de los análisis de investigación
        # (research.py): filtros de emisoras con información pasada y carteras sólo largas
        no = pd.concat([o.assign(horizon=h) for h, o in nested_oos.items()])
        no.to_parquet(pipeline.artifacts_dir(market_key) / "oos_nested.parquet")
        if mkt.allocation:
            # comparación de carteras balanceadas (E18 en dólares; E19 en pesos con CETES 28) con los nuevos pronósticos
            from stockcast import research
            for exp in mkt.allocation:
                try:
                    getattr(research, exp.lower())(market_key)
                except Exception as e:   # E19 y E20 requieren la caché de Banxico (BANXICO_TOKEN)
                    log.warning("[%s] %s no disponible: %s", market_key, exp, e)
    df = pd.DataFrame(rows)
    out = pipeline.artifacts_dir(market_key) / "comparison.json"
    if out.exists():  # conserva especificaciones y horizontes de ejecuciones previas no repetidos en ésta
        prev = pd.DataFrame(json.loads(out.read_text()))
        keep = ~prev.set_index(["horizon", "engine"]).index.isin(df.set_index(["horizon", "engine"]).index)
        df = pd.concat([prev[keep], df], ignore_index=True)
    order = {e: i for i, e in enumerate(cc["engines"])}
    df = df.sort_values(["horizon", "engine"], key=lambda s: s.map(order) if s.name == "engine" else s)
    out.write_text(json.dumps(df.to_dict("records"), indent=2, default=str), encoding="utf-8")
    return df.reset_index(drop=True)


def report(path=None) -> str:
    """Tabla Markdown con la comparación de todos los mercados (docs/RESULTS.md)."""
    def f(v, fmt):
        return "–" if v is None or (isinstance(v, float) and v != v) else format(v, fmt)

    lines = ["# Resultados de validación fuera de muestra", "",
             "Generado con `stockcast compare` y `stockcast report`. Validación walk-forward de 4 bloques sobre el 40% "
             "final de la muestra, con purga del horizonte. p-valores frente a 300 permutaciones de los pronósticos "
             "entre emisoras (hipótesis nula de ordenamiento aleatorio). `nested`: selección anidada (especificación "
             "en uso). Deflated Sharpe: probabilidad de que el Sharpe verdadero sea positivo, corregida por el número "
             "de especificaciones evaluadas en el mercado.", ""]
    for mk in config.markets():
        f_json = pipeline.artifacts_dir(mk) / "comparison.json"
        if not f_json.exists():
            continue
        df = pd.DataFrame(json.loads(f_json.read_text()))
        lines += [f"## {config.load()['markets'][mk]['name']}", "",
                  "| Horizonte | Especificación | IC | p IC | Sharpe long-short | p Sharpe | Deflated Sharpe | Acierto direccional "
                  "| Regla 'siempre sube' | Cobertura p10–p90 | Brier (base) | Seg. |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for _, r in df.iterrows():
            brier = f"{f(r.get('brier'), '.4f')} ({f(r.get('brier_base'), '.4f')})" if "brier" in r else "–"
            lines.append(f"| {r['horizon']} d | {r['engine']} | {f(r['ic'], '.3f')} | {f(r['p_value_ic'], '.3f')} | "
                         f"{f(r['sharpe_long_short'], '.2f')} | {f(r['p_value_sharpe'], '.3f')} | "
                         f"{f(r.get('dsr'), '.0%')} | "
                         f"{f(r['hit_rate'], '.1%')} | {f(r['hit_always_up'], '.1%')} | {f(r['coverage'], '.1%')} | "
                         f"{brier} | {f(r['seconds'], '.0f')} |")
        lines.append("")
    text = "\n".join(lines)
    out = path or config.ROOT / "docs" / "RESULTS.md"
    out.write_text(text, encoding="utf-8")
    return text


def screen(market_key: str, n_perm: int = 100) -> tuple[bool, list[dict]]:
    """Etapa 1 (prueba preliminar): Ridge y `n_perm` permutaciones del IC; si Ridge no la supera, LightGBM.

    Condición necesaria para la rentabilidad long-short: un ordenamiento superior al azar en algún horizonte. Si
    no se cumple, se omiten la comparación completa y la ablación (detención temprana, como en *successive halving*
    y Hyperband). La etapa no genera falsos positivos; sólo reduce el cómputo. La segunda especificación se añadió
    el 28 de noviembre de 2026: en el mercado multiactivo, Ridge (IC 0.009) descartó un universo con ordenamiento no
    lineal (LightGBM, IC 0.07 a 0.09) y evidencia moderada en la evaluación completa.
    """
    cfg = config.load()
    g = cfg["gate"]
    q = cfg["quantiles"]
    inputs = pipeline.load_inputs(market_key, refresh=False, with_news=False)
    panel, mkt = inputs["panel"], inputs["market"]
    feats = feature_columns(panel)
    top_k = mkt.top_k or cfg["backtest"]["top_k"]
    def task(t):
        eng, h = t
        oos = evaluation.oos_predictions(panel, feats, h, eng, q, pipeline._model_params(eng), cfg["model"]["cv_splits"])
        rnd = evaluation.random_test(oos, h, top_k, 0, n_perm)
        return {"horizon": h, "engine": eng, "ic": rnd["ic"], "p_value_ic": rnd["p_value_ic"]}

    rows = []
    for eng in ("ridge", "lightgbm"):
        # en procesos hijos, como la comparación: LightGBM (OpenMP) no se inicializa en el proceso principal, que
        # después crea procesos por fork
        new = parallel.map_tasks(task, [(eng, h) for h in cfg["compare"]["horizons"]])
        for r in new:
            log.info("[%s] prueba preliminar %s h=%d ic=%.3f p=%.3f", market_key, eng, r["horizon"], r["ic"],
                     r["p_value_ic"])
        rows += new
        ok = any(r["p_value_ic"] < g["max_p_ic"] and r["ic"] >= g.get("min_ic", 0) for r in rows)
        if ok:
            break
    return ok, rows


def evaluate(market_key: str, force: bool = False) -> dict:
    """Evaluación por etapas de un mercado (ejecución semanal).

    1. Prueba preliminar: si no se supera, el mercado se descarta (o se suspende, si es núcleo).
    2. Comparación completa → 3. ablación → 4. nueva comparación si la ablación excluyó familias.
    5. El criterio de evidencia fija el nivel por horizonte y se actualiza el registro de experimentos.
    """
    from stockcast import ablation, experiments, gate

    g0 = config.load()["gate"]
    # mercados núcleo y del panel: evaluación semanal en cualquier estado (suspendidos, nunca descartados); los del
    # panel conservan el umbral de mercado candidato en el criterio de evidencia (gate.decide)
    core = market_key in g0["core_markets"] or market_key in g0.get("panel_markets", [])
    if config.market(market_key).requires == "banxico":
        from stockcast.data import banxico
        if not banxico.token():
            return experiments.record(market_key, "pendiente", "requiere BANXICO_TOKEN (token gratuito de Banxico)",
                                      "datos")
    if config.market(market_key).requires == "sec":
        from stockcast.data import sec
        if not sec.user_agent():
            return experiments.record(market_key, "pendiente", "requiere SEC_USER_AGENT (nombre y correo de contacto "
                                      "para la API de la SEC)", "datos")
    if not force and not experiments.due_for_evaluation(market_key):
        e = experiments.get(market_key)
        log.info("[%s] descartado el %s (%s); reevaluación al cumplirse el periodo", market_key,
                 e["updated"][:10], e["reason"])
        return e
    ok, rows = screen(market_key)
    if not ok:
        best = max(rows, key=lambda r: r["ic"])
        reason = (f"ningún horizonte con IC significativo y ≥ {config.load()['gate'].get('min_ic', 0)} "
                  f"(mejor IC {best['ic']:.3f}, p={best['p_value_ic']:.3f})")
        return experiments.record(market_key, "pausa" if core else "descartado", reason, "prueba preliminar")
    run(market_key)
    ablation.run(market_key)                 # contribución por familia (descriptiva)
    d = gate.decide(market_key)
    good = {h: v for h, v in d["horizons"].items() if v.get("evidence", "ninguna") != "ninguna"}
    status, hist = experiments.transition(market_key, bool(good), core)
    if config.market(market_key).reference:   # se evalúa como referencia; nunca emite señales
        status = "referencia"
    g = config.load()["gate"]
    if good:
        txt = ", ".join(f"{h} d ({v['evidence']})" for h, v in sorted(good.items()))
        reason = f"evidencia en {txt}"
        if status == "observacion":
            reason += (f"; evidencia en {sum(hist[-g.get('activate_window', 4):])} de las últimas "
                       f"{min(len(hist), g.get('activate_window', 4))} evaluaciones (se requieren "
                       f"{g.get('activate_k', 3)})")
        return experiments.record(market_key, status, reason, "evaluación completa", horizons=sorted(good),
                                  history=hist)
    best = max(d["horizons"].values(), key=lambda v: v["sharpe_long_short"]) if d["horizons"] else None
    reason = ("IC significativo, pero la cartera long-short no es rentable de forma significativa neta de costos"
              + (f" (mejor Sharpe {best['sharpe_long_short']:.2f})" if best else ""))
    if status == "pausa" and not core:
        reason += "; primer fallo consecutivo: se mantiene en evaluación semanal"
    return experiments.record(market_key, status, reason, "evaluación completa", history=hist)
