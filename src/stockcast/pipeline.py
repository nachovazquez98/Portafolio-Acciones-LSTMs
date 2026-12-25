"""Flujo de estimación: datos → variables → validación → modelo final → pronóstico → resultados.

Resultados en artifacts/<mercado>/:
  forecasts.parquet         último pronóstico por emisora y horizonte (intervalo p10–p90)
  forecast_history.parquet  pronósticos emitidos (seguimiento en tiempo real)
  metrics.json              métricas fuera de muestra y criterio de evidencia
  backtest.parquet          simulación de la especificación diaria
  importance.parquet        importancia de las variables explicativas
  model_h<h>.joblib         modelos finales para pronóstico (stockcast predict)
"""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime

import joblib
import numpy as np
import pandas as pd

from stockcast import config, evaluation, signals
from stockcast.data import central_banks, fred, market, news, universe
from stockcast.features import build_panel, feature_columns
from stockcast.models import make_model

log = logging.getLogger(__name__)
MIN_NEWS_DAYS = 250  # el sentimiento se incorpora al modelo sólo con ~1 año de histórico propio


def artifacts_dir(market_key: str):
    d = config.path("artifacts") / market_key
    d.mkdir(parents=True, exist_ok=True)
    return d


def point_in_time_universe(stocks: pd.DataFrame, top_n: int | None, window: int,
                           min_dollar_volume: float = 0.0, sectors: dict[str, str] | None = None,
                           per_sector: int | None = None, shares: pd.DataFrame | None = None,
                           split_data: pd.DataFrame | None = None) -> pd.MultiIndex:
    """Pares (fecha, emisora) del universo: mediana del monto operado (precio × volumen) en los `window` días
    previos ≥ min_dollar_volume y, si se solicita, dentro de las top_n (o de las `per_sector` de mayor monto en
    cada sector). El desfase shift(1) garantiza que la pertenencia en t sólo emplee datos hasta t−1."""
    dv = (stocks.assign(dv=stocks["close"] * stocks["volume"])
          .pivot_table(index="date", columns="ticker", values="dv").sort_index())
    liq = dv.rolling(window, min_periods=window // 2).median().shift(1)
    member = liq >= min_dollar_volume
    # activos sin volumen publicado (deuda gubernamental de Banxico): permanecen siempre que tengan precio
    novol = sorted(set(stocks["ticker"].unique()) - set(dv.columns))
    if novol and not top_n and not per_sector and shares is None:
        has = (stocks[stocks["ticker"].isin(novol)].pivot_table(index="date", columns="ticker", values="close")
               .notna().reindex(member.index.union(stocks["date"].unique())))
        member = member.reindex(has.index).fillna(False).join(has.fillna(False))
    if shares is not None and not shares.empty:
        # capitalización punto en el tiempo: precio × acciones en circulación del último reporte presentado;
        # promedio de 21 días y desfase de un día. Sólo fechas en que ≥ 90% de las candidatas tienen dato.
        close = stocks.pivot_table(index="date", columns="ticker", values="close").sort_index()
        if split_data is not None:
            # precio y acciones en la misma base de splits (véase data/capitalization.py)
            from stockcast.data import capitalization
            raw_cap = capitalization.market_cap(shares, split_data, close.index).reindex(columns=close.columns)
        else:   # series sin splits (pruebas sintéticas)
            sh = (shares.pivot_table(index="filed", columns="ticker", values="shares").sort_index()
                  .reindex(close.index.union(shares["filed"].unique())).ffill().shift(1).reindex(close.index))
            raw_cap = close * sh.reindex(columns=close.columns)
        cap = raw_cap.rolling(21, min_periods=10).mean().shift(1)
        # cobertura medida sobre las 100 candidatas de mayor liquidez, las relevantes para un ranking de las
        # mayores: la adopción escalonada de XBRL (2009–2011) deja sin dato a emisoras pequeñas al inicio
        # emisoras sin ningún reporte 10-K/10-Q (emisoras extranjeras con 20-F o 40-F) no cuentan en la cobertura
        top_liq = liq[cap.columns[cap.notna().any()]].rank(axis=1, ascending=False) <= 100
        top_liq = top_liq.reindex(columns=liq.columns, fill_value=False)
        covered = (cap.notna() & top_liq).sum(axis=1) / top_liq.sum(axis=1).replace(0, np.nan) >= 0.9
        liq = cap.where(covered, np.nan)
        member = liq.notna()
    if per_sector:
        sec = pd.Series({t: (sectors or {}).get(t, "Otro") for t in liq.columns})
        rank = pd.concat([liq[cols].rank(axis=1, ascending=False) for _, cols in sec.groupby(sec).groups.items()],
                         axis=1)[liq.columns]
        member &= (rank <= per_sector) & (sec[liq.columns] != "Otro").to_numpy()
    if top_n:
        member &= liq.rank(axis=1, ascending=False) <= top_n
    member = member.stack()
    return member[member].index.set_names(["date", "ticker"])


def market_prices(m, refresh: bool = True) -> pd.DataFrame:
    """Precios del mercado en formato largo y en su moneda: deuda gubernamental de Banxico (CETES, Bonos M,
    Udibonos), activos y variables de Yahoo Finance y conversión de los ETF del SIC con el tipo de cambio."""
    if m.requires == "banxico":
        # deuda gubernamental (CETES, Bonos M, Udibonos) desde Banxico; el resto de activos y las variables de mercado
        # desde Yahoo Finance
        from stockcast.data import banxico
        gov = [t for t in m.tickers if t in banxico.GOV]
        yahoo = sorted(set([t for t in m.tickers if t not in banxico.GOV] + m.macro + [m.benchmark]
                           + ([m.fx_ticker] if m.fx_ticker else [])))
        prices = pd.concat([banxico.government_prices(gov, refresh=refresh),
                            market.load_prices(yahoo, refresh=refresh)], ignore_index=True)
    else:
        prices = market.load_prices(sorted(set(m.tickers + m.macro + [m.benchmark]
                                               + ([m.fx_ticker] if m.fx_ticker else []))), refresh=refresh)
    if m.fx_convert and m.fx_ticker:
        # ETF del SIC: precio en dólares × tipo de cambio del mismo día (último valor observado)
        fxs = prices.loc[prices["ticker"] == m.fx_ticker].set_index("date")["close"].sort_index()
        conv = prices["ticker"].isin(m.fx_convert)
        rate = fxs.reindex(fxs.index.union(prices.loc[conv, "date"].unique())).ffill()
        f = prices["date"].map(rate).where(conv, 1.0)
        prices = prices.copy()
        for c in ("open", "high", "low", "close"):
            prices[c] = prices[c] * f
        prices = prices[~conv | f.notna()]
    return prices


def load_inputs(market_key: str, refresh: bool = True, with_news: bool = True,
                overrides: dict | None = None) -> dict:
    """Panel del mercado. `overrides`: campos del mercado sustituidos sólo en esta llamada (experimentos)."""
    cfg = config.load()
    m = config.market(market_key)
    if overrides:
        import dataclasses
        m = dataclasses.replace(m, **overrides)
    prices = market_prices(m, refresh)
    stocks = prices[prices["ticker"].isin(m.tickers)]
    pit_members = None
    if m.pit_top_n or m.pit_per_sector or m.pit_min_dollar_volume > 0:
        shares = None
        if m.pit_rank_by == "market_cap":
            from stockcast.data import sec
            # una sola serie por emisora (p. ej., GOOG y GOOGL): se conserva la de mayor monto operado, ya que las
            # acciones en circulación reportadas suman todas las series
            dv = (stocks["close"] * stocks["volume"]).groupby(stocks["ticker"]).median()
            cik = pd.Series({t: sec.cik_of(t) for t in dv.index})
            keep = dv.groupby(cik.reindex(dv.index).fillna(pd.Series(dv.index, index=dv.index))).idxmax()
            stocks = stocks[stocks["ticker"].isin(set(keep))]
            shares = sec.load_shares(sorted(stocks["ticker"].unique()))
            from stockcast.data import capitalization
            split_data = capitalization.load_split_data(sorted(stocks["ticker"].unique()))
        else:
            split_data = None
        pit_members = point_in_time_universe(stocks, m.pit_top_n, m.pit_window, m.pit_min_dollar_volume,
                                             m.sectors, m.pit_per_sector, shares, split_data)
        log.info("[%s] universo punto en el tiempo (top %s, mínimo %.0f diario): %d candidatas, %d distintas en la "
                 "historia", market_key, m.pit_top_n or "todas", m.pit_min_dollar_volume, stocks["ticker"].nunique(),
                 pit_members.get_level_values("ticker").nunique())
    if m.min_dollar_volume > 0:
        keep = universe.liquid(stocks, m.min_dollar_volume)
        log.info("[%s] %d de %d emisoras superan el filtro de liquidez", market_key, len(keep), stocks["ticker"].nunique())
        stocks = stocks[stocks["ticker"].isin(keep)]
    macro_close = market.close_matrix(prices[prices["ticker"].isin(m.macro + [m.benchmark])])

    try:
        cb = central_banks.load_policy_rates(refresh=refresh)
    except Exception as e:
        log.warning("Sin tasas de bancos centrales: %s", e)
        cb = None
    try:
        series = {**cfg.get("fred", {}), **{sid: cfg.get("fred_labels", {}).get(sid, sid) for sid in m.fred_extra}}
        fr = fred.load_fred(series=series, refresh=refresh, cache_name="fred" if not m.fred_extra else f"fred_{market_key}")
    except Exception as e:
        log.warning("Sin series FRED: %s", e)
        fr = None

    news_daily = None
    if with_news and m.news:
        try:
            hist = news.update_news_history(m.tickers, market_key) if refresh else \
                pd.read_parquet(config.path("data") / "news.parquet")
            hist = hist[hist["ticker"].isin(m.tickers)]
            # días distintos con titulares dentro de los últimos 18 meses: Google News devuelve notas antiguas
            # dispersas en varios años, que no constituyen una serie diaria utilizable
            recent = hist[hist["published"] >= pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=548)]
            days = recent["published"].dt.normalize().nunique() if not recent.empty else 0
            if days >= MIN_NEWS_DAYS:
                news_daily = news.daily_sentiment(hist)
            else:
                log.info("[%s] titulares en %d días distintos (< %d): sin incorporación al modelo",
                         market_key, days, MIN_NEWS_DAYS)
        except Exception as e:
            log.warning("Titulares no disponibles: %s", e)

    fund = None
    if m.fundamentals == "sec":
        from stockcast.data import sec
        fund = sec.load_fundamentals(m.tickers, refresh=False)
    earn = None
    if m.earnings == "sec":
        from stockcast.data import sec
        earn = sec.load_earnings(m.tickers)
    fx = None
    if m.asset_area:
        # divisa de cada área frente al dólar (familia «área propia», E17)
        areas = sorted(set(m.asset_area.values()))
        fx_tickers = sorted({central_banks.FX_QUOTE[a][0] for a in areas if a in central_banks.FX_QUOTE})
        fx_close = market.close_matrix(market.load_prices(fx_tickers, refresh=refresh))
        fx = central_banks.usd_per_local(fx_close, areas)
    panel = build_panel(stocks, macro_close, cb, cfg["horizons"], news_daily, fr,
                        cfg["central_banks"]["breadth_window_days"], fund, liquidity=m.liquidity_features,
                        earnings=earn, asset_area=m.asset_area or None, fx=fx, lag=cfg.get("execution_lag", 0))
    panel = panel[panel["ret_126"].notna()]
    if pit_members is not None:
        panel = panel[panel.index.isin(pit_members)]
    if m.feature_groups:   # especificación restringida a ciertas familias (p. ej., sólo técnicas)
        from stockcast.ablation import group_of
        panel = panel.drop(columns=[c for c in panel.columns if not c.startswith("y_") and c != "close"
                                    and group_of(c) not in m.feature_groups])
    return {"market": m, "panel": panel, "macro_close": macro_close}


def _calibrate(pred: pd.DataFrame, quantiles: list[float], k: float) -> pd.DataFrame:
    """Aplica el factor conformal k al intervalo alrededor de la mediana."""
    out = pred.copy()
    for q in quantiles:
        if q != 0.5:
            out[f"q{q}"] = pred["q0.5"] + k * (pred[f"q{q}"] - pred["q0.5"])
    return out


def _model_params(engine: str) -> dict:
    m = config.load()["model"]
    if engine == "ensemble":
        return {"lightgbm": dict(m.get("lightgbm", {})), "ridge": dict(m.get("ridge", {}))}
    return dict(m.get(engine, {}))


def latest_rows(pred: pd.DataFrame, pit: bool) -> pd.DataFrame:
    """Última fila de cada emisora para el pronóstico. Con universo punto en el tiempo, sólo las que lo integran en la
    última fecha del panel: una emisora que salió del universo conserva en el panel su última fila anterior y no debe
    recibir un pronóstico con datos atrasados. Sin él, cada emisora usa su última fecha (bolsas con días inhábiles
    distintos)."""
    last = pred.groupby(level="ticker").tail(1)
    if pit:
        dates = pred.index.get_level_values("date")
        last = last[last.index.get_level_values("date") == dates.max()]
    return last


def run(market_key: str, refresh: bool = True, engine: str | None = None,
        evaluate: bool = True, with_news: bool = True) -> dict:
    t0 = time.time()
    cfg = config.load()
    from stockcast import experiments, gate
    decision = gate.decide(market_key)
    engine = engine or cfg["model"]["engine"]
    quantiles, horizons = cfg["quantiles"], cfg["horizons"]
    status = experiments.get(market_key)["status"]
    if cfg["gate"].get("train_only_with_evidence", False) and (decision.get("evaluated") or status == "descartado"):
        # sólo se reestiman los horizontes con evidencia; el resto no emite señales. Un mercado descartado en la
        # prueba preliminar carece de evaluación completa y tampoco se reestima
        horizons = [h for h in horizons
                    if decision.get("horizons", {}).get(h, {}).get("evidence", "ninguna") != "ninguna"]
        if status not in ("activo", "pendiente"):
            # sólo se reestiman los mercados activos (histéresis: sin señales hasta que la evidencia se sostenga);
            # suspendidos, en observación y referencias se reevalúan cada semana, sin reestimación diaria
            horizons = []
        if not horizons:
            out_dir = artifacts_dir(market_key)
            (out_dir / "forecasts.parquet").unlink(missing_ok=True)   # evita presentar pronósticos desactualizados
            info = {"market": market_key, "status": status if status in ("observacion", "referencia", "descartado")
                    else "pausa", "gate": decision, "run_at": datetime.now().isoformat(timespec="seconds"),
                    "metrics": json.loads((out_dir / "metrics.json").read_text()).get("metrics", {})
                    if (out_dir / "metrics.json").exists() else {}}
            (out_dir / "metrics.json").write_text(json.dumps(info, indent=2, default=str), encoding="utf-8")
            if experiments.get(market_key)["status"] == "pendiente":   # conserva el motivo registrado en la evaluación
                experiments.record(market_key, "pausa", "ningún horizonte con evidencia: no se reestima", "reestimación")
            log.info("[%s] sin reestimación (estado: %s)", market_key, info["status"])
            _portfolios(market_key, refresh, with_news)
            return info
        log.info("[%s] horizontes con evidencia a reestimar: %s", market_key, horizons)
    inputs = load_inputs(market_key, refresh=refresh, with_news=with_news)
    m, panel = inputs["market"], inputs["panel"]
    feats = feature_columns(panel)
    out_dir = artifacts_dir(market_key)
    log.info("[%s] panel %s, %d variables, especificación=%s", market_key, panel.shape, len(feats), engine)

    all_metrics, forecasts, importances = {}, [], []
    prev_k = {}  # sin validación, se reutiliza la calibración conformal de la última evaluación completa
    if (out_dir / "metrics.json").exists():
        prev = json.loads((out_dir / "metrics.json").read_text()).get("metrics", {})
        prev_k = {int(h): v.get("conformal_k", 1.0) for h, v in prev.items() if h.isdigit()}
    bt_h = cfg["backtest"]["horizon"]
    bt = pd.DataFrame()
    for h in horizons:
        target = f"y_{h}"
        g_h = decision["horizons"].get(h, {})
        eng_h = g_h.get("engine", engine) if engine == cfg["model"]["engine"] else engine
        params = _model_params(eng_h)
        if evaluate:
            n_splits = cfg["model"]["cv_splits"]
            oos = evaluation.oos_predictions(panel, feats, h, eng_h, quantiles, params, n_splits)
            naive = evaluation.oos_predictions(panel, feats, h, "naive", quantiles, {}, n_splits)
            all_metrics[h] = {"engine": eng_h, eng_h: evaluation.metrics(oos, quantiles),
                              "naive": evaluation.metrics(naive, quantiles),
                              "conformal_k": evaluation.conformal_scale(oos, quantiles)}
            log.info("[%s] h=%d skill=%.3f hit=%.3f ic=%.3f", market_key, h,
                     all_metrics[h][eng_h]["skill_vs_naive"], all_metrics[h][eng_h]["hit_rate"],
                     all_metrics[h][eng_h]["ic"])
            if h == bt_h:
                bench = inputs["macro_close"].get(m.benchmark)
                bt = evaluation.backtest(oos, h, (m.top_k or cfg["backtest"]["top_k"]),
                                         m.cost_bps if m.cost_bps is not None else cfg["backtest"]["cost_bps"], bench,
                                         cfg["backtest"]["borrow_bps_annual"])
                all_metrics["backtest"] = evaluation.summarize_backtest(bt, h)

        train = panel.dropna(subset=[target])
        model = make_model(eng_h, quantiles, params).fit(train[feats], train[target], h)
        joblib.dump({"model": model, "features": feats, "horizon": h, "engine": eng_h,
                     "conformal_k": all_metrics.get(h, {}).get("conformal_k", prev_k.get(h, 1.0))},
                    out_dir / f"model_h{h}.joblib")
        if hasattr(model, "feature_importance"):
            importances.append(model.feature_importance().rename(f"h{h}"))

        # Pronóstico desde la última fecha disponible de cada emisora
        dates = panel.index.get_level_values("date")
        ctx = panel[dates > dates.max() - pd.Timedelta(days=200)]
        pred = model.predict(ctx[feats])
        last = latest_rows(pred, pit=bool(m.pit_top_n or m.pit_per_sector or m.pit_min_dollar_volume > 0))
        k = all_metrics.get(h, {}).get("conformal_k", prev_k.get(h, 1.0))
        last = _calibrate(last, quantiles, k)
        for (d, t), row in last.iterrows():
            close = panel.loc[(d, t), "close"]
            lag = cfg.get("execution_lag", 0)
            rec = {"ticker": t, "as_of": d, "horizon": h, "close": close, "engine": eng_h,
                   "validated": bool(g_h.get("validated", False)),
                   "evidence": g_h.get("evidence", "ninguna"),
                   # entrada al cierre de la sesión siguiente a la señal; salida h días hábiles después
                   "entry_date": d + pd.offsets.BDay(lag), "target_date": d + pd.offsets.BDay(h + lag)}
            rec["conformal_k"] = k
            for q in quantiles:
                rec[f"ret_q{q}"] = float(np.expm1(row[f"q{q}"]))
                rec[f"price_q{q}"] = float(close * np.exp(row[f"q{q}"]))
            forecasts.append(rec)

    fc = signals.add_signals(pd.DataFrame(forecasts), quantiles, long_only=m.long_only).assign(run_at=datetime.now())
    fc.to_parquet(out_dir / "forecasts.parquet", index=False)
    hist_path = out_dir / "forecast_history.parquet"
    hist = pd.concat([pd.read_parquet(hist_path), fc]) if hist_path.exists() else fc
    hist.drop_duplicates(["ticker", "as_of", "horizon", "engine"], keep="last").to_parquet(hist_path, index=False)
    _portfolios(market_key, panel=panel, forecasts=fc)
    if importances:
        pd.concat(importances, axis=1).to_parquet(out_dir / "importance.parquet")
    if not bt.empty:
        bt.to_parquet(out_dir / "backtest.parquet")
    reg_status = experiments.get(market_key)["status"]
    info = {"market": market_key, "engine": engine, "gate": decision,
            "status": reg_status if reg_status in ("observacion", "pausa", "referencia") else "activo", "run_at": datetime.now().isoformat(timespec="seconds"),
            "rows": int(len(panel)), "n_features": len(feats), "tickers": sorted(panel.index.unique("ticker")),
            "seconds": round(time.time() - t0, 1),
            "metrics": {str(k): v for k, v in all_metrics.items()} if evaluate else
            (json.loads((out_dir / "metrics.json").read_text()).get("metrics", {})
             if (out_dir / "metrics.json").exists() else {})}
    (out_dir / "metrics.json").write_text(json.dumps(info, indent=2, default=str), encoding="utf-8")
    log.info("[%s] concluido en %.0f s", market_key, info["seconds"])
    return info


def _portfolios(market_key: str, refresh: bool = False, with_news: bool = False, panel: pd.DataFrame | None = None,
                forecasts: pd.DataFrame | None = None) -> None:
    """Carteras vigentes con el último cierre: balanceadas (E18–E20) y simplificada (E25 y E26), opciones de «Mi
    cartera». No requieren el modelo de pronóstico: sin pronósticos se omite la cartera «modelo»."""
    from stockcast import research, simplified
    m = config.market(market_key)
    if not m.allocation and market_key != simplified.MARKET:
        return
    if panel is None:
        panel = load_inputs(market_key, refresh=refresh, with_news=with_news)["panel"]
    out_dir = artifacts_dir(market_key)
    fc = forecasts if forecasts is not None else pd.DataFrame()
    if m.allocation:
        research.current_allocation(panel, fc, market_key).to_parquet(out_dir / "allocation_current.parquet",
                                                                      index=False)
    if market_key == simplified.MARKET:
        # cartera simplificada vigente (k = 1, 2, 3 por clase; E25 y E26)
        try:
            simplified.current(panel, market_key).to_parquet(out_dir / "allocation_simplified.parquet", index=False)
            simplified.universe_table(panel, market_key).to_parquet(out_dir / "simplified_universe.parquet",
                                                                    index=False)
        except Exception as e:
            log.warning("[%s] sin cartera simplificada: %s", market_key, e)


def predict(market_key: str, refresh: bool = True) -> pd.DataFrame:
    """Pronóstico sin reestimar: carga model_h*.joblib y pronostica con datos actualizados."""
    out_dir = artifacts_dir(market_key)
    inputs = load_inputs(market_key, refresh=refresh, with_news=False)
    panel = inputs["panel"]
    dates = panel.index.get_level_values("date")
    ctx = panel[dates > dates.max() - pd.Timedelta(days=200)]
    rows = []
    for path in sorted(out_dir.glob("model_h*.joblib")):
        art = joblib.load(path)
        X = ctx.reindex(columns=art["features"])  # columnas nuevas o faltantes -> NaN
        last = art["model"].predict(X).groupby(level="ticker").tail(1)
        last = _calibrate(last, config.load()["quantiles"], art.get("conformal_k", 1.0))
        for (d, t), row in last.iterrows():
            close = panel.loc[(d, t), "close"]
            rows.append({"ticker": t, "as_of": d, "horizon": art["horizon"], "close": close,
                         **{f"price_{c}": close * np.exp(v) for c, v in row.items()},
                         **{f"ret_{c}": np.expm1(v) for c, v in row.items()}})
    return pd.DataFrame(rows)
