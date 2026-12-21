"""Diagnóstico de la señal: qué tan real, robusta y novedosa es la rentabilidad medida.

Estos análisis no buscan especificaciones nuevas (no suman pruebas a la familia); evalúan las ya registradas.

D1 · Atribución a factores. Regresión de la cartera long-short semanal sobre factores conocidos, con errores
     estándar de Newey y West (1987): en EE. UU., los cinco factores de Fama y French (2015) y momentum (Carhart,
     1997) de la biblioteca de Kenneth French; en todos los mercados, factores locales construidos con el mismo
     universo (momentum de 6 meses y baja volatilidad), que controlan por lo que la señal podría estar
     replicando.
D2 · Intervalo de confianza del Sharpe por bootstrap estacionario (Politis y Romano, 1994).
D3 · Pruebas de pruebas múltiples sobre la familia completa: SPA de Hansen (2005) y p-valores escalonados de
     Romano y Wolf (2005), con bootstrap estacionario.
D4 · Probabilidad de sobreajuste del backtest (PBO) por validación cruzada simétrica combinatoria (Bailey,
     Borwein, López de Prado y Zhu, 2017).
D5 · Desempeño por régimen: terciles del VIX y fase del ciclo monetario global (difusión de recortes y alzas).
D7 · Validación cruzada combinatoria purgada: distribución del Sharpe en 5 trayectorias fuera de muestra.
D6 · Costos por emisora: el costo fijo del mercado se reparte según la iliquidez relativa de cada emisora, medida con
     el diferencial estimado de Corwin y Schultz (2012) dividido entre su mediana en la fecha. El estimador no se
     usa en niveles: con datos diarios sobreestima el diferencial de emisoras líquidas (Abdi y Ranaldo, 2017);
     medido en este proyecto, da 43 pb para Apple, cuyo diferencial observado es de 1 a 2 pb.
"""
from __future__ import annotations

import io
import itertools
import json
import logging
import zipfile
from collections import deque

import numpy as np
import pandas as pd
import requests

from stockcast import config, pipeline

log = logging.getLogger(__name__)
PPY = 252 / 5
FRENCH = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/{name}_CSV.zip"


# ------------------------------------------------------------------ utilidades estadísticas
def sharpe(r: np.ndarray | pd.Series, ppy: float = PPY) -> float:
    r = np.asarray(r, dtype=float)
    r = r[np.isfinite(r)]
    return float(r.mean() / r.std(ddof=1) * np.sqrt(ppy)) if len(r) > 2 and r.std(ddof=1) > 0 else float("nan")


def stationary_bootstrap_idx(n: int, block: float, reps: int, rng: np.random.Generator) -> np.ndarray:
    """Índices del bootstrap estacionario (bloques de longitud geométrica con media `block`)."""
    idx = np.empty((reps, n), dtype=int)
    p = 1.0 / block
    start = rng.integers(0, n, size=reps)
    idx[:, 0] = start
    new = rng.random((reps, n)) < p
    jumps = rng.integers(0, n, size=(reps, n))
    for t in range(1, n):
        idx[:, t] = np.where(new[:, t], jumps[:, t], (idx[:, t - 1] + 1) % n)
    return idx


def newey_west_ols(y: np.ndarray, X: np.ndarray, lags: int) -> dict:
    """MCO con errores estándar robustos a heterocedasticidad y autocorrelación (Newey y West, 1987)."""
    X = np.column_stack([np.ones(len(y)), X])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ beta
    xu = X * u[:, None]
    S = xu.T @ xu
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        G = xu[L:].T @ xu[:-L]
        S += w * (G + G.T)
    XtX_inv = np.linalg.inv(X.T @ X)
    V = XtX_inv @ S @ XtX_inv
    se = np.sqrt(np.diag(V))
    r2 = 1 - (u @ u) / ((y - y.mean()) @ (y - y.mean()))
    return {"beta": beta, "se": se, "t": beta / se, "r2": float(r2), "n": int(len(y))}


# ------------------------------------------------------------------ insumos
def _nested(market_key: str) -> pd.DataFrame:
    return pd.read_parquet(pipeline.artifacts_dir(market_key) / "backtest_nested.parquet")


def family_trials(market_key: str) -> pd.DataFrame:
    """Series long-short semanales de todas las especificaciones elegibles de la familia de pruebas del mercado."""
    cfg = config.load()
    fam = config.market(market_key).trial_family
    members = [m for m in config.markets() if fam and cfg["markets"][m].get("trial_family") == fam] or [market_key]
    eligible = set(cfg["gate"]["engines"])
    cols = {}
    for m in members:
        f = pipeline.artifacts_dir(m) / "trials_ls.parquet"
        if not f.exists():
            continue
        t = pd.read_parquet(f)
        for c in t.columns:
            if c.split("|")[1] in eligible:
                cols[f"{m}|{c}"] = t[c]
    M = pd.DataFrame(cols).sort_index()
    # periodo común: las semanas del propio mercado; se conservan las pruebas con ≥ 90% de cobertura en ellas
    own = [c for c in M.columns if c.startswith(f"{market_key}|")]
    if own:
        ref = M[own].dropna(how="all").index
        M = M.reindex(ref)
        M = M.loc[:, M.notna().mean() >= 0.9]
    return M


def _french(name: str) -> pd.DataFrame:
    """Factores de la biblioteca de Kenneth French (porcentajes → proporciones), con caché local."""
    cache = config.path("data") / "french" / f"{name}.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    raw = requests.get(FRENCH.format(name=name), timeout=60, headers={"User-Agent": "stockcast"}).content
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        text = z.read(z.namelist()[0]).decode("latin-1")
    lines = text.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.strip().startswith(",") or ln.lower().startswith(",mkt"))
    block = []
    for ln in lines[start:]:
        if not ln.strip():
            if block:
                break
            continue
        block.append(ln)
    df = pd.read_csv(io.StringIO("\n".join(block)), index_col=0)
    df.index = pd.to_datetime(df.index.astype(str).str.strip(), format="%Y%m%d", errors="coerce")
    df = df[df.index.notna()].apply(pd.to_numeric, errors="coerce") / 100
    df.columns = [c.strip() for c in df.columns]
    cache.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache)
    return df


def _local_factors(market_key: str) -> pd.DataFrame:
    """Factores locales semanales con el mismo universo: momentum (6 meses) y baja volatilidad (63 días).

    Cartera de tercil superior menos tercil inferior, equiponderada, bruta, formada en t con información de t y
    medida con el rendimiento a 5 días (misma convención que la cartera evaluada)."""
    panel = pipeline.load_inputs(market_key, refresh=False, with_news=False)["panel"]
    y = np.expm1(panel["y_5"])
    out = {}
    for name, col, sign in (("momentum", "ret_126", 1), ("baja_vol", "vol_63", -1)):
        x = panel[col] * sign
        rk = x.groupby(level="date").rank(pct=True)
        top = y.where(rk >= 2 / 3).groupby(level="date").mean()
        bot = y.where(rk <= 1 / 3).groupby(level="date").mean()
        out[name] = top - bot
    return pd.DataFrame(out)


# ------------------------------------------------------------------ D1
def attribution(market_key: str) -> dict:
    bt = _nested(market_key)
    loc = _local_factors(market_key)
    use_french = config.market(market_key).currency == "USD"
    ff = None
    if use_french:
        try:
            f5 = _french("F-F_Research_Data_5_Factors_2x3_daily")
            mom = _french("F-F_Momentum_Factor_daily")
            ff = f5.join(mom, how="inner").drop(columns=["RF"])
            ff.columns = [c.replace("Mom", "MOM") for c in ff.columns]
        except Exception as e:   # noqa: BLE001
            log.warning("Factores de Kenneth French no disponibles: %s", e)
    rows = []
    for h, g in bt.groupby("horizon"):
        y = g["long_short"]
        X = loc.reindex(y.index)
        if ff is not None:
            days = ff.index
            comp = {}
            for d in y.index:
                # mismo periodo que la cartera: de t + lag a t + lag + 5
                i = days.searchsorted(d, side="right") + int(config.load().get("execution_lag", 0))
                win = ff.iloc[i:i + 5]
                if len(win) == 5:
                    comp[d] = (1 + win).prod() - 1
            X = X.join(pd.DataFrame(comp).T, how="left")
        data = pd.concat([y.rename("y"), X], axis=1).dropna()
        lags = max(4, int(h // 5) + 2)
        fit = newey_west_ols(data["y"].to_numpy(), data.drop(columns="y").to_numpy(), lags)
        names = ["alfa"] + list(data.columns.drop("y"))
        rows.append({"horizon": int(h), "n": fit["n"], "r2": fit["r2"],
                     "alfa_anual": float(fit["beta"][0] * PPY), "t_alfa": float(fit["t"][0]),
                     "sharpe_bruto_de_factores": sharpe(data["y"]),
                     "coeficientes": {n: {"beta": float(b), "t": float(t)}
                                      for n, b, t in zip(names, fit["beta"], fit["t"])}})
        log.info("[%s] D1 h=%d alfa anual %.1f%% (t=%.2f), R²=%.2f", market_key, h, 100 * rows[-1]["alfa_anual"],
                 rows[-1]["t_alfa"], fit["r2"])
    return {"rows": rows, "factores": "Fama-French 5 + momentum + locales" if ff is not None else "locales"}


# ------------------------------------------------------------------ D2
def bootstrap_ci(market_key: str, reps: int = 5000, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    rows = []
    for h, g in _nested(market_key).groupby("horizon"):
        r = g["long_short"].dropna().to_numpy()
        block = max(4.0, 2 * h / 5)
        idx = stationary_bootstrap_idx(len(r), block, reps, rng)
        sims = r[idx]
        srs = sims.mean(axis=1) / sims.std(axis=1, ddof=1) * np.sqrt(PPY)
        lo, hi = np.percentile(srs, [5, 95])
        rows.append({"horizon": int(h), "sharpe": sharpe(r), "ic90_inf": float(lo), "ic90_sup": float(hi),
                     "prob_sharpe_positivo": float((srs > 0).mean())})
        log.info("[%s] D2 h=%d Sharpe %.2f, IC 90%% [%.2f, %.2f]", market_key, h, rows[-1]["sharpe"], lo, hi)
    return {"rows": rows, "reps": reps}


# ------------------------------------------------------------------ D3
def multiple_testing(market_key: str, reps: int = 2000, seed: int = 0) -> dict:
    """SPA de Hansen (2005) y p-valores escalonados de Romano y Wolf (2005) sobre la familia (H0: media ≤ 0)."""
    M = family_trials(market_key).dropna()
    rng = np.random.default_rng(seed)
    X = M.to_numpy()
    n, k = X.shape
    mu = X.mean(axis=0)
    sd = X.std(axis=0, ddof=1)
    t_obs = np.sqrt(n) * mu / sd
    idx = stationary_bootstrap_idx(n, 8.0, reps, rng)
    boot_mu = np.stack([X[i].mean(axis=0) for i in idx])          # reps × k
    centered = np.sqrt(n) * (boot_mu - mu) / sd
    # SPA consistente: recentrado sólo de las especificaciones con media muy por debajo de cero
    thresh = -np.sqrt(2 * np.log(np.log(n))) * sd / np.sqrt(n)
    mu_c = np.where(mu >= thresh, 0.0, mu)
    spa_stat = max(t_obs.max(), 0.0)
    spa_null = np.maximum((centered + np.sqrt(n) * mu_c / sd).max(axis=1), 0.0)
    p_spa = float((spa_null >= spa_stat).mean())
    # Romano-Wolf escalonado
    order = np.argsort(-t_obs)
    p_rw = np.empty(k)
    prev = 0.0
    for j, col in enumerate(order):
        rest = order[j:]
        mx = centered[:, rest].max(axis=1)
        p = max(prev, float((mx >= t_obs[col]).mean()))
        p_rw[col] = p
        prev = p
    res = pd.DataFrame({"prueba": M.columns, "sharpe": [sharpe(X[:, j]) for j in range(k)], "t": t_obs,
                        "p_romano_wolf": p_rw}).sort_values("t", ascending=False)
    log.info("[%s] D3 familia de %d pruebas, %d semanas comunes: p SPA = %.3f; mejor p Romano-Wolf = %.3f",
             market_key, k, n, p_spa, res["p_romano_wolf"].min())
    return {"n_pruebas": int(k), "semanas_comunes": int(n), "desde": str(M.index.min().date()),
            "p_spa": p_spa, "romano_wolf": res.head(15).to_dict("records")}


# ------------------------------------------------------------------ D4
def pbo(market_key: str, n_blocks: int = 16) -> dict:
    """Probabilidad de sobreajuste por validación cruzada simétrica combinatoria (Bailey et al., 2017)."""
    M = family_trials(market_key).dropna()
    X = M.to_numpy()
    T = (len(X) // n_blocks) * n_blocks
    blocks = np.array_split(np.arange(T), n_blocks)
    logits, degr = [], []
    for comb in itertools.combinations(range(n_blocks), n_blocks // 2):
        is_idx = np.concatenate([blocks[b] for b in comb])
        oos_idx = np.concatenate([blocks[b] for b in range(n_blocks) if b not in comb])
        sr_is = X[is_idx].mean(axis=0) / X[is_idx].std(axis=0, ddof=1)
        sr_oos = X[oos_idx].mean(axis=0) / X[oos_idx].std(axis=0, ddof=1)
        best = int(np.nanargmax(sr_is))
        rank = 1 + int((sr_oos < sr_oos[best]).sum())          # 1 = peor fuera de muestra
        w = rank / (X.shape[1] + 1)
        logits.append(np.log(w / (1 - w)))
        degr.append((sr_is[best] * np.sqrt(PPY), sr_oos[best] * np.sqrt(PPY)))
    logits = np.array(logits)
    d = np.array(degr)
    out = {"n_pruebas": int(X.shape[1]), "semanas": int(T), "combinaciones": int(len(logits)),
           "pbo": float((logits <= 0).mean()),
           "sharpe_is_mejor_mediana": float(np.median(d[:, 0])), "sharpe_oos_mejor_mediana": float(np.median(d[:, 1])),
           "prob_oos_negativo": float((d[:, 1] < 0).mean())}
    log.info("[%s] D4 PBO = %.2f (%d pruebas, %d combinaciones); Sharpe del mejor: %.2f dentro, %.2f fuera",
             market_key, out["pbo"], out["n_pruebas"], out["combinaciones"], out["sharpe_is_mejor_mediana"],
             out["sharpe_oos_mejor_mediana"])
    return out


# ------------------------------------------------------------------ D5
def regimes(market_key: str) -> dict:
    inputs = pipeline.load_inputs(market_key, refresh=False, with_news=False)
    panel, macro = inputs["panel"], inputs["macro_close"]
    vix = macro["^VIX"].dropna() if "^VIX" in macro else None
    breadth = panel["cb_breadth"].groupby(level="date").first() if "cb_breadth" in panel else None
    rows = []
    for h, g in _nested(market_key).groupby("horizon"):
        r = g["long_short"]
        if vix is not None:
            v = vix.reindex(r.index, method="ffill")
            terc = pd.qcut(v, 3, labels=["VIX bajo", "VIX medio", "VIX alto"])
            for lab, rr in r.groupby(terc, observed=True):
                rows.append({"horizon": int(h), "regimen": str(lab), "semanas": int(len(rr)), "sharpe": sharpe(rr)})
        if breadth is not None:
            b = breadth.reindex(r.index, method="ffill")
            lab = np.where(b > 0, "ciclo de recortes", np.where(b < 0, "ciclo de alzas", "neutral"))
            for l, rr in r.groupby(lab):
                rows.append({"horizon": int(h), "regimen": str(l), "semanas": int(len(rr)), "sharpe": sharpe(rr)})
    for x in rows:
        log.info("[%s] D5 h=%d %-18s %3d semanas Sharpe %.2f", market_key, x["horizon"], x["regimen"], x["semanas"],
                 x["sharpe"])
    return {"rows": rows}


# ------------------------------------------------------------------ D6
def stock_costs(market_key: str) -> dict:
    """Long-short traslapada con costo por emisora = costo fijo × diferencial relativo de Corwin y Schultz."""
    from stockcast.features import liquidity_features
    cfg = config.load()
    mkt = config.market(market_key)
    top_k = mkt.top_k or cfg["backtest"]["top_k"]
    fixed = (mkt.cost_bps if mkt.cost_bps is not None else cfg["backtest"]["cost_bps"]) / 1e4
    borrow = cfg["backtest"]["borrow_bps_annual"] / 1e4 * 5 / 252
    prices = pipeline.market_prices(mkt, refresh=False) if mkt.tickers else None
    oos = pd.read_parquet(pipeline.artifacts_dir(market_key) / "oos_nested.parquet")
    panel = pipeline.load_inputs(market_key, refresh=False, with_news=False)["panel"]
    if prices is None or prices.empty:
        return {"rows": [], "nota": "universo dinámico: sin lista fija de precios"}
    cs = pd.concat({t: liquidity_features(g.set_index("date").sort_index())["lq_cs21"]
                    for t, g in prices.groupby("ticker")}, names=["ticker", "date"]).swaplevel().sort_index()
    rows = []
    for h, pred in oos.groupby("horizon"):
        score = pred["q0.5"].unstack("ticker").sort_index()
        dates = list(score.index[score.notna().sum(axis=1) >= 2 * top_k])[::5]
        R = np.expm1(panel["y_5"].unstack("ticker")).reindex(index=dates, columns=score.columns).to_numpy()
        rel = cs.unstack("ticker").reindex(index=dates, columns=score.columns)
        rel = rel.div(rel.median(axis=1), axis=0).clip(0.25, 4.0)
        C = (fixed * rel).fillna(fixed).to_numpy()
        S = score.reindex(dates).to_numpy()
        n = max(int(h) // 5, 1)
        k = S.shape[1]
        live = deque(maxlen=n)
        wl_prev = np.zeros(k); ws_prev = np.zeros(k)
        net_cs, net_fixed = [], []
        for i in range(len(dates)):
            valid = np.flatnonzero(~np.isnan(S[i]))
            o = valid[np.argsort(S[i, valid])]
            live.append((o[-top_k:], o[:top_k]))
            wl = np.zeros(k); ws = np.zeros(k)
            for L, Sh in live:
                np.add.at(wl, L, 1 / (len(live) * top_k)); np.add.at(ws, Sh, 1 / (len(live) * top_k))
            dl, ds = np.abs(wl - wl_prev), np.abs(ws - ws_prev)
            wl_prev, ws_prev = wl, ws
            if np.all(np.isnan(R[i])):
                continue
            gross = 0.5 * (np.nanmean([np.nanmean(R[i, L]) for L, _ in live]) -
                           np.nanmean([np.nanmean(R[i, Sh]) for _, Sh in live]))
            net_cs.append(gross - 0.5 * (np.nansum(dl * C[i]) + np.nansum(ds * C[i])) - 0.5 * borrow)
            net_fixed.append(gross - 0.5 * (dl.sum() + ds.sum()) * fixed - 0.5 * borrow)
        med_cost = float(np.nanmedian(C) * 1e4)
        rows.append({"horizon": int(h), "sharpe_costo_fijo": sharpe(net_fixed), "sharpe_costo_por_emisora": sharpe(net_cs),
                     "costo_mediano_pb": med_cost, "costo_fijo_pb": fixed * 1e4})
        log.info("[%s] D6 h=%d Sharpe costo fijo %.2f → costo por emisora %.2f (mediana %.0f pb frente a %.0f pb)",
                 market_key, h, rows[-1]["sharpe_costo_fijo"], rows[-1]["sharpe_costo_por_emisora"], med_cost,
                 fixed * 1e4)
    return {"rows": rows, "metodo": "costo fijo × diferencial relativo de Corwin y Schultz (acotado entre 0.25 y 4)"}


def run(market_key: str, which: list[str] | None = None) -> dict:
    which = which or ["D1", "D2", "D3", "D4", "D5", "D6", "D7"]
    fns = {"D1": attribution, "D2": bootstrap_ci, "D3": multiple_testing, "D4": pbo, "D5": regimes, "D6": stock_costs,
           "D7": cpcv}
    out = {"market": market_key}
    for w in which:
        try:
            out[w] = fns[w](market_key)
        except Exception as e:   # noqa: BLE001
            log.warning("[%s] %s no disponible: %s", market_key, w, e)
            out[w] = {"error": str(e)}
    f = pipeline.artifacts_dir(market_key) / "diagnostics.json"
    prev = json.loads(f.read_text()) if f.exists() else {}
    prev.update(out)
    f.write_text(json.dumps(prev, indent=2, ensure_ascii=False, default=str))
    return out


# ------------------------------------------------------------------ D7
def cpcv(market_key: str, n_groups: int = 6, k_test: int = 2, engine: str = "ensemble") -> dict:
    """Validación cruzada combinatoria purgada (López de Prado, 2018, cap. 12).

    La muestra se divide en `n_groups` bloques consecutivos; cada combinación de `k_test` bloques es un periodo de
    prueba y el resto, de estimación, con purga de h días hábiles antes y después de cada bloque de prueba. Con 6 y
    2 se obtienen 15 estimaciones y 5 trayectorias fuera de muestra que cubren toda la muestra; se reporta la
    distribución del Sharpe neto entre trayectorias."""
    from stockcast import evaluation, parallel
    from stockcast.features import feature_columns
    from stockcast.models import make_model
    cfg = config.load()
    mkt = config.market(market_key)
    panel = pipeline.load_inputs(market_key, refresh=False, with_news=False)["panel"]
    feats = feature_columns(panel)
    q = cfg["quantiles"]
    top_k = mkt.top_k or cfg["backtest"]["top_k"]
    cost = mkt.cost_bps if mkt.cost_bps is not None else cfg["backtest"]["cost_bps"]
    borrow = cfg["backtest"]["borrow_bps_annual"]
    dates = panel.index.get_level_values("date")
    udates = dates.unique().sort_values()
    groups = np.array_split(np.arange(len(udates)), n_groups)
    combos = list(itertools.combinations(range(n_groups), k_test))
    params = pipeline._model_params(engine)

    def task(t):
        h, combo = t
        target = f"y_{h}"
        test_pos = np.concatenate([groups[g] for g in combo])
        purge = np.zeros(len(udates), dtype=bool)
        for g in combo:
            a, b = groups[g][0], groups[g][-1]
            g = h + int(config.load().get("execution_lag", 0))   # la variable abarca de t + lag a t + lag + h
            purge[max(0, a - g - 1):min(len(udates), b + g + 2)] = True
        train_dates = udates[~purge]
        test_dates = udates[test_pos]
        train = panel[dates.isin(train_dates)].dropna(subset=[target])
        model = make_model(engine, q, params).fit(train[feats], train[target], h)
        test = panel[dates.isin(test_dates)]
        pred = model.predict(test[feats])
        pred["y"] = test[target]
        return h, combo, pred.dropna(subset=["y"])

    res = parallel.map_tasks(task, [(h, c) for h in cfg["compare"]["horizons"] for c in combos])
    out = {"market": market_key, "grupos": n_groups, "prueba": k_test, "especificacion": engine, "rows": []}
    for h in cfg["compare"]["horizons"]:
        preds = {c: p for hh, c, p in res if hh == h}
        # trayectorias: cada bloque aparece en C(n-1, k-1) combinaciones; la j-ésima aparición forma la trayectoria j
        n_paths = len([c for c in combos if 0 in c])
        seen = {g: 0 for g in range(n_groups)}
        paths = [[] for _ in range(n_paths)]
        for c in combos:
            for g in c:
                gd = udates[groups[g]]
                p = preds[c]
                paths[seen[g]].append(p[p.index.get_level_values("date").isin(gd)])
                seen[g] += 1
        srs = []
        for parts in paths:
            pr = pd.concat(parts).sort_index()
            bt = evaluation.backtest(pr, h, top_k, cost, None, borrow, y_step=panel["y_5"])
            srs.append(sharpe(bt["long_short"]))
        out["rows"].append({"horizon": int(h), "sharpe_trayectorias": [round(x, 3) for x in srs],
                            "media": float(np.mean(srs)), "min": float(np.min(srs)), "max": float(np.max(srs))})
        log.info("[%s] D7 h=%d Sharpe en %d trayectorias: media %.2f, rango [%.2f, %.2f]", market_key, h, n_paths,
                 np.mean(srs), np.min(srs), np.max(srs))
    return out
