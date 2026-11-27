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
