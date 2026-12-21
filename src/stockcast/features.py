"""Construcción de variables explicativas en formato de panel (fecha, emisora).

Diferencias respecto de la especificación original:
- Se modelan *retornos logarítmicos* (estacionarios), no niveles de precio.
- Todas las variables emplean sólo información disponible al cierre de la fecha t.
- Las variables dependientes y_h son el retorno de t a t+h (pronóstico directo multihorizonte), lo que evita
  realimentar el modelo con sus propios pronósticos y mantener constantes las variables macro durante 30 días.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss.replace(0, np.nan))


def ticker_features(df: pd.DataFrame) -> pd.DataFrame:
    """Indicadores técnicos normalizados de una emisora (df ordenado por fecha)."""
    c, h, l, v = df["close"], df["high"], df["low"], df["volume"]
    logc = np.log(c)
    out = pd.DataFrame(index=df.index)
    for n in (1, 5, 21, 63, 126):
        out[f"ret_{n}"] = logc.diff(n)
    r1 = logc.diff()
    for n in (5, 21, 63):
        out[f"vol_{n}"] = r1.rolling(n).std() * np.sqrt(252)
    out["vol_ratio"] = out["vol_5"] / out["vol_63"]
    sma20, std20 = c.rolling(20).mean(), c.rolling(20).std()
    out["bb_pos"] = (c - sma20) / (2 * std20)                      # posición en Bandas de Bollinger
    out["sma50_ratio"] = c / c.rolling(50).mean() - 1
    out["sma200_ratio"] = c / c.rolling(200).mean() - 1
    out["rsi_14"] = _rsi(c, 14)
    ema12, ema26 = c.ewm(span=12, adjust=False).mean(), c.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    out["macd_hist"] = (macd - macd.ewm(span=9, adjust=False).mean()) / c
    low14, high14 = l.rolling(14).min(), h.rolling(14).max()
    out["stoch_k"] = 100 * (c - low14) / (high14 - low14).replace(0, np.nan)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    out["atr_pct"] = tr.rolling(14).mean() / c
    out["dist_52w_high"] = c / c.rolling(252, min_periods=60).max() - 1
    lv = np.log1p(v.replace(0, np.nan))
    out["volume_z"] = (lv - lv.rolling(20).mean()) / lv.rolling(20).std()
    return out


def liquidity_features(df: pd.DataFrame) -> pd.DataFrame:
    """Liquidez y volumen de una emisora (familia «liquidez», prefijo lq_; experimento E12).

    - lq_dv21: logaritmo de la mediana del monto operado (precio × volumen) en 21 días.
    - lq_amihud21: logaritmo de la iliquidez de Amihud (2002), |rendimiento| / monto operado, promedio de 21 días.
    - lq_turn_chg: cambio de la actividad, volumen medio de 21 días frente al de 126 (Datar, Naik y Radcliffe, 1998).
    - lq_cs21: diferencial de compra-venta estimado con máximos y mínimos de dos días consecutivos (Corwin y
      Schultz, 2012), con el par (t − 1, t) para no usar información posterior; promedio de 21 días.
    """
    c, h, l, v = df["close"], df["high"], df["low"], df["volume"]
    dv = (c * v).where(v > 0)
    r1 = np.log(c).diff().abs()
    out = pd.DataFrame(index=df.index)
    out["lq_dv21"] = np.log(dv.rolling(21, min_periods=10).median())
    out["lq_amihud21"] = np.log((r1 / dv).rolling(21, min_periods=10).mean() * 1e9 + 1e-12)
    out["lq_turn_chg"] = np.log(v.rolling(21, min_periods=10).mean() / v.rolling(126, min_periods=60).mean())
    hl = np.log(h / l.where(l > 0)) ** 2
    beta = hl + hl.shift(1)
    gamma = np.log(pd.concat([h, h.shift(1)], axis=1).max(axis=1) /
                   pd.concat([l, l.shift(1)], axis=1).min(axis=1).where(lambda x: x > 0)) ** 2
    k = 3 - 2 * np.sqrt(2)
    alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / k - np.sqrt(gamma / k)
    spread = (2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))).clip(lower=0)
    out["lq_cs21"] = spread.rolling(21, min_periods=10).mean()
    return out.replace([np.inf, -np.inf], np.nan)


def macro_features(macro_close: pd.DataFrame) -> pd.DataFrame:
    """Retornos y variaciones de índices, VIX, tasas y divisas (calendario diario, último valor observado)."""
    m = macro_close.sort_index()
    m = m.reindex(pd.date_range(m.index.min(), m.index.max(), freq="D")).ffill()
    out = pd.DataFrame(index=m.index)
    for col in m.columns:
        name = col.replace("^", "").replace("=", "").replace("-", "").replace(".", "")
        s = m[col]
        if col in ("^TNX", "^VIX", "^IRX", "^FVX"):  # niveles con interpretación propia
            out[f"m_{name}"] = s
            out[f"m_{name}_chg21"] = s - s.shift(30)
        else:
            ls = np.log(s.where(s > 0))  # el precio del petróleo fue negativo en abril de 2020
            out[f"m_{name}_ret5"] = ls.diff(7)
            out[f"m_{name}_ret21"] = ls.diff(30)
    return out.rename_axis("date")


def central_bank_features(rates: pd.DataFrame, breadth_days: int = 90) -> pd.DataFrame:
    """Ciclo de política monetaria de todos los bancos centrales del BIS.

    Sólo transformaciones estacionarias: con niveles de tasa, los árboles identifican épocas (2021 = tasa
    nula) y su desempeño fuera de muestra se deteriora.
    - cb_<AREA>_chg90: variación a 90 días (pb), fase de alzas o recortes de cada banco
    - cb_breadth: (bancos que recortaron − bancos que subieron) / total en la ventana
    - cb_spread_<MX|XM|GB|JP>_US: diferencial de tasas frente a la Fed (carry)
    """
    out = pd.DataFrame(index=rates.index)
    chg = (rates - rates.shift(breadth_days)) * 100
    for a in rates.columns:
        out[f"cb_{a}_chg90"] = chg[a]
    valid = chg.notna().sum(axis=1).replace(0, np.nan)
    out["cb_breadth"] = ((chg < 0).sum(axis=1) - (chg > 0).sum(axis=1)) / valid
    if "US" in rates:
        out["cb_US_chg30"] = (rates["US"] - rates["US"].shift(30)) * 100
        for a in ("MX", "XM", "GB", "JP"):  # diferencial de tasas frente a la Fed (carry y presión cambiaria)
            if a in rates:
                out[f"cb_spread_{a}_US"] = rates[a] - rates["US"]
    return out.rename_axis("date")


def own_area_features(rates: pd.DataFrame, fx: pd.DataFrame | None = None) -> pd.DataFrame:
    """Banco central y divisa del área de cada activo (familia «área propia», prefijo oa_; experimento E17).

    Devuelve un formato largo indexado por (date, area), con calendario diario y sólo información disponible en t:
    - oa_cb_chg30, oa_cb_chg90: variación de la tasa de política propia a 30 y 90 días (pb).
    - oa_carry: diferencial de la tasa propia frente a la Reserva Federal (puntos porcentuales; Koijen et al., 2018).
    - oa_carry_chg90: variación a 90 días del diferencial (pb).
    - oa_fx_ret21, oa_fx_ret63: apreciación logarítmica de la divisa local frente al dólar a ~1 y ~3 meses.
    """
    r = rates.sort_index()
    carry = r.sub(r["US"], axis=0) if "US" in r else pd.DataFrame(index=r.index)
    feats = {"oa_cb_chg30": (r - r.shift(30)) * 100, "oa_cb_chg90": (r - r.shift(90)) * 100,
             "oa_carry": carry, "oa_carry_chg90": (carry - carry.shift(90)) * 100}
    if fx is not None and not fx.empty:
        lf = np.log(fx.sort_index().reindex(r.index.union(fx.index)).ffill()).reindex(r.index)
        feats["oa_fx_ret21"] = lf - lf.shift(30)
        feats["oa_fx_ret63"] = lf - lf.shift(91)
    long = pd.concat({k: v.rename_axis(index="date", columns="area").stack() for k, v in feats.items()}, axis=1)
    return long


def fred_features(fred: pd.DataFrame) -> pd.DataFrame:
    """Niveles suavizados y variaciones a 30 días de las series de estrés e incertidumbre de FRED.

    Si se dispone de las tasas del Tesoro por plazo (mercado de renta fija), añade la estructura de tasas:
    pendiente 10a−3m (Fama y Bliss, 1987; Campbell y Shiller, 1991) y curvatura 2·5a−1a−30a (Litterman y
    Scheinkman, 1991), en nivel y variación a 30 días.
    """
    out = pd.DataFrame(index=fred.index)
    if {"DGS10", "DGS3MO"} <= set(fred.columns):
        slope = fred["DGS10"] - fred["DGS3MO"]
        out["f_slope_10y3m"] = slope
        out["f_slope_10y3m_chg30"] = slope - slope.shift(30)
    if {"DGS1", "DGS5", "DGS30"} <= set(fred.columns):
        curv = 2 * fred["DGS5"] - fred["DGS1"] - fred["DGS30"]
        out["f_curvature"] = curv
        out["f_curvature_chg30"] = curv - curv.shift(30)
    for c in fred.columns:
        s = fred[c].rolling(30, min_periods=1).mean() if c == "USEPUINDXD" else fred[c]
        if c in ("USEPUINDXD", "BAA10Y"):  # indicadores de estrés con rango estable (tasas: sólo variaciones)
            out[f"f_{c}"] = s
        out[f"f_{c}_chg30"] = s - s.shift(30)
    return out.rename_axis("date")


def build_panel(prices: pd.DataFrame, macro_close: pd.DataFrame | None = None,
                cb_rates: pd.DataFrame | None = None, horizons: list[int] = (1, 5, 10, 21),
                news_daily: pd.DataFrame | None = None, fred: pd.DataFrame | None = None,
                breadth_days: int = 90, fundamentals: pd.DataFrame | None = None,
                liquidity: bool = False, earnings: pd.DataFrame | None = None,
                asset_area: dict[str, str] | None = None, fx: pd.DataFrame | None = None,
                lag: int = 0) -> pd.DataFrame:
    """Panel con variables explicativas X y dependientes y_<h>, indexado por (date, ticker).

    `lag`: retraso de ejecución en días hábiles; y_<h> es el rendimiento logarítmico del cierre de t + lag al de
    t + lag + h (rendimiento ejecutable con la señal calculada al cierre de t)."""
    frames = []
    for t, g in prices.sort_values("date").groupby("ticker"):
        g = g.set_index("date")
        f = ticker_features(g)
        if liquidity:
            f = f.join(liquidity_features(g))
        logc = np.log(g["close"])
        for h in horizons:
            f[f"y_{h}"] = logc.shift(-h - lag) - logc.shift(-lag)
        f["close"] = g["close"]
        f["ticker"] = t
        frames.append(f)
    panel = pd.concat(frames).reset_index()

    # Momentum relativo: retorno de la emisora menos el promedio del universo en la fecha
    for n in (21, 63):
        panel[f"rel_ret_{n}"] = panel[f"ret_{n}"] - panel.groupby("date")[f"ret_{n}"].transform("mean")
    if liquidity:   # posición de la emisora en la liquidez del universo en la fecha (0 = menos líquida)
        for col in ("lq_dv21", "lq_amihud21"):
            panel[f"{col}_rank"] = panel.groupby("date")[col].rank(pct=True)

    calendar_extra = []
    if macro_close is not None and not macro_close.empty:
        calendar_extra.append(macro_features(macro_close))
    if cb_rates is not None and not cb_rates.empty:
        calendar_extra.append(central_bank_features(cb_rates, breadth_days))
    if fred is not None and not fred.empty:
        calendar_extra.append(fred_features(fred))
    for extra in calendar_extra:
        panel = panel.merge(extra, left_on="date", right_index=True, how="left")

    if asset_area and cb_rates is not None and not cb_rates.empty:
        # variables del banco central y la divisa del área de cada activo; áreas sin dato quedan vacías
        oa = own_area_features(cb_rates, fx).reset_index()
        panel["area"] = panel["ticker"].map(asset_area)
        panel = panel.merge(oa, on=["date", "area"], how="left").drop(columns="area").copy()
        panel["oa_carry_rank"] = panel.groupby("date")["oa_carry"].rank(pct=True)

    if news_daily is not None and not news_daily.empty:
        panel = panel.merge(news_daily, on=["date", "ticker"], how="left")
        panel[["news_sent", "news_count"]] = panel[["news_sent", "news_count"]].fillna(0)

    if fundamentals is not None and not fundamentals.empty:
        # fundamentales punto en el tiempo: el último valor presentado a la SEC antes de cada fecha
        fa = fundamentals.rename(columns={"filed": "date"}).sort_values("date")
        fa["date"] = pd.to_datetime(fa["date"])
        panel = pd.merge_asof(panel.sort_values("date"), fa, on="date", by="ticker", direction="backward",
                              allow_exact_matches=False)
        panel["fa_debt_ni"] = panel["fa_debt_ni"].clip(0, 50)
        panel["fa_da_gp"] = panel["fa_da_gp"].clip(0, 2)

    if earnings is not None and not earnings.empty:
        # deriva posterior al reporte (Bernard y Thomas, 1989): última sorpresa presentada antes de cada fecha y días
        # transcurridos desde su presentación
        er = earnings.rename(columns={"filed": "date"}).sort_values("date")
        er["date"] = pd.to_datetime(er["date"])
        er["ticker"] = er["ticker"].astype(panel["ticker"].dtype)
        er["er_filed"] = er["date"]
        panel = pd.merge_asof(panel.sort_values("date"), er, on="date", by="ticker", direction="backward",
                              allow_exact_matches=False)
        panel["er_days"] = (panel["date"] - panel["er_filed"]).dt.days.clip(upper=400)
        panel = panel.drop(columns="er_filed")

    # float32: la mitad de memoria (relevante con ~1,600 emisoras) sin pérdida práctica de precisión
    num = panel.select_dtypes("float64").columns.difference(["close"])
    panel[num] = panel[num].astype("float32")
    return panel.set_index(["date", "ticker"]).sort_index()


def feature_columns(panel: pd.DataFrame) -> list[str]:
    return [c for c in panel.columns if not c.startswith("y_") and c != "close"]
