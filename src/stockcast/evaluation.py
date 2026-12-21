"""Validación walk-forward, métricas fuera de muestra y simulación de carteras.

- Walk-forward con *purga*: entre la última fecha de estimación y la primera de prueba se dejan h días, de modo
  que la variable dependiente y_h de la estimación no se traslape con el periodo de prueba.
- Toda especificación se contrasta con la caminata aleatoria (retorno esperado nulo).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from stockcast.models import make_model
from stockcast.simplified import session_counts


def walk_forward_splits(dates: pd.DatetimeIndex, n_splits: int, horizon: int, test_frac: float = 0.4):
    dates = pd.DatetimeIndex(sorted(dates.unique()))
    test_len = int(len(dates) * test_frac) // n_splits
    first_test = len(dates) - test_len * n_splits
    for k in range(n_splits):
        a = first_test + k * test_len
        b = a + test_len if k < n_splits - 1 else len(dates)
        train_end = dates[a - horizon - 1]
        yield train_end, dates[a], dates[b - 1]


def oos_predictions(panel: pd.DataFrame, features: list[str], horizon: int, engine: str,
                    quantiles: list[float], params: dict, n_splits: int) -> pd.DataFrame:
    """Pronósticos fuera de muestra concatenados de todos los bloques."""
    from stockcast import config
    target = f"y_{horizon}"
    dates = panel.index.get_level_values("date")
    out = []
    # purga: la variable dependiente abarca de t + lag a t + lag + h
    gap = horizon + int(config.load().get("execution_lag", 0))
    for train_end, test_start, test_end in walk_forward_splits(dates, n_splits, gap):
        train = panel[(dates <= train_end)].dropna(subset=[target])
        # contexto previo (las variables sólo usan el pasado; se conserva la interfaz por fecha)
        ctx = panel[(dates > test_start - pd.Timedelta(days=200)) & (dates <= test_end)]
        model = make_model(engine, quantiles, params).fit(train[features], train[target], horizon)
        pred = model.predict(ctx[features])
        test_mask = ctx.index.get_level_values("date") >= test_start
        pred = pred[test_mask].join(ctx.loc[test_mask, [target]].rename(columns={target: "y"}))
        out.append(pred.assign(fold=str(test_start.date())))
    return pd.concat(out).dropna(subset=["y"])


def metrics(pred: pd.DataFrame, quantiles: list[float]) -> dict:
    lo, med, hi = (f"q{q}" for q in (min(quantiles), 0.5, max(quantiles)))
    p = pred.dropna(subset=[med])
    err = p["y"] - p[med]
    nz = p["y"] != 0
    ic = p.groupby(level="date").apply(
        lambda g: g[med].corr(g["y"], method="spearman") if len(g) > 2 and g[med].nunique() > 1 else np.nan)
    return {
        "n": int(len(p)),
        "mae": float(err.abs().mean()),
        "mae_naive": float(p["y"].abs().mean()),           # caminata aleatoria: pronóstico nulo
        "skill_vs_naive": float(1 - err.abs().mean() / p["y"].abs().mean()),
        # acierto direccional (NaN si la especificación no toma postura, p. ej., naive)
        "hit_rate": float((np.sign(p.loc[nz, med]) == np.sign(p.loc[nz, "y"])).mean())
        if (p[med] != 0).any() else np.nan,
        # referencia: en un periodo alcista, la regla "siempre sube" acierta más del 50%
        "hit_always_up": float((p.loc[nz, "y"] > 0).mean()),
        "ic": float(ic.mean()),
        "ic_ir": float(ic.mean() / ic.std()) if ic.std() > 0 else np.nan,
        "coverage": float(((p["y"] >= p[lo]) & (p["y"] <= p[hi])).mean()),
        **_prob_calibration(p, quantiles),
        "coverage_target": max(quantiles) - min(quantiles),
    }


def _prob_calibration(p: pd.DataFrame, quantiles: list[float]) -> dict:
    """Calibración de P(sube): puntaje de Brier frente a la frecuencia histórica de alzas, y frecuencia observada
    de alzas entre los casos con P(sube) ≥ 0.65 o ≤ 0.35."""
    from stockcast.signals import prob_up_vec
    pu = prob_up_vec(p[[f"q{q}" for q in quantiles]].to_numpy(), quantiles)
    up = (p["y"] > 0).to_numpy().astype(float)
    base = up.mean()
    hi, lo = pu >= 0.65, pu <= 0.35
    return {
        "brier": float(np.mean((pu - up) ** 2)),
        "brier_base": float(np.mean((base - up) ** 2)),
        "n_confident_up": int(hi.sum()), "up_rate_when_confident_up": float(up[hi].mean()) if hi.any() else np.nan,
        "n_confident_down": int(lo.sum()), "up_rate_when_confident_down": float(up[lo].mean()) if lo.any() else np.nan,
    }


def conformal_scale(pred: pd.DataFrame, quantiles: list[float]) -> float:
    """Factor k que ajusta la amplitud del intervalo hasta la cobertura nominal.

    Versión simplificada de la regresión cuantil conformal (Romano, Patterson y Candès, 2019): intervalo
    calibrado = mediana ± k·(distancia al cuantil), con k estimado sobre residuos fuera de muestra.
    """
    lo, med, hi = (f"q{q}" for q in (min(quantiles), 0.5, max(quantiles)))
    p = pred.dropna(subset=[lo, med, hi])
    target = max(quantiles) - min(quantiles)
    for k in np.arange(0.5, 4.01, 0.05):
        inside = (p["y"] >= p[med] - k * (p[med] - p[lo])) & (p["y"] <= p[med] + k * (p[hi] - p[med]))
        if inside.mean() >= target:
            return float(round(k, 2))
    return 4.0


def _turnover(prev: pd.Series, new: pd.Series) -> float:
    """Rotación del periodo = Σ|w_t − w_{t−1}| (compras y ventas), con los pesos de la cartera agregada.

    Los costos se aplican sólo a la fracción efectivamente negociada: una emisora que permanece en la cartera no
    se vende ni se recompra (Novy-Marx y Velikov, 2016). Se omite la deriva de los pesos por variación de
    precios (aproximación estándar)."""
    return float(prev.sub(new, fill_value=0).abs().sum())


def backtest(pred: pd.DataFrame, horizon: int, top_k: int, cost_bps: float,
             benchmark: pd.Series | None = None, borrow_bps_annual: float = 50.0,
             y_step: pd.Series | None = None, step: int = 5, band: int | None = None) -> pd.DataFrame:
    """Rebalanceo cada `horizon` días según la mediana pronosticada del retorno.

    Con `y_step` (retorno a `step` días por emisora) y horizon > step, se emplean carteras traslapadas
    (Jegadeesh y Titman, 1993): véase `backtest_overlapping`.

    - estrategia: cartera larga en las top_k emisoras.
    - long_short: larga en top_k y corta en bottom_k (neutral al mercado), neta de costos de ambas patas y del
      préstamo de valores.
    - equiponderado / benchmark: referencias pasivas.
    """
    if band is not None and y_step is not None:
        return backtest_band(pred, top_k, band, cost_bps, y_step, borrow_bps_annual, step)
    if y_step is not None and horizon > step:
        return backtest_overlapping(pred, horizon, top_k, cost_bps, y_step, step, borrow_bps_annual)
    med = "q0.5"
    # sólo fechas con suficientes emisoras (excluye fines de semana en que sólo cotizan criptoactivos)
    counts = session_counts(pred.assign(_n=1.0)["_n"].unstack("ticker"))   # sin feriados con sólo deuda
    dates = list(counts[counts >= 2 * top_k].index)[::horizon]
    borrow = borrow_bps_annual / 1e4 * horizon / 252
    c = cost_bps / 1e4
    w_l = w_s = pd.Series(dtype=float)
    rows = []
    for d in dates:
        g = pred.xs(d, level="date")
        if len(g) < 2 * top_k:
            continue
        ranked = g.sort_values(med)
        longs, shorts = ranked.tail(top_k), ranked.head(top_k)
        r_long = np.expm1(longs["y"]).mean()
        r_short = np.expm1(shorts["y"]).mean()
        nl, ns = pd.Series(1 / top_k, index=longs.index), pd.Series(1 / top_k, index=shorts.index)
        t_l, t_s = _turnover(w_l, nl), _turnover(w_s, ns)
        w_l, w_s = nl, ns
        rows.append({"date": d,
                     "estrategia": r_long - t_l * c,
                     "long_short": 0.5 * (r_long - r_short) - 0.5 * (t_l + t_s) * c - 0.5 * borrow,
                     "rotacion": 0.5 * (t_l + t_s), "costo_ls": 0.5 * (t_l + t_s) * c,
                     "equiponderado": np.expm1(g["y"]).mean(),
                     "picks": ", ".join(longs.index[::-1]), "shorts": ", ".join(shorts.index)})
    bt = pd.DataFrame(rows).set_index("date") if rows else pd.DataFrame()
    if bt.empty:
        return bt
    if benchmark is not None:
        b = benchmark.sort_index()
        fwd = b.shift(-horizon) / b - 1
        bt["benchmark"] = fwd.reindex(bt.index, method="ffill").fillna(0).to_numpy()
    for col in STRATS:
        if col in bt:
            bt[f"{col}_equity"] = (1 + bt[col]).cumprod()
    bt.attrs["periods_per_year"] = 252 / horizon
    return bt


def backtest_overlapping(pred: pd.DataFrame, horizon: int, top_k: int, cost_bps: float,
                         y_step: pd.Series, step: int = 5, borrow_bps_annual: float = 50.0) -> pd.DataFrame:
    """Carteras traslapadas (Jegadeesh y Titman, 1993).

    Cada `step` días se forma una cartera (top_k larga, bottom_k corta) que se mantiene n = horizon // step
    periodos. El rendimiento de cada periodo promedia las n carteras vigentes, medido con el retorno a `step`
    días; los costos se aplican sobre la rotación neta de la cartera agregada. Se obtiene una serie de
    frecuencia `step` (≈ semanal) en lugar de una observación cada `horizon` días: ~n veces más observaciones
    para estimar el Sharpe.
    """
    from collections import deque

    med = "q0.5"
    counts = session_counts(pred.assign(_n=1.0)["_n"].unstack("ticker"))   # sin feriados con sólo deuda
    dates = list(counts[counts >= 2 * top_k].index)[::step]
    n = max(horizon // step, 1)
    ys = y_step.dropna()
    ys_dates = set(ys.index.get_level_values("date"))
    live: deque = deque(maxlen=n)
    borrow = borrow_bps_annual / 1e4 * step / 252
    c = cost_bps / 1e4
    w_l = w_s = pd.Series(dtype=float)

    def weights(legs):  # peso agregado de las carteras vigentes (cada una, 1/n del capital)
        return pd.Series(np.concatenate(legs), dtype=object).value_counts().astype(float) / (len(legs) * top_k)

    rows = []
    for d in dates:
        g = pred.xs(d, level="date")
        ranked = g.sort_values(med)
        live.append((list(ranked.index[-top_k:]), list(ranked.index[:top_k])))
        # rebalanceo en cada fecha de formación, con o sin retorno observable ese día
        nl, ns = weights([L for L, _ in live]), weights([S for _, S in live])
        t_l, t_s = _turnover(w_l, nl), _turnover(w_s, ns)
        w_l, w_s = nl, ns
        if d not in ys_dates:
            continue
        yd = np.expm1(ys.xs(d, level="date"))
        r_l = np.nanmean([yd.reindex(L).mean() for L, _ in live])
        r_s = np.nanmean([yd.reindex(S).mean() for _, S in live])
        rows.append({"date": d, "estrategia": r_l - t_l * c,
                     "long_short": 0.5 * (r_l - r_s) - 0.5 * (t_l + t_s) * c - 0.5 * borrow,
                     "rotacion": 0.5 * (t_l + t_s), "costo_ls": 0.5 * (t_l + t_s) * c,
                     "equiponderado": yd.reindex(g.index).mean(),
                     "picks": ", ".join(live[-1][0][::-1]), "shorts": ", ".join(live[-1][1])})
    bt = pd.DataFrame(rows).set_index("date") if rows else pd.DataFrame()
    for col in STRATS:
        if col in bt:
            bt[f"{col}_equity"] = (1 + bt[col]).cumprod()
    bt.attrs["periods_per_year"] = 252 / step
    return bt


def _band_core(S: np.ndarray, R: np.ndarray, top_k: int, band: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Núcleo de la cartera con banda: devuelve, por periodo, el diferencial bruto long-short, la rotación
    (mitad de la suma de cambios absolutos de peso de ambas patas) y el rendimiento bruto de la pata larga."""
    n, k = S.shape
    long_set: list[int] = []
    short_set: list[int] = []
    wl_prev, ws_prev = np.zeros(k), np.zeros(k)
    gross, turn, longr = np.full(n, np.nan), np.zeros(n), np.full(n, np.nan)
    for i in range(n):
        valid = np.flatnonzero(~np.isnan(S[i]))
        if len(valid) < 2 * top_k:
            continue
        order = valid[np.argsort(-S[i, valid], kind="stable")]          # mejor primero
        pos = np.empty(k, dtype=int)
        pos[:] = -1
        pos[order] = np.arange(len(order))
        keep_l = [j for j in long_set if pos[j] >= 0 and pos[j] < top_k + band]
        keep_s = [j for j in short_set if pos[j] >= 0 and pos[j] >= len(order) - top_k - band]
        long_set = keep_l + [j for j in order if j not in keep_l][:top_k - len(keep_l)]
        short_set = keep_s + [j for j in order[::-1] if j not in keep_s][:top_k - len(keep_s)]
        wl, ws = np.zeros(k), np.zeros(k)
        wl[long_set] = 1 / top_k
        ws[short_set] = 1 / top_k
        turn[i] = 0.5 * (np.abs(wl - wl_prev).sum() + np.abs(ws - ws_prev).sum())
        wl_prev, ws_prev = wl, ws
        rl, rs = np.nanmean(R[i, long_set]), np.nanmean(R[i, short_set])
        gross[i] = 0.5 * (rl - rs)
        longr[i] = rl
    return gross, turn, longr


def backtest_band(pred: pd.DataFrame, top_k: int, band: int, cost_bps: float, y_step: pd.Series,
                  borrow_bps_annual: float = 50.0, step: int = 5) -> pd.DataFrame:
    """Long-short con rebalanceo semanal y banda de no operación (Gârleanu y Pedersen, 2013, en versión de rangos).

    Una emisora entra a la pata larga si está entre las top_k y permanece mientras siga entre las top_k + band
    (simétrico en la pata corta). Reduce la rotación sin cambiar la señal: en el experimento E14 aumentó el Sharpe
    neto en los 9 casos evaluados (3 mercados × 3 horizontes)."""
    score = pred["q0.5"].unstack("ticker").sort_index()
    counts = session_counts(score)          # sin feriados con sólo deuda (simplified.session_counts)
    dates = list(counts[counts >= 2 * top_k].index)[::step]
    ret = np.expm1(y_step.dropna().unstack("ticker")).reindex(index=dates, columns=score.columns)
    S, R = score.reindex(dates).to_numpy(), ret.to_numpy()
    gross, turn, longr = _band_core(S, R, top_k, band)
    c = cost_bps / 1e4
    borrow = borrow_bps_annual / 1e4 * step / 252
    ew = np.nanmean(np.where(np.isnan(S), np.nan, R), axis=1)
    bt = pd.DataFrame({"estrategia": longr - turn * c, "long_short": gross - turn * c - 0.5 * borrow,
                       "rotacion": turn, "costo_ls": turn * c, "equiponderado": ew}, index=pd.Index(dates, name="date"))
    bt = bt[np.isfinite(bt["long_short"])]
    for col in ("estrategia", "long_short", "equiponderado"):
        bt[f"{col}_equity"] = (1 + bt[col]).cumprod()
    bt.attrs["periods_per_year"] = 252 / step
    return bt


def band_random_test(pred: pd.DataFrame, top_k: int, band: int, y_step: pd.Series, cost_per_period: float,
                     borrow_bps_annual: float, n_perm: int = 300, seed: int = 0, step: int = 5) -> dict:
    """Prueba de permutación de la cartera con banda: señales reasignadas al azar entre emisoras en cada fecha, misma
    construcción y el costo medio observado por periodo (sólo se contrasta la capacidad de selección)."""
    rng = np.random.default_rng(seed)
    score = pred["q0.5"].unstack("ticker").sort_index()
    counts = session_counts(score)          # sin feriados con sólo deuda (simplified.session_counts)
    dates = list(counts[counts >= 2 * top_k].index)[::step]
    R = np.expm1(y_step.dropna().unstack("ticker")).reindex(index=dates, columns=score.columns).to_numpy()
    S = score.reindex(dates).to_numpy()
    borrow = borrow_bps_annual / 1e4 * step / 252
    ppy = 252 / step

    def sr(g):
        x = g[np.isfinite(g)] - cost_per_period - 0.5 * borrow
        return float(x.mean() / x.std() * np.sqrt(ppy)) if len(x) > 2 and x.std() > 0 else 0.0

    real = sr(_band_core(S, R, top_k, band)[0])
    null = np.empty(n_perm)
    valid = ~np.isnan(S)
    for b in range(n_perm):
        keys = np.where(valid, rng.random(S.shape), np.inf)
        Sp = np.full_like(S, np.nan)
        for i in range(len(S)):
            v = np.flatnonzero(valid[i])
            Sp[i, v] = S[i, v[np.argsort(keys[i, v])]]
        null[b] = sr(_band_core(Sp, R, top_k, band)[0])
    return {"sharpe_ls": real, "sharpe_random_p95": float(np.percentile(null, 95)),
            "p_value_sharpe": float((np.sum(null >= real) + 1) / (n_perm + 1))}


STRATS = ("estrategia", "long_short", "equiponderado", "benchmark")


def band_of(top_k: int) -> int | None:
    """Banda de no operación configurada (backtest.construction = "banda"; ancho = band_factor × top_k)."""
    from stockcast import config
    bt = config.load().get("backtest", {})
    if bt.get("construction") != "banda":
        return None
    return max(1, int(round(float(bt.get("band_factor", 1.0)) * top_k)))


def summarize_backtest(bt: pd.DataFrame, horizon: int) -> dict:
    periods = bt.attrs.get("periods_per_year", 252 / horizon)
    out = {}
    for col in STRATS:
        if col not in bt:
            continue
        r = bt[col]
        eq = (1 + r).cumprod()
        out[col] = {
            "retorno_total": float(eq.iloc[-1] - 1),
            "cagr": float(eq.iloc[-1] ** (periods / len(r)) - 1),
            "sharpe": float(r.mean() / r.std() * np.sqrt(periods)) if r.std() > 0 else np.nan,
            "max_drawdown": float((eq / eq.cummax() - 1).min()),
        }
    return out


def _zrank(v: np.ndarray) -> np.ndarray:
    from scipy.stats import rankdata
    r = rankdata(v)
    sd = r.std()
    return (r - r.mean()) / sd if sd > 0 else np.zeros_like(r)


def random_test(pred: pd.DataFrame, horizon: int, top_k: int, cost_bps: float,
                n_perm: int = 300, seed: int = 0, y_step: pd.Series | None = None, step: int = 5,
                borrow_bps_annual: float = 50.0, cost_per_period: float | None = None) -> dict:
    """Contraste frente a la hipótesis nula de ordenamiento aleatorio.

    Prueba de permutación: en cada fecha se permutan los pronósticos entre emisoras (misma distribución de
    pronósticos, sin información de orden) y se recalculan el IC y el Sharpe long-short con la misma
    construcción de cartera que la simulación (traslapada si se proporciona `y_step`). p-valor = fracción de
    permutaciones que igualan o superan a la especificación evaluada. Incluye una prueba binomial del acierto
    direccional.

    Implementación vectorizada: las `n_perm` permutaciones se evalúan simultáneamente como una matriz (fila 0 =
    pronósticos observados), ~50 veces más rápido que un ciclo por permutación.
    """
    from scipy.stats import binomtest

    rng = np.random.default_rng(seed)
    p = pred.dropna(subset=["q0.5"])[["q0.5", "y"]]
    p = p[p.groupby(level="date")["q0.5"].transform("size") >= 2 * top_k]
    y = p["y"].to_numpy()
    s0 = p["q0.5"].to_numpy()
    groups = list(p.groupby(level="date").indices.values())
    overlapping = y_step is not None and horizon > step
    every = step if overlapping else horizon
    rebal_ids = set(range(0, len(groups), every))
    n_live = max(horizon // step, 1) if overlapping else 1
    # mismos costos que la simulación: rotación y préstamo de valores de la pata corta
    # `cost_per_period`: costo de rotación observado en la especificación evaluada (rotación neta), aplicado por
    # igual a todas las permutaciones para contrastar sólo la capacidad de selección. Sin él: rotación completa.
    trade = cost_per_period if cost_per_period is not None else 2 * cost_bps / 1e4 / n_live
    cost = trade + 0.5 * borrow_bps_annual / 1e4 * every / 252
    ppy = 252 / step if overlapping else 252 / horizon
    P = n_perm + 1

    if overlapping:
        tickers = p.index.get_level_values("ticker").to_numpy()
        rebal_dates = [p.index[groups[i][0]][0] for i in sorted(rebal_ids)]
        ymat = np.expm1(y_step.dropna()).unstack("ticker").reindex(index=rebal_dates)
        col = {t: i for i, t in enumerate(ymat.columns)}
        ymat_v = np.column_stack([ymat.to_numpy(), np.full(len(ymat), np.nan)])  # columna adicional = sin dato
        miss = ymat_v.shape[1] - 1
        R = len(rebal_dates)
        acc = {leg: (np.zeros((R, P)), np.zeros((R, P))) for leg in ("L", "S")}
    ls_cols = []
    ic_sum, ic_n = np.zeros(P), 0
    ri = -1
    for gi, g in enumerate(groups):
        m = len(g)
        perm = np.argsort(rng.random((P, m)), axis=1)
        perm[0] = np.arange(m)                                   # fila 0 = pronósticos observados
        zs, zy = _zrank(s0[g]), _zrank(y[g])
        if zs.any() and zy.any():
            ic_sum += (zs[perm] * zy).mean(axis=1)
            ic_n += 1
        if gi not in rebal_ids:
            continue
        ri += 1
        order0 = np.argsort(s0[g], kind="stable")
        is_top = np.isin(perm, order0[-top_k:])                  # posiciones largas de cada permutación
        is_bot = np.isin(perm, order0[:top_k])
        if not overlapping:
            ey = np.expm1(y[g])
            ls_cols.append(0.5 * ((is_top * ey).sum(1) - (is_bot * ey).sum(1)) / top_k - cost)
            continue
        codes = np.array([col.get(t, miss) for t in tickers[g]])
        for leg, mask in (("L", is_top), ("S", is_bot)):
            pos = np.argsort(~mask, axis=1, kind="stable")[:, :top_k]
            sel = codes[pos]                                    # P × top_k emisoras seleccionadas
            for j in range(n_live):                             # la cartera permanece n_live periodos
                t = ri + j
                if t >= R:
                    break
                v = np.nanmean(ymat_v[t][sel], axis=1)
                ok = np.isfinite(v)
                acc[leg][0][t, ok] += v[ok]
                acc[leg][1][t, ok] += 1
    if overlapping:
        with np.errstate(invalid="ignore", divide="ignore"):
            r_l = acc["L"][0] / acc["L"][1]
            r_s = acc["S"][0] / acc["S"][1]
        ls = 0.5 * (r_l - r_s) - cost
        ls = ls[np.isfinite(ls).all(axis=1)]
    else:
        ls = np.array(ls_cols)
    if len(ls) > 1:
        sd = ls.std(axis=0)
        sharpe = np.where(sd > 0, ls.mean(axis=0) / np.where(sd > 0, sd, 1) * np.sqrt(ppy), 0.0)
    else:
        sharpe = np.zeros(P)
    ic = ic_sum / ic_n if ic_n else np.full(P, np.nan)
    real_ic, real_sh = float(ic[0]), float(sharpe[0])
    perm_ic, perm_sh = ic[1:], sharpe[1:]
    nz = p["y"] != 0
    hits = int((np.sign(p.loc[nz, "q0.5"]) == np.sign(p.loc[nz, "y"])).sum())
    return {
        "ic": real_ic, "ic_random_p95": float(np.nanpercentile(perm_ic, 95)),
        "p_value_ic": float((np.sum(perm_ic >= real_ic) + 1) / (n_perm + 1)),
        "sharpe_ls": real_sh, "sharpe_random_p95": float(np.nanpercentile(perm_sh, 95)),
        "p_value_sharpe": float((np.sum(perm_sh >= real_sh) + 1) / (n_perm + 1)),
        "hit_rate": hits / int(nz.sum()),
        # H0: el acierto no supera al de la regla "siempre sube" (no al 50%, referencia sesgada)
        "p_value_hit": float(binomtest(hits, int(nz.sum()), max(0.5, float((p.loc[nz, "y"] > 0).mean())),
                                       alternative="greater").pvalue),
    }


# ---------------------------------------------------------------------------
# Corrección por pruebas múltiples
# ---------------------------------------------------------------------------

def _fold_ic(pred: pd.DataFrame) -> pd.Series:
    """IC promedio de cada bloque de validación."""
    def ic(g):
        d = g.groupby(level="date").apply(
            lambda x: x["q0.5"].corr(x["y"], method="spearman") if x["q0.5"].nunique() > 1 else np.nan)
        return d.mean()
    return pred.groupby("fold").apply(ic)


def nested_selection(oos_by_engine: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, list[dict], str]:
    """Selección anidada (*nested walk-forward*) de la especificación.

    En cada bloque k se elige la especificación con mayor IC promedio en los bloques anteriores y se emplean sus
    pronósticos del bloque k. El primer bloque carece de historia para la elección y se excluye. El resultado
    mide el desempeño del *procedimiento de selección*, libre del sesgo de selección ex post. Devuelve
    (pronósticos concatenados, elecciones por bloque, especificación elegida con todos los bloques).
    """
    scores = pd.DataFrame({e: _fold_ic(p) for e, p in oos_by_engine.items()}).sort_index()
    folds = list(scores.index)
    parts, choices = [], []
    for k in range(1, len(folds)):
        best = scores.iloc[:k].mean().idxmax()
        p = oos_by_engine[best]
        parts.append(p[p["fold"] == folds[k]])
        choices.append({"fold": folds[k], "engine": best})
    final = scores.mean().idxmax()
    return (pd.concat(parts) if parts else pd.DataFrame()), choices, final


def deflated_sharpe(returns: pd.Series, trial_sharpes: np.ndarray) -> float:
    """Deflated Sharpe Ratio (Bailey y López de Prado, 2014).

    Probabilidad de que el Sharpe verdadero sea positivo, corregida por la selección entre N pruebas.
    `returns`: retornos por periodo de la estrategia evaluada. `trial_sharpes`: Sharpe por periodo de todas las
    especificaciones evaluadas (incluida ésta). 0.95 = 95% de confianza tras la corrección.
    """
    from scipy.stats import kurtosis, norm, skew

    r = pd.Series(returns).dropna()
    t = len(r)
    if t < 5 or r.std() == 0:
        return np.nan
    sr = r.mean() / r.std()
    trials = np.asarray([x for x in trial_sharpes if np.isfinite(x)])
    n = max(len(trials), 1)
    euler = 0.5772156649
    sr0 = 0.0 if n == 1 else np.sqrt(trials.var(ddof=1)) * (
        (1 - euler) * norm.ppf(1 - 1 / n) + euler * norm.ppf(1 - 1 / (n * np.e)))
    g3, g4 = skew(r), kurtosis(r, fisher=False)
    denom = np.sqrt(max(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2, 1e-9))
    return float(norm.cdf((sr - sr0) * np.sqrt(t - 1) / denom))
