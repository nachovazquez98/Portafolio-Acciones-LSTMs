"""Pruebas sin red: datos sintéticos para variables, validación, especificaciones y simulación de carteras."""
import numpy as np
import pandas as pd
import pytest

from stockcast import evaluation
from stockcast.features import build_panel, central_bank_features, feature_columns
from stockcast.models import make_model

Q = [0.1, 0.5, 0.9]


@pytest.fixture(scope="module")
def prices():
    rng = np.random.default_rng(0)
    dates = pd.bdate_range("2018-01-01", periods=900)
    rows = []
    for t in ["AAA", "BBB", "CCC", "DDD"]:
        close = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.015, len(dates))))
        rows.append(pd.DataFrame({"date": dates, "ticker": t, "open": close, "high": close * 1.01,
                                  "low": close * 0.99, "close": close, "volume": rng.integers(1e5, 1e6, len(dates))}))
    return pd.concat(rows, ignore_index=True)


@pytest.fixture(scope="module")
def panel(prices):
    rates = pd.DataFrame({"US": 2.0, "MX": 7.0}, index=pd.date_range("2017-01-01", "2022-01-01"))
    rates.loc["2019-06-01":, "US"] = 1.5
    p = build_panel(prices, cb_rates=rates, horizons=[1, 5])
    return p[p["ret_126"].notna()]


def test_targets_are_future_returns(prices, panel):
    g = prices[prices.ticker == "AAA"].set_index("date")["close"]
    d = panel.xs("AAA", level="ticker").index[10]
    nxt = g.index[g.index.get_loc(d) + 5]
    assert panel.loc[(d, "AAA"), "y_5"] == pytest.approx(np.log(g[nxt] / g[d]))


def test_features_do_not_use_future(prices):
    """La modificación de precios futuros no debe alterar variables pasadas."""
    base = build_panel(prices, horizons=[1])
    cut = prices["date"].sort_values().unique()[600]
    shocked = prices.copy()
    shocked.loc[shocked["date"] > cut, "close"] *= 3
    after = build_panel(shocked, horizons=[1])
    cols = [c for c in feature_columns(base) if c != "y_1"]
    past = base.index.get_level_values("date") <= cut
    pd.testing.assert_frame_equal(base.loc[past, cols], after.loc[past, cols])


def test_walk_forward_purges_horizon(panel):
    dates = panel.index.get_level_values("date")
    udates = pd.DatetimeIndex(sorted(dates.unique()))
    for train_end, test_start, _ in evaluation.walk_forward_splits(dates, 3, 5):
        assert udates.get_loc(test_start) - udates.get_loc(train_end) > 5


def test_central_bank_breadth():
    rates = pd.DataFrame({"US": [5.0] * 100 + [4.75] * 100, "XM": [4.0] * 200},
                         index=pd.date_range("2020-01-01", periods=200))
    f = central_bank_features(rates, breadth_days=90)
    assert f["cb_breadth"].iloc[150] == pytest.approx(0.5)  # 1 de 2 bancos centrales recortó
    assert f["cb_US_chg90"].iloc[150] == pytest.approx(-25)
    assert "cb_US" not in f  # sin niveles (no estacionarios)


@pytest.mark.parametrize("engine", ["lightgbm", "naive"])
def test_oos_and_backtest(panel, engine):
    feats = feature_columns(panel)
    params = {"n_estimators": 30, "num_leaves": 7} if engine == "lightgbm" else {}
    oos = evaluation.oos_predictions(panel, feats, 5, engine, Q, params, n_splits=2)
    assert {"q0.1", "q0.5", "q0.9", "y"} <= set(oos.columns)
    assert (oos["q0.1"] <= oos["q0.9"]).all()
    m = evaluation.metrics(oos, Q)
    assert 0 <= m["coverage"] <= 1
    k = evaluation.conformal_scale(oos, Q)
    assert 0.5 <= k <= 4
    bt = evaluation.backtest(oos, 5, top_k=2, cost_bps=10)
    assert "estrategia_equity" in bt


def test_quantile_model_predicts_all_rows(panel):
    feats = feature_columns(panel)
    train = panel.dropna(subset=["y_1"])
    m = make_model("lightgbm", Q, {"n_estimators": 20}).fit(train[feats], train["y_1"])
    pred = m.predict(panel[feats])
    assert len(pred) == len(panel) and not pred.isna().any().any()


@pytest.mark.parametrize("engine", ["momentum", "ridge"])
def test_simple_models(panel, engine):
    feats = feature_columns(panel)
    train = panel.dropna(subset=["y_5"])
    pred = make_model(engine, Q).fit(train[feats], train["y_5"], 5).predict(panel[feats])
    assert (pred["q0.1"] <= pred["q0.5"]).all() and (pred["q0.5"] <= pred["q0.9"]).all()


def test_signals_rank_and_prob():
    from stockcast.signals import add_signals
    fc = pd.DataFrame({"ticker": list("ABCDEFGHIJ"), "horizon": 5,
                       "ret_q0.5": np.linspace(-0.05, 0.05, 10)})
    fc["ret_q0.1"], fc["ret_q0.9"] = fc["ret_q0.5"] - 0.04, fc["ret_q0.5"] + 0.04
    out = add_signals(fc, Q).set_index("ticker")
    assert out.loc["J", "signal"] == "COMPRA" and out.loc["A", "signal"] == "VENTA EN CORTO"
    assert out.loc["J", "prob_up"] > 0.5 > out.loc["A", "prob_up"]


def test_random_test_detects_signal(panel):
    """Un pronóstico con información del futuro debe obtener un p-valor bajo; uno aleatorio, no."""
    df = panel.dropna(subset=["y_5"])[["y_5"]].rename(columns={"y_5": "y"})
    oracle = df.assign(**{"q0.5": df["y"]})
    rng = np.random.default_rng(1)
    noise = df.assign(**{"q0.5": rng.normal(size=len(df))})
    assert evaluation.random_test(oracle, 5, 1, 0, n_perm=50)["p_value_ic"] < 0.05
    assert evaluation.random_test(noise, 5, 1, 0, n_perm=50)["p_value_ic"] > 0.05


def test_gate_requires_significant_profit(tmp_path, monkeypatch):
    import json
    from stockcast import gate, pipeline
    rows = [  # h=5: lightgbm satisface el criterio; h=21: ninguna especificación (Sharpe bajo o p alto)
        {"horizon": 5, "engine": "lightgbm", "ic": .06, "p_value_ic": .003, "sharpe_long_short": 1.0, "p_value_sharpe": .01},
        {"horizon": 5, "engine": "ridge", "ic": .03, "p_value_ic": .003, "sharpe_long_short": .7, "p_value_sharpe": .02},
        {"horizon": 5, "engine": "momentum", "ic": .09, "p_value_ic": .003, "sharpe_long_short": 2.0, "p_value_sharpe": .01},
        {"horizon": 21, "engine": "ensemble", "ic": .10, "p_value_ic": .003, "sharpe_long_short": .4, "p_value_sharpe": .2},
    ]
    (tmp_path / "comparison.json").write_text(json.dumps(rows))
    monkeypatch.setattr(pipeline, "artifacts_dir", lambda mk: tmp_path)
    d = gate.decide("de")
    assert d["horizons"][5] == {**d["horizons"][5], "engine": "lightgbm", "validated": True}  # momentum no es una especificación elegible
    assert not d["horizons"][21]["validated"]
    assert d["active"]
    (tmp_path / "comparison.json").write_text(json.dumps(rows[3:]))
    assert not gate.decide("de")["active"]   # candidato sin horizontes con evidencia -> excluido
    assert gate.decide("us")["active"]       # mercado núcleo: siempre activo


def test_ablation_contribution_sign():
    from stockcast.ablation import contribution, group_of
    assert group_of("cb_US_chg90") == "bancos_centrales" and group_of("m_VIX") == "macro"
    assert group_of("f_T10Y2Y_chg30") == "fred" and group_of("rsi_14") == "tecnicos"
    df = pd.DataFrame({"horizon": [5, 5, 5], "variant": ["todas", "sin_macro", "sin_fred"],
                       "ic": [.06, .02, .07], "sharpe_long_short": [1.0, .2, 1.1]})
    df["delta_ic"] = df["ic"] - .06
    df["delta_sharpe"] = df["sharpe_long_short"] - 1.0
    c = contribution(df)
    assert c.loc["macro", "aporte_ic"] > 0 and c.loc["fred", "aporte_ic"] < 0  # fred sin contribución marginal


def test_glossary_describes_every_feature(panel):
    from stockcast import glossary
    t = glossary.table(feature_columns(panel))
    assert (t["descripcion"] != "").all(), t[t["descripcion"] == ""]["variable"].tolist()
    assert glossary.label("cb_MX_chg90").startswith("Banco de México")
    assert glossary.label("m_DXYNYB_ret21") == "Índice del dólar (DXY): retorno 1 mes"


def test_point_in_time_universe_uses_only_past(prices):
    from stockcast.pipeline import point_in_time_universe
    p = prices.copy()
    big = p["ticker"] == "AAA"
    p.loc[big, "volume"] *= 100                      # AAA: siempre la emisora más líquida
    late = p["date"] > p["date"].sort_values().unique()[700]
    p.loc[late & (p["ticker"] == "BBB"), "volume"] *= 10_000   # BBB: líquida sólo al final de la muestra
    mem = point_in_time_universe(p, top_n=1, window=20)
    d_early = p["date"].sort_values().unique()[400]
    d_late = p["date"].sort_values().unique()[-1]
    assert (d_early, "AAA") in mem and (d_early, "BBB") not in mem   # sin anticipación: BBB no se incluye antes de ser líquida
    assert (d_late, "BBB") in mem


def test_nested_selection_uses_only_previous_folds():
    idx = pd.MultiIndex.from_product([pd.bdate_range("2024-01-01", periods=40), list("ABCDE")], names=["date", "ticker"])
    rng = np.random.default_rng(0)
    y = rng.normal(size=len(idx))
    folds = np.repeat(["f1", "f2", "f3", "f4"], len(idx) // 4)
    good = pd.DataFrame({"q0.5": y, "y": y, "fold": folds}, index=idx)          # ordenamiento perfecto
    bad = pd.DataFrame({"q0.5": rng.normal(size=len(idx)), "y": y, "fold": folds}, index=idx)
    nested, choices, final = evaluation.nested_selection({"good": good, "bad": bad})
    assert final == "good" and all(c["engine"] == "good" for c in choices)
    assert set(nested["fold"]) == {"f2", "f3", "f4"}                           # el primer bloque se excluye


def test_deflated_sharpe_penalizes_many_trials():
    rng = np.random.default_rng(0)
    r = pd.Series(rng.normal(0.003, 0.02, 200))                                 # Sharpe moderado
    alone = evaluation.deflated_sharpe(r, np.array([r.mean() / r.std()]))
    many = evaluation.deflated_sharpe(r, rng.normal(0, 0.1, 50))               # seleccionado entre 50 pruebas
    assert alone > many


def test_evidence_levels_control_signals():
    from stockcast.signals import add_signals
    fc = pd.DataFrame({"ticker": list("ABCDEFGHIJ") * 2, "horizon": [5] * 10 + [21] * 10,
                       "ret_q0.5": np.tile(np.linspace(-0.05, 0.05, 10), 2),
                       "evidence": ["moderada"] * 10 + ["ninguna"] * 10})
    fc["ret_q0.1"], fc["ret_q0.9"] = fc["ret_q0.5"] - 0.04, fc["ret_q0.5"] + 0.04
    out = add_signals(fc, Q)
    assert set(out.loc[out["horizon"] == 5, "signal"]) >= {"COMPRA", "VENTA EN CORTO"}
    assert set(out.loc[out["horizon"] == 21, "signal"]) == {"SIN SEÑAL"}


def test_overlapping_backtest_gives_more_observations(panel):
    feats = feature_columns(panel)
    oos = evaluation.oos_predictions(panel, feats, 5, "ridge", Q, {}, n_splits=2)
    oos21 = oos.rename(columns={})  # mismos pronósticos, evaluados con horizonte de 21 días
    plain = evaluation.backtest(oos21, 21, 1, 10)
    over = evaluation.backtest(oos21, 21, 1, 10, y_step=panel["y_5"])
    assert len(over) > 3 * len(plain)
    assert over.attrs["periods_per_year"] == pytest.approx(252 / 5)
    rnd = evaluation.random_test(oos21, 21, 1, 10, n_perm=20, y_step=panel["y_5"])
    assert 0 < rnd["p_value_sharpe"] <= 1


def test_turnover_only_charges_what_changes(panel):
    feats = feature_columns(panel)
    oos = evaluation.oos_predictions(panel, feats, 5, "ridge", Q, {}, n_splits=2)
    fixed = oos.copy()
    fixed["q0.5"] = fixed.index.get_level_values("ticker").map({t: i for i, t in enumerate(
        sorted(oos.index.get_level_values("ticker").unique()))}).astype(float)   # ordenamiento constante
    bt = evaluation.backtest(fixed, 21, 1, 10, y_step=panel["y_5"])
    assert bt["rotacion"].iloc[1:].max() < 1e-12          # tras la compra inicial, rotación nula
    churn = evaluation.backtest(oos, 21, 1, 10, y_step=panel["y_5"])
    assert churn["rotacion"].iloc[5:].max() <= 2 / 4 + 1e-9   # rotación máxima: 1/n del capital por periodo


def test_dsr_uses_evaluated_frequency():
    rng = np.random.default_rng(0)
    r = pd.Series(rng.normal(0.004, 0.02, 400))
    ann = np.array([1.0, 0.5, 0.2, -0.3])
    weekly = evaluation.deflated_sharpe(r, ann / np.sqrt(52))
    wrong = evaluation.deflated_sharpe(r, ann / np.sqrt(np.array([252, 52, 25, 12])))  # mezcla de frecuencias
    assert weekly != wrong and 0 <= weekly <= 1


def test_experiment_registry_skips_recent_discards(tmp_path, monkeypatch):
    from datetime import datetime, timedelta
    from stockcast import experiments
    monkeypatch.setattr(experiments, "_path", lambda: tmp_path / "experiments.json")
    assert experiments.due_for_evaluation("de")                       # nunca evaluado → corresponde evaluar
    experiments.record("de", "descartado", "sin señal", "prueba preliminar")
    assert not experiments.due_for_evaluation("de")                   # descartado recientemente → no se reevalúa
    reg = experiments.load()
    reg["de"]["updated"] = (datetime.now() - timedelta(days=400)).isoformat()
    experiments.save(reg)
    assert experiments.due_for_evaluation("de")                       # periodo cumplido → se reevalúa
    experiments.record("mx", "pausa", "sin ganancia", "evaluación completa")
    assert experiments.due_for_evaluation("mx")                       # suspendido → se sigue evaluando


def test_forecast_excludes_tickers_that_left_pit_universe():
    """Universo punto en el tiempo: la emisora que salió del universo (última fila anterior) no recibe pronóstico."""
    from stockcast import pipeline
    idx = pd.MultiIndex.from_tuples([(pd.Timestamp("2026-10-28"), "OUT"), (pd.Timestamp("2026-12-23"), "A"),
                                     (pd.Timestamp("2026-12-24"), "A"), (pd.Timestamp("2026-12-24"), "B")],
                                    names=["date", "ticker"])
    pred = pd.DataFrame({"q0.5": [0.1, 0.2, 0.3, 0.4]}, index=idx)
    assert set(pipeline.latest_rows(pred, pit=True).index.get_level_values("ticker")) == {"A", "B"}
    assert set(pipeline.latest_rows(pred, pit=False).index.get_level_values("ticker")) == {"A", "B", "OUT"}


def test_screen_discard_is_not_reestimated(tmp_path, monkeypatch):
    """Un mercado descartado en la prueba preliminar (sin evaluación completa) no se reestima ni emite pronósticos."""
    from stockcast import experiments, gate, pipeline
    monkeypatch.setattr(experiments, "_path", lambda: tmp_path / "experiments.json")
    monkeypatch.setattr(pipeline, "artifacts_dir", lambda mk: tmp_path)
    monkeypatch.setattr(gate, "decide", lambda mk: {"evaluated": False})
    monkeypatch.setattr(pipeline, "load_inputs", lambda *a, **k: (_ for _ in ()).throw(AssertionError("reestimó")))
    (tmp_path / "forecasts.parquet").write_bytes(b"")
    experiments.record("us", "descartado", "sin señal", "prueba preliminar")
    info = pipeline.run("us", refresh=False, evaluate=False, with_news=False)
    assert info["status"] == "descartado" and not (tmp_path / "forecasts.parquet").exists()


def test_hysteresis_requires_sustained_evidence(tmp_path, monkeypatch):
    from stockcast import experiments
    monkeypatch.setattr(experiments, "_path", lambda: tmp_path / "experiments.json")

    from datetime import datetime, timedelta

    def step(mk, ev, core=False):
        status, hist = experiments.transition(mk, ev, core)
        experiments.record(mk, status, "", "evaluación completa", history=hist)
        reg = experiments.load()     # simula evaluaciones en semanas consecutivas
        reg[mk]["updated"] = (datetime.now() - timedelta(days=7)).isoformat()
        experiments.save(reg)
        return status

    assert step("uk", True) == "observacion"        # una evaluación con evidencia no basta
    assert step("uk", True) == "observacion"
    assert step("uk", True) == "activo"             # 3 de las últimas 4
    assert step("uk", False) == "pausa"             # un fallo: suspendido, sigue en evaluación
    assert step("uk", True) == "activo"             # 3 de las últimas 4 se mantiene
    assert step("uk", False) == "pausa"
    assert step("uk", False) == "descartado"        # dos fallos consecutivos
    experiments.record("us", "activo", "", "evaluación completa")   # activo previo sin historial
    assert step("us", True, core=True) == "activo"
    assert step("us", False, core=True) == "pausa"
    assert step("us", False, core=True) == "pausa"  # núcleo: nunca se descarta
    status, hist = experiments.transition("us", True, True)
    experiments.record("us", status, "", "evaluación completa", history=hist)
    assert len(experiments.transition("us", True, True)[1]) == len(hist)   # misma semana: reemplaza, no acumula


def test_break_test_flags_sustained_deterioration():
    from stockcast.tracking import break_test
    rng = np.random.default_rng(0)
    sigma = 1 / np.sqrt(11)
    ok = break_test(list(rng.normal(0.04, sigma, 30)), 0.04, 12)
    bad = break_test(list(rng.normal(-0.40, sigma, 30)), 0.04, 12)
    few = break_test([-0.5, -0.4], 0.04, 12)
    assert ok["diagnostico"].startswith("consistente")
    assert bad["diagnostico"].startswith("ruptura")
    assert few["diagnostico"].startswith("insuficiente")


def test_cetes_holding_index():
    from stockcast.data.banxico import holding_index
    idx = pd.bdate_range("2024-01-01", periods=300)
    flat = holding_index(pd.Series(10.0, index=idx), 364)
    years = (idx[-1] - idx[0]).days / 360
    r = flat.iloc[-1] / flat.iloc[0] - 1                      # sólo devengo, con reinversión diaria:
    assert 0.10 * years <= r <= np.exp(0.10 * years) - 1      # entre interés simple y continuo
    falling = pd.Series(np.linspace(10, 8, 300), index=idx)
    assert holding_index(falling, 364).iloc[-1] > holding_index(falling, 28).iloc[-1]  # ante una baja de tasas, el plazo largo obtiene mayor rendimiento


def test_long_only_has_no_shorts():
    from stockcast.signals import add_signals
    fc = pd.DataFrame({"ticker": ["C28", "C91", "C182", "C364", "X"], "horizon": 21,
                       "ret_q0.5": [0.008, 0.009, 0.010, 0.012, 0.001]})
    fc["ret_q0.1"], fc["ret_q0.9"] = fc["ret_q0.5"] - 0.002, fc["ret_q0.5"] + 0.002
    out = add_signals(fc, Q, long_only=True)
    assert "VENTA EN CORTO" not in set(out["signal"]) and (out["signal"] == "COMPRA").sum() == 1


def test_market_cap_universe_is_point_in_time():
    from stockcast.pipeline import point_in_time_universe
    dates = pd.bdate_range("2020-01-01", periods=120)
    rows = []
    for t, px in (("AAA", 10.0), ("BBB", 10.0)):
        rows.append(pd.DataFrame({"date": dates, "ticker": t, "close": px, "volume": 1e6}))
    stocks = pd.concat(rows)
    # BBB emite muchas acciones a mitad de la muestra: sólo después debe ser la de mayor capitalización
    shares = pd.DataFrame({"filed": [dates[0], dates[0], dates[60]], "ticker": ["AAA", "BBB", "BBB"],
                           "shares": [100.0, 50.0, 1000.0]})
    m = point_in_time_universe(stocks, 1, 21, shares=shares)
    first = m[m.get_level_values("date") < dates[60]].get_level_values("ticker")
    late = m[m.get_level_values("date") > dates[90]].get_level_values("ticker")
    assert set(first) == {"AAA"} and set(late) == {"BBB"}


def test_market_cap_split_consistent_and_outliers():
    """Precio ajustado por splits × acciones reportadas sin ajustar: la capitalización no salta en el split y los
    reportes con error de escala se descartan."""
    from stockcast.data.capitalization import market_cap
    dates = pd.bdate_range("2015-01-01", periods=200)
    split = pd.Series(0.0, index=dates)
    split.iloc[100] = 2.0                                   # split 2:1 en la fecha 100
    sd = pd.DataFrame({"date": dates, "ticker": "AAA", "close": 10.0, "split": split.to_numpy()})
    shares = pd.DataFrame({"filed": [dates[0], dates[40], dates[80], dates[120], dates[160]], "ticker": "AAA",
                           "shares": [100.0, 100.0, 100_000.0, 200.0, 200.0]})   # 100_000: error de captura
    cap = market_cap(shares, sd, dates)["AAA"].dropna()
    assert np.allclose(cap.to_numpy(), 2000.0)              # base actual: 10 × 200 en toda la muestra


def test_class_weights_change_at_split_dates():
    """Ponderación por clase vigente en la fecha de presentación (Berkshire 2010, Visa 2015)."""
    from stockcast.data.sec import _class_weights
    assert _class_weights("BRK-B", pd.Timestamp("2009-11-06"))["A"] == 30.0
    assert _class_weights("BRK-B", pd.Timestamp("2010-05-07"))["A"] == 1500.0
    assert _class_weights("V", pd.Timestamp("2014-07-24"))["C"] == 1.0
    assert _class_weights("V", pd.Timestamp("2015-04-23"))["B"] == 1.6


def test_past_skill_uses_only_concluded_horizons():
    """E8: el historial de acierto en t no cambia al alterar pronósticos o retornos posteriores a t − h."""
    from stockcast.research import past_skill
    rng = np.random.default_rng(0)
    dates = pd.bdate_range("2018-01-01", periods=400)
    idx = pd.MultiIndex.from_product([dates, ["A", "B", "C", "D"]], names=["date", "ticker"])
    pred = pd.DataFrame({"q0.5": rng.normal(size=len(idx)), "y": rng.normal(size=len(idx))}, index=idx)
    h, t = 5, dates[300]
    base = past_skill(pred, h).loc[t]
    alt = pred.copy()
    later = alt.index.get_level_values("date") > dates[300 - h - 1]
    alt.loc[later, ["q0.5", "y"]] = rng.normal(size=(later.sum(), 2))
    assert np.allclose(past_skill(alt, h).loc[t].to_numpy(), base.to_numpy(), equal_nan=True)


def test_liquidity_features_use_only_past(prices):
    """E12: las variables de liquidez en t no cambian al alterar los precios posteriores a t."""
    from stockcast.features import liquidity_features
    g = prices[prices["ticker"] == prices["ticker"].iloc[0]].set_index("date").sort_index()
    t = g.index[150]
    base = liquidity_features(g).loc[t]
    alt = g.copy()
    alt.loc[alt.index > t, ["close", "high", "low", "volume"]] *= 3.0
    assert np.allclose(liquidity_features(alt).loc[t].to_numpy(), base.to_numpy(), equal_nan=True)


def test_band_core_keeps_positions_within_band():
    """Banda de no operación: sin banda se rebalancea por completo; con banda 1, una emisora que baja del 1.º al
    2.º lugar se conserva (rotación nula) y se vende al salir de las top_k + banda."""
    from stockcast.evaluation import _band_core
    S = np.array([[4, 3, 2, 1.0], [3, 4, 2, 1.0], [1, 4, 3, 2.0]])     # emisora 0: 1.º, 2.º, 4.º lugar
    R = np.zeros_like(S)
    _, turn0, _ = _band_core(S, R, top_k=1, band=0)
    _, turn1, _ = _band_core(S, R, top_k=1, band=1)
    assert turn0[1] > 0 and turn1[1] == 0          # sin banda cambia; con banda conserva la posición larga
    assert turn1[2] > 0                             # fuera de la banda se rebalancea


def test_own_area_features_map_each_asset_and_use_only_past(prices):
    from stockcast.features import own_area_features
    cal = pd.date_range("2017-06-01", "2021-12-31", freq="D")
    rates = pd.DataFrame({"US": 1.0, "MX": 7.0}, index=cal)
    rates.loc["2019-06-01":, "MX"] = 8.0
    fx = pd.DataFrame({"US": 1.0, "MX": 0.05}, index=cal)
    area = {"AAA": "US", "BBB": "MX", "CCC": "MX", "DDD": "US"}
    p = build_panel(prices, cb_rates=rates, asset_area=area, fx=fx, horizons=[5])
    d = pd.Timestamp("2019-07-01")
    assert p.loc[(d, "BBB"), "oa_carry"] == pytest.approx(7.0)
    assert p.loc[(d, "AAA"), "oa_carry"] == pytest.approx(0.0)
    assert p.loc[(d, "BBB"), "oa_cb_chg90"] == pytest.approx(100.0)
    # una alza posterior no altera las variables de fechas previas
    later = rates.copy()
    later.loc["2020-06-01":, "MX"] = 12.0
    q = build_panel(prices, cb_rates=later, asset_area=area, fx=fx, horizons=[5])
    cols = [c for c in p.columns if c.startswith("oa_")]
    early = p.index.get_level_values("date") < "2020-06-01"
    pd.testing.assert_frame_equal(p.loc[early, cols], q.loc[early, cols])


def test_allocation_weights_sum_to_one_and_trend_moves_to_safe():
    from stockcast.research import _holm, target_weights
    cols = ["SPY", "IEF", "SHY", "GLD"]
    S = np.array([0.01, 0.0, -0.01, 0.02])
    V = np.array([0.16, 0.07, 0.02, 0.15])
    T = np.array([0.05, -0.02, 0.01, -0.10])
    for sch in ("1/N", "paridad de riesgo", "60/40", "tendencia", "modelo"):
        assert target_weights(sch, S, V, T, cols).sum() == pytest.approx(1.0)
    rp = target_weights("paridad de riesgo", S, V, T, cols)
    tr = target_weights("tendencia", S, V, T, cols)
    assert tr[1] == 0 and tr[3] == 0 and tr[2] == pytest.approx(rp[1] + rp[2] + rp[3])
    md = target_weights("modelo", S, V, T, cols)
    assert md[3] / rp[3] > md[2] / rp[2]          # mayor pronóstico ajustado por riesgo, mayor inclinación
    assert _holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_current_allocation_without_forecasts_omits_model():
    """Mercado sin reestimación (§ modificación del 21-dic-2026): carteras vigentes sin la cartera «modelo»."""
    from stockcast.research import current_allocation
    idx = pd.MultiIndex.from_product([pd.to_datetime(["2026-12-17", "2026-12-18"]), ["SPY", "IEF", "SHY", "GLD"]],
                                     names=["date", "ticker"])
    panel = pd.DataFrame({"vol_63": np.tile([0.16, 0.07, 0.02, 0.15], 2),
                          "sma200_ratio": np.tile([0.05, -0.02, 0.01, -0.10], 2)}, index=idx)
    empty = current_allocation(panel, pd.DataFrame())
    assert "modelo" not in set(empty["cartera"]) and empty["horizon"].nunique() == 1
    assert empty.groupby("cartera")["peso"].sum().to_numpy() == pytest.approx(1.0)
    fc = pd.DataFrame({"ticker": ["SPY", "IEF", "SHY", "GLD"], "horizon": 21, "ret_q0.5": [0.01, 0.0, -0.01, 0.02]})
    full = current_allocation(panel, fc)
    assert "modelo" in set(full["cartera"])
    same = full[full["cartera"] != "modelo"].drop(columns="horizon").reset_index(drop=True)
    assert same.equals(empty.drop(columns="horizon").reset_index(drop=True))


def test_coupon_index_duration_and_class_budgets():
    from stockcast.data.banxico import coupon_holding_index
    from stockcast.research import target_weights
    d = pd.bdate_range("2020-01-01", periods=3)
    idx = coupon_holding_index(pd.Series([8.0, 8.0, 9.0], index=d), years=10)
    # alza de 100 pb: pérdida cercana a la duración modificada de un bono a la par a 10 años (~6.5)
    assert -0.075 < idx.iloc[2] / idx.iloc[1] - 1 < -0.055
    cols = ["CETES28", "BONOM10", "BONOM3", "SPY"]
    G = np.array(["CETES", "Bonos M", "Bonos M", "Acciones"])
    V = np.array([0.004, 0.09, 0.04, 0.16])
    S = np.array([0.0, 0.01, 0.0, 0.02])
    T = np.array([0.1, -0.1, 0.1, 0.1])
    rp = target_weights("paridad de riesgo", S, V, T, cols, groups=G, exclude=("CETES28",))
    assert rp[0] == 0 and rp[1] + rp[2] == pytest.approx(0.5) and rp[3] == pytest.approx(0.5)
    tr = target_weights("tendencia", S, V, T, cols, safe="CETES28", groups=G, exclude=("CETES28",))
    assert tr[0] == pytest.approx(rp[1]) and tr[1] == 0


def test_rebalance_band_and_cash_offset(monkeypatch):
    from stockcast import rebalance
    monkeypatch.setattr(rebalance, "targets", lambda *a, **k: pd.Series(
        {"CETES28": 0.10, "BONOM10": 0.40, "NAFTRACISHRS.MX": 0.30, "SPY": 0.20}))
    hold = pd.DataFrame({"activo": ["BONOM10", "SPY", "WALMEX.MX", "efectivo"], "monto": [41.0, 10.0, 20.0, 29.0]})
    t, s = rebalance.plan(hold, "paridad de riesgo", band=0.02, market_key="cartera_mx")
    t = t.set_index("activo")
    assert t.loc["BONOM10", "operacion"] == "Mantener"           # 41% frente a 40%: dentro de la banda
    assert t.loc["SPY", "monto_operacion"] == pytest.approx(10.0)
    assert t.loc["NAFTRACISHRS.MX", "peso_objetivo"] == pytest.approx(0.10)   # 30% de la clase menos 20% en WALMEX
    assert t["monto_operacion"].sum() == pytest.approx(0.0)       # compras y ventas compensadas con CETES 28
    assert s["valor_total"] == pytest.approx(100.0)


def test_execution_lag_target_is_next_session_return(prices):
    p0 = build_panel(prices, horizons=[5], lag=0)
    p1 = build_panel(prices, horizons=[5], lag=1)
    c = prices[prices["ticker"] == "AAA"].set_index("date")["close"]
    d = c.index[300]
    assert p0.loc[(d, "AAA"), "y_5"] == pytest.approx(np.log(c.iloc[305] / c.iloc[300]), rel=1e-5)
    assert p1.loc[(d, "AAA"), "y_5"] == pytest.approx(np.log(c.iloc[306] / c.iloc[301]), rel=1e-5)
    feats = [x for x in p0.columns if not x.startswith("y_")]
    pd.testing.assert_frame_equal(p0[feats], p1[feats])     # las variables explicativas no cambian


def test_bbva_profiles_debt_share_and_class_costs():
    from stockcast.research import target_weights
    cols = ["CETES28", "CETES91", "BONOM10", "NAFTRACISHRS.MX", "SPY"]
    G = np.array(["CETES", "CETES", "Bonos M", "Acciones México", "Acciones globales"])
    V = np.array([0.004, 0.006, 0.09, 0.18, 0.16])
    S = np.zeros(5)
    T = np.ones(5)
    w = target_weights("perfil moderado (BBVA)", S, V, T, cols, safe="CETES28", groups=G, exclude=("CETES28",))
    assert w[[1, 2]].sum() == pytest.approx(0.69) and w[[3, 4]].sum() == pytest.approx(0.31)
    assert w[1] == pytest.approx(0.345) and w[3] == pytest.approx(0.155)       # igual presupuesto por clase
    trad = target_weights("perfil tradicional (BBVA)", S, V, T, cols, safe="CETES28", groups=G, exclude=("CETES28",))
    assert trad[0] == pytest.approx(1.0)


def test_rebalance_counts_bbva_fund_by_class(monkeypatch):
    from stockcast import rebalance
    monkeypatch.setattr(rebalance, "targets", lambda *a, **k: pd.Series(
        {"CETES91": 0.20, "BONOM10": 0.30, "NAFTRACISHRS.MX": 0.20, "SPY": 0.30}))
    monkeypatch.setattr(rebalance, "bbva_funds", lambda: {"BBVACR": {"clases": {"Acciones globales": 0.6,
                                                                                 "Bonos M": 0.3, "Alternativos": 0.1}}})
    hold = pd.DataFrame({"activo": ["BBVACR", "efectivo"], "monto": [50.0, 50.0]})
    t, s = rebalance.plan(hold, "1/N", band=0.0, market_key="cartera_mx")
    t = t.set_index("activo")
    # Alternativos (5% del total) reduce todos los objetivos; el fondo cubre 30% en Acciones globales y 15% en Bonos M
    assert "SPY" not in t.index        # el fondo ya cubre (30%) el objetivo de la clase (30% × 0.95): no se compra
    assert t.loc["BONOM10", "peso_objetivo"] == pytest.approx(0.30 * 0.95 - 0.15)
    assert t.loc["BBVACR", "operacion"] == "Mantener"
    assert s["exposicion_conservada"]["Alternativos"] == pytest.approx(0.05)


def _toy_panel(dates, avail: dict) -> pd.DataFrame:
    """Panel mínimo: `avail` = {activo: primera fecha disponible}."""
    rows = [(d, t) for d in dates for t, first in avail.items() if d >= first]
    idx = pd.MultiIndex.from_tuples(rows, names=["date", "ticker"])
    return pd.DataFrame({"vol_63": 0.2, "sma200_ratio": 0.01, "close": 100.0}, index=idx)


def test_simplified_selection_keeps_incumbent_unless_strict_vehicle():
    from stockcast import simplified
    dates = list(pd.date_range("2016-01-04", "2018-12-31", freq="MS"))
    first = {"NAFTRACISHRS.MX": dates[0], "MEXTRAC09.MX": pd.Timestamp("2017-01-01"), "WALMEX.MX": dates[0],
             "AMXB.MX": dates[0], "CETES28": dates[0], "CETES91": dates[0]}
    panel = _toy_panel(dates, first)
    sectors = {t: "Acciones México" for t in first if t.endswith(".MX")} | {"CETES28": "CETES", "CETES91": "CETES"}
    liq = {"NAFTRACISHRS.MX": 3, "MEXTRAC09.MX": 1, "WALMEX.MX": 5, "AMXB.MX": 4}
    key = lambda d: (lambda t: liq.get(t, 0))  # noqa: E731
    base = simplified.selection(panel, dates, sectors, 2, key)
    strict = simplified.selection(panel, dates, sectors, 2, key, strict=True)
    d17 = pd.Timestamp("2017-02-01")
    # 2016: sin MEXTRAC; NAFTRAC (vehículo) + la más líquida; deuda por plazo
    assert base[dates[0]] == {"NAFTRACISHRS.MX", "WALMEX.MX", "CETES28", "CETES91"}
    # 2017: la permanencia conserva WALMEX con la regla de E25; el vehículo estricto la desplaza por MEXTRAC
    assert base[d17] >= {"NAFTRACISHRS.MX", "WALMEX.MX"} and "MEXTRAC09.MX" not in base[d17]
    assert strict[d17] >= {"NAFTRACISHRS.MX", "MEXTRAC09.MX"} and "WALMEX.MX" not in strict[d17]


def test_simplified_buy_whole_units_and_fractions():
    from stockcast import simplified
    w = pd.Series({"SPY": 0.5, "CETES28": 0.5})
    px = pd.Series({"SPY": 14_000.0, "CETES28": 10.0})
    sectors = {"SPY": "Acciones globales", "CETES28": "CETES"}
    whole = simplified.buy(w, px, sectors, 20_000, udi=8.5, fractional=set())
    frac = simplified.buy(w, px, sectors, 20_000, udi=8.5)          # por monto (BBVA, §22): todo salvo la deuda
    # títulos enteros: 0 de SPY (cuesta 14 mil > 10 mil); el sobrante va a CETES 28
    assert whole.set_index("activo").loc["SPY", "titulos"] == 0
    assert abs(whole["monto"].sum() - 20_000) < 10
    assert simplified.deviation(whole)["desviacion_total"] == pytest.approx(0.5)
    assert simplified.deviation(frac)["desviacion_total"] < 1e-9
    assert simplified.platform("SPY", "Acciones globales", 20_000, {"SPY"}).startswith("BBVA, por monto")
    assert simplified.platform("CETES28", "CETES", 20_000, {"SPY"}) == "Cetesdirecto"
    # mínimo de compra: 50 pesos de SPY no se compran; tope por clase según el monto (Udibonos: un título)
    small = simplified.buy(w, px, sectors, 100, udi=8.5, min_order=100)
    assert small.set_index("activo").loc["SPY", "monto"] == 0
    caps = simplified.class_caps({"SPY": "Acciones globales", "UDIBONO3": "Udibonos"}, 2_000, udi=8.5)
    assert caps == {"Acciones globales": 10, "Udibonos": 1}


def test_snapshot_roundtrip(tmp_path, monkeypatch):
    from stockcast import config, snapshot
    data = tmp_path / "data"
    data.mkdir()
    p = pd.DataFrame({"date": pd.to_datetime(["2026-01-02", "2026-01-05"] * 2), "ticker": ["SPY"] * 2 + ["XYZ"] * 2,
                      "open": 1.0, "high": 1.0, "low": 1.0, "close": [1.0, 2.0, 3.0, 4.0], "volume": 10.0})
    p.to_parquet(data / "prices.parquet", index=False)
    pd.DataFrame({"x": [1.0]}).to_parquet(data / "fred.parquet")
    monkeypatch.setattr(snapshot, "root", lambda: tmp_path / "snaps")
    import os
    from pathlib import Path
    monkeypatch.setattr(config, "path", lambda name: Path(os.environ.get("STOCKCAST_DATA_DIR") or data))
    monkeypatch.setattr(snapshot, "_tickers", lambda m: ["SPY"])
    monkeypatch.setattr(config, "market", lambda k: config.Market(k, k, "USD", "SPY", ["SPY"], [], {}))
    monkeypatch.delenv("STOCKCAST_DATA_DIR", raising=False)
    man = snapshot.save("toy", "2026-01-06")
    assert man["emisoras"] == 1 and {"prices.parquet", "fred.parquet"} <= set(man["archivos"])
    with snapshot.use("toy", "2026-01-06") as m2:
        assert m2["huella"] == man["huella"]
        assert snapshot.save("toy")["huella"] == man["huella"]   # dentro de una copia no se crea otra
        got = pd.read_parquet(config.path("data") / "prices.parquet")
        assert set(got["ticker"]) == {"SPY"}
    assert snapshot.available("toy") == ["2026-01-06"]
    assert snapshot.save("toy", "2026-01-06")["copia"] == "toy/2026-01-06"     # mismos datos: se reutiliza
    p.assign(close=p["close"] * 2).to_parquet(data / "prices.parquet", index=False)
    man2 = snapshot.save("toy", "2026-01-06")                                   # datos revisados el mismo día
    assert man2["huella"] != man["huella"] and man2["copia"].startswith("toy/2026-01-06_")
    assert len(snapshot.available("toy")) == 2


def test_session_counts_drop_debt_only_holidays():
    from stockcast import simplified
    d = pd.to_datetime(["2026-12-31", "2027-01-01", "2027-01-04"])
    mixed = pd.DataFrame({"CETES28": [1.0, 1.0, 1.0], "SPY": [1.0, np.nan, 1.0]}, index=d)
    assert simplified.session_counts(mixed).tolist() == [2, 0, 2]          # 1 de enero: sólo deuda
    debt_only = pd.DataFrame({"CETES28": [1.0, 1.0, 1.0], "CETES91": [1.0, 1.0, 1.0]}, index=d)
    assert simplified.session_counts(debt_only).tolist() == [2, 2, 2]     # mercado de CETES: sin cambio


def test_daily_nav_tracks_held_asset():
    from stockcast import research
    days = pd.bdate_range("2026-01-01", periods=60)
    px = pd.Series(100 * 1.001 ** np.arange(60), index=days)
    idx = pd.MultiIndex.from_product([days, ["A"]], names=["date", "ticker"])
    panel = pd.DataFrame({"close": px.values, "vol_63": 0.2, "sma200_ratio": 0.1}, index=idx)
    pred = pd.DataFrame({"q0.5": 0.0}, index=idx)
    nav = research._daily_nav("1/N", pred, panel, list(days[::20]), {"cost_bps": 0})
    lag = int(research.config.load().get("execution_lag", 0))
    # 100% en A desde la ejecución: el valor sigue al precio
    assert nav.iloc[-1] / nav.iloc[0] == pytest.approx(px.iloc[-1] / px.iloc[lag], rel=1e-9)


def test_one_per_index_keeps_one_vehicle_per_index():
    from stockcast import simplified
    idx = pd.bdate_range("2018-01-01", "2021-03-01")
    g = np.arange(len(idx))
    close = pd.DataFrame({"SPY": 100 * np.exp(0.0004 * g), "CSPX.MX": 100 * np.exp(0.0005 * g),
                          "IVVPESOISHRS.MX": 100 * np.exp(0.0003 * g), "NAFTRACISHRS.MX": 50 * np.exp(0.0001 * g),
                          "MEXTRAC09.MX": 50 * np.exp(0.0002 * g)}, index=idx)
    liq = {"SPY": (9e6, 0), "CSPX.MX": (5e6, 0), "IVVPESOISHRS.MX": (3e6, 0), "NAFTRACISHRS.MX": (8e6, 0),
           "MEXTRAC09.MX": (1e6, 0)}
    key = liq.get
    d = pd.Timestamp("2021-02-01")
    by_cost = simplified.one_per_index(close, "costo")(d, list(close.columns), key)
    by_liq = simplified.one_per_index(close, "liquidez")(d, list(close.columns), key)
    # costo: CSPX (mayor rendimiento) entre sustitutos; MEXTRAC no cumple liquidez mínima → NAFTRAC por liquidez
    assert by_cost == {"SPY", "IVVPESOISHRS.MX", "MEXTRAC09.MX"}
    # entre variantes cambiarias se conserva la más líquida; con liquidez, SPY y NAFTRAC
    assert by_liq == {"CSPX.MX", "IVVPESOISHRS.MX", "MEXTRAC09.MX"}


def test_dynamic_k_follows_tracking_error_threshold():
    from stockcast import simplified
    rng = np.random.default_rng(0)
    idx = pd.date_range("2015-01-31", periods=48, freq="ME")
    common = rng.normal(0, 0.04, 48)
    close_like = pd.DataFrame({f"A{i}": common + rng.normal(0, 0.002, 48) for i in range(4)} |
                              {f"B{i}": rng.normal(0, 0.08, 48) for i in range(6)}, index=idx)
    fn_tight = simplified.dynamic_k(close_like, tau=0.05)
    d = pd.Timestamp("2019-01-15")
    # clase casi idéntica (deuda o vehículos amplios): basta 1; clase con riesgo propio alto: se requieren más
    assert fn_tight("A", [f"A{i}" for i in range(4)], d) == 1
    kb = fn_tight("B", [f"B{i}" for i in range(6)], d)
    assert 3 <= kb <= 6
    assert simplified.dynamic_k(close_like, tau=1.0)("B", [f"B{i}" for i in range(6)], d) == 1
    # selection usa el número por clase
    dates = list(pd.date_range("2016-01-04", "2016-03-01", freq="MS"))
    first = {"NAFTRACISHRS.MX": dates[0], "WALMEX.MX": dates[0], "AMXB.MX": dates[0], "CETES28": dates[0],
             "CETES91": dates[0]}
    panel = _toy_panel(dates, first)
    sectors = {"NAFTRACISHRS.MX": "Acciones México", "WALMEX.MX": "Acciones México", "AMXB.MX": "Acciones México",
               "CETES28": "CETES", "CETES91": "CETES"}
    rec: list = []
    sel = simplified.selection(panel, dates, sectors, 0, lambda d: (lambda t: 0),
                               k_fn=lambda cls, order, d: 1 if cls == "CETES" else 3, ks_record=rec)
    assert sel[dates[0]] == {"CETES28", "NAFTRACISHRS.MX", "WALMEX.MX", "AMXB.MX"}
    assert {r["clase"]: r["k"] for r in rec} == {"CETES": 1, "Acciones México": 3}


def test_assistant_chunks_search_and_scoring():
    from stockcast import assistant
    md = ("## 19. Resultados\n\n### E27 · Un vehículo\n\nLa regla no se adopta: caída 2.6 puntos peor.\n\n"
          "## 15. E25\n\n**Resultado original de E25 (sustituido).** Cifra vieja 35.8%.\n\n"
          "**Hallazgo.** Texto vigente sobre CETES.")
    ch = assistant._split_markdown("PREREGISTRO", md)
    labels = [c["fuente"] for c in ch]
    assert "PREREGISTRO · 19. E27 · Un vehículo" in labels            # la subsección conserva el número de sección
    assert not any("35.8" in c["texto"] for c in ch)                    # resultados sustituidos fuera del índice
    assert any("vigente sobre CETES" in c["texto"] for c in ch)
    idx = assistant.Index(ch)
    assert idx.search("¿Por qué no se adopta la regla de un vehículo?")[0]["fuente"].startswith("PREREGISTRO · 19")
    item = {"clave": [["2.6"]], "fuente": ["PREREGISTRO · 19"]}
    res = {"respuesta": "No se adopta: la caída es 2,6 puntos peor [1].",
           "fuentes": [{"n": 1, "fuente": "PREREGISTRO · 19. E27 · Un vehículo"}]}
    assert assistant.score(item, res) == {"correcta": True, "cita_correcta": True}
    none = {"clave": [["no hay respaldo"]], "fuente": [], "sin_respaldo": True}
    assert assistant.score(none, {"respuesta": assistant.NO_SUPPORT, "fuentes": []}) == {"correcta": True,
                                                                                         "cita_correcta": True}


def test_rebalance_plan_with_explicit_target(monkeypatch):
    from stockcast import rebalance, simplified
    monkeypatch.setattr(simplified, "udi_value", lambda: 8.95)
    monkeypatch.setattr(rebalance, "bbva_funds", lambda: {})
    target = pd.DataFrame({"peso": [0.5, 0.5], "precio": [14_000.0, 10.0]}, index=["SPY", "CETES28"])
    plan, summ = rebalance.plan(pd.DataFrame({"activo": ["efectivo"], "monto": [2_000.0]}), "tendencia",
                                market_key="cartera_total", target=target, label="1 por clase")
    spy = plan.set_index("activo").loc["SPY"]
    assert spy["operacion"] == "Comprar" and spy["titulos"] == pytest.approx(1_000 / 14_000)   # fracción por monto
    assert spy["donde_comprar"].startswith("BBVA, por monto")
    assert summ["cartera"] == "tendencia, 1 por clase"


def test_plazos_simulate_inflation_and_costs():
    """Si todos los bloques siguen a la UDI, el resultado real es cero; la comisión y el ISR lo reducen."""
    import numpy as np
    from stockcast import plazos as P
    n = 60
    udi = np.linspace(1.0, 1.3, n)
    prices = np.repeat(udi[:, None], len(P.BLOCKS), axis=1)
    w = P.weights(36, 0.5)
    assert abs(w.sum() - 1) < 1e-12 and w[P.BLOCKS.index("Deuda largo plazo")] > 0
    assert P.weights(6, 0.0)[0] == 1.0
    sim = P.simulate(prices, udi, 12, w, commission=0.0, isr=0.0)
    assert np.allclose(sim["real"], 0.0)
    costly = P.simulate(prices, udi, 12, w)
    assert (costly["real"] < 0).all()
    disc = P.simulate(prices, udi, 12, w, amount=5_000, titles=np.full_like(prices, 50.0), udi_today=udi[-1],
                      commission=0.0, isr=0.0)
    assert (disc["real"] <= 1e-9).all() and disc["deviation"].mean() < 0.05


def test_plazos_choose_and_horizon():
    from stockcast import plazos as P
    rows = [{"acciones": 0.0, "peor_real": -0.01, "mediana_real": 0.0, "gana_inflacion": 0.4},
            {"acciones": 0.5, "peor_real": -0.10, "mediana_real": 0.02, "gana_inflacion": 0.6}]
    assert P.choose(rows)["acciones"] == 0.5 and not P.choose(rows)["siempre_gano"]
    rows[0]["peor_real"] = 0.0
    assert P.choose(rows)["acciones"] == 0.0 and P.choose(rows)["siempre_gano"]
    assert P.horizon_for(20) == 18 and P.horizon_for(0.5) is None and P.class_of(36) == "mediano"


def test_plazos_kataoka_and_direct_weights():
    from stockcast import plazos as P
    rows = [{"acciones": 0.0, "cuantil_5": -0.02, "mediana_real": 0.01},
            {"acciones": 0.5, "cuantil_5": -0.01, "mediana_real": 0.05},
            {"acciones": 0.8, "cuantil_5": -0.01 + 1e-9, "mediana_real": 0.05 + 1e-9}]
    assert P.kataoka(rows)["acciones"] == 0.5          # mayor cuantil; empate numérico → menos acciones
    assert P.cetes_for(1) == "CETES28" and P.cetes_for(9) == "CETES182" and P.cetes_for(60) == "CETES364"
    w = P.direct_weights(12, 0.2)
    assert np.isclose(w.sum(), 1) and np.isclose(w[0], 0.8) and w[1] == w[2] == 0
    w = P.direct_weights(36, 0.4)
    assert np.allclose(w[:3], 0.2) and np.allclose(w[3:], 0.2)


def test_plazos_allocate_quincena():
    from stockcast import plazos as P
    w = P.direct_weights(60, 0.2)          # 80% deuda en tercios, 20% acciones
    out = P.allocate(1_000, np.zeros(5), w, trader=True)
    assert np.isclose(out["compra"].sum() + out["a_reserva"], 1_000) and out["compra"][3:].sum() == 0
    assert np.isclose(out["reserva"], 200) and np.isclose(out["a_reserva"], 200) and "primera compra" in out["nota"]
    out = P.allocate(1_000, np.zeros(5), w, trader=True, reserve=2_900)
    assert out["reserva"] == 0
    assert out["reserva_usada"] == 2_900 and out["compra"][3:].sum() > 2_900
    out = P.allocate(1_000, np.array([0, 0, 0, 500, 500.0]), w, trader=False)   # acciones arriba de su peso
    assert out["compra"][3:].sum() == 0 and np.isclose(out["compra"].sum(), 1_000)
    e32 = {"montos": {str(h): {"monto_minimo": 100, "monto_minimo_sin_custodia": 100, "malla": {
        "100": {"eleccion": {"acciones": 0.2, "vehiculo": "fondos de renta variable"},
                "si_no_hay_custodia": {"acciones": 0.5, "vehiculo": "BBVA Trader"}}}} for h in P.HORIZONS}}
    r = P.recommend(e32, 60, 5_000, P.CUSTODY_OPTIONS[0])
    assert r["vehiculo"] == "fondos de renta variable" and "Fondo" in r["instrumentos"][3]
    assert P.recommend(e32, 60, 50, P.CUSTODY_OPTIONS[2])["eleccion"]["acciones"] == 0.5


def test_plazos_plan_quincena_shared_trader():
    from stockcast import plazos as P
    w = P.direct_weights(60, 0.5)
    b = lambda a: {"aportacion": a, "tenencias": np.zeros(5), "pesos": w, "trader": P.DIRECT_TRADER, "usa_trader": True}
    out = P.plan_quincena([b(1_000), b(1_000)], reserve=0.0)            # 500 + 500 a acciones < 3 mil
    assert np.isclose(out["a_reserva"], 1_000) and all(c[3:].sum() == 0 for c in out["compras"])
    out = P.plan_quincena([b(1_000), b(1_000)], reserve=2_500)           # 2,500 + 1,000 ≥ 3 mil: compra conjunta
    assert out["reserva"] == 0 and np.isclose(sum(c[3:].sum() for c in out["compras"]), 3_500)
    assert np.isclose(out["compras"][0][3:].sum(), out["compras"][1][3:].sum())
    out = P.plan_quincena([b(1_000)], started=True)
    assert np.isclose(out["compras"][0].sum(), 1_000) and out["a_reserva"] == 0


def test_whole_titles_and_unit_prices_for_confirmed_platforms():
    """§32: compra en títulos completos; lo que no alcanza un título pasa a CETES; ETF con la comisión de GBM+."""
    from stockcast import plazos as P
    names = P.instruments(60, "GBM+", "C")
    unit = P.unit_prices(names, 8.6, {"NAFTRAC (GBM+)": 65.0, "IVVPESO (GBM+)": 155.0})
    assert list(unit[:3]) == pytest.approx([10.0, 100.0, 860.0])
    comm = np.array([P.GBM_COMMISSION if "GBM+" in n else 0.0 for n in names])
    r = P.whole_titles(np.array([305.0, 250.0, 300.0, 140.0, 150.0]), unit, comm)
    assert list(r["titulos"][1:]) == [2, 0, 2, 0]           # Udibono e IVVPESO no alcanzan un título
    assert r["monto"].sum() + r["comision"].sum() + r["sin_invertir"] == pytest.approx(1145.0)
    assert 0 <= r["sin_invertir"] < 10.0 and r["monto"][0] % 10 == 0


def test_recommend_confirmed_options_and_gbm_without_minimum():
    from stockcast import plazos as P
    cell = {"eleccion": {"acciones": 0.5, "vehiculo": "GBM+", "cuantil_5": -0.01, "mediana_real": 0.08},
            "solo_deuda": {"acciones": 0.0, "vehiculo": "GBM+", "cuantil_5": -0.03, "mediana_real": 0.03}}
    src = {"montos": {str(h): {"monto_minimo": 100, "monto_minimo_solo_deuda": 200, "malla": {"100": cell}}
                      for h in P.HORIZONS}}
    c = P.recommend(src, 60, 1_000, P.CUSTODY_OPTIONS[0], "C")
    d = P.recommend(src, 60, 1_000, P.CUSTODY_OPTIONS[0], "D")
    assert c["eleccion"]["acciones"] == 0.5 and c["vehiculo"] == "GBM+" and c["instrumentos"][3] == "NAFTRAC (GBM+)"
    assert d["eleccion"]["acciones"] == 0.0 and d["vehiculo"] is None and d["monto_minimo"] == 200
    w = P.direct_weights(60, 0.5)
    with_min = P._deficit_alloc(300.0, np.zeros(5), w)
    exempt = P._deficit_alloc(300.0, np.zeros(5), w, exempt=P.DIRECT_TRADER)
    assert with_min[3] == 0 and exempt[3] == pytest.approx(75.0)   # 75 pesos: menos de la orden mínima de 100


def test_published_tracking_summary(tmp_path, monkeypatch):
    """La copia publicada incluye el seguimiento ya calculado, con el IC esperado de la última validación; sin
    historial o sin precios, se omite sin interrumpir la publicación."""
    import json

    from stockcast import publication, tracking
    src, out = tmp_path / "src", tmp_path / "out"
    src.mkdir()
    out.mkdir()
    (src / "metrics.json").write_text(json.dumps({"gate": {"horizons": {"21": {"ic": 0.04}}}}))
    seen = {}

    def fake(mk, expected):
        seen.update(expected)
        return pd.DataFrame({"horizon": [21], "ic_real": [0.01]})
    monkeypatch.setattr(tracking, "summary", fake)
    publication._tracking("x", src, out)
    assert seen == {21: 0.04}
    assert pd.read_parquet(out / publication.TRACKING)["horizon"].tolist() == [21]

    (out / publication.TRACKING).unlink()

    def broken(mk, expected):
        raise KeyError("sin precios")
    monkeypatch.setattr(tracking, "summary", broken)
    publication._tracking("x", src, out)
    assert not (out / publication.TRACKING).exists()


def test_fred_api_first_with_key_and_csv_fallback(monkeypatch, caplog):
    """Con FRED_API_KEY se consulta primero la API oficial; si falla, el CSV público, sin que la clave aparezca en el
    registro; sin clave, sólo el CSV."""
    import requests

    from stockcast.data import fred
    calls = []

    class Resp:
        def __init__(self, url):
            self.url = url
            self.text = "observation_date,X\n2024-01-02,1.5\n2024-01-03,.\n"

        def raise_for_status(self):
            if "api.stlouisfed" in self.url and fail:
                raise requests.HTTPError(f"500 Server Error for url: {self.url}?series_id=X&api_key=secreta123")

        def json(self):
            return {"observations": [{"date": "2024-01-02", "value": "1.5"}, {"date": "2024-01-03", "value": "."}]}

    def get(url, **kw):
        calls.append("api" if "api.stlouisfed" in url else "csv")
        return Resp(url)
    monkeypatch.setattr(fred.requests, "get", get)

    fail = False
    monkeypatch.setenv("FRED_API_KEY", "secreta123")
    s = fred._download("X", "2024-01-01")
    assert calls == ["api"] and s.iloc[0] == 1.5 and np.isnan(s.iloc[1])

    calls.clear()
    fail = True
    with caplog.at_level("WARNING", logger=fred.log.name):
        s = fred._download("X", "2024-01-01")
    assert calls == ["api", "csv"] and s.iloc[0] == 1.5 and np.isnan(s.iloc[1])
    assert "secreta123" not in caplog.text and "CSV público" in caplog.text

    calls.clear()
    monkeypatch.delenv("FRED_API_KEY")
    fred._download("X", "2024-01-01")
    assert calls == ["csv"]


def test_accumulation_rule_buys_when_pool_reaches_a_title():
    """Regla de §36 con un caso calculable a mano: 100 pesos por quincena, mitad deuda y mitad un título de 250 pesos
    sin comisión. El saldo reúne 250 pesos en la quinta quincena, compra un título y conserva 50 al final."""
    from stockcast import plazos as P
    k = 6                                           # 3 meses
    prices = np.ones((k + 1, 2))
    titles = np.zeros((k + 1, 2))
    titles[:, 1] = 250.0
    udi = np.ones(k + 1)
    w = np.array([0.5, 0.5])
    kw = dict(amount=100.0, titles=titles, udi_today=1.0, trader=(1,), isr=0.0, commission=0.0, first=0.0,
              min_order=0.0)
    acc = P.simulate(prices, udi, 3, w, accumulate=True, **kw)
    assert acc["real"][0] == pytest.approx(0.0)                         # 300 deuda + 250 título + 50 saldo = 600
    assert acc["deviation"][0] == pytest.approx(350 / 600 - 0.5)        # el saldo cuenta como efectivo
    assert acc["saldo_final"][0] == pytest.approx(50 / 600)
    cur = P.simulate(prices, udi, 3, w, **kw)
    assert cur["deviation"][0] == pytest.approx(0.5)                     # sin acumulación nunca alcanza el título
    with pytest.raises(ValueError):
        P.simulate(prices, udi, 3, w, accumulate=True, **{**kw, "first": 3000.0})


def test_platform_costs_and_new_fees_in_simulation():
    """§38: costos de la plataforma configurable. Casos calculables a mano con precio constante de 1 (sin ganancia ni
    ISR): toda la aportación a renta variable, títulos de 10 o 30 pesos, 100 pesos por quincena durante 3 meses."""
    from stockcast import plazos as P
    ex = P.platform_costs(P.PLATFORM_EXAMPLE)
    assert ex["commission"] == pytest.approx(P.GBM_COMMISSION) and ex["min_fee"] == 0 and not ex["fractions"]
    assert P.platform_costs({**P.PLATFORM_EXAMPLE, "iva_incluido": True, "comision_minima": 5.0})["min_fee"] == 5.0
    assert P.platform_costs({**P.PLATFORM_EXAMPLE, "comision_minima": 5.0})["min_fee"] == pytest.approx(5.8)
    k = 6
    prices, udi, w = np.ones((k + 1, 2)), np.ones(k + 1), np.array([0.0, 1.0])

    def run(title, **kw):
        titles = np.zeros((k + 1, 2))
        titles[:, 1] = title
        base = dict(amount=100.0, titles=titles, udi_today=1.0, trader=(1,), isr=0.0, commission=0.0, first=0.0,
                    min_order=0.0)
        return P.simulate(prices, udi, 3, w, **{**base, **kw})
    # comisión mínima de 5: 9 títulos (90) + 5 de comisión por quincena, 5 a CETES; venta final con mínimo de 5
    assert run(10.0, min_fee=5.0)["real"][0] == pytest.approx((6 * 90 - 5 + 6 * 5) / 600 - 1)
    # cuota mensual de 10 desde que hay posición (quincenas 3 y 5): 580 invertidos de 600
    assert run(10.0, monthly_fee=10.0)["real"][0] == pytest.approx(580 / 600 - 1)
    # títulos de 30: completos dejan 60 en CETES (desviación 10%); con fracciones, ninguna desviación
    assert run(30.0)["deviation"][0] == pytest.approx(0.1)
    assert run(30.0, fractions=True)["deviation"][0] == pytest.approx(0.0)
    # sin costos nuevos, el resultado es idéntico al de la simulación anterior; la cuota fija equivale a la custodia
    rng = np.random.default_rng(0)
    px = np.cumprod(1 + rng.normal(0.003, 0.02, (60, 5)), axis=0)
    tt = np.zeros((60, 5))
    tt[:, 3:] = px[:, 3:] * 50
    kw = dict(amount=1_000.0, titles=tt, udi_today=1.0, trader=(3, 4))
    u = np.linspace(1, 1.2, 60)
    a = P.simulate(px, u, 12, P.direct_weights(12, 0.5), **kw)
    b = P.simulate(px, u, 12, P.direct_weights(12, 0.5), min_fee=0.0, monthly_fee=0.0, fractions=False, **kw)
    assert np.array_equal(a["real"], b["real"])
    c = P.simulate(px, u, 12, P.direct_weights(12, 0.5), custody=True, **kw)
    d = P.simulate(px, u, 12, P.direct_weights(12, 0.5), monthly_fee=P.CUSTODY, **kw)
    assert np.array_equal(c["real"], d["real"])
    with pytest.raises(ValueError):
        run(10.0, accumulate=True, min_fee=5.0)


def test_whole_titles_with_minimum_fee_and_fractions():
    from stockcast import plazos as P
    unit = np.array([10.0, 30.0])
    r = P.whole_titles(np.array([0.0, 100.0]), unit, np.array([0.0, 0.01]), np.array([0.0, 5.0]))
    assert list(r["titulos"]) == [0, 3] and r["comision"][1] == pytest.approx(5.0)   # mínimo > 1% de 90
    assert r["sin_invertir"] == pytest.approx(5.0)
    f = P.whole_titles(np.array([0.0, 100.0]), unit, np.array([0.0, 0.01]), np.array([0.0, 5.0]),
                       np.array([False, True]))
    assert f["titulos"][1] == pytest.approx(95 / 30) and f["sin_invertir"] == pytest.approx(0.0)


def test_plan_quincena_with_platform_minimums_and_first_purchase():
    from stockcast import plazos as P
    w = P.direct_weights(60, 0.5)
    b = {"aportacion": 300.0, "tenencias": np.zeros(5), "pesos": w, "trader": P.DIRECT_TRADER, "usa_trader": False,
         "sin_minimo": P.DIRECT_TRADER, "minimos": {3: 200.0, 4: 200.0}}
    out = P.plan_quincena([b])
    assert out["compras"][0][3:].sum() == 0 and out["compras"][0].sum() == pytest.approx(300.0)   # 75 < 200: a CETES
    out = P.plan_quincena([{**b, "minimos": None, "usa_trader": True}], first=5_000.0, platform="Plataforma X",
                          reserve_place="CETES (Cetesdirecto)")
    assert out["a_reserva"] == pytest.approx(150.0) and "Plataforma X" in out["nota"] and "CETES" in out["nota"]


def test_recommend_platform_live_choice():
    """§38: elección de Kataoka con los costos capturados; con una comisión mínima mayor que cualquier compra no se
    adquiere renta variable y la elección es 0%."""
    from stockcast import plazos as P
    rng = np.random.default_rng(1)
    n = 24 * 12
    px = np.cumprod(1 + rng.normal(0.002, 0.01, (n, 5)), axis=0)
    titles = np.zeros((n, 5))
    titles[:, 3:] = 50.0
    S = {"px": {h: px for h in P.HORIZONS}, "udi": np.linspace(1, 1.5, n), "today": 1.5, "years": n / 24,
         "titles": titles}
    pf = {**P.PLATFORM_EXAMPLE, "nombre": "Plataforma X"}
    r = P.recommend_platform(S, 24, 1_000.0, pf)
    rows = []
    for e in P.EQUITY_SHARES:
        sim = P.simulate(px, S["udi"], 24, P.direct_weights(24, e), amount=1_000.0, titles=titles, udi_today=1.5,
                         trader=P.DIRECT_TRADER, custody=False, **P.platform_costs(pf))
        rows.append({"acciones": e, **P.summarize(sim, 24, S["years"])})
    assert r["eleccion"]["acciones"] == P.kataoka(rows)["acciones"]
    assert r["instrumentos"][3:] == ["NAFTRAC (Plataforma X)", "IVVPESO (Plataforma X)"] and r["opcion"] == "C"
    assert P.recommend_platform(S, 24, 1_000.0, pf, debt_only=True)["eleccion"]["acciones"] == 0.0
    costly = P.recommend_platform(S, 24, 1_000.0, {**pf, "comision_minima": 10_000.0})
    assert costly["eleccion"]["acciones"] == 0.0 and costly["vehiculo"] is None


def test_cartera_file_round_trip_and_validation():
    """Archivo de «Mi cartera»: lo guardado se restablece igual; valores fuera de rango, archivos ajenos y CSV
    anteriores se manejan sin error."""
    import json
    from stockcast import plazos as P
    pf = {**P.PLATFORM_EXAMPLE, "nombre": "Plataforma X", "comision_minima": 5.0, "fracciones": True}
    metas = {"corto": {"horizonte": 12, "porcentaje": 20.0}, "mediano": {"horizonte": 36, "porcentaje": 30.0},
             "largo": {"horizonte": 60, "porcentaje": 50.0}}
    hold = [{"Meta": "Largo plazo", "Instrumento": "NAFTRAC (Plataforma X)", "Monto actual": 1_200.0},
            {"Meta": "Largo plazo", "Instrumento": "CETES a 364 días (Cetesdirecto)", "Monto actual": 800.0},
            {"Meta": "Reserva común", "Instrumento": "Reserva para la primera compra en Plataforma X",
             "Monto actual": 300.0}]
    raw = json.dumps(P.cartera_file(2_500.0, "C", metas, pf, hold, "2026-12-22T20:00:00")).encode("utf-8")
    state, got, notes = P.parse_cartera(raw, "mi_cartera.json", ["C", "D"])
    assert notes == [] and state["meta_total"] == 2_500.0 and state["meta_opt"] == "C"
    assert state["meta_h_largo"] == 60 and state["meta_s_corto"] == 20.0
    assert state["pf_nombre"] == "Plataforma X" and state["pf_comision_minima"] == 5.0 and state["pf_fracciones"] is True
    # las tenencias se reconocen sin el nombre de la plataforma ni el plazo del CETE
    assert got == {("Largo plazo", "NAFTRAC"): 1_200.0, ("Largo plazo", "CETES"): 800.0,
                   ("Reserva común", "Reserva"): 300.0}
    assert P.instrument_family("CETES a 182 días (Cetesdirecto)") == "CETES"
    bad = json.loads(raw)
    bad["opcion"], bad["aportacion"], bad["metas"]["largo"]["horizonte"] = "A", 5.0, 7
    bad["plataforma"]["comision"] = 50.0
    state, _, notes = P.parse_cartera(json.dumps(bad).encode("utf-8"), "x.json", ["C", "D"])
    assert "meta_opt" not in state and "meta_total" not in state and "meta_h_largo" not in state
    assert "pf_comision" not in state and len(notes) == 1 and "fuera de rango" in notes[0]
    assert P.parse_cartera(b'{"otro": 1}', "x.json", ["C"])[2][0].startswith("El archivo no corresponde")
    csv = b"Meta,Instrumento,Monto actual\nCorto plazo,CETES a 364 d\xc3\xadas (Cetesdirecto),500\nCorto plazo,X,abc\n"
    state, got, notes = P.parse_cartera(csv, "registro.csv", ["C"])
    assert state == {} and got == {("Corto plazo", "CETES"): 500.0} and "1 tenencia sin" in notes[0]


def test_simulate_dollar_block_spread_and_tax():
    """E34 (§39): dólares con diferencial (mitad en cada compra y en la venta) e ISR sobre la ganancia, sin crédito
    por pérdida; caso calculable a mano con dos quincenas."""
    from stockcast import plazos as P
    udi = np.ones(3)
    w = np.array([0.5, 0.0, 0.5])

    def run(end, c=0.0, tau=0.0, fx=(2,)):
        px = np.array([[1.0, 1.0, 10.0], [1.0, 1.0, 10.0], [1.0, 1.0, end]])
        return P.simulate(px, udi, 1, w, trader=(1,), commission=0.0, isr=0.0, fx=fx, fx_cost=c,
                          fx_tax=tau)["real"][0]

    assert run(12.0) == pytest.approx(0.1)
    assert run(12.0) == pytest.approx(run(12.0, fx=()))          # sin costos: igual que un bloque ordinario
    c, tau = 0.01, 0.35
    v = 1.2 * (1 - c) * (1 + 0.25 * c) * (1 - c)                  # venta: unidades × 12 × (1 − c)
    basis = 1 + 0.25 * c
    final = (1 - 0.25 * c) + v - tau * max(v - basis, 0.0)
    assert run(12.0, c, tau) == pytest.approx(final / 2 - 1)
    v_loss = 0.8 * (1 - c) * (1 + 0.25 * c) * (1 - c)             # pérdida: sin ISR ni crédito
    assert run(8.0, c, tau) == pytest.approx(((1 - 0.25 * c) + v_loss) / 2 - 1)
    assert run(8.0, c, tau) == pytest.approx(run(8.0, c, 0.0))
    with pytest.raises(ValueError):
        run(12.0, fx=(1,))


def test_usd_weights_sum_to_one():
    from stockcast import plazos as P
    for h in (12, 36):
        w = P.usd_weights(h, 0.3, 0.2)
        assert w.sum() == pytest.approx(1.0)
        assert w[P.USD_IDX[0]] == pytest.approx(0.2)
        assert w[list(P.DIRECT_TRADER)].sum() == pytest.approx(0.3)


def test_e35_block_bootstrap_and_zero_real_drift():
    """E35 (§41): valor p del remuestreo por bloques en casos extremos y ajuste del rendimiento real a cero."""
    from stockcast import research as R
    rng = np.random.default_rng(1)
    b = rng.normal(0, 0.02, 200)
    assert R._block_boot_p(b + 0.05, b, 20, B=2000) == pytest.approx(1 / 2001)
    assert R._block_boot_p(b, b, 20, B=2000) == pytest.approx(1.0)
    idx = pd.bdate_range("2010-01-01", periods=500)
    udi = pd.Series(np.linspace(4.0, 5.0, 500), index=idx)
    gold = pd.Series(np.exp(np.linspace(0, 0.8, 500)), index=idx)
    z = R._zero_real_drift(gold, udi)
    assert (z.iloc[-1] / udi.iloc[-1]) / (z.iloc[0] / udi.iloc[0]) == pytest.approx(1.0)


def test_simulate_trend_sell_and_equivalence():
    """E36a (§43): con señal negativa se vende la renta variable (ISR sobre la ganancia) y el importe pasa a CETES;
    con la señal siempre positiva, la simulación coincide con la compra continua de `simulate`."""
    from stockcast import plazos as P
    px = np.array([[1.0, 10.0], [1.0, 12.0], [1.0, 15.0]])
    udi = np.ones(3)
    w = np.array([0.5, 0.5])
    on = np.ones((3, 2), bool)
    off = on.copy()
    off[1, 1] = False
    r_off = P.simulate_trend(px, udi, 1, w, off, 1.0, 1.0, (1,), commission=0.0, isr=0.1)["real"][0]
    r_on = P.simulate_trend(px, udi, 1, w, on, 1.0, 1.0, (1,), commission=0.0, isr=0.1)["real"][0]
    assert r_off == pytest.approx(2.09 / 2 - 1)
    assert r_on == pytest.approx(2.32625 / 2 - 1)
    ref = P.simulate(px, udi, 1, w, trader=(1,), commission=0.003, isr=0.1, discrete=False)["real"][0]
    assert P.simulate_trend(px, udi, 1, w, on, 1.0, 1.0, (1,), commission=0.003, isr=0.1)["real"][0] == \
        pytest.approx(ref)


def test_trend_signal_uses_closed_months_only():
    from stockcast import plazos as P
    idx = pd.bdate_range("2020-01-01", "2021-06-30")
    level = pd.Series(np.r_[np.linspace(100, 150, 260), np.linspace(150, 80, len(idx) - 260)], index=idx)
    q = pd.DatetimeIndex(["2020-06-01", "2021-03-01", "2021-03-31"])
    sig = P.trend_signal(level, q)
    assert sig[0]                       # menos de 10 meses de historia: positiva
    assert not sig[1]                   # caída sostenida: cierre de febrero bajo el promedio
    m = level.resample("ME").last()
    assert sig[2] == bool(m.loc["2021-02"].iloc[0] >= m.loc[:"2021-02"].tail(10).mean())


def test_parallel_children_keep_openmp_out_of_parent(monkeypatch):
    """in_child y map_tasks con una sola tarea se ejecutan en otro proceso (LightGBM, FAQ 11); los errores se propagan."""
    import os
    from stockcast import parallel
    monkeypatch.setenv("STOCKCAST_WORKERS", "4")
    seen = []
    parallel.in_child(lambda: seen.append(1))      # la lista del hijo no es la del proceso principal
    assert seen == []
    assert parallel.map_tasks(lambda t: os.getpid(), [0])[0] != os.getpid()
    with pytest.raises(ZeroDivisionError):
        parallel.in_child(lambda: 1 / 0)
    monkeypatch.setenv("STOCKCAST_WORKERS", "1")   # secuencial: en el mismo proceso
    assert parallel.map_tasks(lambda t: os.getpid(), [0, 1]) == [os.getpid()] * 2


def test_e37_sector_neutral_ranks_within_sector():
    from stockcast import research as R
    idx = pd.MultiIndex.from_product([pd.to_datetime(["2024-01-02", "2024-01-03"]), ["A", "B", "C", "D"]],
                                     names=["date", "ticker"])
    q5 = np.array([0.05, 0.03, -0.01, -0.03, 0.01, 0.02, 0.00, 0.04])
    pred = pd.DataFrame({"q0.1": q5 - 0.02, "q0.5": q5, "q0.9": q5 + 0.02}, index=idx)
    out = R._sector_neutral(pred, {"A": "S1", "B": "S1", "C": "S2", "D": "S2"})
    med = out["q0.5"].groupby([out.index.get_level_values("date"), out.index.map(lambda i: i[1] in "AB")]).median()
    assert np.allclose(med, 0)                                    # mediana cero en cada sector y fecha
    assert np.allclose(out["q0.9"] - out["q0.1"], 0.04)            # el ancho del intervalo se conserva
    d1 = out.xs(pd.Timestamp("2024-01-02"), level="date")["q0.5"]
    assert d1["A"] > d1["B"] and d1["C"] > d1["D"]               # el orden dentro de cada sector se conserva
    assert np.isclose(d1["A"], d1["C"])                          # entre sectores sólo cuenta la posición relativa
    assert R._sector_neutral(pred, {}).loc[:, "q0.5"].groupby(level="date").median().abs().max() < 1e-12


def test_ficha_number_verifier_and_score():
    """E38 (§47): una cifra que no está en la ficha hace incorrecta la respuesta; el redondeo a menos decimales se admite."""
    from stockcast import ficha
    c = {"ticker": "X", "secciones": [{"n": 1, "titulo": "Precio y riesgo", "fuente": "f",
                                       "lineas": ["Rendimiento: 12 meses 34.4%.", "Caída máxima de 12 meses: −16.8%."]}],
         "datos": {"sec_precio": 1, "rend_12m": 0.344, "caida_12m": -0.168, "pronosticos": []}}
    ft = ficha.text(c)
    assert ficha.unverified("Subió 34.4% [1]", ft) == []
    assert ficha.unverified("Subió 34% [1]", ft) == []
    assert ficha.unverified("Subió 35.0% [1]", ft) == [35.0]
    assert ficha.score(c, "rend_12m", "El rendimiento fue de 34.4% [1].")["correcta"]
    assert not ficha.score(c, "rend_12m", "El rendimiento fue de 34.4% y llegará a 50% [1].")["correcta"]
    assert ficha.score(c, "caida_12m", "La caída máxima fue de −16.8% [1].")["cita_correcta"]
    assert ficha.route("¿lo compro?") == "comprar" and ficha.route("cuanta lana necesito") == "compra"


def test_glossary_one_fragment_per_term():
    """E39 (§49): cada término del glosario es un fragmento propio de la búsqueda."""
    from stockcast import assistant
    g = assistant._glossary()
    assert len(g) >= 20 and any(f["fuente"] == "GLOSARIO · ETF" for f in g)
    assert all(f["encabezado"] and f["texto"] for f in g)


def test_equity_names_follow_definition():
    from stockcast import plazos
    assert plazos.equity_names() == "NAFTRAC e IVVPESO"
    assert all(plazos.EQUITY_NAME[b] in plazos.VEHICLE[b] for b in plazos.TRADER)


def test_assistant_data_formats():
    from stockcast import assistant, datos_asistente as D
    assert [D.plazo(h) for h in (1, 6, 12, 18, 24, 60)] == ["1 mes", "6 meses", "1 año", "año y medio", "2 años",
                                                             "5 años"]
    assert D._signed(-0.035) == ["−3.5%"] and D._signed(0.089) == ["8.9%"] and D._share(0.5) == ["50%"]
    assert "100% en cetes" in D._share(0.0)
    assert "DATOS" in assistant.SYSTEM_DATOS and assistant.normalize("portafolio") == "cartera"


def test_e41_instrument_detection(monkeypatch):
    """E41 (§57): clave exacta o inicio único de 4 letras o más; fuera las palabras vacías y los términos del glosario."""
    from stockcast import assistant as A
    monkeypatch.setattr(A, "_KEYS", {"cemexcpo": "CEMEXCPO.MX", "bolsaa": "BOLSAA.MX", "danhos13": "DANHOS13.MX",
                                     "spy": "SPY", "gapb": "GAPB.MX", "peoles": "PE&OLES.MX", "ra": "RA.MX"})
    monkeypatch.setattr(A, "_glossary", lambda: [{"encabezado": "Bolsa de valores"}])
    assert A.mentioned("¿Cuánto ha subido cemex?") == ["CEMEXCPO.MX"]
    assert A.mentioned("y spy? y PE&OLES?") == ["SPY", "PE&OLES.MX"]
    assert A.mentioned("¿Qué es la bolsa?") == []
    assert A.mentioned("¿Cuánto dan los cetes?") == []
    assert A.mentioned("¿y gap?") == []
    assert A.mentioned("¿Debo comprar RA?") == ["RA.MX"] and A.mentioned("ra ra") == []


def test_e41_instructions_and_sections():
    from stockcast import assistant as A
    assert A.SYSTEM_DATOS_F != A.SYSTEM_DATOS
    for part in ("la primera oración da el número", "«DATOS · Ficha de …»", "no respondas que no hay respaldo"):
        assert part in A.SYSTEM_DATOS_F and part not in A.SYSTEM_DATOS
    assert A.ASSISTANT_RE.search("55. E40 · Asistente general") and A.ASSISTANT_RE.search("21. Resultados de A1 · X")
    assert not A.ASSISTANT_RE.search("45. E37 · Variables")


def test_saved_answers_reuse(monkeypatch, tmp_path):
    """La misma consulta al modelo se responde una vez; con otra conversación o datos distintos se consulta de nuevo."""
    from stockcast import assistant
    calls = []
    monkeypatch.setattr(assistant, "chat", lambda msgs, model=None, timeout=90: calls.append(1) or
                        {"texto": f"respuesta {len(calls)}", "segundos": 1.0, "entrada": 1, "salida": 1,
                         "unidades": 5.0})
    monkeypatch.setattr(assistant, "_MEMO", {})
    monkeypatch.setattr(assistant, "saved_answers", lambda: {})
    m1 = [{"role": "user", "content": "Fragmentos: precio 10\n\nPregunta: ¿qué es un ETF?"}]
    m2 = [{"role": "user", "content": "Fragmentos: precio 11\n\nPregunta: ¿qué es un ETF?"}]
    a, b, c = (assistant.saved_chat(m, model="x") for m in (m1, m1, m2))
    assert (a["guardada"], b["guardada"], c["guardada"]) == (False, True, False)
    assert b["texto"] == a["texto"] and b["unidades"] == 0.0 and len(calls) == 2
    key = assistant.answer_key(m2, "x")
    monkeypatch.setattr(assistant, "_MEMO", {})
    monkeypatch.setattr(assistant, "saved_answers", lambda: {key: {"pregunta": "q", "texto": "publicada"}})
    assert assistant.saved_chat(m2, model="x")["texto"] == "publicada" and len(calls) == 2
