"""Panel local de stockcast. Ejecución: stockcast app (o streamlit run app/streamlit_app.py)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib  # noqa: E402

import explain as X  # noqa: E402

X = importlib.reload(X)  # Streamlit no recarga módulos importados al editarlos; así los textos siempre están al día
from stockcast import config, evaluation, experiments, glossary, pipeline, tracking  # noqa: E402
from stockcast.ablation import GROUPS, group_of  # noqa: E402
from stockcast.data import central_banks, fred, fundamentals, market, news  # noqa: E402
from stockcast.features import _rsi  # noqa: E402

st.set_page_config(page_title="stockcast", page_icon="📈", layout="wide")
CFG = config.load()
HORIZON_LABEL = {1: "1 día", 5: "1 semana", 10: "2 semanas", 21: "1 mes"}
GREEN, RED, BLUE, GRAY = "#1e9e5a", "#d0453a", "#2a6fdb", "#9aa5b1"


def hl(h) -> str:
    return HORIZON_LABEL.get(int(h), f"{h} d")


def pct(x: float, nd: int = 1) -> str:
    return f"{x * 100:+.{nd}f}%"


def how_to(text: str, title: str = "Nota de lectura"):
    with st.expander(title):
        st.markdown(text)


def compact(fig, h: int):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
                      legend=dict(orientation="h", y=1.08, x=0))
    return fig


# ---------------- carga con caché ----------------
@st.cache_data(ttl=3600, show_spinner=False)
def load_artifacts(mk: str, _stamp: float):
    d = pipeline.artifacts_dir(mk)
    out = {"info": json.loads((d / "metrics.json").read_text()) if (d / "metrics.json").exists() else None}
    ab = d / "ablation.json"
    out["ablation"] = json.loads(ab.read_text()) if ab.exists() else None
    cmp = d / "comparison.json"
    out["comparison"] = pd.DataFrame(json.loads(cmp.read_text())) if cmp.exists() else pd.DataFrame()
    for name in ("forecasts", "backtest", "backtest_nested", "importance"):
        p = d / f"{name}.parquet"
        out[name] = pd.read_parquet(p) if p.exists() else pd.DataFrame()
    return out


@st.cache_data(ttl=3600, show_spinner=False)
def load_prices(tickers: tuple[str, ...]):
    return market.load_prices(list(tickers), refresh=False)


@st.cache_data(ttl=6 * 3600, show_spinner="Descargando tasas de bancos centrales (BIS)…")
def load_rates():
    return central_banks.load_policy_rates(refresh=not (config.path("data") / "central_banks.parquet").exists())


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def load_fred():
    return fred.load_fred(refresh=not (config.path("data") / "fred.parquet").exists())


@st.cache_data(ttl=1800, show_spinner=False)
def load_news(ticker: str, mk: str):
    return news.fetch_news(ticker, mk)


@st.cache_data(ttl=3600, show_spinner=False)
def load_tracking(mk: str, _stamp: float, expected: tuple):
    return tracking.summary(mk, dict(expected))


@st.cache_data(ttl=24 * 3600, show_spinner="Descargando estados financieros…")
def load_moat(ticker: str):
    return fundamentals.moat_table([ticker])


# ---------------- barra lateral ----------------
st.sidebar.title("stockcast")
st.sidebar.caption("Modelo de retornos esperados de corte transversal con información de mercado, macrofinanciera y de política monetaria. Ejecución local.")
REG = experiments.load()
# mercados principales (en cualquier estado), activos y referencias metodológicas; las variantes experimentales se
# consultan en el registro de experimentos de la pestaña de validación
CORE = CFG["gate"]["core_markets"]
SHOWN = ("activo", "referencia")
avail = [k for k in CORE if k in config.markets()] + [
    k for k in config.markets() if k not in CORE and (REG.get(k, {}).get("status") in SHOWN or (
        k not in REG and (pipeline.artifacts_dir(k) / "forecasts.parquet").exists()))] or config.markets()
BADGE = {"pausa": "  ⏸️", "observacion": "  🔎", "referencia": "  📎"}
mk = st.sidebar.radio("Mercado", avail, format_func=lambda k: CFG["markets"][k]["name"] + BADGE.get(
    REG.get(k, {}).get("status"), ""))
M = config.market(mk)
adir = pipeline.artifacts_dir(mk)
stamp = (adir / "metrics.json").stat().st_mtime if (adir / "metrics.json").exists() else 0
A = load_artifacts(mk, stamp)
INFO = A["info"] or {}
GATE = {int(h): v for h, v in INFO.get("gate", {}).get("horizons", {}).items()}
EV_BADGE = {"fuerte": "✅ evidencia fuerte", "moderada": "🟡 evidencia moderada", "ninguna": "sin señal"}


def evidence(h) -> str:
    return GATE.get(int(h), {}).get("evidence", "fuerte" if GATE.get(int(h), {}).get("validated") else "ninguna")
SECTOR = M.sectors

st.sidebar.divider()
if INFO:
    st.sidebar.markdown(f"**Última actualización**  \n{INFO['run_at'].replace('T', ' ')}")
if st.sidebar.button("🔄 Actualizar datos y pronósticos", width="stretch",
                     help="Descarga precios y reestima los modelos activos (1–5 min). La validación completa se ejecuta "
                          "semanalmente (`stockcast evaluate`)."):
    from stockcast.lock import RunLock
    with st.spinner("Actualizando datos y pronósticos (1–5 min; en espera si hay otra ejecución en curso)…"), RunLock():
        pipeline.run(mk, refresh=True, evaluate=False)
    st.cache_data.clear()
    st.rerun()
st.sidebar.divider()
st.sidebar.caption("La especificación, la validación y sus limitaciones se describen en la pestaña **Metodología**.")
st.sidebar.caption("Uso académico y educativo. No constituye recomendación de inversión.")
st.sidebar.caption("Desarrollo: Ignacio David Vázquez Pérez. Créditos y referencias: pestaña **Metodología**.")

def experiments_table():
    st.subheader("Registro de experimentos")
    st.dataframe(experiments.summary_table(), hide_index=True, width="stretch",
                 column_config={"Motivo": st.column_config.TextColumn(width="large")})
    st.caption("Evaluación semanal por etapas: prueba preliminar (Ridge, 100 permutaciones) → evaluación completa sólo "
               "para los mercados que la superan → criterio de activación por horizonte. Los mercados descartados se "
               f"reevalúan cada {CFG['gate'].get('recheck_days', 180)} días. Sólo se reestiman diariamente los "
               "horizontes con evidencia.")


def diagnostics_section(market_key: str):
    """Diagnóstico de la señal (D1–D7) y experimentos sobre los pronósticos fuera de muestra (E8–E15)."""
    import json as _json
    base = pipeline.artifacts_dir(market_key)
    f = base / "diagnostics.json"
    if not f.exists():
        return
    d = _json.loads(f.read_text())
    st.subheader("Diagnóstico de la señal")
    st.caption("Análisis que evalúan las especificaciones ya registradas, sin buscar especificaciones nuevas: "
               "intervalos por bootstrap estacionario (Politis y Romano, 1994), atribución a factores con errores de "
               "Newey y West (1987), SPA de Hansen (2005), Romano y Wolf (2005), probabilidad de sobreajuste (Bailey "
               "et al., 2017) y validación cruzada combinatoria purgada (López de Prado, 2018).")
    rows = []
    by_h = {}
    for key, label in (("D2", "bootstrap"), ("D1", "factores"), ("D7", "cpcv")):
        for r in d.get(key, {}).get("rows", []):
            by_h.setdefault(r["horizon"], {})[label] = r
    for h, v in sorted(by_h.items()):
        b, fct, cp = v.get("bootstrap", {}), v.get("factores", {}), v.get("cpcv", {})
        rows.append({"Horizonte": hl(h), "Sharpe": b.get("sharpe"),
                     "Intervalo de 90%": (f"[{b['ic90_inf']:.2f}, {b['ic90_sup']:.2f}]" if b else "–"),
                     "Alfa anual tras factores": fct.get("alfa_anual"), "t del alfa": fct.get("t_alfa"),
                     "Sharpe medio en trayectorias CPCV": cp.get("media")})
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     column_config={"Sharpe": st.column_config.NumberColumn(format="%.2f"),
                                    "Alfa anual tras factores": st.column_config.NumberColumn(format="percent"),
                                    "t del alfa": st.column_config.NumberColumn(format="%.2f"),
                                    "Sharpe medio en trayectorias CPCV": st.column_config.NumberColumn(format="%.2f")})
    c1, c2 = st.columns(2)
    d3, d4 = d.get("D3", {}), d.get("D4", {})
    if "p_spa" in d3:
        c1.metric("p-valor SPA de la familia", f"{d3['p_spa']:.3f}",
                  help=f"{d3['n_pruebas']} pruebas, {d3['semanas_comunes']} semanas comunes. H0: ninguna especificación "
                       "tiene rendimiento esperado positivo.")
    if "pbo" in d4:
        c2.metric("Probabilidad de sobreajuste (PBO)", f"{d4['pbo']:.0%}",
                  help="Proporción de particiones en que la mejor especificación dentro de muestra queda por debajo de la "
                       "mediana fuera de muestra.")
    extra = []
    for exp, label, col in (("E9", "Sólo larga: razón de información frente al universo", "ir_frente_universo"),
                            ("E14", "Banda de no operación: Sharpe", "sharpe_banda")):
        g = base / f"research_{exp}.json"
        if g.exists():
            for r in _json.loads(g.read_text()).get("rows", []):
                extra.append({"Análisis": label, "Horizonte": hl(r["horizon"]), "Valor": r.get(col)})
    if extra:
        st.dataframe(pd.DataFrame(extra), hide_index=True, width="stretch",
                     column_config={"Valor": st.column_config.NumberColumn(format="%.2f")})


if A["forecasts"].empty:
    st.title(M.name)
    e = REG.get(mk, {})
    if INFO.get("status") == "pausa":
        st.warning(f"**Mercado suspendido:** {e.get('reason', 'ningún horizonte con evidencia')}. No se reestima ni se "
                   "emiten señales; se reevalúa automáticamente cada semana.")
        rows = [{"Horizonte": hl(h), "IC": v["ic"], "p IC": v["p_value_ic"], "Sharpe long-short": v["sharpe_long_short"],
                 "p Sharpe": v["p_value_sharpe"], "Deflated Sharpe": v.get("dsr"), "Evidencia": v.get("evidence", "-")}
                for h, v in sorted(GATE.items())]
        if rows:
            st.markdown("**Última validación fuera de muestra** (selección anidada):")
            st.dataframe(pd.DataFrame(rows).style.format({"IC": "{:.3f}", "p IC": "{:.3f}", "Sharpe long-short": "{:.2f}",
                                                          "p Sharpe": "{:.3f}", "Deflated Sharpe": "{:.0%}"}, na_rep="–"),
                         hide_index=True, width="stretch")
            how_to("- Un **IC** significativo (p < 0.05) indica capacidad de ordenamiento superior al azar.\n"
                   "- Si el **Sharpe long-short** neto de costos es bajo o no significativo, esa capacidad no compensa "
                   f"los costos de transacción ({M.cost_bps if M.cost_bps is not None else CFG['backtest']['cost_bps']:g} pb por operación).\n"
                   "- La suspensión refleja que existe contenido predictivo, pero no es explotable de forma rentable.",
                   "Criterio de suspensión")
    else:
        st.info("No hay pronósticos disponibles para este mercado. Para generarlos: `stockcast evaluate --market " + mk + "`.")
    experiments_table()
    st.stop()

STATUS_NOTE = {
    "observacion": ("info", "**En observación.** {reason}. Los pronósticos se presentan con fines informativos; no se "
                    "generan órdenes hasta que la evidencia se sostenga en 3 de las últimas 4 evaluaciones semanales."),
    "pausa": ("warning", "**Suspendido.** {reason}. Los pronósticos se presentan con fines informativos; ningún horizonte "
              "emite señales operables."),
    "referencia": ("info", "**Referencia metodológica.** Se evalúa cada semana para documentar el sesgo de selección y "
                   "cuenta en la familia de pruebas; no emite señales operables. Última evaluación: {reason}."),
}

FC = A["forecasts"].copy()
FC["sector"] = FC["ticker"].map(SECTOR).fillna("Otro")
stock_dates = pd.to_datetime(FC.loc[~FC["ticker"].str.endswith("-USD"), "as_of"])
AS_OF = (stock_dates if len(stock_dates) else pd.to_datetime(FC["as_of"])).max().date()

st.title(M.name)
_st = REG.get(mk, {}).get("status")
if _st in STATUS_NOTE:
    kind, txt = STATUS_NOTE[_st]
    getattr(st, kind)(txt.format(reason=REG.get(mk, {}).get("reason", "–")))
st.caption(X.INTRO)
if M.caveat:
    st.warning(f"**Advertencia metodológica.** {M.caveat}")
if M.pit_top_n:
    _cand = "S&P 500 y Nasdaq-100" if M.universe else "lista del mercado"
    _crit = ("mayor capitalización (acciones en circulación de la SEC × precio, promedio de 21 días)"
             if M.pit_rank_by == "market_cap" else f"mayor monto operado en los {M.pit_window} días previos")
    st.caption(f"Universo punto en el tiempo: de {len(M.tickers)} emisoras candidatas ({_cand}), en cada fecha se "
               f"incluyen las {M.pit_top_n} de {_crit}, con información disponible el día anterior.")

tabs = st.tabs(["Señales", "Análisis por emisora", "Entorno macrofinanciero", "Noticias", "Validación empírica",
                "Metodología"])


# =====================================================================
# 1. SEÑALES
# =====================================================================
with tabs[0]:
    hs = sorted(FC["horizon"].unique())
    valid = [h for h in hs if evidence(h) != "ninguna"]
    # horizonte por defecto: el de mayor Deflated Sharpe entre los que tienen evidencia
    best_h = max(valid, key=lambda h: GATE.get(h, {}).get("dsr") or 0) if valid else hs[-1]
    h_sig = st.segmented_control(
        "Horizonte de inversión", hs, default=best_h,
        format_func=lambda h: f"{hl(h)} " + {"fuerte": "✅", "moderada": "🟡"}.get(evidence(h), "(sin señal)"))
    h_sig = h_sig or best_h
    cur = FC[FC["horizon"] == h_sig].set_index("ticker").sort_values("ret_q0.5", ascending=False)
    is_valid = h_sig in valid
    # lo relevante es el retorno RELATIVO: mediana de cada emisora menos el promedio del universo
    cur["rel"] = cur["ret_q0.5"] - cur["ret_q0.5"].mean()
    pr = cur["ret_q0.5"].rank(pct=True)
    longs, shorts = cur[pr > 0.8], cur[pr <= 0.2].iloc[::-1]
    spread = longs["ret_q0.5"].mean() - (cur["ret_q0.5"].mean() if M.long_only else shorts["ret_q0.5"].mean())

    c = st.columns(4)
    c[0].metric("Emisoras en el universo", FC["ticker"].nunique())
    c[1].metric("Datos al cierre de", str(AS_OF))
    n_strong = sum(evidence(h) == "fuerte" for h in hs)
    c[2].metric("Horizontes con señal", f"{len(valid)} de {len(hs)}",
                f"{n_strong} con evidencia fuerte" if n_strong else "evidencia moderada" if valid else None,
                delta_color="off",
                help="Horizontes en los que, fuera de muestra, el ordenamiento superó al azar y la cartera long-short fue "
                     "rentable neta de costos. 'Fuerte' = además supera la corrección por pruebas múltiples.")
    c[3].metric(f"Diferencial esperado · {hl(h_sig)}", f"{spread * 100:+.2f} pp",
                help="Retorno esperado (mediana) del quintil superior menos el del quintil inferior (o menos el promedio "
                     "del universo si el mercado es sólo de compras). Es la fuente de rendimiento de la cartera "
                     "long-short, antes de costos.")

    # --- lectura sintética ---
    sec_rel = cur.groupby("sector")["rel"].mean().sort_values()
    with st.container(border=True):
        st.markdown(f"##### Lectura al {AS_OF:%d/%m/%Y} · horizonte de {hl(h_sig)}")
        txt = (f"El modelo ubica en el quintil superior a **{', '.join(longs.index)}**"
               + ("" if M.long_only else f" y en el inferior a **{', '.join(shorts.index)}**")
               + f". El diferencial esperado entre ambos grupos es de **{spread * 100:+.2f} puntos porcentuales**; "
               f"por sector, se favorece **{sec_rel.index[-1]}** y se desfavorece **{sec_rel.index[0]}** "
               "respecto al promedio del universo.")
        if is_valid:
            g = GATE[h_sig]
            dsr = g.get("dsr")
            txt += (f" Validación fuera de muestra: IC {g['ic']:.3f} (p = {g['p_value_ic']:.3f}), Sharpe long-short "
                    f"{g['sharpe_long_short']:.2f} neto de costos"
                    + (f", Deflated Sharpe {dsr:.0%}" if dsr is not None else "") + ".")
        st.markdown(txt)
        if not is_valid:
            st.error("**Sin señal**: en este horizonte no se rechazó la hipótesis nula de ordenamiento aleatorio. "
                     "Los pronósticos se presentan sólo con fines descriptivos.")
        elif evidence(h_sig) == "fuerte":
            st.success("✅ **Evidencia fuerte**: el resultado se mantiene tras la corrección por pruebas múltiples.")
        else:
            st.warning("🟡 **Evidencia moderada**: ordenamiento y rentabilidad significativos, pero el Deflated Sharpe "
                       "no alcanza el umbral de 95%. Se recomienda exposición reducida o simulación (*paper trading*).")

    # --- tarjetas: quintil superior e inferior ---
    left, right = st.columns(2)
    for col, title, df in (
            (left, "Quintil superior" + (" · COMPRA" if is_valid else ""), longs),
            (right, ("Quintil inferior" + (" · VENTA EN CORTO" if is_valid else "")) if not M.long_only
             else "Menor retorno esperado", shorts)):
        with col.container(border=True):
            st.markdown(f"#### {title}")
            for t, r in df.iterrows():
                color = GREEN if r["rel"] > 0 else RED
                a, b, cc = st.columns([2, 1.4, 2.2])
                a.markdown(f"**{t}**  \n<span style='color:{GRAY};font-size:0.85em'>{r['sector']}</span>",
                           unsafe_allow_html=True)
                b.markdown(f"<span style='color:{color};font-size:1.25em;font-weight:600'>{r['rel'] * 100:+.2f} pp</span>"
                           f"<br><span style='color:{GRAY};font-size:0.75em'>vs. promedio</span>", unsafe_allow_html=True)
                cc.markdown(f"<span style='font-size:0.85em'>Esperado {pct(r['ret_q0.5'])} "
                            f"(p10–p90: {pct(r['ret_q0.1'])} a {pct(r['ret_q0.9'])})<br>"
                            f"Precio {r['close']:,.2f} → {r['price_q0.5']:,.2f}</span>", unsafe_allow_html=True)
    st.caption("El número principal es el **retorno esperado relativo**: mediana de la emisora menos el promedio del "
               "universo, en puntos porcentuales. Como la señal es de corte transversal, una emisora del quintil "
               "inferior puede tener un retorno esperado positivo: lo relevante es que se espera que rinda menos que "
               "el resto.")
    how_to(X.HOW_TO_READ_SIGNALS, "Definición de señales e indicadores")

    # --- por sector ---
    st.subheader(f"Posicionamiento sectorial · {hl(h_sig)}")
    by_sec = cur.groupby("sector")["rel"].agg(["mean", "count"]).sort_values("mean")
    fig = go.Figure(go.Bar(x=by_sec["mean"], y=[f"{sec} ({n})" for sec, n in by_sec["count"].items()],
                           orientation="h", marker_color=[GREEN if v > 0 else RED for v in by_sec["mean"]],
                           hovertemplate="%{y}: %{x:+.2%}<extra></extra>"))
    fig.add_vline(x=0, line_color=GRAY)
    fig.update_layout(xaxis_tickformat="+.1%", xaxis_title="Retorno esperado relativo al promedio del universo")
    st.plotly_chart(compact(fig, max(260, 34 * len(by_sec))), width="stretch")
    how_to("Promedio sectorial del retorno esperado relativo (mediana de cada emisora menos el promedio del universo). "
           "Verde: sector favorecido; rojo: desfavorecido. Entre paréntesis, número de emisoras. "
           "Permite identificar la **rotación sectorial implícita** en el ordenamiento (p. ej., sectores defensivos "
           "—consumo básico, salud— frente a cíclicos —tecnología, materiales—).")

    # --- tabla completa ---
    st.subheader("Universo completo")
    f1, f2 = st.columns(2)
    sectors = sorted(cur["sector"].unique())
    sec_sel = f1.multiselect("Sector", sectors, placeholder="Todos los sectores")
    sig_opts = ["COMPRA", "VENTA EN CORTO", "NEUTRAL", "SIN SEÑAL"]
    sig_sel = f2.multiselect("Señal", sig_opts, placeholder="Todas las señales")
    view = cur.copy()
    if sec_sel:
        view = view[view["sector"].isin(sec_sel)]
    if sig_sel:
        view = view[view["signal"].isin(sig_sel)]
    other = FC.pivot(index="ticker", columns="horizon", values="ret_q0.5")
    table = pd.DataFrame({
        "Sector": view["sector"], "Señal": view["signal"], "Precio": view["close"],
        "Relativo (pp)": view["rel"] * 100, f"Esperado {hl(h_sig)}": view["ret_q0.5"], "Pesimista (p10)": view["ret_q0.1"],
        "Optimista (p90)": view["ret_q0.9"],
        **{f"Esperado {hl(h)}": other.loc[view.index, h] for h in hs if h != h_sig},
    })
    sig_color = {"COMPRA": "background-color: rgba(30,158,90,.22)", "VENTA EN CORTO": "background-color: rgba(208,69,58,.22)"}
    pcols = [c for c in table.columns if c not in ("Sector", "Señal", "Precio", "Relativo (pp)")]
    st.dataframe(table.style.format({"Precio": "{:,.2f}", "Relativo (pp)": "{:+.2f}", **{c: "{:+.2%}" for c in pcols}})
                 .map(lambda v: sig_color.get(v, ""), subset=["Señal"])
                 .background_gradient(cmap="RdYlGn", subset=["Relativo (pp)"], vmin=-1.5, vmax=1.5),
                 width="stretch", height=min(45 + 35 * len(table), 640))
    st.caption(f"{len(table)} emisoras. Generación de órdenes: `stockcast orders --market {mk} --horizon {h_sig}`.")

    # --- rango ---
    with st.expander(f"Intervalos de predicción · {hl(h_sig)}"):
        rng = view.sort_values("ret_q0.5")
        if len(rng) > 40:
            rng = pd.concat([rng.head(20), rng.tail(20)])
            st.caption("Se muestran las 20 emisoras con mayor y las 20 con menor retorno esperado; el filtro sectorial permite ver el resto.")
        colors = [GREEN if s == "COMPRA" else RED if s == "VENTA EN CORTO" else BLUE for s in rng["signal"]]
        fig = go.Figure(go.Scatter(
            x=rng["ret_q0.5"], y=rng.index, mode="markers", marker=dict(size=10, color=colors),
            error_x=dict(type="data", symmetric=False, array=rng["ret_q0.9"] - rng["ret_q0.5"],
                         arrayminus=rng["ret_q0.5"] - rng["ret_q0.1"], color="#c5cfdb", thickness=2),
            customdata=np.column_stack([rng["ret_q0.1"], rng["ret_q0.9"], rng["sector"]]),
            hovertemplate="<b>%{y}</b> (%{customdata[2]})<br>Esperado %{x:+.2%}<br>"
                          "p10–p90: %{customdata[0]:+.2%} a %{customdata[1]:+.2%}<extra></extra>"))
        fig.add_vline(x=0, line_dash="dot", line_color=GRAY)
        fig.update_layout(xaxis_tickformat="+.0%", showlegend=False, hovermode="closest")
        st.plotly_chart(compact(fig, max(320, 24 * len(rng))), width="stretch")
        st.markdown(X.HOW_TO_READ_RANGE)


# =====================================================================
# 2. ACCIÓN
# =====================================================================
with tabs[1]:
    s1, s2 = st.columns([1, 3])
    sec_pick = s1.selectbox("Sector", ["Todos"] + sorted(FC["sector"].unique()))
    opts = sorted(FC.loc[FC["sector"] == sec_pick, "ticker"].unique()) if sec_pick != "Todos" else sorted(FC["ticker"].unique())
    tick = s2.selectbox("Emisora", opts)
    px_all = load_prices(tuple(M.tickers))
    g = px_all[px_all["ticker"] == tick].set_index("date").sort_index()
    f_t = FC[FC["ticker"] == tick].sort_values("horizon")
    close = g["close"]
    st.header(f"{tick} · {SECTOR.get(tick, '')}")

    cols = st.columns(len(f_t) + 1)
    cols[0].metric("Último cierre", f"{close.iloc[-1]:,.2f} {M.currency}")
    for col, (_, r) in zip(cols[1:], f_t.iterrows()):
        badge = {"fuerte": " ✅", "moderada": " 🟡"}.get(evidence(r["horizon"]), " · sin señal")
        col.metric(f"{hl(r['horizon'])}{badge}", f"{r['price_q0.5']:,.2f}", pct(r["ret_q0.5"], 2),
                   help=f"Intervalo p10–p90: {r['price_q0.1']:,.2f} a {r['price_q0.9']:,.2f}. Señal: {r['signal']}")

    # indicadores técnicos resumidos
    sma50, sma200 = close.rolling(50).mean().iloc[-1], close.rolling(200).mean().iloc[-1]
    rsi = _rsi(close).iloc[-1]
    ret6m = close.iloc[-1] / close.iloc[-127] - 1 if len(close) > 127 else np.nan
    vol_now = np.log(close).diff().tail(21).std() * np.sqrt(252)
    vol_hist = np.log(close).diff().tail(756).std() * np.sqrt(252)
    dd52 = close.iloc[-1] / close.tail(252).max() - 1
    trend = ("Alcista" if close.iloc[-1] > sma50 > sma200 else "Bajista" if close.iloc[-1] < sma50 < sma200
             else "Lateral")
    readings = [
        ("Tendencia", trend, f"Precio frente a las medias de 50 y 200 días ({close.iloc[-1] / sma200 - 1:+.1%} respecto a la de 200)."),
        ("Momentum 6 meses", pct(ret6m), "Persistencia de rendimientos a 3–12 meses (Jegadeesh y Titman, 1993)."),
        ("RSI 14", f"{rsi:.0f} · " + ("sobrecompra" if rsi > 70 else "sobreventa" if rsi < 30 else "neutral"),
         "> 70: sobrecompra; < 30: sobreventa."),
        ("Volatilidad", f"{vol_now:.0%} anual · " + ("más alta de lo normal" if vol_now > 1.2 * vol_hist
                                                    else "más baja de lo normal" if vol_now < 0.8 * vol_hist else "normal"),
         f"Volatilidad realizada a 21 días frente al promedio de 3 años ({vol_hist:.0%})."),
        ("Distancia al máximo de 52 semanas", pct(dd52), "0% = máximo de 52 semanas."),
    ]
    rc = st.columns(len(readings))
    for col, (name, val, tip) in zip(rc, readings):
        with col.container(border=True):
            st.caption(name)
            st.markdown(f"**{val}**")
            st.caption(tip)

    gg = g.iloc[-400:]
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=gg.index, open=gg["open"], high=gg["high"], low=gg["low"], close=gg["close"],
                                 name="Precio", increasing_line_color=GREEN, decreasing_line_color=RED), row=1, col=1)
    fig.add_trace(go.Scatter(x=gg.index, y=close.rolling(50).mean().loc[gg.index], name="Media 50 días",
                             line=dict(width=1.3, color="#f0a202")), row=1, col=1)
    fig.add_trace(go.Scatter(x=gg.index, y=close.rolling(200).mean().loc[gg.index], name="Media 200 días",
                             line=dict(width=1.3, color="#7d4cdb")), row=1, col=1)
    x0 = [gg.index[-1]] + list(pd.to_datetime(f_t["target_date"]))
    y0 = gg["close"].iloc[-1]
    fig.add_trace(go.Scatter(x=x0, y=[y0] + list(f_t["price_q0.9"]), line=dict(width=0), showlegend=False,
                             hoverinfo="skip"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x0, y=[y0] + list(f_t["price_q0.1"]), fill="tonexty", line=dict(width=0),
                             fillcolor="rgba(42,111,219,0.18)", name="Intervalo p10–p90"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x0, y=[y0] + list(f_t["price_q0.5"]), name="Pronóstico (mediana)",
                             line=dict(color=BLUE, dash="dash", width=2), mode="lines+markers"), row=1, col=1)
    fig.add_trace(go.Scatter(x=gg.index, y=_rsi(close).loc[gg.index], name="RSI 14", line=dict(color="#8e44ad")),
                  row=2, col=1)
    fig.add_hrect(y0=70, y1=100, fillcolor=RED, opacity=0.07, line_width=0, row=2, col=1)
    fig.add_hrect(y0=0, y1=30, fillcolor=GREEN, opacity=0.07, line_width=0, row=2, col=1)
    fig.update_layout(xaxis_rangeslider_visible=False)
    fig.update_yaxes(range=[0, 100], row=2, col=1)
    st.plotly_chart(compact(fig, 640), width="stretch")
    how_to(X.HOW_TO_READ_STOCK_CHART)

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Noticias recientes")
        nd = load_news(tick, mk)
        if nd.empty:
            st.caption("No hay notas disponibles.")
        else:
            st.caption(f"Tono promedio {nd['sentiment'].mean():+.2f} (−1 negativo · +1 positivo). "
                       "Información contextual; no forma parte del conjunto de predictores.")
            for _, r in nd.head(8).iterrows():
                icon = "🟢" if r["sentiment"] > 0.15 else "🔴" if r["sentiment"] < -0.15 else "⚪"
                when = r["published"].strftime("%d-%b") if pd.notna(r["published"]) else ""
                st.markdown(f"{icon} [{r['title']}]({r['url']}) <span style='color:{GRAY};font-size:0.8em'>"
                            f"· {r['source']} · {when}</span>", unsafe_allow_html=True)
    with right:
        st.subheader("Ventaja competitiva (moat)")
        if tick.endswith("-USD"):
            st.caption("No aplica a criptomonedas.")
        else:
            mt = load_moat(tick)
            if not mt.empty:
                r = mt.iloc[0]
                fmt = {"Deuda LP / Utilidad neta": "{:.1f}x", "D&A / Utilidad bruta": "{:.0%}",
                       "Margen bruto %": "{:.0f}%", "ROE %": "{:.0f}%", "P/E": "{:.1f}", "P/B": "{:.1f}"}
                rows = [(k, (f.format(r[k]) if pd.notna(r.get(k)) and r.get(k) is not None else "–"))
                        for k, f in fmt.items()]
                st.dataframe(pd.DataFrame(rows, columns=["Indicador", "Valor"]), hide_index=True, width="stretch")
                st.markdown("**Moat probable** ✅" if r.get("Moat probable") else "**Moat probable** ✗")
                st.caption("Criterio de Jiménez-Preciado et al. (2022): bajo endeudamiento de largo plazo respecto a la "
                           "utilidad neta y baja depreciación respecto a la utilidad bruta. Información contextual; "
                           "no forma parte del conjunto de predictores.")


# =====================================================================
# 3. ENTORNO ECONÓMICO
# =====================================================================
with tabs[2]:
    st.info("El modelo **incorpora** estas variables: la variación a 90 días de las tasas de ~40 bancos centrales, el "
            "ciclo monetario global, los diferenciales de tasas frente a la Fed y los indicadores de estrés de FRED.")
    rates = load_rates()
    fr = load_fred()
    # --- síntesis del régimen macrofinanciero ---
    _chg = (rates - rates.shift(90)) * 100
    _b = (((_chg < 0).sum(axis=1) - (_chg > 0).sum(axis=1)) / _chg.notna().sum(axis=1)).dropna().iloc[-1]
    parts = [f"ciclo monetario global {'expansivo' if _b > 0.15 else 'restrictivo' if _b < -0.15 else 'neutral'} "
             f"(difusión {_b:+.0%})"]
    if not fr.empty:
        def _p(sid):
            x = fr[sid].dropna()
            x = x.rolling(30).mean().dropna() if sid == "USEPUINDXD" else x
            return (x.loc["2010":] < x.iloc[-1]).mean(), x.iloc[-1]
        if "BAA10Y" in fr:
            q, v = _p("BAA10Y")
            parts.append(f"estrés crediticio {'elevado' if q > 0.7 else 'bajo' if q < 0.3 else 'moderado'} "
                         f"(diferencial Baa {v:.2f} pp, percentil {q:.0%})")
        if "USEPUINDXD" in fr:
            q, _ = _p("USEPUINDXD")
            parts.append(f"incertidumbre de política {'elevada' if q > 0.7 else 'baja' if q < 0.3 else 'moderada'} "
                         f"(percentil {q:.0%})")
        if "T10Y2Y" in fr:
            v = fr["T10Y2Y"].dropna().iloc[-1]
            parts.append(f"curva {'invertida' if v < 0 else 'con pendiente positiva'} (10a − 2a: {v:+.2f} pp)")
        if "DFII10" in fr:
            q, v = _p("DFII10")
            parts.append(f"tasa real a 10 años {'alta' if q > 0.7 else 'baja' if q < 0.3 else 'intermedia'} "
                         f"({v:.2f}%, percentil {q:.0%})")
    with st.container(border=True):
        st.markdown("##### Síntesis del entorno")
        st.markdown("Régimen actual: " + "; ".join(parts) + ".")
        st.caption("Percentiles calculados sobre la historia desde 2010. Interpretación de cada indicador en las "
                   "secciones siguientes.")
    since = st.slider("Periodo desde", 2010, pd.Timestamp.today().year, 2018)

    st.subheader("Bancos centrales principales")
    key = [a for a in ["US", "XM", "MX", "GB", "JP", "BR"] if a in rates.columns]
    kc = st.columns(len(key))
    for col, a in zip(kc, key):
        s = rates[a].dropna()
        ch90 = (s.iloc[-1] - s.asof(s.index[-1] - pd.Timedelta(days=90))) * 100
        moves = s[s.diff().fillna(0) != 0]
        col.metric(central_banks.BANKS.get(a, a).split(" (")[0], f"{s.iloc[-1]:.2f}%",
                   f"{ch90:+.0f} pb en 90 d" if ch90 else None, delta_color="inverse",
                   help=f"Último movimiento: {moves.index[-1].date() if len(moves) else 'n/d'}")
        if not ch90:
            col.caption("Sin cambio en 90 días")

    sel = st.multiselect("Comparar tasas de política", list(rates.columns), default=key,
                         format_func=lambda a: central_banks.BANKS.get(a, a))
    if sel:
        r = rates.loc[str(since):, sel].resample("W").last()
        fig = go.Figure([go.Scatter(x=r.index, y=r[a], name=central_banks.BANKS.get(a, a).split(" (")[0],
                                    line_shape="hv") for a in sel])
        fig.update_layout(yaxis_title="Tasa de política (%)")
        st.plotly_chart(compact(fig, 400), width="stretch")
    how_to(X.HOW_TO_READ_RATES)

    st.subheader("Ciclo monetario global")
    chg = (rates - rates.shift(90)) * 100
    breadth = (((chg < 0).sum(axis=1) - (chg > 0).sum(axis=1)) / chg.notna().sum(axis=1)).loc[str(since):]
    bnow = breadth.dropna().iloc[-1]
    st.markdown(f"**Hoy: {bnow:+.0%}** → " + (
        "predominan los **recortes** de tasas (expansión de la liquidez global)." if bnow > 0.15
        else "predominan las **alzas** de tasas (endurecimiento monetario global)." if bnow < -0.15
        else "posturas **divergentes o en pausa**."))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=breadth.index, y=breadth.clip(lower=0), fill="tozeroy", line=dict(width=0),
                             fillcolor="rgba(30,158,90,.35)", name="Recortes"))
    fig.add_trace(go.Scatter(x=breadth.index, y=breadth.clip(upper=0), fill="tozeroy", line=dict(width=0),
                             fillcolor="rgba(208,69,58,.35)", name="Alzas"))
    fig.update_layout(yaxis_tickformat=".0%", yaxis_range=[-1, 1])
    st.plotly_chart(compact(fig, 260), width="stretch")
    how_to(X.HOW_TO_READ_CYCLE)

    with st.expander("Tabla completa de bancos centrales"):
        summ = central_banks.summary(rates)
        st.dataframe(summ.style.format({"Tasa actual %": "{:.2f}", "Cambio 3m (pb)": "{:+.0f}", "Cambio 12m (pb)": "{:+.0f}"})
                     .background_gradient(cmap="RdYlGn_r", subset=["Cambio 12m (pb)"], vmin=-200, vmax=200),
                     width="stretch", hide_index=True, height=420)
        st.caption("Fuente: BIS, base WS_CBPOL. Verde: recortes en 12 meses; rojo: alzas.")

    st.subheader("Indicadores de estrés financiero e incertidumbre (FRED)")
    if not fr.empty:
        cols2 = st.columns(2)
        for i, sid in enumerate([s for s in X.FRED_SERIES if s in fr.columns]):
            meta = X.FRED_SERIES[sid]
            s = fr[sid].dropna()
            s = s.rolling(30).mean().dropna() if sid == "USEPUINDXD" else s
            now = s.iloc[-1]
            pctile = (s.loc["2010":] < now).mean()
            level = "alto" if pctile > 0.7 else "bajo" if pctile < 0.3 else "intermedio"
            if sid == "T10Y2Y" and now < 0:
                level = "invertida"
            with cols2[i % 2].container(border=True):
                st.markdown(f"**{meta['titulo']}**")
                st.markdown(f"Último dato: **{now:.2f}** · nivel **{level}** (percentil {pctile:.0%} desde 2010)")
                ss = s.loc[str(since):]
                fig = go.Figure(go.Scatter(x=ss.index, y=ss, line=dict(color="#e67e22", width=1.6), name=sid))
                if sid == "T10Y2Y":
                    fig.add_hline(y=0, line_dash="dot", line_color=RED)
                fig.add_hline(y=float(s.loc["2010":].median()), line_dash="dot", line_color=GRAY,
                              annotation_text="mediana", annotation_position="top left")
                st.plotly_chart(compact(fig, 200), width="stretch")
                with st.expander("Definición e interpretación"):
                    st.markdown(f"{meta['que_es']}\n\n- **Alto:** {meta['alto']}\n- **Bajo:** {meta['bajo']}")


# =====================================================================
# 4. NOTICIAS (por sector → acción)
# =====================================================================
with tabs[3]:
    st.info("Las noticias son **información contextual** y no forman parte del conjunto de predictores: las fuentes "
            "gratuitas no ofrecen historia suficiente para validarlas. Se almacenan diariamente; con ~1 año de "
            "historia se evaluará su contribución marginal, siguiendo a Zúñiga-Cedillo et al. (2025) para el mercado "
            "mexicano.")
    sec_n = st.selectbox("Sector", sorted(FC["sector"].unique()), key="news_sector")
    tick_n = sorted(FC.loc[FC["sector"] == sec_n, "ticker"].unique())
    if st.button(f"Consultar noticias de {sec_n} ({len(tick_n)} emisoras)", type="primary"):
        st.session_state[f"news_{mk}_{sec_n}"] = {t: load_news(t, mk) for t in tick_n}
    loaded = st.session_state.get(f"news_{mk}_{sec_n}")
    if loaded:
        agg = pd.DataFrame({t: {"tono": d["sentiment"].mean() if not d.empty else np.nan, "notas": len(d)}
                            for t, d in loaded.items()}).T.sort_values("tono")
        fig = go.Figure(go.Bar(x=agg["tono"], y=agg.index, orientation="h",
                               marker_color=[GREEN if v > 0.05 else RED if v < -0.05 else GRAY for v in agg["tono"]],
                               text=[f"{int(n)} notas" for n in agg["notas"]], textposition="outside"))
        fig.update_layout(xaxis_title="Tono promedio de los titulares (−1 negativo · +1 positivo)", xaxis_range=[-1, 1])
        st.plotly_chart(compact(fig, max(220, 34 * len(agg))), width="stretch")
        for t in agg.index[::-1]:
            d = loaded[t]
            sig = FC[(FC["ticker"] == t) & (FC["horizon"] == (valid[0] if valid else hs[-1]))]["signal"]
            with st.expander(f"{t} · tono {agg.loc[t, 'tono']:+.2f} · señal: {sig.iloc[0] if len(sig) else '–'}"):
                if d.empty:
                    st.caption("No hay notas disponibles.")
                for _, r in d.iterrows():
                    icon = "🟢" if r["sentiment"] > 0.15 else "🔴" if r["sentiment"] < -0.15 else "⚪"
                    when = r["published"].strftime("%d-%b-%Y") if pd.notna(r["published"]) else ""
                    st.markdown(f"{icon} [{r['title']}]({r['url']}) <span style='color:{GRAY};font-size:0.8em'>"
                                f"· {r['source']} · {when}</span>", unsafe_allow_html=True)
        how_to("El **tono** se calcula con VADER (Hutto y Gilbert, 2014), un clasificador léxico de sentimiento que asigna "
               "a cada titular un puntaje de −1 (negativo) a +1 (positivo). Es una medida aproximada del sentimiento "
               "de prensa; los titulares neutros o técnicos se ubican cerca de 0.", "Medición del tono")
    else:
        st.caption("Seleccionar un sector para consultar las notas recientes de sus emisoras.")


# =====================================================================
# 5. VALIDACIÓN EMPÍRICA
# =====================================================================
with tabs[4]:
    st.markdown("Los resultados de esta sección son **fuera de muestra**: se obtienen mediante validación *walk-forward* "
                "con purga, sobre periodos no utilizados en la estimación.")
    experiments_table()
    diagnostics_section(mk)
    if GATE:
        st.subheader("Resultado por horizonte")
        gc = st.columns(len(GATE))
        for col, (h, v) in zip(gc, sorted(GATE.items())):
            with col.container(border=True):
                ev = evidence(h)
                st.markdown(f"### {hl(h)} {({'fuerte': '✅', 'moderada': '🟡'}).get(ev, '❌')}")
                st.markdown(f"**{({'fuerte': 'Evidencia fuerte', 'moderada': 'Evidencia moderada'}).get(ev, 'Sin evidencia')}**")
                lines = [f"- Ordenamiento superior al azar: **{'sí' if v['p_value_ic'] < 0.05 else 'no'}** "
                         f"(IC {v['ic']:.3f}, p={v['p_value_ic']:.3f})",
                         f"- Cartera long-short rentable: **{'sí' if v['sharpe_long_short'] >= 0.3 else 'no'}** "
                         f"(Sharpe {v['sharpe_long_short']:.2f}, p={v['p_value_sharpe']:.3f})"]
                if v.get("dsr") is not None:
                    lines.append(f"- Supera la corrección por {v.get('n_trials', '?')} pruebas: "
                                 f"**{'sí' if v['dsr'] >= CFG['gate'].get('min_dsr', 0.95) else 'no'}** "
                                 f"(Deflated Sharpe {v['dsr']:.0%})")
                lines.append(f"- Especificación: {v['engine']}" + (" · selección anidada" if v.get("method") == "nested" else ""))
                st.markdown("\n".join(lines))
        how_to("- **IC**: correlación de rangos entre pronóstico y retorno observado (0 = sin información; 0.03–0.10 es "
               "económicamente relevante).\n"
               "- **Sharpe long-short**: rendimiento por unidad de riesgo de la cartera larga en el quintil superior y "
               "corta en el inferior, neto de costos.\n"
               "- **p**: p-valor de la prueba de permutación frente a la hipótesis nula de ordenamiento aleatorio.\n"
               "- **Deflated Sharpe**: probabilidad de que el Sharpe verdadero sea positivo, corrigiendo por el número "
               "de especificaciones evaluadas (modelos × horizontes). Umbral: 95%.\n"
               "- **Selección anidada**: la especificación de cada bloque se elige sólo con bloques anteriores, lo que "
               "elimina el sesgo de selección *ex post*.\n"
               "- ✅ **Fuerte**: satisface todos los criterios. 🟡 **Moderada**: IC y Sharpe significativos, Deflated "
               "Sharpe inferior a 95%. ❌ **Ninguna**: no se rechaza la hipótesis nula.",
               "Definición de los indicadores")

    st.subheader("Seguimiento en tiempo real")
    live = load_tracking(mk, stamp, tuple((int(h), float(v.get("ic", 0.0))) for h, v in GATE.items()))
    if not live.empty:   # sólo horizontes vigentes (el de 1 día se retiró)
        live = live[live["horizon"].isin(CFG["horizons"])]
    if live.empty:
        st.info("Aún no vence ningún pronóstico registrado. Cada ejecución diaria almacena sus pronósticos, que se contrastan "
                "con el retorno realizado al llegar la fecha objetivo. Es la evaluación más estricta, pues no admite "
                "ninguna selección posterior.")
    else:
        cols = ["horizon", "fechas", "obs_independientes", "ic_real", "long_short_real", "cobertura_real", "z",
                "diagnostico"]
        st.dataframe(live[[c for c in cols if c in live]].assign(horizon=live["horizon"].map(hl)).rename(columns={
            "horizon": "Horizonte", "fechas": "Fechas de pronóstico", "obs_independientes": "Observaciones independientes",
            "ic_real": "IC realizado", "long_short_real": "Long-short realizado (prom.)",
            "cobertura_real": "Cobertura p10–p90", "z": "z frente al IC histórico", "diagnostico": "Diagnóstico"})
            .style.format({"IC realizado": "{:.3f}", "Long-short realizado (prom.)": "{:+.2%}",
                           "Cobertura p10–p90": "{:.0%}", "z frente al IC histórico": "{:+.2f}"}, na_rep="–"),
            hide_index=True, width="stretch")
        how_to("- **Observaciones independientes**: fechas de pronóstico no traslapadas (cada una posterior a la fecha "
               "objetivo de la anterior). Los pronósticos diarios a varios días comparten información y no son "
               "observaciones independientes.\n"
               "- **z frente al IC histórico**: distancia, en errores estándar, entre el IC realizado y el estimado fuera "
               "de muestra. Con n emisoras, el IC de una fecha tiene una desviación de ≈ 1/√(n−1) (≈ 0.30 con 12).\n"
               "- **Diagnóstico**: CUSUM unilateral (Page, 1954) sobre el IC estandarizado; señala *ruptura* ante un "
               "deterioro sostenido. Detectar un IC de 0.04 con 12 emisoras exige ~350 semanas independientes; "
               "el seguimiento opera como prueba de ruptura, no como confirmación.",
               "Interpretación del seguimiento")

    names = {"long_short": ("Cartera long-short (quintil superior − inferior)", BLUE, 3),
             "estrategia": ("Cartera larga (quintil superior)", GREEN, 1.6),
             "equiponderado": ("Cartera equiponderada del universo", GRAY, 1.4),
             "benchmark": (f"Índice {M.benchmark}", "#f0a202", 1.4)}
    nb = A["backtest_nested"]
    nb_h = sorted(nb["horizon"].unique()) if not nb.empty else []
    if nb_h:
        st.subheader("Desempeño simulado fuera de muestra (selección anidada, neto de costos)")
        h_bt = st.segmented_control("Horizonte", nb_h, default=h_sig if h_sig in nb_h else nb_h[-1],
                                    format_func=hl, key="bt_h") or nb_h[-1]
        bt = nb[nb["horizon"] == h_bt].drop(columns=["horizon"])
        bt.attrs["periods_per_year"] = float(bt.pop("ppy").iloc[0]) if "ppy" in bt else 252 / h_bt
        summ = evaluation.summarize_backtest(bt, h_bt)
        note = ("Misma serie que sustenta el resultado por horizonte: en cada bloque de validación se usa la "
                "especificación elegida sólo con bloques anteriores. Carteras formadas semanalmente y mantenidas "
                f"{hl(h_bt)} (traslapadas).")
    else:   # respaldo: simulación de la especificación diaria (antes de correr `stockcast compare`)
        bt = A["backtest"]
        summ = INFO.get("metrics", {}).get("backtest", {})
        if not bt.empty:
            st.subheader(f"Desempeño simulado fuera de muestra (rebalanceo cada {hl(CFG['backtest']['horizon'])}, "
                         "neto de costos)")
        note = ("Simulación de la especificación vigente sin selección anidada; para la serie anidada, ejecutar "
                "`stockcast compare`.")
    if not bt.empty:
        fig = go.Figure()
        for k, (label, color, w) in names.items():
            if k in bt:
                eq = (1 + bt[k]).cumprod()
                fig.add_trace(go.Scatter(x=bt.index, y=eq, name=label, line=dict(color=color, width=w)))
        fig.add_hline(y=1, line_color=GRAY, line_dash="dot")
        fig.update_layout(yaxis_type="log", yaxis_title="Valor de 1 unidad invertida (escala logarítmica)")
        st.plotly_chart(compact(fig, 380), width="stretch")
        if summ:
            label_map = {k: v[0] for k, v in names.items()}
            tb = pd.DataFrame(summ).T.rename(index=label_map).rename(columns={
                "retorno_total": "Rendimiento acumulado", "cagr": "Tasa anual compuesta", "sharpe": "Sharpe",
                "max_drawdown": "Drawdown máximo"})
            st.dataframe(tb.style.format({"Rendimiento acumulado": "{:+.1%}", "Tasa anual compuesta": "{:+.1%}",
                                          "Sharpe": "{:.2f}", "Drawdown máximo": "{:.1%}"}), width="stretch")
        st.caption(note)
        how_to("- La **cartera long-short** (línea azul) aísla el contenido predictivo del ordenamiento: su rendimiento "
               "depende del diferencial entre quintiles y no de la dirección del mercado.\n"
               "- La **cartera larga** combina ese diferencial con la exposición al mercado (beta).\n"
               "- Una trayectoria creciente y estable de la cartera long-short indica un ordenamiento informativo.\n"
               "- **Escala logarítmica**: pendientes iguales equivalen a tasas de crecimiento iguales, lo que permite "
               "comparar carteras con rendimientos acumulados muy distintos.\n"
               "- **Drawdown máximo**: mayor pérdida acumulada desde un máximo previo.\n"
               f"- Neto de {M.cost_bps if M.cost_bps is not None else CFG['backtest']['cost_bps']:g} pb por operación "
               "sobre la rotación neta y de 50 pb anuales por préstamo de valores.")

    if A["ablation"]:
        st.subheader("Contribución marginal por familia de variables (ablación)")
        contrib = pd.DataFrame(A["ablation"]["contribution"])
        tab = pd.DataFrame({
            "Familia": contrib["grupo"].map(lambda g: GROUPS.get(g, g).split(" (")[0]),
            "Aporte al IC": contrib["aporte_ic"], "Aporte al Sharpe": contrib["aporte_sharpe"]})
        st.dataframe(tab.style.format({"Aporte al IC": "{:+.4f}", "Aporte al Sharpe": "{:+.2f}"}),
                     hide_index=True, width="stretch")
        how_to("Cada familia se excluye por separado y el modelo se reestima. **Aporte** = deterioro del IC o del Sharpe "
               "long-short fuera de muestra al excluirla (promedio entre horizontes); positivo indica que la familia "
               "contiene información. Medida descriptiva: todas las familias se conservan, porque excluirlas con estos mismos "
               "resultados sería una selección no anidada; las diferencias suelen ser menores que el error de estimación "
               "del Sharpe (Lo, 2002).")

    imp = A["importance"]
    if not imp.empty:
        st.subheader("Importancia de las variables")
        h_sel = st.segmented_control("Horizonte", list(imp.columns), default=imp.columns[-1],
                                     format_func=lambda c: hl(c.lstrip("h")), key="imp_h") or imp.columns[-1]
        top = imp[h_sel].sort_values().tail(15)
        info = glossary.table(top.index).set_index("variable")
        fig = go.Figure(go.Bar(
            x=top / imp[h_sel].sum(), y=[info.loc[c, "nombre"] for c in top.index], orientation="h",
            marker_color=[{"Técnicos de la acción": BLUE, "Mercado y macro": "#f0a202",
                           "Tasas de bancos centrales": "#7d4cdb"}.get(info.loc[c, "grupo"], "#1a9e9e") for c in top.index],
            customdata=[[c, info.loc[c, "descripcion"], info.loc[c, "grupo"]] for c in top.index],
            hovertemplate="<b>%{y}</b><br>%{customdata[1]}<br><i>%{customdata[2]}</i> · peso %{x:.1%}<extra></extra>"))
        fig.update_layout(xaxis_tickformat=".0%", xaxis_title="Importancia relativa", hovermode="closest")
        st.plotly_chart(compact(fig, 480), width="stretch")
        st.caption("Color por familia: azul, técnicos; naranja, mercado y macro; morado, bancos centrales; turquesa, "
                   "estrés financiero e incertidumbre (FRED). Medida: ganancia de información (LightGBM) o |coeficiente "
                   "estandarizado| (Ridge), normalizada a 100%. La definición de cada variable aparece al posicionar el cursor.")

    with st.expander("Anexo técnico: comparación de especificaciones"):
        cmp = A["comparison"]
        if cmp.empty:
            st.caption("Para generarla: `stockcast compare`.")
        else:
            show = cmp.rename(columns={"horizon": "Horizonte (días)", "engine": "Especificación", "ic": "IC", "p_value_ic": "p IC",
                                       "dsr": "Deflated Sharpe",
                                       "sharpe_long_short": "Sharpe L/S", "p_value_sharpe": "p Sharpe",
                                       "hit_rate": "Acierto direccional", "hit_always_up": "Regla 'siempre sube'",
                                       "coverage": "Cobertura p10–p90", "seconds": "Segundos"})
            keep = [c for c in ["Horizonte (días)", "Especificación", "IC", "p IC", "Sharpe L/S", "p Sharpe", "Deflated Sharpe",
                                "Acierto direccional",
                                "Regla 'siempre sube'", "Cobertura p10–p90", "Segundos"] if c in show]
            st.dataframe(show[keep].style.format(precision=3, na_rep="–"), hide_index=True, width="stretch")
            st.caption("naive: caminata aleatoria (retorno esperado nulo); momentum: retorno de 6 meses; ridge: regresión lineal "
                       "regularizada; lightgbm: gradient boosting cuantil; ensemble: promedio de lightgbm y ridge; nested: "
                       "selección anidada (especificación en uso). Ninguna especificación supera a la regla 'siempre sube' "
                       "en acierto direccional; el contenido predictivo reside en el ordenamiento relativo (IC).")


# =====================================================================
# 6. METODOLOGÍA
# =====================================================================
with tabs[5]:
    st.markdown(X.METHOD)
    st.subheader("Glosario de conceptos")
    gcols = st.columns(2)
    for i, (k, v) in enumerate(X.CONCEPTS.items()):
        with gcols[i % 2].expander(k):
            st.markdown(v)
    st.subheader("Diccionario de variables del mercado")
    cols_used = list(A["importance"].index) if not A["importance"].empty else []
    if cols_used:
        dic = glossary.table(cols_used)
        q = st.text_input("Buscar variable", placeholder="p. ej., volatilidad, Fed, dólar, momentum")
        if q:
            dic = dic[dic.apply(lambda r: q.lower() in " ".join(map(str, r.values)).lower(), axis=1)]
        st.dataframe(dic.rename(columns={"variable": "Código", "nombre": "Nombre", "descripcion": "Definición",
                                         "grupo": "Familia"})[["Familia", "Nombre", "Definición", "Código"]],
                     hide_index=True, width="stretch", height=min(45 + 35 * len(dic), 560))
        st.caption(f"{len(dic)} variables en este mercado. Diccionario completo: docs/VARIABLES.md")

    st.divider()
    st.subheader("Créditos")
    st.markdown(X.CREDITS)
    st.subheader("Referencias")
    st.caption("† Línea de investigación de la Escuela Superior de Economía (IPN) incorporada en el sistema.")
    st.markdown("\n".join(f"- {r}" for r in X.REFERENCES))
