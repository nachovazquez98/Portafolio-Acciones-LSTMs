"""stockcast: estimación de retornos esperados de corte transversal.

  stockcast evaluate --market all      # evaluación semanal por etapas y registro de experimentos
  stockcast run --market all --no-eval # reestimación y pronóstico de los horizontes activos
  stockcast compare --market us        # comparación de especificaciones fuera de muestra y frente al azar
  stockcast ablation --market us       # contribución marginal por familia de variables
  stockcast research --market mx --exp E9  # experimentos sobre pronósticos fuera de muestra (E8–E19)
  stockcast predict --market mx        # pronóstico con los modelos almacenados, sin reestimar
  stockcast report                     # genera docs/RESULTS.md y docs/VARIABLES.md
  stockcast orders --market us --capital 10000           # órdenes de la cartera en CSV
  stockcast orders --market us --capital 10000 --submit  # envío a Alpaca (modo simulado)
  stockcast data | news                # actualización de datos o de titulares
  stockcast app                        # panel de Streamlit
"""
from __future__ import annotations

import argparse
import logging
import subprocess
import sys

from stockcast import config
from stockcast.lock import RunLock as _Lock
from stockcast.models import ENGINES


HEAVY = {"run", "compare", "ablation", "predict", "data", "evaluate", "research", "diagnose"}


def _markets(arg: str) -> list[str]:
    """'all': mercados núcleo y candidatos con evidencia vigente (criterio de evidencia)."""
    if arg != "all":
        return [arg]
    from stockcast import gate
    return gate.active_markets()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="stockcast", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="estimación, validación y pronóstico")
    r.add_argument("--market", default="all")
    r.add_argument("--engine", choices=ENGINES, default=None)
    r.add_argument("--no-eval", action="store_true", help="omite la validación walk-forward")
    r.add_argument("--offline", action="store_true", help="utiliza exclusivamente la caché local")
    r.add_argument("--no-news", action="store_true")

    pr = sub.add_parser("predict", help="pronóstico con los modelos almacenados")
    pr.add_argument("--market", default="all")
    pr.add_argument("--offline", action="store_true")

    n = sub.add_parser("news", help="actualiza titulares y sentimiento de prensa")
    n.add_argument("--market", default="all")

    c = sub.add_parser("compare", help="comparación de especificaciones fuera de muestra y frente al azar")
    c.add_argument("--market", default="all")
    c.add_argument("--engines", nargs="*", choices=ENGINES, default=None)
    c.add_argument("--refresh", action="store_true", help="descarga datos antes de evaluar (por defecto, caché)")

    o = sub.add_parser("orders", help="genera y, opcionalmente, envía las órdenes de la cartera long-short")
    o.add_argument("--market", default="us")
    o.add_argument("--capital", type=float, default=10_000)
    o.add_argument("--horizon", type=int, default=5)
    o.add_argument("--top-k", type=int, default=None)
    o.add_argument("--no-short", action="store_true", help="sólo posiciones largas")
    o.add_argument("--submit", action="store_true", help="envía las órdenes a Alpaca (modo simulado por defecto)")

    rb = sub.add_parser("rebalance", help="operaciones para llevar la cartera actual a una cartera objetivo (E20)")
    rb.add_argument("--cartera", required=True, help="CSV con columnas activo y monto (pesos)")
    rb.add_argument("--esquema", default="1/N",
                    choices=["1/N", "paridad de riesgo", "60/40", "tendencia", "modelo", "perfil tradicional (BBVA)",
                             "perfil conservador (BBVA)", "perfil moderado (BBVA)", "perfil agresivo (BBVA)"])
    rb.add_argument("--banda", type=float, default=0.02, help="tolerancia por activo (fracción; 0.02 = 2 pp)")
    rb.add_argument("--horizon", type=int, default=21)
    rb.add_argument("--k", type=int, choices=[1, 2, 3], default=None,
                    help="cartera simplificada: instrumentos por clase (3 recomendado; E25); esquemas 1/N y tendencia")

    ev = sub.add_parser("evaluate", help="evaluación por etapas y actualización del registro de experimentos")
    ev.add_argument("--market", default="all")
    ev.add_argument("--force", action="store_true", help="reevalúa también los mercados descartados recientemente")

    ab = sub.add_parser("ablation", help="contribución marginal por familia de variables")
    ab.add_argument("--market", default="all")

    dg = sub.add_parser("diagnose", help="diagnóstico de la señal: factores, bootstrap, SPA/Romano-Wolf, PBO, "
                                         "regímenes y costos por emisora (D1–D6)")
    dg.add_argument("--market", required=True)
    dg.add_argument("--only", nargs="*", choices=["D1", "D2", "D3", "D4", "D5", "D6", "D7"])

    rs = sub.add_parser("research", help="experimentos sobre los pronósticos fuera de muestra (E8: descarte con "
                                         "información pasada; E9: cartera sólo larga; E18 y E19: cartera "
                                         "balanceada multiactivo en dólares y en pesos)")
    rs.add_argument("--market", required=True)
    rs.add_argument("--exp", choices=["E8", "E9", "E10", "E13", "E14", "E15", "E18", "E19", "E20", "E23", "E25",
                                      "E26", "E27", "E28", "E29", "E29b", "E30", "E31", "E32", "E32c", "E32d", "E32e", "E32f", "E34", "E35", "E36", "E37", "E37c", "E37e"], required=True)

    sub.add_parser("report", help="genera docs/RESULTS.md y docs/VARIABLES.md")
    asst = sub.add_parser("assistant", help="preguntas sobre la herramienta con un modelo local (Ollama, qwen2.5:7b)")
    asst.add_argument("pregunta", nargs="?", help="pregunta en lenguaje natural")
    asst.add_argument("--eval", choices=["desarrollo", "evaluacion"],
                      help="evalúa el asistente con el banco de preguntas (docs/PREREGISTRO.md §20)")
    asst.add_argument("--ficha", metavar="CLAVE", help="pregunta sobre un instrumento, con su ficha de datos (E38)")
    asst.add_argument("--eval-fichas", choices=["desarrollo", "evaluacion"],
                      help="evalúa el asistente por instrumento (docs/PREREGISTRO.md §47)")
    asst.add_argument("--eval-general", choices=["desarrollo", "evaluacion"],
                      help="evalúa el asistente general de E39 (docs/PREREGISTRO.md §49)")
    asst.add_argument("--coloquial", action="store_true", help="con --eval-general: banco coloquial de E39b (§51)")
    asst.add_argument("--coloquial2", action="store_true", help="con --eval-general: banco coloquial de E39c (§53)")
    asst.add_argument("--lectura", action="store_true", help="con --eval-general: lectura de la búsqueda (E39c)")
    asst.add_argument("--normalizar", action="store_true", help="con --eval-general: normaliza la pregunta (E39b)")
    asst.add_argument("--datos", action="store_true",
                      help="con --eval-general: datos vigentes e instrucciones de E40 (§55); con --banco, genera su banco")
    asst.add_argument("--banco", action="store_true", help="genera config/asistente_instrumentos.yaml (semilla 38)")
    asst.add_argument("--e41", choices=["banco", "desarrollo", "evaluacion", "sugeridas", "control-e40", "control-e39"],
                      help="E41 (§57): genera el banco de fichas, lo evalúa, evalúa las sugeridas o los controles")
    asst.add_argument("--e42", choices=["banco", "evaluacion", "sugeridas", "control-e40", "control-e39"],
                      help="E42 (§59): genera el banco de fichas sin los instrumentos de E41, lo evalúa o los controles")
    asst.add_argument("--repetir-e39", action="store_true",
                      help="con --eval-general --datos: banco de E39 con la configuración de E40 (control, §55)")
    asst.add_argument("--modelo", default="gemma4", help="gemma4 (Cloudflare) o un modelo de Ollama")
    asst.add_argument("--precalcular", metavar="COPIA",
                      help="respuestas guardadas de las preguntas ya redactadas para la copia publicada COPIA")
    asst.add_argument("--presupuesto", type=float, default=1200.0,
                      help="con --precalcular: unidades calculadas máximas de Cloudflare (1200 por omisión)")
    sub.add_parser("data", help="actualiza precios, tasas de política monetaria y series de FRED")
    sub.add_parser("app", help="abre el panel de Streamlit")

    a = p.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    for noisy in ("yfinance", "urllib3", "peewee"):
        logging.getLogger(noisy).setLevel(logging.CRITICAL if not a.verbose else logging.WARNING)

    if a.cmd in HEAVY:
        with _Lock():
            return _dispatch(a)
    return _dispatch(a)


def _dispatch(a) -> int:
    if a.cmd == "run":
        from stockcast import pipeline
        for mk in _markets(a.market):
            pipeline.run(mk, refresh=not a.offline, engine=a.engine,
                         evaluate=not a.no_eval, with_news=not a.no_news)
    elif a.cmd == "predict":
        from stockcast import pipeline
        for mk in _markets(a.market):
            print(pipeline.predict(mk, refresh=not a.offline).to_string(index=False))
    elif a.cmd == "compare":
        from stockcast import compare
        cols = ["horizon", "engine", "hit_rate", "hit_always_up", "p_value_hit", "ic", "p_value_ic",
                "sharpe_long_short", "p_value_sharpe", "sharpe_long", "sharpe_equal_weight", "coverage", "seconds"]
        for mk in (config.markets() if a.market == "all" else [a.market]):
            df = compare.run(mk, refresh=a.refresh, engines=a.engines)
            print(f"\n=== {mk} ===")
            print(df[cols].round(3).to_string(index=False))
    elif a.cmd == "rebalance":
        import pandas as pd
        from stockcast import rebalance
        t, summ = rebalance.plan(pd.read_csv(a.cartera), a.esquema, a.banda, a.horizon, k=a.k)
        out = config.path("artifacts") / rebalance.MARKET / "rebalanceo.csv"
        t.to_csv(out, index=False)
        cols = ["activo", "clase", "peso_actual", "peso_objetivo", "operacion", "monto_operacion"] + \
            (["titulos"] if a.k else []) + ["donde_comprar"]
        print(t[cols].to_string(index=False, float_format=lambda x: f"{x:,.3f}"))
        print(f"\nCartera objetivo: {summ['cartera']} · valor {summ['valor_total']:,.0f} MXN · {summ['operaciones']} "
              f"operaciones · monto operado {summ['monto_operado']:,.0f} · costo estimado {summ['costo_estimado']:,.0f}")
        print("Resultado informativo; no se envían órdenes. Detalle en", out)
    elif a.cmd == "orders":
        from stockcast import signals
        top_k = a.top_k or config.load()["backtest"]["top_k"]
        df = signals.orders_cli(a.market, a.capital, a.horizon, top_k, a.no_short, a.submit)
        print(df.to_string(index=False))
    elif a.cmd == "evaluate":
        from stockcast import compare, experiments, parallel, pipeline
        mks = config.markets() if a.market == "all" else [a.market]
        from stockcast import snapshot
        for mk in mks:
            if experiments.due_for_evaluation(mk) or a.force:
                snapshot.save(mk)   # copia fechada de los datos de la evaluación (reproducibilidad)
            e = compare.evaluate(mk, force=a.force)
            print(f"{mk:9s} {experiments.STATUS_LABEL.get(e['status'], e['status']):15s} [{e['stage']}] {e['reason']}")
            if e["status"] == "activo":   # métricas y calibración de los horizontes con evidencia, en un proceso hijo
                # para que LightGBM no se inicialice en este proceso, que crea procesos por fork en los mercados
                # siguientes (parallel.in_child)
                parallel.in_child(pipeline.run, mk, refresh=False, evaluate=True)
        print()
        print(experiments.summary_table().to_string(index=False))
    elif a.cmd == "ablation":
        from stockcast import ablation
        for mk in _markets(a.market):
            df = ablation.run(mk)
            print(f"\n=== {mk} ===")
            print(df[["horizon", "engine", "variant", "n_features", "ic", "sharpe_long_short"]].round(3).to_string(index=False))
            print("\nAporte por grupo (positivo = ayuda):")
            print(ablation.contribution(df).round(3).to_string())
    elif a.cmd == "diagnose":
        import json
        from stockcast import diagnostics
        out = diagnostics.run(a.market, a.only)
        print(json.dumps(out, indent=2, ensure_ascii=False, default=str)[:6000])
    elif a.cmd == "research":
        import json
        from stockcast import research
        out = getattr(research, a.exp.lower())(a.market)
        print(json.dumps(out, indent=2, ensure_ascii=False, default=str))
    elif a.cmd == "assistant":
        import json
        from stockcast import assistant
        model = assistant.GEMMA if a.modelo == "gemma4" else a.modelo
        if a.precalcular:
            from stockcast import publication
            print(json.dumps(publication.precompute_answers(a.precalcular, a.presupuesto), ensure_ascii=False))
            return 0
        if a.e42 == "banco":
            import yaml
            from stockcast import ficha
            prev = yaml.safe_load((config.ROOT / "config" / assistant.BANK_FICHAS).read_text())
            used = tuple({it["ticker"] for sp in ("desarrollo", "evaluacion") for it in prev[sp]})
            dest = config.ROOT / "config" / assistant.BANK_FICHAS_E42
            head = "# Banco de E42 (docs/PREREGISTRO.md §59), generado antes de la primera consulta al modelo.\n"
            bank = ficha.generate_bank(seed=42, n_con=4, n_sin=4, lower=True, exclude=used)
            bank["evaluacion"] = bank["desarrollo"] + bank["evaluacion"]   # sin banco de desarrollo (§59)
            bank["desarrollo"] = []
            dest.write_text(head + yaml.safe_dump(bank, allow_unicode=True, sort_keys=False, width=120))
            print(f"Banco escrito en {dest}.")
            return 0
        if a.e42:
            if a.e42.startswith("control"):
                out = assistant.evaluate("evaluacion", model=model, general=True, normalized=True, data=True,
                                         cards=True, system=assistant.SYSTEM_DATOS_G,
                                         bank=assistant.BANK_DATOS if a.e42 == "control-e40" else None)
            else:
                out = assistant.evaluate_e41(a.e42, model=model, suggested=a.e42 == "sugeridas", e42=True)
            print(json.dumps(out["resumen"], indent=2, ensure_ascii=False))
            return 0
        if a.e41 == "banco":
            import yaml
            from stockcast import ficha
            dest = config.ROOT / "config" / assistant.BANK_FICHAS
            head = "# Banco de E41 (docs/PREREGISTRO.md §57), generado antes de la primera consulta al modelo.\n"
            dest.write_text(head + yaml.safe_dump(ficha.generate_bank(seed=41, n_con=4, n_sin=4, lower=True),
                                                  allow_unicode=True, sort_keys=False, width=120))
            print(f"Banco escrito en {dest}.")
            return 0
        if a.e41:
            if a.e41.startswith("control"):
                out = assistant.evaluate("evaluacion", model=model, general=True, normalized=True, data=True,
                                         cards=True, bank=assistant.BANK_DATOS if a.e41 == "control-e40" else None)
            else:
                out = assistant.evaluate_e41(a.e41, model=model, suggested=a.e41 == "sugeridas")
            print(json.dumps(out["resumen"], indent=2, ensure_ascii=False))
            return 0
        if a.banco and a.datos:
            import yaml
            from stockcast import datos_asistente
            dest = config.ROOT / "config" / assistant.BANK_DATOS
            head = "# Banco de E40 (docs/PREREGISTRO.md §55), generado antes de la primera consulta al modelo.\n"
            class _Plain(yaml.SafeDumper):
                def ignore_aliases(self, data):
                    return True
            dest.write_text(head + yaml.dump(datos_asistente.generate_bank(), Dumper=_Plain, allow_unicode=True,
                                             sort_keys=False, width=120))
            print(f"Banco escrito en {dest}.")
            return 0
        if a.banco:
            import yaml
            from stockcast import ficha
            dest = config.ROOT / "config" / ficha.BANK
            dest.write_text(yaml.safe_dump(ficha.generate_bank(), allow_unicode=True, sort_keys=False, width=120))
            print(f"Banco escrito en {dest}.")
            return 0
        if a.eval_fichas:
            out = assistant.evaluate_cards(a.eval_fichas, model=model)
            print(json.dumps(out["resumen"], indent=2, ensure_ascii=False))
            return 0
        if a.eval_general:
            out = assistant.evaluate(a.eval_general, model=model, general=True, normalized=a.normalizar or a.datos,
                                     reading=a.lectura, data=a.datos, bank=assistant.BANK_DATOS if a.datos
                                     and not a.repetir_e39 else "asistente_coloquial2.yaml" if a.coloquial2 else
                                     "asistente_coloquial.yaml" if a.coloquial else None)
            print(json.dumps(out["resumen"], indent=2, ensure_ascii=False))
            return 0
        if a.ficha:
            res = assistant.ask_card(a.ficha, a.pregunta or "", model=model)
            print(res["presentada"])
            print(f"  (origen: {res['origen']}; {res['segundos']:.1f} s; {res['unidades']:.1f} unidades)")
            return 0
        ok, msg = assistant.available()
        if not ok:
            print(msg)
            return 1
        if a.eval:
            out = assistant.evaluate(a.eval)
            print(json.dumps(out["resumen"], indent=2, ensure_ascii=False))
        elif a.pregunta:
            res = assistant.answer(a.pregunta)
            print(res["respuesta"])
            for f in res["fuentes"]:
                print(f"  [{f['n']}] {f['fuente']}")
            print(f"  ({res['segundos']:.1f} s)")
        else:
            print("Indicar una pregunta o --eval.")
    elif a.cmd == "report":
        from stockcast import compare, glossary, pipeline
        from stockcast.features import feature_columns
        print(compare.report())
        cols = set()
        for mk in config.markets():
            try:
                cols |= set(feature_columns(pipeline.load_inputs(mk, refresh=False, with_news=False)["panel"]))
            except Exception:
                pass
        glossary.write_markdown(cols)
        print("Escrito docs/RESULTS.md y docs/VARIABLES.md")
    elif a.cmd == "news":
        from stockcast.data import news
        for mk in [m for m in _markets(a.market) if config.market(m).news]:
            df = news.update_news_history(config.market(mk).tickers, mk)
            print(f"{mk}: {len(df)} noticias en el histórico")
    elif a.cmd == "data":
        from stockcast import experiments
        from stockcast.data import central_banks, fred, market
        # sólo mercados activos o con reevaluación pendiente (se omiten los descartados)
        mks = [mk for mk in config.markets() if experiments.due_for_evaluation(mk)]
        ms = [config.market(mk) for mk in mks]
        tickers = {t for m in ms for t in m.tickers + m.macro + [m.benchmark]}
        # divisas de la familia «área propia» (E17)
        tickers |= {central_banks.FX_QUOTE[a][0] for m in ms for a in m.asset_area.values() if a in central_banks.FX_QUOTE}
        if any(m.allocation for m in ms):
            tickers.add("MXN=X")   # conversión a pesos de la cartera balanceada (E19)
        from stockcast import simplified
        if simplified.MARKET in mks:   # liquidez en México de la cartera simplificada (E25): cotizaciones .MX
            tickers |= set(simplified.local_quotes(config.market(simplified.MARKET).tickers).values())
        market.load_prices(sorted(tickers))
        central_banks.load_policy_rates()
        fred.load_fred()
        labels = config.load().get("fred_labels", {})
        for m in ms:   # series FRED propias de cada mercado (caché fred_<mercado>)
            if m.fred_extra:
                fred.load_fred(series={**config.load().get("fred", {}), **{s: labels.get(s, s) for s in m.fred_extra}},
                               cache_name=f"fred_{m.key}")
        from stockcast.data import banxico
        if banxico.token() and any(m.allocation or m.requires == "banxico" for m in ms):
            banxico.cetes_prices(refresh=True)   # CETES 28: activo seguro y tasa libre de riesgo en pesos (E19)
            banxico.government_prices(list(banxico.GOV), refresh=True)   # CETES, Bonos M y Udibonos (E20)
        tickers_fx = {m.fx_ticker for m in ms if m.fx_ticker}
        if tickers_fx:
            market.load_prices(sorted(tickers_fx))
        print("Datos actualizados en", config.path("data"))
    elif a.cmd == "app":
        app = config.ROOT / "app" / "streamlit_app.py"
        return subprocess.call([sys.executable, "-m", "streamlit", "run", str(app)])
    return 0


if __name__ == "__main__":
    sys.exit(main())
