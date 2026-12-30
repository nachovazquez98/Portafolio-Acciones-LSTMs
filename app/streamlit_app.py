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


def _fresh_stockcast() -> None:
    """Streamlit conserva los módulos importados entre actualizaciones del código publicado: si algún archivo de
    src/stockcast cambió desde la última carga, los módulos se descargan para importarlos de nuevo."""
    src = Path(__file__).resolve().parents[1] / "src" / "stockcast"
    stamp = max(f.stat().st_mtime for f in src.rglob("*.py"))
    pkg = sys.modules.get("stockcast")
    if pkg is not None and getattr(pkg, "_panel_stamp", None) != stamp:
        for name in [n for n in sys.modules if n == "stockcast" or n.startswith("stockcast.")]:
            del sys.modules[name]
    import stockcast
    stockcast._panel_stamp = stamp


_fresh_stockcast()
from stockcast import config, evaluation, experiments, glossary, pipeline, tracking  # noqa: E402
from stockcast.ablation import GROUPS as FAMILIES  # noqa: E402
from stockcast.data import central_banks, fred, fundamentals, market, news  # noqa: E402
from stockcast.features import _rsi  # noqa: E402

st.set_page_config(page_title="stockcast", page_icon="📈", layout="wide")
from stockcast import publication  # noqa: E402

PUBLIC = publication.is_public()   # versión publicada (Streamlit Community Cloud): datos de la rama datos-publicados
if PUBLIC:
    import os as _os
    _os.environ["STOCKCAST_OFFLINE"] = "1"   # sin descargas de listas de índices: se usan las de la copia publicada


@st.cache_data(ttl=3600, show_spinner="Descargando los datos publicados…")
def published_stamp() -> dict:
    """Copia publicada vigente; se revisa cada hora (stockcast.publication)."""
    return publication.ensure()


PUB = published_stamp() if PUBLIC else {}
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


PLAZO_LABEL = {1: "1 mes", 3: "3 meses", 6: "6 meses", 9: "9 meses", 12: "1 año", 18: "año y medio", 24: "2 años",
               36: "3 años", 48: "4 años", 60: "5 años"}
META_LABEL = {"corto": "Corto plazo", "mediano": "Mediano plazo", "largo": "Largo plazo"}
META_DEFAULT = {"corto": 12, "mediano": 36, "largo": 60}
POR_CONFIRMAR = ("Supuestos pendientes de confirmación en la aplicación de BBVA: si BBVA Trader cobra custodia o cuota de supervisión "
                 "(200 pesos + IVA al mes); compra por monto con fracciones y comisión mínima por orden; primera compra "
                 "de 3 mil pesos; costo real de los fondos de renta variable de BBVA (se supone 2.6% anual); mínimos y "
                 "permanencia de los fondos de deuda de BBVA. Las cifras se recalculan al confirmarlos.")


def _platform(name: str) -> str:
    if "Cetesdirecto" in name:
        return "Cetesdirecto"
    if name.startswith("Fondo"):
        return "Fondos de BBVA"
    if name.endswith("(BBVA Trader)"):
        return "BBVA Trader"
    return name[name.rfind("(") + 1:].rstrip(")") if "(" in name else name   # plataforma configurable (§38)


PF_HELP = {
    "nombre": "Nombre con el que se identifica la plataforma en la compra propuesta (casa de bolsa o aplicación).",
    "comision": ("Porcentaje que cobra la plataforma por cada compra y cada venta. Aparece en la sección de "
                 "comisiones de su Guía de Servicios de Inversión o en el contrato (arts. 24 y 44 de las "
                 "disposiciones de la CNBV sobre servicios de inversión)."),
    "iva_incluido": ("Si no se marca, se suma el IVA de 16% a la comisión, a la comisión mínima y a la cuota "
                     "mensual, como en las tarifas que dicen «más IVA» (art. 1 de la Ley del IVA)."),
    "comision_minima": ("Cobro mínimo por operación, cuando el porcentaje da un monto menor. Si la guía lo menciona "
                        "sin cantidad, la cantidad se confirma con la plataforma."),
    "cuota_mensual": ("Cobro fijo cada mes por custodia, administración o mantenimiento de la cuenta mientras se "
                      "tengan acciones. Si depende del saldo o de la actividad («en su caso»), conviene calcular con "
                      "y sin el cobro."),
    "orden_minima": "Monto mínimo por compra. Si una compra es menor, ese dinero se invierte en CETES.",
    "primera_compra": ("Monto mínimo de la primera compra o del depósito inicial. Mientras no se alcanza, la parte "
                       "de acciones se invierte en CETES."),
    "fracciones": ("Se marca si la plataforma permite comprar fracciones de un título. Si no, se compran títulos "
                   "completos y lo que no alcanza para un título se invierte en CETES."),
}
PF_PROCEDURE = (
    "1. **Guía de Servicios de Inversión.** Las entidades que prestan servicios de inversión entregan esta guía antes de "
    "prestar el servicio o indican la página electrónica donde se consulta (art. 24), y en ella informan las comisiones "
    "que cobran (art. 44; Disposiciones de carácter general aplicables a las entidades financieras y demás personas que "
    "proporcionen servicios de inversión, CNBV, DOF del 9 de enero de 2015 y sus reformas). Se consulta la sección de "
    "comisiones, costos o cargos del servicio de ejecución de operaciones, sin asesoría.\n"
    "2. **Contrato.** El contrato de intermediación y sus anexos establecen las comisiones pactadas; los contratos de "
    "adhesión de las entidades financieras se consultan en el Registro de Contratos de Adhesión (RECA) de CONDUSEF.\n"
    "3. **Comprobante de una operación.** Si ya existe una compra, su comprobante o el estado de cuenta permiten "
    "verificar la comisión efectivamente cobrada y su IVA.\n"
    "4. **Atención a clientes.** Los datos que no consten en los documentos se solicitan por escrito: porcentaje por "
    "compra y por venta y si incluye IVA; comisión mínima por operación; cuotas de custodia, administración o "
    "inactividad y sus condiciones; monto mínimo por orden y de apertura; y admisión de fracciones de título.\n"
    "5. **Documentos revisados en este proyecto.** GBM+: Guía de Servicios de Inversión de GBM (septiembre de 2026), "
    "corretaje de hasta 0.25% + IVA por compra y por venta, sin custodia ni primera compra mínima. Actinver Trade: Guía "
    "de Servicios de Inversión de Actinver (versión 26.1.3, §6.4), corretaje de 0.25% + IVA (operación acumulada de "
    "hasta un millón de pesos en 30 días), sin cuota de administración ni custodia, y «comisiones mínimas por "
    "compraventa de acciones» sin importe publicado.")


def _pf_name(text: str) -> str:
    import re
    return re.sub(r"[()\[\]*_`#<>|$\\]", "", text or "").strip()[:40] or "Plataforma de ejemplo"


def platform_form() -> dict:
    """Plataforma de renta variable configurable (§38): costos capturados por el usuario; valores iniciales de
    ejemplo (plazos.PLATFORM_EXAMPLE)."""
    from stockcast import plazos as P
    ex = P.PLATFORM_EXAMPLE
    with st.container(border=True):
        st.markdown("**Paso 3 · Plataforma de renta variable y sus costos**")
        if st.button("Restablecer los valores de ejemplo", key="pf_reset"):
            for k, v in ex.items():
                st.session_state[f"pf_{k}"] = v
        for k, v in ex.items():
            st.session_state.setdefault(f"pf_{k}", v)
        a, b, c = st.columns(3)
        pf = {"nombre": _pf_name(a.text_input("Nombre de la plataforma", key="pf_nombre", max_chars=40,
                                               help=PF_HELP["nombre"])),
              "comision": b.number_input("Comisión por compra y por venta (% del monto)", 0.0, 5.0, step=0.01,
                                         format="%.3f", key="pf_comision", help=PF_HELP["comision"]),
              "iva_incluido": c.checkbox("La comisión y las cuotas ya incluyen IVA", key="pf_iva_incluido",
                                         help=PF_HELP["iva_incluido"])}
        a, b, c = st.columns(3)
        pf["comision_minima"] = a.number_input("Comisión mínima por operación (pesos)", 0.0, 10_000.0, step=5.0,
                                               key="pf_comision_minima", help=PF_HELP["comision_minima"])
        pf["cuota_mensual"] = b.number_input("Cuota mensual fija (pesos)", 0.0, 10_000.0, step=10.0,
                                             key="pf_cuota_mensual", help=PF_HELP["cuota_mensual"])
        pf["orden_minima"] = c.number_input("Monto mínimo por orden (pesos)", 0.0, 100_000.0, step=50.0,
                                            key="pf_orden_minima", help=PF_HELP["orden_minima"])
        a, b, _ = st.columns(3)
        pf["primera_compra"] = a.number_input("Primera compra mínima (pesos)", 0.0, 1_000_000.0, step=500.0,
                                              key="pf_primera_compra", help=PF_HELP["primera_compra"])
        pf["fracciones"] = b.checkbox("Compra de fracciones de título", key="pf_fracciones", help=PF_HELP["fracciones"])
        k = P.platform_costs(pf)
        if all(pf[f] == ex[f] for f in ex if f != "nombre"):
            st.caption(("Valores de ejemplo: son la tarifa máxima publicada por GBM+ (Guía de Servicios de "
                        "Inversión, septiembre de 2026), la única plataforma de acciones con costos confirmados en "
                        "este proyecto. Se reemplazan por los de la plataforma propia."))
        else:
            st.caption(("Costos indicados por el usuario. La aplicación no los verifica; la recomendación usa esos "
                        "valores."))
        st.caption(f"Costo con IVA que se simula: {100 * k['commission']:.3f}% por compra y por venta"
                   + (f", con mínimo de {k['min_fee']:,.2f} pesos por operación" if k["min_fee"] else "")
                   + (f"; cuota de {k['monthly_fee']:,.2f} pesos al mes con posición" if k["monthly_fee"] else "")
                   + (f"; orden mínima de {k['min_order']:,.0f} pesos" if k["min_order"] else "")
                   + (f"; primera compra de {k['first']:,.0f} pesos" if k["first"] else "")
                   + ("; compra en fracciones." if k["fractions"] else "; compra en títulos completos."))
        how_to(PF_PROCEDURE, "Procedimiento para obtener los costos de la plataforma")
    return pf


GUIA_CARTERA = (
    ("1. **Cartera guardada (opcional).** La primera quincena se omite. En las siguientes se carga el archivo que se "
     "descargó con «Guardar la cartera»; así se recuperan la aportación, las metas, los costos de la plataforma y "
     "los montos.\n2. **Aportación, opción y metas.** Se indica cuánto se invierte en la quincena, la opción de "
     "inversión y, para cada meta (corto, mediano y largo plazo), su plazo y qué porcentaje del dinero recibe.\n3. "
     "**Plataforma de renta variable y sus costos.** Se indican el nombre y las comisiones de la plataforma donde se "
     "compran las acciones. Si falta algún dato, el «Procedimiento para obtener los costos de la plataforma» explica "
     "dónde encontrarlo; mientras tanto se usan los valores de ejemplo.\n4. **Recomendación por meta.** Para cada "
     "meta se indica qué parte va a acciones y qué parte a deuda del gobierno, con su resultado en las simulaciones; "
     "la tabla compara las opciones.\n5. **Montos actuales.** La primera quincena, los montos son cero. Después, "
     "cada monto es el valor que muestra la plataforma correspondiente.\n6. **Compra de la quincena.** La tabla "
     "indica, para cada meta, qué instrumento comprar, en qué plataforma, cuántos títulos y por qué monto. Las "
     "compras se hacen a mano en cada plataforma: el panel no envía órdenes.\n7. **Guardar la cartera.** El botón "
     "descarga un archivo con la aportación, las metas, los costos y los montos después de la compra. El archivo se "
     "queda en el dispositivo del usuario; el panel no lo guarda en el servidor.\n\n| Dato | Dónde se obtiene "
     "|\n|---|---|\n| Aportación de la quincena | Presupuesto del usuario |\n| Plazo y porcentaje de cada meta | "
     "Decisión del usuario |\n| Costos de la plataforma de renta variable | Guía de Servicios de Inversión, "
     "contrato o atención a clientes |\n| Valor actual de cada instrumento | Sección de posiciones o estado de "
     "cuenta de Cetesdirecto y de la plataforma |\n\n**Términos**\n- *Rendimiento real:* lo que se gana después "
     "de descontar la inflación, medida con la UDI.\n- *Escenario desfavorable (cuantil 5%):* resultado que sólo 5 "
     "de cada 100 periodos simulados tuvieron por debajo. Es el criterio para elegir la combinación.\n- *Escenario "
     "central (mediana):* resultado típico; la mitad de los periodos tuvo un resultado igual o mayor.\n- *Renta "
     "variable:* inversión en acciones de empresas mediante fondos que cotizan en bolsa (ETF); su precio sube y baja "
     "con el mercado.\n- *Deuda gubernamental:* préstamos al Gobierno Federal (CETES, Bonos M y Udibonos), "
     "comprados en Cetesdirecto.\n- *Título:* unidad mínima de compra de un instrumento."))


def _load_saved(opts: list[str]) -> None:
    """Carga de la cartera guardada (JSON) o del registro anterior (CSV): restablece los controles y las tenencias una
    sola vez por archivo (plazos.parse_cartera)."""
    from stockcast import plazos as P
    up = st.file_uploader("Cartera guardada (archivo JSON de este panel) o registro anterior (CSV)", type=["json", "csv"],
                          key="meta_archivo", help="Archivo descargado con «Guardar la cartera» en una quincena anterior. "
                          "Restablece la aportación, las metas, los costos de la plataforma y los montos.")
    if up is None:
        st.session_state.pop("_meta_sig", None)
        st.session_state.pop("_meta_hold", None)
        st.session_state.pop("_meta_notes", None)
        return
    import hashlib
    raw = up.getvalue()
    sig = hashlib.sha256(raw).hexdigest()[:12]
    if st.session_state.get("_meta_sig") != sig:
        try:
            state, hold, notes = P.parse_cartera(raw, up.name, opts)
        except Exception as e:   # archivo dañado o de otro formato: no se modifica el estado
            state, hold, notes = {}, {}, [f"No fue posible leer el archivo ({type(e).__name__})."]
        st.session_state.update(state)
        st.session_state.update({"_meta_sig": sig, "_meta_hold": hold, "_meta_notes": notes})
    for n in st.session_state.get("_meta_notes") or []:
        st.warning(n)
    hold = st.session_state.get("_meta_hold") or {}
    if hold:
        st.caption(f"Cartera cargada: {len(hold)} tenencias por meta e instrumento, {sum(hold.values()):,.0f} pesos.")


def plazo_section(src: dict):
    """«Mi cartera», modo por plazo: aportación total de la quincena repartida entre metas de corto, mediano y largo
    plazo; opción A (Cetesdirecto + BBVA, E32) y B (todo en BBVA, E32c); compra de la quincena con una sola cuenta de
    BBVA Trader (PREREGISTRO §28–§31)."""
    from stockcast import plazos as P
    st.markdown("El ahorro de cada quincena se reparte entre metas con plazo definido. Para cada meta se elige la "
                "combinación de deuda y acciones con el mejor resultado en el escenario desfavorable (cuantil 5%) al "
                f"simular aportaciones quincenales de {sim_years()} (criterio de «seguridad primero»; Kataoka, 1963).")
    opts = [o for o in "ABCD" if o in src]
    bbva = any(o in opts for o in "AB")
    if bbva:
        st.caption(POR_CONFIRMAR)
    else:
        st.caption(("Deuda del gobierno en Cetesdirecto: sin comisiones y desde 100 pesos (según sus documentos "
                    "oficiales). Las acciones se compran en la plataforma que se elija, con las comisiones que se "
                    "indiquen en «Plataforma de renta variable y sus costos»; los valores iniciales son de ejemplo."))
    how_to(GUIA_CARTERA, "Guía de uso de «Mi cartera»")
    st.markdown("**Paso 1 · Cartera guardada (opcional)**")
    _load_saved(opts)
    st.session_state.setdefault("meta_total", 3_000.0)
    if st.session_state.get("meta_opt") not in opts:
        st.session_state["meta_opt"] = opts[0]
    for cls in P.CLASSES:
        st.session_state.setdefault(f"meta_h_{cls}", META_DEFAULT[cls])
        st.session_state.setdefault(f"meta_s_{cls}", round(100 / 3, 1))
    st.markdown("**Paso 2 · Aportación, opción y metas**")
    c1, c2, c3 = st.columns([1, 1.5, 1.3])
    total = c1.number_input("Aportación total de esta quincena (MXN)", 100.0, 1_000_000.0, step=100.0, key="meta_total",
                            help=("Dinero de la quincena que se destina a invertir; puede cambiar de una quincena a "
                                  "otra."))
    opt = c2.radio("Opción de inversión", opts, format_func=P.OPTION_NAMES.get, key="meta_opt",
                   help=("Cetesdirecto y plataforma elegida: la combinación recomendada, con las acciones en la "
                         "plataforma indicada. Sólo Cetesdirecto: sólo deuda del gobierno, sin intermediario (0% en "
                         "acciones).") + (" A: deuda en Cetesdirecto y renta variable en BBVA. B: todos los instrumentos "
                                        "dentro de BBVA." if bbva else ""))
    cust = P.CUSTODY_OPTIONS[0] if not bbva else c3.radio("Cobro de custodia en BBVA Trader", P.CUSTODY_OPTIONS,
                    help=("Cuota de supervisión de 200 pesos + IVA al mes «en su caso» (Guía de Servicios de BBVA). "
                          "Mientras no se confirme, se usa la combinación con el mejor resultado en el peor "
                          "escenario (criterio maximin; Wald, 1950)."))
    cols = st.columns(3)
    horizons, shares = {}, {}
    for col, cls in zip(cols, P.CLASSES):
        horizons[cls] = col.selectbox(f"Horizonte · {META_LABEL[cls].lower()}", P.CLASSES[cls],
                                      format_func=PLAZO_LABEL.get, key=f"meta_h_{cls}")
        shares[cls] = col.number_input(f"Porcentaje de la aportación · {META_LABEL[cls].lower()}", 0.0, 100.0,
                                       step=1.0, key=f"meta_s_{cls}")
    tot = sum(shares.values())
    if tot <= 0:
        st.error("Se requiere un porcentaje mayor que cero en al menos una meta.")
        return
    amounts = {cls: total * shares[cls] / tot for cls in P.CLASSES if shares[cls] > 0}
    if abs(tot - 100) > 0.5:
        st.caption(f"Los porcentajes suman {tot:.1f}; se reescalan a 100.")
    pf = platform_form() if "C" in opts else None
    pf_items = tuple(sorted(pf.items())) if pf else ()
    recs = {cls: {o: (platform_rec(horizons[cls], round(float(a), 2), pf_items, o == "D") if o in LIVE
                      else P.recommend(src[o], horizons[cls], a, cust, o)) for o in opts}
            for cls, a in amounts.items()}
    rows = []
    for cls, a in amounts.items():
        for o in opts:
            r, c = recs[cls][o], recs[cls][o]["eleccion"]
            row = {"Meta": META_LABEL[cls], "Horizonte": PLAZO_LABEL[r["plazo"]], "Aportación": a, "Opción": o,
                   "Proporción en renta variable": c["acciones"], "Vehículo de renta variable": r["vehiculo"] or "—",
                   "Rendimiento real, cuantil 5%": c["cuantil_5"], "Rendimiento real, mediana": c["mediana_real"],
                   "Periodos por encima de la inflación": c["gana_inflacion"]}
            if any(x not in LIVE for x in opts):   # malla precalculada (opciones A y B)
                row["Aportación mínima con mediana real no negativa"] = (
                    "no aplica (cálculo en vivo)" if o in LIVE else
                    f"{r['monto_minimo']:,}" if r["monto_minimo"] else "no se alcanza en la malla")
            rows.append(row)
    st.markdown(f"**Paso 4 · Recomendación por meta** · {P.OPTION_NAMES[opt]}")
    if opt in LIVE and (ctx := platform_ctx()) is not None:
        from stockcast.ficha import fecha
        st.caption(f"Cálculo con precios del {fecha(ctx['inicio'])} al {fecha(ctx['fin'])}. La parte en acciones se "
                   "calcula de nuevo en cada consulta con el monto, el plazo y las comisiones indicadas, y cambia con "
                   "cada actualización diaria de precios. Los instrumentos se eligieron con pruebas: los demás ETF, "
                   "FIBRAs y acciones disponibles no pasaron la prueba para incluirse (E32e–E35, §34–§42; E37, §46).")
    lines = []
    for cls, a in amounts.items():
        r, c = recs[cls][opt], recs[cls][opt]["eleccion"]
        e = c["acciones"]
        debt_txt = ("deuda gubernamental (fondos de deuda de BBVA)" if opt == "B" else
                    ("CETES" if r["plazo"] < P.DIRECT_BONDS_FROM else "CETES, Bonos M y Udibonos") + " en Cetesdirecto")
        mix = (f"100% en {debt_txt}" if e == 0 else
               f"{e:.0%} en renta variable ({P.equity_names()}, en {r['vehiculo']}) y {1 - e:.0%} en {debt_txt}")
        lines.append(f"- **{META_LABEL[cls]} ({PLAZO_LABEL[r['plazo']]}; {a:,.0f} pesos por quincena):** {mix}. En las "
                     f"simulaciones, el rendimiento real acumulado fue de {c['cuantil_5']:+.1%} en el escenario "
                     f"desfavorable (cuantil 5%) y de {c['mediana_real']:+.1%} en el escenario central (mediana); el valor "
                     f"final superó a la inflación en {c['gana_inflacion']:.0%} de los periodos.")
    st.markdown("\n".join(lines))
    if opt != "B" and any(recs[c][opt]["eleccion"]["acciones"] == 0 for c in amounts):
        st.caption(("Una recomendación de 100% en CETES también es una inversión: los CETES pagan la tasa vigente de "
                    "su plazo.") + ("" if opt == "D" else
                               ("En las simulaciones, esa combinación tuvo el mejor resultado en el escenario "
                                "desfavorable para esa meta. Las acciones entran cuando mejoran ese resultado, lo "
                                "que ocurre en metas más largas.")))
    st.caption(("Comparación de las opciones por meta (rendimiento real acumulado al final del plazo; al pasar el "
                "cursor sobre el título de cada columna aparece su explicación):"))
    col_help = {"Proporción en renta variable": ("Porcentaje de la aportación que va a acciones; el resto va a "
                                                  "deuda del gobierno."),
                "Rendimiento real, cuantil 5%": ("Rendimiento acumulado después de inflación en el escenario "
                                                 "desfavorable: el 95% de los periodos simulados tuvo un resultado "
                                                 "mejor. Es el criterio para elegir la combinación."),
                "Rendimiento real, mediana": ("Rendimiento acumulado después de inflación en el escenario central: "
                                              "la mitad de los periodos tuvo un resultado igual o mayor."),
                "Periodos por encima de la inflación": ("Porcentaje de los periodos simulados en que el valor final "
                                                         "superó lo aportado, actualizado por la UDI.")}
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={"Aportación": st.column_config.NumberColumn(format="$%.0f")} |
                               {k: st.column_config.NumberColumn(format="percent", help=h) for k, h in col_help.items()})
    for cls, a in amounts.items():
        if a < P.MIN_ORDER:
            st.warning(f"{META_LABEL[cls]}: {a:,.0f} pesos es inferior al mínimo de 100 pesos por orden.")
        if recs[cls][opt]["tope_malla"]:
            st.caption(f"{META_LABEL[cls]}: la malla evaluada llega a {recs[cls][opt]['monto_malla']:,} pesos por "
                       "quincena; se emplea ese monto.")
        dev = recs[cls][opt]["eleccion"].get("desviacion_media") or 0.0
        if dev > P.BAND:
            st.warning(f"{META_LABEL[cls]}: con {a:,.0f} pesos por quincena, al comprar títulos completos no se "
                       "alcanza la proporción recomendada. En la simulación, al final del plazo el instrumento más "
                       f"alejado de su proporción se desvía en promedio {100 * dev:.0f} puntos porcentuales (margen "
                       f"aceptado: {100 * P.BAND:.0f} puntos, §28); la diferencia queda en CETES. La proporción indicada "
                       "es una meta; la real puede ser distinta.")
    if any(recs[c][opt]["vehiculo"] == "fondos de renta variable" for c in amounts):
        st.info(("En al menos una meta, las acciones se compran mediante fondos de BBVA: con ese monto, el cobro "
                 "mensual de BBVA Trader, si existe, supera el costo anual del fondo. El fondo específico (uno de "
                 "acciones de México y otro de EE. UU.) se identifica en la aplicación de BBVA."))

    st.markdown("**Paso 5 · Montos actuales**")
    st.caption(("Valor actual de cada instrumento: cero la primera quincena; después, el valor que muestra cada "
                "plataforma (al cargar la cartera guardada en el paso 1, la tabla se llena sola). La aportación de "
                "cada meta se reparte entre los instrumentos que están por debajo de su proporción, según lo que les "
                "falta."))
    live_c = opt == "C"
    costs = P.platform_costs(pf) if live_c else None
    reserve_name = f"Reserva para la primera compra en {pf['nombre']}" if live_c else P.RESERVE
    first_c = live_c and costs["first"] > 0
    if opt in LIVE:
        uses_trader = first_c and any(recs[c][opt]["vehiculo"] for c in amounts)
    else:
        uses_trader = any(recs[c][opt]["vehiculo"] == "BBVA Trader" for c in amounts)
    loaded = st.session_state.get("_meta_hold") or {}
    fam = P.instrument_family
    base = [{"Meta": META_LABEL[cls], "Instrumento": n,
             "Monto actual": float(loaded.get((META_LABEL[cls], fam(n)), 0.0))}
            for cls in amounts for n, w in zip(recs[cls][opt]["instrumentos"], recs[cls][opt]["pesos"])
            if w > 0 or loaded.get((META_LABEL[cls], fam(n)), 0.0) > 0]
    if uses_trader or loaded.get(("Reserva común", "Reserva"), 0.0) > 0:
        base.append({"Meta": "Reserva común", "Instrumento": reserve_name,
                     "Monto actual": float(loaded.get(("Reserva común", "Reserva"), 0.0))})
    used = {(b["Meta"], fam(b["Instrumento"])) for b in base}
    extra = [f"{mt} · {it} ({v:,.0f} pesos)" for (mt, it), v in loaded.items() if v > 0 and (mt, it) not in used]
    if extra:
        st.warning("Tenencias del archivo que no corresponden a las metas ni a la opción elegidas, y que no se "
                   "consideran en la compra: " + "; ".join(extra) + ".")
    base = pd.DataFrame(base)
    key = ("meta_hold_" + opt + "_" + st.session_state.get("_meta_sig", "") + "_"
           + "_".join(f"{c}{recs[c][opt]['plazo']}{recs[c][opt]['vehiculo']}" for c in amounts))
    hold = st.data_editor(base, key=key, hide_index=True, width="stretch", disabled=["Meta", "Instrumento"],
                          column_config={"Monto actual": st.column_config.NumberColumn(format="$%.0f", min_value=0.0)})
    hold = hold.assign(**{"Monto actual": pd.to_numeric(hold["Monto actual"], errors="coerce").fillna(0.0)})
    val = {(mt, it): float(v) for mt, it, v in zip(hold["Meta"], hold["Instrumento"], hold["Monto actual"])}
    spec = P.option_spec(opt)
    titled = opt in LIVE             # Cetesdirecto y plataforma configurable: títulos completos o fracciones (§32, §38)
    mins = {i: costs["min_order"] for i in spec["trader"]} if live_c and costs["min_order"] > 0 else None
    buckets = [{"aportacion": a, "pesos": recs[cls][opt]["pesos"], "trader": spec["trader"],
                "usa_trader": (first_c and recs[cls][opt]["vehiculo"] is not None) if opt in LIVE
                else recs[cls][opt]["vehiculo"] == "BBVA Trader",
                "sin_minimo": spec["trader"] if titled else (), "minimos": mins,
                "tenencias": np.array([val.get((META_LABEL[cls], n), 0.0) for n in recs[cls][opt]["instrumentos"]])}
               for cls, a in amounts.items()]
    started = any(b["tenencias"][list(spec["trader"])].sum() > 0 for b in buckets)
    if opt in LIVE:
        out = P.plan_quincena(buckets, val.get(("Reserva común", reserve_name), 0.0), started,
                              first=costs["first"] if live_c else 0.0, platform=pf["nombre"] if live_c else "",
                              reserve_place="CETES (Cetesdirecto)")
    else:
        out = P.plan_quincena(buckets, val.get(("Reserva común", P.RESERVE), 0.0), started)
    left = 0.0
    frac_any = bool(live_c and costs["fractions"])
    if titled:
        from stockcast import simplified
        base_px, close_date = etf_closes()
        udi = simplified.udi_value()
        buy = []
        for cls, alloc in zip(amounts, out["compras"]):
            names = recs[cls][opt]["instrumentos"]
            closes = {n: base_px[n.split(" (")[0]] for n in names if n.split(" (")[0] in base_px}
            unit = P.unit_prices(names, udi, closes)
            eq = np.array([live_c and n.split(" (")[0] in base_px for n in names])
            r = P.whole_titles(alloc, unit, np.where(eq, costs["commission"] if live_c else 0.0, 0.0),
                               np.where(eq, costs["min_fee"] if live_c else 0.0, 0.0), eq & frac_any)
            left += r["sin_invertir"]
            buy += [{"Meta": META_LABEL[cls], "Instrumento": n, "Plataforma": _platform(n), "Títulos": t,
                     "Precio por título": u, "Monto de compra": m, "Comisión estimada": c}
                    for n, t, u, m, c in zip(names, r["titulos"], unit, r["monto"], r["comision"]) if t > 0]
    else:
        buy = [{"Meta": META_LABEL[cls], "Instrumento": n, "Plataforma": _platform(n), "Monto de compra": v}
               for cls, alloc in zip(amounts, out["compras"]) for n, v in zip(recs[cls][opt]["instrumentos"], alloc)
               if v > 0.005]
    if out["a_reserva"] > 0:
        buy.append({"Meta": "Reserva común", "Instrumento": reserve_name,
                    "Plataforma": "Cetesdirecto" if opt in LIVE else "BBVA (cuenta o fondo de liquidez)",
                    "Monto de compra": out["a_reserva"]})
    buy = pd.DataFrame(buy)
    st.markdown(f"**Paso 6 · Compra de esta quincena** · {P.OPTION_NAMES[opt]}")
    st.caption("Las compras se registran a mano en cada plataforma; el panel no envía órdenes.")
    if not buy.empty:
        by_pf = buy.groupby("Plataforma")["Monto de compra"].sum()
        for mc, (dest, v) in zip(st.columns(len(by_pf)), by_pf.items()):
            mc.metric(f"Destino: {dest}", f"${v:,.0f}")
        st.dataframe(buy, hide_index=True, width="stretch",
                     column_config={"Monto de compra": st.column_config.NumberColumn(format="$%.0f"),
                                    "Precio por título": st.column_config.NumberColumn(format="$%,.2f"),
                                    "Comisión estimada": st.column_config.NumberColumn(format="$%.2f"),
                                    "Títulos": st.column_config.NumberColumn(format="%.4f" if frac_any else "%d")})
    if titled:
        st.caption(f"Deuda en títulos completos al valor nominal (CETE 10 pesos, Bono M 100 pesos, Udibono 100 UDIS, "
                   f"{100 * udi:,.0f} pesos con la UDI vigente); renta variable "
                   f"{'en fracciones de título' if frac_any else 'en títulos completos'} al cierre del {close_date}, con "
                   "la comisión indicada. El precio de compra es el vigente en cada plataforma. Lo que no alcanza para un "
                   "título se invierte en CETES."
                   + (f" Sobrante sin invertir: {left:,.0f} pesos, que se suma a la aportación de la quincena siguiente."
                      if left >= 1 else ""))
    if out["nota"]:
        st.info(out["nota"])
    add = {(b["Meta"], b["Instrumento"]): b["Monto de compra"] for b in buy.to_dict("records")} if not buy.empty else {}
    reg = hold.copy()
    reg["Monto actual"] = [v + add.get((mt, it), 0.0)
                           for mt, it, v in zip(reg["Meta"], reg["Instrumento"], reg["Monto actual"])]
    if out["reserva_usada"]:
        reg.loc[(reg["Meta"] == "Reserva común") & (reg["Instrumento"] == reserve_name), "Monto actual"] = 0.0
    from datetime import datetime
    st.markdown("**Paso 7 · Guardar la cartera**")
    st.caption(("El archivo conserva la aportación, las metas, los costos de la plataforma y los montos después de "
                "esta compra; la siguiente quincena se carga en el paso 1."))
    saved = P.cartera_file(total, opt, {cls: {"horizonte": int(horizons[cls]), "porcentaje": float(shares[cls])}
                                        for cls in P.CLASSES}, pf, reg.to_dict("records"),
                           datetime.now().isoformat(timespec="seconds"))
    d1, d2 = st.columns(2)
    d1.download_button("Guardar la cartera (archivo para cargarla en la quincena siguiente)",
                       json.dumps(saved, ensure_ascii=False, indent=1).encode("utf-8"), "mi_cartera.json",
                       "application/json", type="primary",
                       help=("Aportación, metas, costos de la plataforma y montos después de esta compra. El archivo "
                             "se queda en el dispositivo del usuario y se carga al inicio de la sección."))
    d2.download_button("Tabla de montos posteriores a esta compra (CSV)", reg.to_csv(index=False).encode("utf-8"),
                       "registro_plan_quincenal.csv", "text/csv",
                       help=("Montos por meta e instrumento, para hojas de cálculo; también puede cargarse la "
                             "siguiente quincena."))
    if titled:
        sale = ""
        if live_c:
            sale = (f" En {pf['nombre']}: comisión de {100 * costs['commission']:.3f}% con IVA por la venta"
                    + (f" (mínimo de {costs['min_fee']:,.2f} pesos por operación)" if costs["min_fee"] else "")
                    + " e ISR de 10% sobre la ganancia de capital (art. 129 LISR).")
        st.markdown(("**Al terminar el plazo de cada meta** se venden todas sus inversiones. En Cetesdirecto, vender "
                     "antes del vencimiento no tiene comisión y se hace a precio de mercado: la instrucción se da "
                     "antes de las 13:00 y fuera de los tres días hábiles previos al vencimiento; el dinero llega el "
                     "mismo día si se pide antes del mediodía.") + sale)
        how_to("- **Deuda:** CETES del plazo más largo que no supera la meta (28, 91, 182 o 364 días; Redington, 1952) y, "
               "a partir de 3 años, Bono M y Udibono a 3 años, en Cetesdirecto (sin comisiones; retención de ISR de 0.90% "
               "anual, LIF 2026).\n"
               f"- **Renta variable (plataforma elegida):** mitad {P.EQUITY_NAME['Acciones México']} (acciones de México) y "
               f"mitad {P.EQUITY_NAME['Acciones EE. UU.']} "
               "(acciones de EE. UU. en pesos), con los costos capturados en «Plataforma de renta variable y sus "
               "costos»: comisión por compra y por venta, comisión mínima, cuota mensual mientras haya posición, orden "
               "mínima, primera compra y compra en fracciones o en títulos completos.\n"
               "- **Sólo Cetesdirecto:** la misma deuda, sin renta variable ni intermediario.\n"
               "- **Criterio:** en cada meta se elige el porcentaje en renta variable (0 a 100%) con el mayor "
               "rendimiento real en el cuantil 5% (Kataoka, 1963), con aportaciones quincenales simuladas de "
               f"{sim_years()} y la aportación exacta de la meta. El cálculo se repite con cada cambio de costos (PREREGISTRO "
               "§38); con los valores de ejemplo coincide con E32d (§32) en las 230 combinaciones de plazo y monto.\n"
               "- **Limitaciones:** la simulación compra deuda en fracciones y la compra real en títulos completos, lo "
               "que retrasa la compra de Udibonos con aportaciones pequeñas; los costos capturados no se verifican; "
               "se omite el ISR anual sobre el interés real; antes de 2015, IVVPESO se aproxima con SPY y cobertura "
               "cambiaria; a 4 y 5 años, el número de periodos independientes es reducido. Resultado informativo: no "
               "se envían órdenes.", "Lectura de la recomendación por horizonte")
        return
    st.markdown("**Al concluir el horizonte de cada meta** se liquidan todas sus posiciones. En BBVA Trader: comisión "
                "de 0.23% + IVA y retención de 10% de ISR sobre la ganancia de capital (art. 129 LISR). En Cetesdirecto, "
                "los títulos no vencidos se venden antes de las 13:00 y fuera de los tres días hábiles previos a su "
                "vencimiento. En los fondos de BBVA se respeta la permanencia mínima.")
    _mx, _us = (P.EQUITY_NAME[b] for b in P.TRADER)
    how_to("- **Deuda, opción A:** CETES del plazo más largo que no supera la meta (28, 91, 182 o 364 días; Redington, "
           "1952) y, a partir de 3 años, Bono M y Udibono a 3 años, en Cetesdirecto (sin comisión; retención de ISR de 0.90% "
           "anual).\n"
           "- **Deuda, opción B:** fondos de BBVA (GUB C, LIQ B, PZO B, UDI C, GLP C) con su costo anual y su "
           "permanencia. De 1 a 9 meses, ninguna combinación obtuvo una mediana real no negativa (§31).\n"
           "- **Validación fuera de muestra (2015–2026):** Cetesdirecto superó a los fondos de deuda de BBVA en todos "
           "los horizontes, por 0.1 a 5.5 puntos porcentuales en la mediana real. El cuantil 5% estimado antes de "
           "2015 se rebasó con mayor frecuencia de la esperada en los repuntes inflacionarios de 2017 y 2021–2022; "
           "la cifra mostrada incluye esos años.\n"
           f"- **Renta variable:** mitad México ({_mx}) y mitad EE. UU. ({_us}), en BBVA Trader (primera compra de "
           "3 mil pesos para la cuenta en conjunto y, después, órdenes desde 100 pesos) o en fondos de renta "
           "variable de BBVA.\n"
           "- **Cada meta** se simula con su proporción de la aportación.\n"
           "- **Limitaciones:** compra de deuda en fracciones continuas; se omite el ISR anual sobre el interés real; "
           "antes de 2015, la renta variable de EE. UU. se aproxima con SPY y cobertura cambiaria; a 4 y 5 años, el "
           "número de periodos independientes es reducido. Resultado "
           "informativo: no se envían órdenes.", "Lectura de la recomendación por horizonte")


# ---------------- carga con caché ----------------
@st.cache_data(ttl=3600, show_spinner=False)
def etf_closes() -> tuple[dict, str]:
    """Último cierre de los instrumentos de renta variable (precio por título en la bolsa mexicana) y su fecha."""
    from stockcast import plazos as P
    names = {P.EQUITY_NAME[b]: P.SOURCE[b] for b in P.TRADER}
    px = market.load_prices(list(names.values()), refresh=False)
    last = px.sort_values("date").groupby("ticker").tail(1).set_index("ticker")
    return ({n: float(last.loc[t, "close"]) for n, t in names.items() if t in last.index},
            str(pd.to_datetime(last["date"]).max().date()) if len(last) else "–")


LIVE = ("C", "D")   # opciones calculadas en vivo con la plataforma configurable (PREREGISTRO §38)


@st.cache_resource(ttl=3600, show_spinner="Preparando la simulación por plazo…")
def platform_ctx():
    """Insumos de la recomendación en vivo (plazos.platform_inputs) o None si faltan datos."""
    from stockcast import plazos
    try:
        return plazos.platform_inputs()
    except Exception as e:   # sin datos de deuda, UDI o ETF: las opciones en vivo no se ofrecen
        st.session_state["_pf_error"] = str(e)
        return None


def sim_years() -> str:
    """Periodo de las simulaciones («2004 a 2026»), tomado de los datos vigentes."""
    from stockcast import plazos
    ctx = platform_ctx()
    return f"{plazos.START[:4]} a {ctx['fin'][:4]}" if ctx else f"{plazos.START[:4]} a la fecha"


@st.cache_data(ttl=3600, max_entries=512, show_spinner=False)
def platform_rec(months: int, amount: float, pf_items: tuple, debt_only: bool) -> dict:
    from stockcast import plazos
    pf = dict(pf_items) if pf_items else plazos.PLATFORM_EXAMPLE
    return plazos.recommend_platform(platform_ctx(), months, amount, pf, debt_only)


@st.cache_data(ttl=3600)
def plazos_src() -> dict:
    """Opciones del modo por horizonte: A (E32) y B (E32c), precalculadas y sólo en el equipo local; C (Cetesdirecto
    y plataforma configurable) y D (sólo Cetesdirecto), calculadas en vivo (PREREGISTRO §38)."""
    from stockcast import plazos
    out = {}
    for o, exp in plazos.OPTION_EXP.items():
        if o in LIVE or (PUBLIC and o not in plazos.PUBLIC_OPTIONS):
            continue
        r = plazos.load_exp(exp)
        if r:
            out[o] = r
    if platform_ctx() is not None:
        out.update({o: {"en_vivo": True} for o in LIVE})
    return out


@st.cache_resource(show_spinner="Cargando la cartera total…")
def simple_context(stamp: float):
    """Panel de la cartera total y clave de liquidez (una vez por ejecución diaria)."""
    from stockcast import simplified
    panel = pipeline.load_inputs(simplified.MARKET, refresh=False, with_news=False)["panel"]
    return panel, simplified.liquidity_key(config.market(simplified.MARKET))


@st.cache_data(ttl=3600, show_spinner="Calculando la cartera objetivo…")
def simple_target(cfg, caps: tuple, stamp: float, _amount: float) -> pd.DataFrame:
    """Cartera simplificada vigente para una configuración y un tope por clase (el monto sólo cuenta por el tope)."""
    from stockcast import simplified
    panel, key = simple_context(stamp)
    cur = simplified.current(panel, simplified.MARKET, ks=(cfg,), amount=_amount, key=key)
    return cur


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


@st.cache_data(ttl=3600, show_spinner=False)
def load_market_prices(mk: str):
    """Precios en la moneda del mercado, como en la estimación (deuda de Banxico y ETF del SIC convertidos)."""
    return pipeline.market_prices(config.market(mk), refresh=False)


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
    # copia publicada: seguimiento calculado al publicar (no incluye los precios de los mercados sin pronósticos)
    pre = pipeline.artifacts_dir(mk) / publication.TRACKING
    if publication.local_stamp() and pre.exists():
        return pd.read_parquet(pre)
    return tracking.summary(mk, dict(expected))


@st.cache_data(ttl=24 * 3600, show_spinner="Descargando estados financieros…")
def load_moat(ticker: str):
    return fundamentals.moat_table([ticker])



@st.cache_data(ttl=3600, show_spinner=False)
def load_card(ticker: str) -> dict:
    from stockcast import ficha
    return ficha.card(ticker)


def instrument_chat(tick: str) -> None:
    """Preguntas sobre un instrumento con su ficha de datos (E38, docs/PREREGISTRO.md §47–§48): preguntas guiadas con
    respuestas de plantilla y preguntas libres con Gemma 4 (Cloudflare); toda cifra se verifica contra la ficha."""
    from stockcast import assistant, ficha
    try:
        c = load_card(tick)
    except Exception as e:   # el panel no debe fallar si falta un dato de la ficha
        st.caption(f"Ficha no disponible para {tick} ({type(e).__name__}).")
        return
    online = assistant.llm_config() is not None
    R = assistant_results().get("instrumentos", {})
    st.caption("Las respuestas explican la ficha de datos del instrumento, calculada por la herramienta; cada dato cita "
               "su sección entre corchetes. Las preguntas sugeridas se responden con plantillas fijas"
               + (". Las preguntas libres las redacta Gemma 4 (Google, en Cloudflare), que recibe sólo la ficha y la "
                  "pregunta; si una cifra de la respuesta no está en la ficha, se presenta la respuesta de plantilla. "
                  + (f"En la prueba con {R['preguntas']} preguntas fijadas de antemano: {R['correctas']:.1%} de "
                     f"respuestas correctas, {R['cita_correcta']:.0%} con la sección correcta y "
                     f"{R['cifra_inventada']:.0%} con cifras inventadas ({R['seccion']})." if R else "")
                  if online else
                  "; las preguntas libres requieren la conexión con el modelo de lenguaje, no configurada en este "
                  "equipo.") + " No constituye una recomendación de inversión.")
    hist = st.session_state.setdefault(f"chat_{tick}", [])
    pick = st.pills("Preguntas sugeridas", list(ficha.GUIDED.values()), key=f"pill_{tick}_{len(hist)}")
    if pick:
        kind = next(k for k, v in ficha.GUIDED.items() if v == pick)
        hist.append({"pregunta": pick, "respuesta": ficha.guided(c, kind), "origen": "plantilla"})
        st.rerun()
    # autocompletado: al escribir se filtran las sugerencias; también se acepta una pregunta propia
    q = st.selectbox("Pregunta libre", list(ficha.SUGGESTED), index=None, accept_new_options=online,
                     key=f"ask_{tick}_{len(hist)}", label_visibility="collapsed",
                     placeholder=("Escribir una pregunta o elegir una sugerencia (al escribir se proponen preguntas)"
                                  if online else "Elegir una pregunta"))
    if q:
        if online:
            with st.spinner("Redactando la respuesta con la ficha…"):
                res = assistant.ask_card(tick, q, card=c, cache=True)
            hist.append({"pregunta": q, "respuesta": res["presentada"],
                         "origen": "modelo" if res["origen"] == assistant.GEMMA else "plantilla",
                         "motivo": res.get("motivo", "")})
        else:
            hist.append({"pregunta": q, "respuesta": ficha.guided(c, ficha.route(q)), "origen": "plantilla"})
        st.rerun()
    for h in reversed(hist[-6:]):
        with st.chat_message("user"):
            st.markdown(h["pregunta"])
        with st.chat_message("assistant"):
            st.markdown(h["respuesta"].replace("$", "\\$"))
            secs = {x["n"]: x for x in c["secciones"]}
            refs = [f"[{n}] {secs[n]['titulo']} ({secs[n]['fuente']})" for n in ficha.cited(h["respuesta"]) if n in secs]
            st.caption(" · ".join(refs + ["respuesta de plantilla" + (f": {h['motivo']}" if h.get("motivo") else "")
                                          if h["origen"] == "plantilla" else "redactada por Gemma 4"]))
    with st.expander("Ficha completa del instrumento"):
        st.text(ficha.text(c))


@st.cache_data(ttl=3600, show_spinner=False)
def data_suggestions() -> dict:
    """Preguntas redactadas con los datos del día (E41, docs/PREREGISTRO.md §57), por grupo."""
    from stockcast import datos_asistente
    try:
        return datos_asistente.suggested()
    except Exception:   # sin datos del día: sólo las preguntas frecuentes
        return {}


@st.cache_data(ttl=3600, show_spinner=False)
def assistant_results() -> dict:
    """Resultados de las configuraciones adoptadas del asistente (config/asistente_resultados.json)."""
    f = config.ROOT / "config" / "asistente_resultados.json"
    return json.loads(f.read_text()) if f.exists() else {}


def preguntas_section() -> None:
    """Asistente general (E40–E42, docs/PREREGISTRO.md §55–§60): uso de la herramienta, conceptos básicos, ahorro por
    metas, origen de los datos, resultados, datos vigentes y la ficha de cada instrumento mencionado."""
    from stockcast import assistant
    model = assistant.GEMMA if assistant.llm_config() else None
    if model is None and not PUBLIC and assistant.available(assistant.MODEL)[0] and assistant.LOCAL_GENERAL:
        model = assistant.MODEL
    st.markdown("Respuestas sobre:\n"
                "- **Uso de la herramienta** y **conceptos básicos** (qué es un ETF, un CETE o una FIBRA).\n"
                "- **Ahorro por metas**, el origen de los datos y cómo leer los resultados.\n"
                "- **Datos vigentes de la herramienta:** el pronóstico de cada mercado activo, los instrumentos que se "
                "pueden comprar y los resultados de la inversión por metas con los valores de ejemplo. Se actualizan "
                "con cada publicación diaria.\n"
                "- **Un instrumento en particular:** basta escribir su clave, como aparece en las tablas del panel; "
                "la respuesta usa su ficha de datos (precio, riesgo, compra mínima, pronóstico e inversión por metas)."
                "\n\n"
                "Cada respuesta usa sólo esos datos, la guía de usuario, el glosario y la documentación, y cita su "
                "fuente entre corchetes. Las preguntas de abajo ya están redactadas con los datos de hoy: al elegir "
                "una, se responde.")
    if model is None:
        st.info("El asistente requiere la conexión con el modelo de lenguaje, no configurada en esta copia. El glosario "
                "y la guía de usuario se consultan en «Inicio» y en «Metodología y alcance».")
        return
    R = assistant_results().get("general", {})
    st.caption(("Modelo: Gemma 4 (Google, en Cloudflare), que recibe sólo la pregunta y los fragmentos recuperados. "
                if model == assistant.GEMMA else "Modelo local: qwen2.5 de 7 mil millones (Ollama). ")
               + (f"En la prueba con {R['preguntas']} preguntas fijadas de antemano: {R['correctas']:.0%} de respuestas "
                  f"correctas, {R['cita_correcta']:.0%} con la fuente correcta y {R['cifra_inventada']:.0%} con cifras "
                  f"inventadas ({R['seccion']})."
                  + (f" Con preguntas sobre un instrumento: {R['fichas']['correctas']:.0%} de respuestas correctas en "
                     f"{R['fichas']['preguntas']} preguntas ({R['fichas']['seccion']})." if R.get("fichas") else "")
                  + " Con preguntas coloquiales y errores de escritura, entre "
                  f"{min(R['coloquial_con_errores']):.0%} y {max(R['coloquial_con_errores']):.0%} de respuestas "
                  f"correctas ({R['coloquial_seccion']}); por eso conviene elegir la pregunta entre las sugerencias. "
                  if R else "")
               + "El pronóstico del modelo no es una recomendación de compra ni asesoría de inversión.")
    hist = st.session_state.setdefault("asistente_general", [])
    groups = {**data_suggestions(), "Preguntas frecuentes": list(assistant.FREQUENT)}
    picks = [st.pills(g, qs, key=f"gen_pill{i}_{len(hist)}") for i, (g, qs) in enumerate(groups.items())]
    pick = next((x for x in picks if x), None)
    # autocompletado: al escribir unas letras se proponen preguntas y términos del glosario; también se acepta una
    # pregunta propia, sin necesidad de escribir con exactitud el nombre de cada instrumento o concepto
    typed = st.selectbox("Pregunta", assistant.suggestions(), index=None, accept_new_options=True,
                         key=f"gen_q_{len(hist)}", label_visibility="collapsed",
                         placeholder="Escribir una pregunta o unas letras del concepto (por ejemplo, «udi» o «fibra») "
                                     "y elegir una sugerencia")
    rel = st.session_state.get(f"gen_rel_{len(hist)}")   # pregunta relacionada elegida bajo la última respuesta
    q = pick or rel or (typed or "").strip()
    if q:
        sugg = assistant.suggestions()
        with st.spinner("Buscando en los datos y en la documentación, y redactando la respuesta…"):
            try:
                # las preguntas ya redactadas no dependen de la conversación: sin ella, su respuesta se reutiliza
                # (generada en la publicación diaria o por otro usuario con los mismos datos) sin consultar el modelo
                res = assistant.answer(q, history=[] if q in sugg else hist, model=model,
                                       system=assistant.SYSTEM_DATOS_G, normalized=True, cache=True)
                if res.get("cifras_inventadas"):
                    res["respuesta"] = ("La respuesta generada contenía una cifra que no figura en las fuentes "
                                        "recuperadas, por lo que no se presenta. Fuentes relacionadas: "
                                        + "; ".join(res["fragmentos"][:3]) + ".")
                    res["fuentes"] = []
            except Exception as e:   # el panel no debe fallar si el servicio no responde
                res = {"respuesta": f"El servicio del modelo no respondió ({type(e).__name__}); se sugiere intentar "
                                    "más tarde.", "fuentes": [], "segundos": 0.0}
        hist.append({"pregunta": q, **res, "relacionadas": [] if q in sugg else assistant.related(q)})
        st.rerun()
    for i, h in enumerate(reversed(hist[-8:])):
        with st.chat_message("user"):
            st.markdown(h["pregunta"])
        with st.chat_message("assistant"):
            st.markdown(h["respuesta"].replace("$", "\\$"))
            if h["fuentes"]:
                st.caption(" · ".join(f"[{f['n']}] {f['fuente']}" for f in h["fuentes"]))
                with st.expander("Datos y textos citados"):
                    for f in h["fuentes"]:
                        st.markdown(f"**[{f['n']}] {f['fuente']}**")
                        st.markdown(f.get("texto", "").replace("$", "\\$"))
            if i == 0 and h.get("relacionadas"):
                st.pills("Preguntas relacionadas, ya redactadas (al elegir una se responde)", h["relacionadas"],
                         key=f"gen_rel_{len(hist)}")
    if hist and st.button("Borrar conversación"):
        st.session_state["asistente_general"] = []
        st.rerun()


# ---------------- navegación superior (sin barra lateral) ----------------
REG = experiments.load()
# mercados principales y del panel (en cualquier estado; sin estado «activo», con su ficha), activos y referencias
# metodológicas; las variantes experimentales se consultan en el registro de experimentos de la pestaña de validación
CORE = CFG["gate"]["core_markets"]
SHOWN = ("activo", "referencia")
PANEL_MK = CFG["gate"].get("panel_markets", [])
avail = [k for k in CORE + PANEL_MK if k in config.markets()] + [
    k for k in config.markets() if k not in CORE + PANEL_MK and (REG.get(k, {}).get("status") in SHOWN or (
        k not in REG and (pipeline.artifacts_dir(k) / "forecasts.parquet").exists()))] or config.markets()
BADGE = {"pausa": "  ⏸️", "observacion": "  🔎", "referencia": "  📎"}
# selector en dos niveles: grupo (pregunta que responde) y mercado dentro del grupo
GROUPS = {g: [k for k in ks if k in avail] for g, ks in CFG.get("panel", {}).get("groups", {}).items()}
_rest = [k for k in avail if not any(k in v for v in GROUPS.values())]
if _rest:
    GROUPS["Otros mercados activos"] = _rest
GROUPS = {g: v for g, v in GROUPS.items() if v} or {"Mercados": avail}
GOALS_MK = "cartera_total" if "cartera_total" in avail else None   # universo de la inversión por metas
SECCIONES = ("Inicio", "Inversión por metas", "Análisis de mercados", "Preguntas", "Metodología y alcance")
SECCION_DESC = {
    "Inicio": "Descripción de la herramienta y pasos para usarla.",
    "Inversión por metas": "Reparto del ahorro entre deuda del gobierno y acciones para cada meta, y compra de cada "
                           "quincena.",
    "Análisis de mercados": "Pronósticos por mercado, indicadores económicos, noticias y pruebas del modelo.",
    "Preguntas": "Respuestas sobre el uso de la herramienta, conceptos básicos, el ahorro por metas, el origen de los "
                 "datos y la lectura de los resultados.",
    "Metodología y alcance": "Detalle técnico: cálculo, supuestos, límites, referencias y pruebas realizadas.",
}


def _go(section: str) -> None:
    st.session_state["seccion"] = section


st.session_state.setdefault("seccion", SECCIONES[0])
_hdr = st.columns([3, 2])
_hdr[0].markdown("**stockcast** · Inversión quincenal por metas y análisis de mercados")
_hdr[1].caption((f"Versión publicada · datos al {PUB.get('datos_hasta') or 'sin fecha'}" if PUBLIC
                 else "Ejecución local") + " · Uso académico y educativo; no constituye asesoría de inversión.")
seccion = st.segmented_control("Sección", SECCIONES, key="seccion", required=True, label_visibility="collapsed",
                               width="stretch") or SECCIONES[0]
st.caption(SECCION_DESC[seccion])

if seccion == "Análisis de mercados":
    _c1, _c2 = st.columns([1, 2])
    grp = _c1.selectbox("Tipo de análisis", list(GROUPS), key="grupo",
                        help=" ".join(f"{g}: {X.GROUP_GUIDE.get(g, '')}" for g in GROUPS))
    mk = _c2.selectbox("Mercado", GROUPS[grp], key=f"mercado_{grp}",
                       format_func=lambda k: CFG["markets"][k]["name"] + BADGE.get(REG.get(k, {}).get("status"), ""))
    st.session_state["mercado_vigente"] = mk
elif seccion == "Inversión por metas" and GOALS_MK:
    mk = GOALS_MK
else:   # metodología: el mercado consultado en último lugar en «Análisis de mercados»
    mk = st.session_state.get("mercado_vigente") or next(iter(GROUPS.values()))[0]
M = config.market(mk)
_e = REG.get(mk, {})
if seccion == "Análisis de mercados":
    _desc = X.GROUP_GUIDE.get(grp, "") + (" " + X.MARKET_GUIDE[mk] if mk in X.MARKET_GUIDE else "")
    if _e.get("status"):
        _desc += f" **Estado:** {experiments.STATUS_LABEL.get(_e['status'], _e['status'])}. {_e.get('reason', '')}"
    st.caption(_desc)
adir = pipeline.artifacts_dir(mk)
stamp = (adir / "metrics.json").stat().st_mtime if (adir / "metrics.json").exists() else 0
A = load_artifacts(mk, stamp)
INFO = A["info"] or {}
GATE = {int(h): v for h, v in INFO.get("gate", {}).get("horizons", {}).items()}
EV_BADGE = {"fuerte": "✅ evidencia fuerte", "moderada": "🟡 evidencia moderada", "ninguna": "sin señal"}


def evidence(h) -> str:
    return GATE.get(int(h), {}).get("evidence", "fuerte" if GATE.get(int(h), {}).get("validated") else "ninguna")
SECTOR = M.sectors

if seccion == "Análisis de mercados":
    _u = st.columns([3, 1])
    if INFO:
        _u[0].caption(f"Última actualización del mercado: {INFO['run_at'].replace('T', ' ')}")
    if not PUBLIC and _u[1].button("🔄 Actualizar datos y pronósticos", width="stretch",
                                   help="Descarga precios y reestima los modelos activos (1–5 min). La validación "
                                        "completa se ejecuta semanalmente (`stockcast evaluate`)."):
        from stockcast.lock import RunLock
        with st.spinner("Actualizando datos y pronósticos (1–5 min; en espera si hay otra ejecución en curso)…"), \
                RunLock():
            pipeline.run(mk, refresh=True, evaluate=False)
        st.cache_data.clear()
        st.rerun()


def markets_guide():
    """Composición de cada mercado del selector y significado de los estados."""
    for _g, _ks in GROUPS.items():
        st.markdown(f"#### {_g}")
        st.caption(X.GROUP_GUIDE.get(_g, ""))
        for _k in _ks:
            st.markdown(f"**{CFG['markets'][_k]['name']}** · "
                        f"{experiments.STATUS_LABEL.get(REG.get(_k, {}).get('status'), '–')}  \n{X.MARKET_GUIDE.get(_k, '')}")
    st.markdown("---")
    for _lbl, _txt in X.STATUS_GUIDE.items():
        st.markdown(f"**{_lbl}**: {_txt}")


def experiments_table():
    st.subheader("Registro de experimentos")
    st.dataframe(experiments.summary_table(), hide_index=True, width="stretch",
                 column_config={"Motivo": st.column_config.TextColumn(width="large")})
    st.caption("Evaluación semanal por etapas: prueba preliminar (Ridge y, si no la supera, LightGBM; 100 permutaciones) "
               "→ evaluación completa sólo "
               "para los mercados que la superan → criterio de activación por horizonte. Los mercados descartados se "
               f"reevalúan cada {CFG['gate'].get('recheck_days', 180)} días. Sólo se reestiman diariamente los "
               "mercados con estado «activo», en sus horizontes con evidencia.")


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


def allocation_section(market_key: str):
    """Carteras balanceadas multiactivo (E18 en dólares, E19 en pesos con CETES 28)."""
    import json as _json
    base = pipeline.artifacts_dir(market_key)
    res = {e: _json.loads((base / f"research_{e}.json").read_text()) for e in ("E18", "E19")
           if (base / f"research_{e}.json").exists()}
    if not res:
        return
    st.subheader("Carteras balanceadas")
    st.caption("Cinco carteras sólo largas con rebalanceo semanal y 5 pb sobre la rotación, en las mismas fechas fuera "
               "de muestra: 1/N (DeMiguel, Garlappi y Uppal, 2009), paridad de riesgo con el inverso de la volatilidad "
               "de 63 días (Maillard, Roncalli y Teïletche, 2010), 60/40 (SPY/IEF), tendencia sobre la media de 200 días "
               "(Faber, 2007) y paridad de riesgo con la inclinación del modelo (λ = 0.5, fijada antes de la estimación).")
    h_pick = st.radio("Horizonte del pronóstico", sorted({r["horizon"] for d in res.values() for r in d["rows"]}),
                      format_func=hl, horizontal=True, key="alloc_h")
    cur_f = base / "allocation_current.parquet"
    if cur_f.exists():
        cur = pd.read_parquet(cur_f)
        cur = cur[cur["horizon"] == h_pick] if h_pick in set(cur["horizon"]) else cur[cur["horizon"] == cur["horizon"].min()]
        if not cur.empty:
            secs = config.market(market_key).sectors
            from stockcast.research import PROFILES, SCHEMES
            wide = (cur.pivot_table(index="ticker", columns="cartera", values="peso", fill_value=0.0)
                    .reindex(columns=[c for c in SCHEMES + tuple(PROFILES) if c in set(cur["cartera"])]))
            wide.insert(0, "Clase", [secs.get(t, "–") for t in wide.index])
            wide = wide.sort_values(["Clase", "paridad de riesgo"] if "paridad de riesgo" in wide else ["Clase"],
                                    ascending=[True, False] if "paridad de riesgo" in wide else True)
            st.markdown("**Composición vigente de las opciones de cartera** (pesos objetivo con el último cierre)")
            st.dataframe(wide.reset_index().rename(columns={"ticker": "ETF"}), hide_index=True, width="stretch",
                         column_config={c: st.column_config.NumberColumn(format="percent")
                                        for c in wide.columns if c != "Clase"})
            st.caption("Opciones informativas; ninguna genera órdenes. Decisión registrada sobre la cartera del modelo "
                       f"(E18): {res.get('E18', {}).get('decision', '–')}. Los ETF son negociables en Alpaca y, desde México, en el SIC; la parte sin "
                       "tendencia de la cartera de tendencia se asigna a SHY (en pesos, a CETES 28).")
    for exp, d in res.items():
        row = next((r for r in d["rows"] if r["horizon"] == h_pick), None)
        if row is None:
            continue
        label = ("En dólares; Sharpe sobre la tasa del Tesoro a 3 meses" if d["moneda"] == "USD"
                 else "En pesos; Sharpe sobre CETES 28 (Banxico), activo seguro de la cartera de tendencia")
        st.markdown(f"**{exp} · {label}** ({row['desde']} a {row['hasta']}, {row['semanas']} semanas)")
        tab = pd.DataFrame([{"Cartera": k, "Rendimiento anual": v["rendimiento_anual"], "Volatilidad": v["volatilidad"],
                             "Sharpe": v["sharpe"], "Caída máxima": v["caida_maxima"]}
                            for k, v in row["carteras"].items()])
        st.dataframe(tab, hide_index=True, width="stretch",
                     column_config={"Rendimiento anual": st.column_config.NumberColumn(format="percent"),
                                    "Volatilidad": st.column_config.NumberColumn(format="percent"),
                                    "Sharpe": st.column_config.NumberColumn(format="%.2f"),
                                    "Caída máxima": st.column_config.NumberColumn(format="percent")})
        if row.get("comparacion_bbva"):
            st.markdown(f"**Perfiles de BBVA Invest reconstruidos con instrumentos comprables** (acumulado al "
                        f"{row['fecha_bbva']}; BBVA publica rendimientos netos de comisiones e impuestos)")
            st.dataframe(pd.DataFrame([{"Perfil": k, "Reconstruido 12 meses": v["reconstruido_12m"],
                                        "BBVA 12 meses": v["bbva_12m"], "Reconstruido 24 meses": v["reconstruido_24m"],
                                        "BBVA 24 meses": v["bbva_24m"]} for k, v in row["comparacion_bbva"].items()]),
                         hide_index=True, width="stretch",
                         column_config={c: st.column_config.NumberColumn(format="percent")
                                        for c in ("Reconstruido 12 meses", "BBVA 12 meses", "Reconstruido 24 meses",
                                                  "BBVA 24 meses")})
        st.caption(f"Inclinación del modelo frente a la paridad de riesgo: razón de información "
                   f"{row['ir_modelo_vs_paridad']:.2f} (p = {row['p_ir']:.3f}; corregido por Holm, "
                   f"{row['p_ir_holm']:.3f}). Decisión registrada: {d['decision']}.")
    how_to("- **Paridad de riesgo**: cada activo aporta un riesgo similar; sin apalancamiento, la cartera se concentra en "
           "bonos.\n- **Razón de información**: rendimiento adicional de la inclinación por unidad de riesgo activo.\n"
           "- **p**: proporción de inclinaciones aleatorias (300) con razón de información igual o mayor; un p bajo con "
           "razón negativa indica que el modelo supera a una inclinación al azar, pero no a la cartera sin inclinación.",
           "Definición de los indicadores")


# «Mi cartera» en los mercados con E20; en la versión publicada, sólo donde existe el modo por horizonte
HAS_CARTERA = "E20" in M.allocation and (not PUBLIC or mk == "cartera_total")


def mi_cartera():
    """«Mi cartera»: cartera objetivo (por horizonte, simplificada o completa) y operaciones propuestas; no depende
    del modelo de pronóstico (E20, E25–E26, E32)."""
    from stockcast import rebalance
    from stockcast import simplified
    from stockcast.research import PROFILES, SCHEMES
    _sf = pipeline.artifacts_dir(mk) / "allocation_simplified.parquet"
    _e32 = plazos_src() if mk == simplified.MARKET else None
    if PUBLIC:   # versión publicada: sólo el modo por horizonte, con plataformas confirmadas (PREREGISTRO §32)
        if _e32:
            plazo_section(_e32)
        else:
            st.info("La combinación por plazo requiere los precios de deuda gubernamental y de renta variable, que no "
                    "están disponibles en esta copia; se incorporan en la siguiente actualización diaria.")
        return
    st.markdown("Comparación de la cartera actual con una cartera objetivo y operaciones propuestas para pasar de una "
                "a otra. Resultado informativo: no se envían órdenes.")
    _kinds = (["Por horizonte: aportación quincenal por metas"] if _e32 else []) \
        + (["Simplificada (pocos instrumentos por clase)"] if mk == simplified.MARKET and _sf.exists() else []) \
        + ["Completa (todos los instrumentos de cada clase)"]
    kind = st.radio("Tipo de cartera objetivo", _kinds, horizontal=True,
                    help="Por horizonte: reparto de la quincena entre metas y compra de cada quincena (E32, E32c y E32d). "
                         "Simplificada: "
                         "k instrumentos por clase elegidos por vehículo diversificado, liquidez en "
                         "México y plazo de la deuda (E25 y E26). Con 3 por clase, el rendimiento y la caída máxima son "
                         "equivalentes a los de la cartera completa (2016–2026).")
    if kind.startswith("Por horizonte"):
        plazo_section(_e32)
    else:
        simple = kind.startswith("Simplificada")
        cfg_manual, mode = None, None
        if simple:
            c1, c1b, c2, c3 = st.columns([2, 1.4, 1, 1])
            scheme = c1.selectbox("Cartera objetivo", list(simplified.SCHEMES),
                                  help="Igual peso por clase (1/N) o tendencia (paridad de riesgo por clase; un "
                                       "instrumento por debajo de su media de 200 días pasa a CETES 28).")
            mode = c1b.radio("Número de instrumentos", ["Recomendado", "Elección manual"], horizontal=True,
                             help="Recomendado: el menor número equivalente a la cartera completa con el monto "
                                  "capturado y el esquema elegido (E28 y E29). Elección manual: cualquier número; la "
                                  "herramienta indica si está respaldado.")
            if mode == "Elección manual":
                cfg_manual = c1b.selectbox("Instrumentos por clase", list(simplified.MANUAL_OPTIONS),
                                           format_func=simplified.config_label, index=3)
        else:
            c1, c2, c3 = st.columns([2, 1, 1])
            _cf = pipeline.artifacts_dir(mk) / "allocation_current.parquet"
            _avail = set(pd.read_parquet(_cf)["cartera"]) if _cf.exists() else set(SCHEMES)
            _opts = [c for c in ("1/N", "paridad de riesgo", "tendencia", "60/40", "modelo") + tuple(PROFILES)
                     if c in _avail]
            scheme = c1.selectbox("Cartera objetivo", _opts,
                                  help="1/N y paridad de riesgo con igual presupuesto por clase; los perfiles de BBVA "
                                       "Invest usan su proporción deuda/renta variable con instrumentos comprables; "
                                       "«modelo» añade la inclinación del pronóstico (decisión registrada en la pestaña "
                                       "de validación).")
        band = c2.number_input("Banda de tolerancia (pp)", 0.0, 10.0, 2.0, 0.5,
                               help="Sólo se opera un activo si su peso difiere del objetivo en más de esta banda "
                                    "(Donohue y Yip, 2003; Masters, 2003).") / 100
        up = c3.file_uploader("CSV (activo, monto)", type="csv")
        if up is not None:
            base_hold = pd.read_csv(up)
        else:
            base_hold = pd.DataFrame({"activo": ["CETES28", "BONOM10", "NAFTRACISHRS.MX", "FUNO11.MX", "SPY", "GLD",
                                                 "efectivo"],
                                      "monto": [30000.0, 20000.0, 20000.0, 5000.0, 15000.0, 5000.0, 5000.0]})
        hold = st.data_editor(base_hold, num_rows="dynamic", width="stretch", key="holdings",
                              column_config={"activo": st.column_config.TextColumn(
                                                 "Activo", help="Clave del universo (p. ej., CETES28, BONOM10, FUNO11.MX, "
                                                                "SPY), acción de la BMV con sufijo .MX, fondo de BBVA "
                                                                "(BBVALIQ, BBVAC+, BBVAGF, BBVACR, BBVAC) o «efectivo»."),
                                             "monto": st.column_config.NumberColumn("Monto (MXN)", format="%.0f")})
        target, cfg = None, None
        if simple:
            _amount = float(pd.to_numeric(hold["monto"], errors="coerce").fillna(0).sum())
            st.caption(f"Monto considerado: {_amount:,.0f} pesos (suma de la tabla; una compra nueva se captura como "
                       "«efectivo»).")
            _mn = simplified.recommended_minimum(scheme)
            q1, q2, q3 = st.columns(3)
            q1.metric("Monto capturado", f"${_amount:,.0f}")
            if _mn:
                q2.metric(f"Monto mínimo recomendado ({scheme})", f"${_mn:,.0f}",
                          delta=("cubierto" if _amount >= _mn else f"faltan ${_mn - _amount:,.0f}"),
                          delta_color="normal" if _amount >= _mn else "inverse",
                          help="Desde este monto siempre existe una cartera simplificada equivalente a la completa "
                               "(E29b, malla de 1 a 50 mil pesos). Por debajo, el mínimo de compra deja fuera "
                               "instrumentos; con igual peso por clase, los Udibonos (895 pesos por título).")
            _other = [x for x in simplified.SCHEMES if x != scheme][0]
            _mo = simplified.recommended_minimum(_other)
            if _mo:
                q3.metric(f"Monto mínimo con «{_other}»", f"${_mo:,.0f}")
            if mode == "Recomendado":
                cfg, _msg = simplified.recommend(scheme, _amount)
                if cfg is None:
                    st.warning(_msg + " Se muestra el número dinámico con el tope por monto, sin respaldo.")
                    cfg = 0.05
                else:
                    st.info(_msg)
            else:
                cfg = cfg_manual
                _ok, _msg = simplified.evidence(cfg, scheme, _amount)
                (st.success if _ok else st.warning)(("Respaldado. " if _ok else "Sin respaldo suficiente. ") + _msg)
            _caps = tuple(sorted(simplified.class_caps(M.sectors, max(_amount, 1.0), simplified.udi_value()).items()))
            _stamp = (pipeline.artifacts_dir(mk) / "allocation_simplified.parquet").stat().st_mtime
            _cur = simple_target(cfg, _caps, _stamp, max(_amount, 1.0))
            target = _cur[_cur["cartera"] == scheme].set_index("ticker")
        try:
            if simple and target.empty:
                raise ValueError("Con este monto no se puede comprar ningún instrumento (mínimo de 100 pesos).")
            plan, summ = rebalance.plan(hold.dropna(), scheme, band, market_key=mk, target=target,
                                        label=simplified.config_label(cfg) if simple else None)
        except (FileNotFoundError, ValueError) as e:
            st.info(str(e))
        else:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Valor de la cartera", f"${summ['valor_total']:,.0f}")
            m2.metric("Operaciones", summ["operaciones"])
            m3.metric("Monto operado", f"${summ['monto_operado']:,.0f}")
            m4.metric("Costo estimado", f"${summ['costo_estimado']:,.0f}",
                      help=f"{M.cost_bps:g} pb sobre el monto operado (supuesto; contrastar con la plataforma).")
            byc = plan.groupby("clase")[["peso_actual", "peso_objetivo", "peso_final"]].sum().reset_index()
            fig = go.Figure()
            for col, name, color in (("peso_actual", "Actual", GRAY), ("peso_objetivo", "Objetivo", BLUE),
                                     ("peso_final", "Tras las operaciones", GREEN)):
                fig.add_trace(go.Bar(x=byc["clase"], y=byc[col], name=name, marker_color=color))
            fig.update_layout(barmode="group", yaxis_tickformat=".0%", legend=dict(orientation="h"))
            st.plotly_chart(compact(fig, 320), width="stretch")
            show = plan[plan["operacion"] != "Mantener"] if st.toggle("Sólo activos con operación", True) else plan
            _units_cols = ["precio_titulo", "titulos"] if simple else []
            st.dataframe(show[["activo", "clase", "monto_actual", "peso_actual", "peso_objetivo", "operacion",
                               "monto_operacion"] + _units_cols + ["peso_final", "costo_estimado", "donde_comprar"]]
                         .rename(columns={"activo": "Activo", "clase": "Clase", "monto_actual": "Monto actual",
                                          "peso_actual": "Peso actual", "peso_objetivo": "Peso objetivo",
                                          "operacion": "Operación", "monto_operacion": "Monto a operar",
                                          "precio_titulo": "Precio por título", "titulos": "Títulos",
                                          "peso_final": "Peso final", "costo_estimado": "Costo",
                                          "donde_comprar": "Dónde se opera"}),
                         hide_index=True, width="stretch",
                         column_config={c: st.column_config.NumberColumn(format="percent")
                                        for c in ("Peso actual", "Peso objetivo", "Peso final")} |
                                       {c: st.column_config.NumberColumn(format="$%.0f")
                                        for c in ("Monto actual", "Monto a operar", "Costo")} |
                                       {"Precio por título": st.column_config.NumberColumn(format="$%,.2f"),
                                        "Títulos": st.column_config.NumberColumn(format="%.2f")})
            if simple:
                _tg = target
                _chk = rebalance.purchase_check(scheme, None, summ["valor_total"], mk, target=target)
                _b = _chk["BBVA por monto y Cetesdirecto"]
                st.markdown("**Compra con montos reales.** Desviación de una compra nueva de esta cartera con el valor "
                            "actual, frente a los pesos objetivo (mitad de la suma de diferencias absolutas).")
                p1, p2 = st.columns(2)
                p1.metric("Desviación de la compra", f"{_b['desviacion_total']:.1%}",
                          help="ETF, acciones y FIBRAs por monto en pesos en BBVA; deuda en Cetesdirecto en títulos "
                               "completos (CETES 10 pesos; Bonos M 100; Udibonos 100 UDIS); mínimo supuesto de 100 "
                               "pesos por instrumento; el sobrante se invierte en CETES 28.")
                p2.metric("Instrumentos fuera de la banda", len(_b["fuera_de_banda"]),
                          help="Instrumentos con desviación mayor a 2 puntos frente a su peso objetivo.")
                st.caption("Plataforma (PREREGISTRO §22): BBVA, por monto en pesos, para ETF, acciones y FIBRAs "
                           "(comisión de 0.23% + IVA); Cetesdirecto para CETES, Bonos M y Udibonos (desde 100 pesos, "
                           "sin comisión). Con montos pequeños, cada instrumento requiere al menos 100 pesos y un "
                           "Udibono, un título (E29).")
                _uf = pipeline.artifacts_dir(mk) / "simplified_universe.parquet"
                if _uf.exists():
                    _u = pd.read_parquet(_uf)
                    _u["elegido"] = _u["ticker"].isin(set(_tg.index))
                    with st.expander(f"Todas las opciones de cada clase ({len(_u)} instrumentos; "
                                     f"{int(_u['elegido'].sum())} en esta cartera)"):
                        _cls = st.selectbox("Clase", sorted(_u["clase"].unique()), key="clase_opciones")
                        _v = _u[_u["clase"] == _cls].copy()
                        _v["peso"] = _v["ticker"].map(_tg["peso"]).fillna(0.0)
                        st.dataframe(_v[["orden", "ticker", "elegido", "peso", "motivo", "precio_titulo",
                                         "compra_minima", "liquidez_mexico_mdp", "rendimiento_12m", "disponible"]]
                                     .rename(columns={"orden": "Lugar en la regla", "ticker": "Instrumento",
                                                      "elegido": "En la cartera", "peso": "Peso objetivo",
                                                      "motivo": "Criterio de orden",
                                                      "precio_titulo": "Precio por título (MXN)",
                                                      "compra_minima": "Compra mínima (MXN)",
                                                      "liquidez_mexico_mdp": "Monto operado en México (mdp diarios)",
                                                      "rendimiento_12m": "Rendimiento 12 meses (pesos)",
                                                      "disponible": "Con datos suficientes"}),
                                     hide_index=True, width="stretch",
                                     column_config={"Peso objetivo": st.column_config.NumberColumn(format="percent"),
                                                    "Rendimiento 12 meses (pesos)":
                                                        st.column_config.NumberColumn(format="percent"),
                                                    "Precio por título (MXN)":
                                                        st.column_config.NumberColumn(format="$%,.2f"),
                                                    "Compra mínima (MXN)": st.column_config.NumberColumn(format="$%,.0f"),
                                                    "Monto operado en México (mdp diarios)":
                                                        st.column_config.NumberColumn(format="%.2f")})
                        st.caption("Regla de selección (se repite cada enero con datos anteriores): vehículo "
                                   "diversificado primero (NAFTRAC, MEXTRAC, FIBRATC14), liquidez en la BMV o el SIC y "
                                   "plazo más corto en la deuda; el elegido se conserva mientras siga entre los 2k "
                                   "primeros, por lo que el lugar de hoy puede diferir de la cartera. El rendimiento "
                                   "de 12 meses es informativo: no interviene en la elección (elegir por rendimiento "
                                   "pasado no superó a la regla en E25). Cuántos instrumentos convienen según el "
                                   "monto: E28 y E29.")
            if summ["fuera_del_universo"]:
                st.caption("Sin clase conocida (se mantienen sin cambios): "
                           + ", ".join(str(r["activo"]) for r in summ["fuera_del_universo"]))
            _funds = rebalance.bbva_funds()
            if _funds:
                with st.expander("Fondos de BBVA: composición y desglose por clase (fichas PDF de BBVA)"):
                    st.dataframe(pd.DataFrame([{"Fondo": k, "Nombre": v["nombre"], "Tipo": v["tipo"],
                                                "Desglose por clase": ", ".join(f"{c} {w:.0%}" for c, w in v["clases"].items()),
                                                "Rendimiento 12 meses": v["rend_pv"]["r12m"]} for k, v in _funds.items()]),
                                 hide_index=True, width="stretch",
                                 column_config={"Rendimiento 12 meses": st.column_config.NumberColumn(format="percent")})
                    st.caption("Composición transcrita de las fichas públicas de cada fondo (datos al 30 de octubre de 2026; "
                               "config/bbva_fondos.yaml). Un fondo capturado como tenencia se conserva y su exposición "
                               "cuenta dentro de cada clase; el retorno absoluto no tiene equivalente y reduce los "
                               "objetivos en proporción.")
            how_to("- **Peso objetivo**: composición vigente de la cartera elegida con el último cierre.\n"
                   "- Las acciones individuales de la BMV cuentan dentro de «Acciones México» y los fondos de BBVA, "
                   "según su desglose por clase: su valor se descuenta del objetivo de los instrumentos de esa clase.\n"
                   "- Un activo dentro de la banda de tolerancia no se opera; la diferencia neta de compras y ventas se "
                   "compensa con CETES 28.\n"
                   "- Restricciones verificadas: sólo compra (la venta en corto no está documentada para personas "
                   "físicas en BBVA Trader ni en GBM+); la deuda en Cetesdirecto se vende antes de las 13:00 y no en "
                   "los tres días hábiles previos a su vencimiento, y los CETES comprados por domiciliación no se "
                   "venden antes de su primer vencimiento; los fondos BBVAC+, BBVAGF, BBVACR y BBVAC liquidan a 48 "
                   "horas hábiles (BBVALIQ, el mismo día); BMV y SIC liquidan en T+1.\n"
                   "- Plataforma: BBVA por monto en pesos para ETF, acciones y FIBRAs; Cetesdirecto para la deuda, "
                   "desde 100 pesos (§22).\n"
                   "- Número de instrumentos: recomendado según el monto y el esquema (E29) o elegido por el usuario, con "
                   "la indicación de si está respaldado (E28 y E29).\n"
                   "- Línea de comandos: `stockcast rebalance --cartera mi_cartera.csv --esquema \"1/N\" --k 3`.",
                   "Lectura del rebalanceo")


@st.cache_data(ttl=3600, show_spinner=False)
def research_line() -> pd.DataFrame | None:
    """Artículos marcados con † en las referencias y su incorporación, tomados del mapa de docs/PAPERS.md."""
    import re as _re
    f = config.ROOT / "docs" / "PAPERS.md"
    if not f.exists():
        return None
    # (primer apellido, año) de cada referencia marcada, p. ej., («Santillán», «2018»)
    keys = {(_re.split(r"[ ,-]", r[2:].strip())[0], _re.search(r"\((\d{4})\)", r).group(1))
            for r in X.REFERENCES if r.startswith("† ") and _re.search(r"\((\d{4})\)", r)}
    rows = []
    for line in f.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("| ") and len(cells) == 3 and any(sn in cells[0] and yr in cells[0] for sn, yr in keys):
            rows.append({"Artículo": cells[0], "Hallazgo": cells[1], "Uso en la herramienta": cells[2].replace("`", "")})
    return pd.DataFrame(rows) if rows else None


@st.cache_data(ttl=3600, show_spinner=False)
def view_prices(mk: str, tickers: tuple[str, ...]) -> pd.DataFrame:
    """Cierres en la moneda del mercado: con deuda de Banxico o ETF convertidos, los precios de la herramienta."""
    m = config.market(mk)
    if m.fx_convert or m.requires == "banxico":
        px = pipeline.market_prices(m, refresh=False)
    else:
        px = market.load_prices(list(tickers), refresh=False)
    return px.loc[px["ticker"].isin(tickers), ["date", "ticker", "close"]]


@st.cache_data(ttl=3600, show_spinner=False)
def latest_members(mk: str) -> tuple[list[str], str | None]:
    """Lista fija del mercado o, si la lista se actualiza cada día, la última lista completa de la validación."""
    m = config.market(mk)
    if not m.pit_top_n:
        return list(m.tickers), None
    f = pipeline.artifacts_dir(mk) / "oos_nested.parquet"
    if not f.exists():
        return [], None
    idx = pd.read_parquet(f, columns=["fold"]).index
    n = pd.Series(idx.get_level_values(1), index=idx.get_level_values(0)).groupby(level=0).nunique()
    full = n[n >= m.pit_top_n]
    d = full.index.max() if len(full) else n.index.max()
    return sorted(idx[idx.get_level_values(0) == d].get_level_values(1).unique()), str(pd.Timestamp(d).date())


def market_view(mk: str) -> None:
    """Instrumentos de un mercado sin pronóstico vigente: precios, rendimiento y riesgo de los últimos 12 meses."""
    from stockcast.ficha import fecha
    m = config.market(mk)
    instr = mk in CFG["gate"].get("panel_markets", [])
    items, art = ("instrumentos", "los") if instr else ("acciones", "las")
    members, as_of = latest_members(mk)
    px = view_prices(mk, tuple(members))
    if px.empty:
        st.info("No hay precios de este mercado en esta copia.")
        return
    wide = px.pivot_table(index="date", columns="ticker", values="close").sort_index().ffill()
    last = wide.index.max()
    year = wide.loc[wide.index >= last - pd.Timedelta(days=365)].dropna(axis=1, how="all")
    base = year.bfill().iloc[0]
    month = wide.loc[wide.index <= last - pd.Timedelta(days=30)].iloc[-1]
    cur = "pesos" if m.currency == "MXN" else "dólares"
    tb = pd.DataFrame({"Clave": year.columns,
                       "Sector o clase": [(m.sectors or {}).get(t, "—") for t in year.columns],
                       "Último cierre": year.iloc[-1].values,
                       "Rendimiento 1 mes": (year.iloc[-1] / month.reindex(year.columns) - 1).values,
                       "Rendimiento 12 meses": (year.iloc[-1] / base - 1).values,
                       "Volatilidad anual": (np.log(year).diff().std() * np.sqrt(252)).values,
                       "Caída máxima 12 meses": (year / year.cummax() - 1).min().values})
    tb = tb.sort_values("Rendimiento 12 meses", ascending=False)
    st.markdown(f"**{items.capitalize()} de este mercado**")
    st.caption(f"Este mercado no tiene pronóstico vigente, por lo que no se muestran señales del modelo. Se presentan "
               f"{art} {len(tb)} {items} con precios en {cur} al {fecha(last)}."
               + (f" Es la última lista completa de la validación del modelo ({fecha(as_of)}); la lista se actualiza "
                  "cada día." if as_of else ""))
    st.dataframe(tb, hide_index=True, width="stretch", column_config={
        "Último cierre": st.column_config.NumberColumn(format="%.2f", help=f"Precio de cierre, en {cur}."),
        "Rendimiento 1 mes": st.column_config.NumberColumn(format="percent", help="Cambio del precio en los últimos 30 días."),
        "Rendimiento 12 meses": st.column_config.NumberColumn(format="percent", help="Cambio del precio en el último año."),
        "Volatilidad anual": st.column_config.NumberColumn(
            format="percent", help="Cuánto suele variar el precio en un año: desviación estándar de los cambios diarios "
                                   "del último año, anualizada. A mayor volatilidad, mayor riesgo."),
        "Caída máxima 12 meses": st.column_config.NumberColumn(
            format="percent", help="Mayor baja desde un máximo previo durante el último año.")})
    bars = tb.sort_values("Rendimiento 12 meses")
    fig = go.Figure(go.Bar(x=bars["Rendimiento 12 meses"], y=bars["Clave"], orientation="h",
                           marker_color=["#2e7d32" if v >= 0 else "#c62828" for v in bars["Rendimiento 12 meses"]]))
    fig.update_layout(title="Rendimiento de los últimos 12 meses", xaxis_tickformat=".0%",
                      height=max(320, 22 * len(bars) + 80), margin=dict(l=10, r=10, t=40, b=10))
    st.plotly_chart(fig, width="stretch")
    pick = st.multiselect(f"{items.capitalize()} en la gráfica de evolución", list(tb["Clave"]),
                          default=list(tb["Clave"][:5]), key=f"mv_{mk}")
    if pick:
        idx = 100 * year[pick] / base[pick]
        fig2 = go.Figure([go.Scatter(x=idx.index, y=idx[t], name=t, mode="lines") for t in pick])
        fig2.update_layout(title="Evolución del precio en los últimos 12 meses (100 = valor de hace un año)",
                           height=420, margin=dict(l=10, r=10, t=40, b=10), hovermode="x unified")
        st.plotly_chart(fig2, width="stretch")
    st.caption("Datos históricos: lo que pasó no garantiza lo que pasará. No constituye una recomendación de inversión.")
    instrument_view(mk, wide, list(tb["Clave"]), m, cur, items)


def instrument_view(mk: str, wide: pd.DataFrame, keys: list[str], m, cur: str, items: str) -> None:
    """Análisis de un instrumento sin pronóstico: precio con historia larga, caídas desde el máximo, datos clave y,
    si tiene ficha, sus preguntas guiadas. Sirve para observar cualquier instrumento, aunque el modelo no lo ordene."""
    from stockcast import ficha
    from stockcast.ficha import fecha
    st.divider()
    st.subheader(f"Análisis de un {items[:-1]}")
    st.caption("Para observar un instrumento por su cuenta: su precio en el periodo elegido, cuánto ha llegado a caer "
               "desde un máximo y sus datos clave. Es información histórica, no un pronóstico ni una recomendación.")
    secs = sorted({(m.sectors or {}).get(t, "—") for t in keys})
    c1, c2, c3 = st.columns([1, 2, 1])
    sec = c1.selectbox("Sector o clase", ["Todos"] + secs, key=f"iv_sec_{mk}")
    opts = [t for t in keys if sec == "Todos" or (m.sectors or {}).get(t, "—") == sec]
    tick = c2.selectbox(items[:-1].capitalize(), opts, key=f"iv_t_{mk}")
    span = c3.segmented_control("Periodo", ["1 año", "3 años", "5 años", "Todo"], default="3 años",
                                key=f"iv_p_{mk}") or "3 años"
    if not tick:
        return
    s = wide[tick].dropna()
    if s.empty:
        st.info("No hay precios de este instrumento en esta copia.")
        return
    last = s.index.max()
    yrs = {"1 año": 1, "3 años": 3, "5 años": 5}.get(span)
    w = s.loc[s.index >= last - pd.DateOffset(years=yrs)] if yrs else s
    rets = np.log(s).diff()
    k = st.columns(5)
    k[0].metric("Último cierre", f"{s.iloc[-1]:,.2f} {cur}", help=f"Precio al {fecha(last)}.")
    k[1].metric(f"Rendimiento ({span.lower()})", f"{w.iloc[-1] / w.iloc[0] - 1:+.1%}",
                help=f"Cambio del precio desde el {fecha(w.index[0])}.")
    k[2].metric("Rendimiento 12 meses", f"{s.iloc[-1] / s.loc[s.index >= last - pd.DateOffset(years=1)].iloc[0] - 1:+.1%}")
    k[3].metric("Volatilidad anual", f"{rets.tail(252).std() * np.sqrt(252):.1%}",
                help="Cuánto suele variar el precio en un año (último año). A mayor volatilidad, mayor riesgo.")
    k[4].metric(f"Caída máxima ({span.lower()})", f"{(w / w.cummax() - 1).min():.1%}",
                help="Mayor baja desde un máximo previo dentro del periodo elegido.")
    dd = w / w.cummax() - 1
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.72, 0.28], vertical_spacing=0.04)
    fig.add_trace(go.Scatter(x=w.index, y=w, name="Precio", line=dict(color=BLUE, width=1.6)), row=1, col=1)
    for n, col in ((50, "#f0a202"), (200, "#7d4cdb")):
        fig.add_trace(go.Scatter(x=w.index, y=s.rolling(n).mean().loc[w.index], name=f"Media de {n} días",
                                 line=dict(width=1.1, color=col)), row=1, col=1)
    fig.add_trace(go.Scatter(x=dd.index, y=dd, name="Caída desde el máximo", fill="tozeroy",
                             line=dict(color=RED, width=1), fillcolor="rgba(208,69,58,0.2)"), row=2, col=1)
    fig.update_yaxes(title_text=cur, row=1, col=1)
    fig.update_yaxes(tickformat=".0%", row=2, col=1)
    fig.update_layout(title=f"{tick}: precio y caídas desde el máximo ({span.lower()})", hovermode="x unified")
    st.plotly_chart(compact(fig, 560), width="stretch")
    st.caption("Las medias de 50 y 200 días suavizan el precio: si el precio está por encima de ellas, la tendencia "
               "reciente ha sido de subida. La franja roja muestra cuánto estaba el precio por debajo de su máximo "
               "anterior en cada fecha.")
    try:
        has_card = tick in ficha.instruments()
    except Exception:
        has_card = False
    if has_card:
        st.markdown(f"**Preguntas sobre {tick}**")
        instrument_chat(tick)


def entorno_tab():
    """Entorno macrofinanciero (común a todos los mercados)."""
    st.info(("El modelo **usa** estas variables: el cambio a 90 días en las tasas de interés de los bancos centrales "
             "que publica el BIS, el ciclo mundial de alzas y recortes, la diferencia de tasas frente a la Fed y los "
             "indicadores de estrés financiero de FRED."))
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
        st.caption(("Percentiles calculados con la historia desde 2010; cada indicador se explica en las secciones "
                    "siguientes."))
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
        else "posturas **divergentes o sin cambios**."))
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


def validation_tab(default_h=None):
    """Validación empírica: resultados de la evaluación semanal (no requieren pronósticos vigentes)."""
    st.markdown(("Los resultados de esta sección se obtienen con datos que el modelo no usó para aprender (**fuera "
                 "de muestra**): el modelo se entrena con el pasado y se prueba en el periodo siguiente, con un "
                 "espacio entre ambos para que no se filtre información (validación *walk-forward* con purga)."))
    experiments_table()
    diagnostics_section(mk)
    allocation_section(mk)
    if GATE:
        st.subheader("Resultado por horizonte")
        gc = st.columns(len(GATE))
        for col, (h, v) in zip(gc, sorted(GATE.items())):
            with col.container(border=True):
                ev = evidence(h)
                st.markdown(f"### {hl(h)} {({'fuerte': '✅', 'moderada': '🟡'}).get(ev, '❌')}")
                st.markdown(f"**{({'fuerte': 'Evidencia fuerte', 'moderada': 'Evidencia moderada'}).get(ev, 'Sin evidencia')}**")
                lines = [f"- El orden del modelo es mejor que uno al azar: **{'sí' if v['p_value_ic'] < 0.05 else 'no'}** "
                         f"(IC {v['ic']:.3f}, p={v['p_value_ic']:.3f})",
                         (f"- Comprar el 20% con mejor pronóstico supera al promedio: **{'sí' if (v.get('ir_long_only') or 0) >= 0.3 else 'no'}** "
                          f"(razón de información {v.get('ir_long_only') or float('nan'):.2f}, "
                          f"p={v.get('p_value_ir_long_only') or float('nan'):.3f}; sin venta en corto)"
                          if v.get("construccion") == "sólo compra" else
                          f"- La estrategia de compra y venta en corto es rentable: **{'sí' if v['sharpe_long_short'] >= 0.3 else 'no'}** "
                          f"(Sharpe {v['sharpe_long_short']:.2f}, p={v['p_value_sharpe']:.3f})")]
                if v.get("dsr") is not None:
                    lines.append(f"- Resiste la corrección por {v.get('n_trials', '?')} pruebas: "
                                 f"**{'sí' if v['dsr'] >= CFG['gate'].get('min_dsr', 0.95) else 'no'}** "
                                 f"(Deflated Sharpe {v['dsr']:.0%})")
                lines.append(f"- Especificación: {v['engine']}" + (" · selección anidada" if v.get("method") == "nested" else ""))
                st.markdown("\n".join(lines))
        how_to(("- **IC:** qué tanto se parece el orden del pronóstico al orden real de los rendimientos "
                "(correlación de rangos). 0 = sin información; entre 0.03 y 0.10 ya es relevante en la práctica.\n- "
                "**Sharpe long-short:** rendimiento por unidad de riesgo de comprar el 20% con mejor pronóstico y "
                "vender en corto el 20% con peor pronóstico, después de costos.\n- **p:** probabilidad de obtener "
                "un resultado así con un orden al azar (prueba de permutación); entre más pequeña, más confiable el "
                "resultado.\n- **Deflated Sharpe:** probabilidad de que el Sharpe verdadero sea positivo, después "
                "de corregir por todas las combinaciones de modelos y plazos que se probaron. Umbral: 95%.\n- "
                "**Selección anidada:** en cada periodo, el modelo se elige sólo con los periodos anteriores; así se "
                "evita elegir con información del futuro.\n- ✅ **Fuerte:** cumple todos los criterios. 🟡 "
                "**Moderada:** IC y Sharpe significativos, pero Deflated Sharpe menor que 95%. ❌ **Ninguna:** el "
                "orden no es mejor que uno al azar."),
               "Definición de los indicadores")

    st.subheader("Seguimiento en tiempo real")
    live = load_tracking(mk, stamp, tuple((int(h), float(v.get("ic", 0.0))) for h, v in GATE.items()))
    if not live.empty:   # sólo horizontes vigentes (el de 1 día se retiró)
        live = live[live["horizon"].isin(CFG["horizons"])]
    if live.empty:
        st.info(("Todavía no vence ningún pronóstico registrado. Cada día se guardan los pronósticos y, al llegar su "
                 "fecha, se comparan con lo que realmente pasó. Es la prueba más estricta, porque no permite elegir "
                 "nada después."))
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
        how_to(("- **Observaciones independientes:** fechas de pronóstico que no se traslapan (cada una empieza "
                "después de que vence la anterior). Los pronósticos diarios a varios días comparten información y no "
                "cuentan como observaciones independientes.\n- **z frente al IC histórico:** distancia, en errores "
                "estándar, entre el IC observado y el estimado en la validación. Con n acciones, el IC de una sola "
                "fecha varía alrededor de 1/√(n−1) (≈ 0.30 con 12).\n- **Diagnóstico:** CUSUM unilateral (Page, "
                "1954) sobre el IC estandarizado; avisa de una *ruptura* si el desempeño se deteriora de forma "
                "sostenida. Confirmar un IC de 0.04 con 12 acciones requiere unas 350 semanas independientes; por "
                "eso el seguimiento sirve para detectar rupturas, no para confirmar el modelo."),
               "Interpretación del seguimiento")

    names = {"long_short": ("Cartera long-short (quintil superior − inferior)", BLUE, 3),
             "estrategia": ("Cartera larga (quintil superior)", GREEN, 1.6),
             "equiponderado": ("Cartera equiponderada del universo", GRAY, 1.4),
             "benchmark": (f"Índice {M.benchmark}", "#f0a202", 1.4)}
    nb = A["backtest_nested"]
    nb_h = sorted(nb["horizon"].unique()) if not nb.empty else []
    if nb_h:
        st.subheader("Desempeño simulado con datos que el modelo no usó (selección anidada, después de costos)")
        h_bt = st.segmented_control("Horizonte", nb_h, default=default_h if default_h in nb_h else nb_h[-1],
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
        note = (("Simulación del modelo vigente sin selección anidada; la serie anidada se obtiene con `stockcast "
                 "compare`."))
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

    if (A["ablation"] or {}).get("contribution"):   # sin ablación con una sola familia (p. ej., sólo técnicas)
        st.subheader("Contribución marginal por familia de variables (ablación)")
        contrib = pd.DataFrame(A["ablation"]["contribution"])
        tab = pd.DataFrame({
            "Familia": contrib["grupo"].map(lambda g: FAMILIES.get(g, g).split(" (")[0]),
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
        st.caption(("Color por familia: azul, técnicos; naranja, mercado y macro; morado, bancos centrales; "
                    "turquesa, estrés financiero e incertidumbre (FRED). Medida: cuánto aporta cada variable al "
                    "modelo (ganancia de información en LightGBM o |coeficiente estandarizado| en Ridge), "
                    "normalizada a 100%. Al pasar el cursor aparece la definición de cada variable."))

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
            st.caption(("naive: sin pronóstico (rendimiento esperado de cero); momentum: rendimiento de los últimos "
                        "6 meses; ridge: regresión lineal con penalización; lightgbm: árboles de decisión por "
                        "*gradient boosting* para cuantiles; ensemble: promedio de lightgbm y ridge; nested: "
                        "selección anidada (modelo en uso). Ninguno acierta la dirección más que la regla «siempre "
                        "sube»; lo que aporta el modelo está en el orden entre acciones (IC)."))


def metodologia_tab():
    """Metodología, glosario, diccionario de variables, créditos y referencias."""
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
    st.caption("† Línea de investigación de la Escuela Superior de Economía (IPN) incorporada en el sistema; su uso "
               "se detalla debajo de la lista.")
    st.markdown("\n".join(f"- {r}" for r in X.REFERENCES))
    _line = research_line()
    if _line is not None:
        with st.expander("Uso en la herramienta de la línea de investigación de la ESE (IPN)"):
            st.dataframe(_line, hide_index=True, width="stretch")
            st.caption("Fuente: docs/PAPERS.md, mapa de la literatura con la incorporación de cada referencia.")


MEJORAS = "Áreas de mejora y recomendaciones"


def _gaps(v: dict) -> list[str]:
    """Criterios de evidencia (src/stockcast/gate.py) que un horizonte no satisface en la última evaluación."""
    g = CFG["gate"]
    max_p_sh = g["max_p_sharpe"] if mk in g["core_markets"] else g.get("candidate_max_p_sharpe", g["max_p_sharpe"])
    out = []
    if not (v["p_value_ic"] < g["max_p_ic"] and v["ic"] >= g.get("min_ic", 0)):
        out.append(f"IC de {v['ic']:.3f} (p = {v['p_value_ic']:.3f}); se requiere p < {g['max_p_ic']:g} e "
                   f"IC ≥ {g.get('min_ic', 0):g}")
    if v.get("construccion") == "sólo compra":
        ir, p_ir = v.get("ir_long_only"), v.get("p_value_ir_long_only")
        if not (ir is not None and ir >= g["min_sharpe_ls"] and p_ir is not None and p_ir < max_p_sh):
            out.append(f"razón de información de la cartera sólo de compra de "
                       f"{ir if ir is not None else float('nan'):.2f} (p = {p_ir if p_ir is not None else float('nan'):.3f}); "
                       f"se requiere ≥ {g['min_sharpe_ls']:g} con p < {max_p_sh:g}")
    elif not (v["sharpe_long_short"] >= g["min_sharpe_ls"] and v["p_value_sharpe"] < max_p_sh):
        out.append(f"Sharpe long-short neto de costos de {v['sharpe_long_short']:.2f} (p = {v['p_value_sharpe']:.3f}); "
                   f"se requiere ≥ {g['min_sharpe_ls']:g} con p < {max_p_sh:g}")
    if v.get("dsr") is not None and v["dsr"] < g.get("min_dsr", 0.95) and v.get("construccion") != "sólo compra":
        out.append(f"Deflated Sharpe de {v['dsr']:.0%} con {v.get('n_trials', '?')} especificaciones evaluadas; la "
                   f"evidencia fuerte requiere ≥ {g.get('min_dsr', 0.95):.0%}")
    return out


def _e32d_table():
    """Elección de E32d por plazo con 1,000 pesos por quincena (docs/PREREGISTRO.md §32 y §33)."""
    f = pipeline.artifacts_dir("cartera_total") / "research_E32d.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text())
    rows = []
    for h, cell in sorted(d.get("montos", {}).items(), key=lambda kv: int(kv[0])):
        c = cell.get("malla", {}).get("1000")
        if not c:
            continue
        e, s = c["eleccion"], c["solo_deuda"]
        rows.append({"Plazo": f"{h} {'mes' if h == '1' else 'meses'}", "Renta variable elegida": e["acciones"],
                     "Cuantil 5% (mal caso)": e["cuantil_5"], "Mediana": e["mediana_real"],
                     "Periodos sobre la inflación": e["gana_inflacion"],
                     "Cuantil 5% · sólo Cetesdirecto": s["cuantil_5"], "Mediana · sólo Cetesdirecto": s["mediana_real"],
                     "_peor": e["peor_real"], "_peor_deuda": s["peor_real"]})
    return pd.DataFrame(rows) if rows else None


def _pending_items() -> dict[str, list[str]]:
    """Tareas sin concluir de docs/PENDIENTES.md, por sección (sólo versión local)."""
    f = config.ROOT / "docs" / "PENDIENTES.md"
    out, sec = {}, None
    for line in (f.read_text().splitlines() if f.exists() else []):
        if line.startswith("## "):
            sec = line[3:].strip()
        elif line.startswith("- [ ] ") and sec:
            out.setdefault(sec, []).append(line[6:].strip())
    return out


def mejoras_tab():
    """Limitaciones medidas y recomendaciones respaldadas por un dato, un experimento o una referencia."""
    st.markdown("Cada punto de esta sección se sustenta en un resultado medido de la herramienta o en una referencia; "
                "los experimentos se describen en `docs/PREREGISTRO.md`.")
    st.subheader("Áreas de mejora")
    st.markdown(f"**Evidencia predictiva de este mercado ({M.name}).**")
    if not GATE:
        st.markdown("- Sin evaluación registrada: el mercado no cuenta con validación fuera de muestra.")
    else:
        lines = []
        for h, v in sorted(GATE.items()):
            gaps = _gaps(v)
            ev = evidence(h)
            label = {"fuerte": "evidencia fuerte", "moderada": "evidencia moderada"}.get(ev, "sin evidencia")
            if not gaps and ev == "moderada" and v.get("construccion") == "sólo compra":
                lines.append(f"- **{hl(h)}**: satisface los criterios de evidencia moderada. La cartera sólo de "
                             "compra carece de Deflated Sharpe propio, por lo que no puede alcanzar el nivel fuerte.")
            elif not gaps:
                lines.append(f"- **{hl(h)}**: satisface todos los criterios ({label}).")
            else:
                lines.append(f"- **{hl(h)}** ({label}): " + "; ".join(gaps) + ".")
        st.markdown("\n".join(lines))
        if all(evidence(h) == "ninguna" for h in GATE):
            st.markdown("Sin evidencia en ningún horizonte, el mercado no se reestima a diario. Se reevalúa cada semana y "
                        f"se activa con evidencia en {CFG['gate'].get('activate_k', 3)} de las últimas "
                        f"{CFG['gate'].get('activate_window', 4)} evaluaciones.")
    pts = []
    cmp = A["comparison"]
    if not cmp.empty and {"hit_rate", "hit_always_up"} <= set(cmp.columns):
        c = cmp.dropna(subset=["hit_rate", "hit_always_up"])
        k = int((c["hit_rate"] <= c["hit_always_up"]).sum())
        if len(c) and k > len(c) / 2:
            pts.append(f"- **Dirección del movimiento.** En {k} de {len(c)} combinaciones de especificación y horizonte, "
                       "el acierto direccional no supera la regla «siempre sube». El contenido predictivo, cuando existe, "
                       "reside en el ordenamiento relativo (IC) y no en anticipar si el precio sube o baja.")
        elif len(c):
            pts.append(f"- **Dirección del movimiento.** En {len(c) - k} de {len(c)} combinaciones de especificación y "
                       "horizonte, el acierto direccional supera la regla «siempre sube»; el criterio de activación se "
                       "basa en el ordenamiento relativo (IC) y en la cartera neta de costos, no en ese acierto.")
    n = len(M.tickers)
    if n > 2:
        sd = 1 / np.sqrt(n - 1)
        weeks = ((1.645 + 0.842) * sd / 0.04) ** 2
        pts.append(f"- **Seguimiento en tiempo real.** Con {n} instrumentos, el IC de una fecha tiene una desviación de "
                   f"≈ 1/√(n−1) = {sd:.2f}; detectar un IC de 0.04 (prueba unilateral con α = 5% y potencia de 80%) "
                   f"exige ≈ {weeks:,.0f} semanas independientes. El seguimiento opera como prueba de ruptura, no como "
                   "confirmación de la evidencia.")
    if (A["ablation"] or {}).get("contribution"):
        pts.append("- **Familias de variables.** Las diferencias de la ablación suelen ser menores que el error de "
                   "estimación del Sharpe (Lo, 2002); por ello se conservan todas las familias.")
    pts.append("- **Universo de emisoras.** Se evaluaron 13 variantes con las mismas reglas de activación (E37, "
               "§45–§46): 10, 20 y 30 de 81 emisoras de la BMV; 25, 50 y 100 emisoras de EE. UU. por capitalización, "
               "con y sin todas las familias de variables, y 186 instrumentos en pesos. Ninguna sustituye a las listas "
               "vigentes. Dos variantes de EE. UU. (25 y 100 emisoras con todas las familias) tienen evidencia moderada "
               "a 2 semanas y permanecen en observación; en 39 pruebas se esperaban alrededor de 2 resultados positivos "
               "por azar. La neutralidad sectorial no mejora la construcción vigente en el horizonte con evidencia. "
               "El detalle se presenta en «Variantes del universo».")
    if pts:
        st.markdown("**Metodología de pronóstico.**\n" + "\n".join(pts))
    st.markdown(
        "**Inversión por plazo («Mi cartera»).**\n"
        "- **Pérdida en un mal caso.** En E32, el cuantil 5% estimado con datos de 2004 a 2014 resultó optimista desde 6 meses: "
        "entre 11% y 32% de las ventanas de 2015 a 2026 quedaron por debajo, frente al 5% esperado, por los repuntes de "
        "inflación de 2016–2018 y 2021–2023 (§29). La cifra presentada usa toda la muestra, que incluye esos episodios, "
        "pero puede subestimar un episodio más adverso.\n"
        "- **Plazos largos.** A 60 meses hay ≈ 4.6 ventanas independientes en la muestra (§27): la evidencia a 4 y 5 "
        "años es débil.\n"
        "- **Renta variable de EE. UU. antes de 2015.** Se aproxima con SPY con cobertura cambiaria; el índice "
        "construido sobrestima ≈ 3.2 puntos anuales frente a IVVPESO desde noviembre de 2014 (§27).\n"
        "- **Bonos M y Udibonos.** Su tasa sólo se observa en las subastas, por lo que la volatilidad simulada está "
        "subestimada (§5).\n"
        "- **Títulos completos.** La simulación compra deuda en fracciones; la compra real redondea a títulos completos, "
        "lo que retrasa la compra de Udibonos (≈ 850 a 900 pesos por título) con aportaciones pequeñas (§32).\n"
        "- **Impuestos.** No se incluye el ISR anual sobre el interés real, que depende de la situación fiscal de cada "
        "persona; sí se incluyen la retención de 0.90% anual sobre la deuda (LIF 2026) y el ISR de 10% sobre la ganancia "
        "en la venta de acciones y ETF de la bolsa mexicana (art. 129 LISR).\n"
        "- **Costos de la plataforma de renta variable.** Se capturan en «Mi cartera» y la aplicación no los verifica; "
        "los valores de ejemplo son el máximo publicado por GBM+ (0.25% + IVA por operación; GBM, Guía de Servicios de "
        "Inversión, septiembre de 2026), cuyo cobro efectivo puede ser menor (§38).\n"
        "- **Más instrumentos en GBM+.** Se evaluó añadir EFA, EEM y VNQ del SIC, comprables con la misma tarifa (E32e y "
        "E32f, §34–§37). Con una regla de compra que acumula efectivo hasta reunir un título, y que por tanto sí los "
        "adquiere, la elección conserva NAFTRAC e IVVPESO en 228 de 230 combinaciones de plazo y monto; en las otras dos "
        "(12 meses con 100 y 200 pesos) el saldo no alcanza a comprarlos. Los ETF de oro, materias primas y bonos y las "
        "FIBRAs se evaluaron después, con dos escenarios fiscales (punto siguiente).\n"
        "- **Todos los ETF y acciones comprables.** Se evaluaron, uno por uno y en canastas por clase, los 89 "
        "instrumentos de la cartera total distintos de la deuda, NAFTRAC e IVVPESO: oro, plata, bonos del Tesoro de EE. "
        "UU., crédito, ETF de 38 países, FIBRAs y las emisoras del IPC (E35, §41–§42). Ninguno cumple la regla de "
        "adopción en ningún plazo. El oro mejora el escenario desfavorable con toda la muestra a 18, 24 y 60 meses, pero "
        "la mejora desaparece cuando su rendimiento real se ajusta a cero: proviene de su alza excepcional en el periodo "
        "y no de su función de cobertura (Erb y Harvey, 2013). Los bonos del Tesoro de largo plazo empeoran el resultado "
        "posterior a 2015 por su caída de 2022. Algunas emisoras individuales mejoran el resultado, sin significancia "
        "estadística y con sesgo de supervivencia, porque la lista es la vigente del IPC. Con el mismo procedimiento se "
        "evaluaron después 81 instrumentos más: 55 acciones de la BMV, 8 FIBRAs, 11 ETF sectoriales y 3 de bonos del "
        "Tesoro de EE. UU. y 4 ETF inversos (E37e, §46); ninguno se adopta en ningún plazo.\n"
        "- **Venta en corto, regla de tendencia y ETF inversos.** La venta en corto directa no está documentada para "
        "personas físicas en las plataformas revisadas (§11). Se evaluaron dos alternativas que sólo requieren compras "
        "(E36, §43–§44). La regla de tendencia, que vende la renta variable cuando su precio está por debajo de su "
        "promedio de 10 meses y la recompra al recuperarse (Faber, 2007), mejoró el escenario desfavorable antes de "
        "2015, que incluye la crisis de 2008, pero desde 2015 lo empeoró en todos los plazos desde 3 meses (hasta 5.70 "
        "puntos a 60 meses). Los ETF que suben cuando cae un índice de EE. UU. (SH, PSQ y DOG) perdieron de 11% a 17% "
        "anual de poder adquisitivo en pesos de 2006 a 2026 y no forman parte de la elección en ningún plazo. Ninguna "
        "de las dos alternativas se adopta. En los 24 meses de mayor caída de la renta variable de agosto de 2006 a "
        "diciembre de 2026, los CETES a 28 días tuvieron rendimiento positivo en los 24; de los otros 56 instrumentos "
        "con datos en esos meses, ninguno lo tuvo en todos (bonos del Tesoro de corto plazo, 21; dólar, 20; oro, 17). "
        "Por ello, los CETES forman la base de la recomendación.\n"
        "- **Dólares.** Se evaluó una parte en dólares sin rendimiento, comprados al tipo de cambio FIX de Banxico sin "
        "diferencial ni impuesto, el escenario más favorable (E34, §39–§40). El dólar tiende a subir cuando caen las "
        "acciones mexicanas (correlación mensual de −0.48), pero de 2004 a 2026 perdió 1.7% anual de poder adquisitivo. "
        "En los plazos en que la selección con datos previos a 2015 incluyó dólares, su resultado posterior fue inferior "
        "al de la selección sin dólares (cuantil 5% menor en 0.26 a 2.01 puntos); por ello no forman parte de la "
        "recomendación. Las cuentas bancarias en dólares para personas físicas se limitan a la franja fronteriza, y el "
        "tratamiento fiscal de los ETF de bonos del Tesoro de EE. UU. en el SIC no está confirmado.\n"
        "- **Montos pequeños.** La regla de compra vigente reparte cada aportación entre los instrumentos por debajo de "
        "su peso, sin acumular efectivo para un título; con 100 a 300 pesos por quincena, la proporción efectiva puede "
        "desviarse de la indicada, y el panel lo advierte. La regla con acumulación (E32f, §36–§37) mantiene la "
        "proporción indicada en las 230 combinaciones (218 con la vigente), pero con 200 pesos a 36, 48 y 60 meses su "
        "cuantil 5% es de 0.14 a 0.39 puntos menor; por la regla fijada de antemano, se conserva la vigente. Desde 400 "
        "pesos, ambas reglas son equivalentes (diferencia de a lo sumo 0.07 puntos).\n"
        "- **Plataformas.** La deuda se adquiere en Cetesdirecto, cuyas condiciones constan completas en documentos "
        "oficiales. La renta variable se calcula con la plataforma y los costos que captura el usuario, con el "
        "procedimiento para obtenerlos (§38). Documentos oficiales revisados el 22 de diciembre de 2026:\n"
        "  - **Actinver Trade:** corretaje de 0.25% + IVA (operación acumulada de hasta un millón de pesos en 30 días), "
        "sin cuota de administración ni custodia; su guía menciona comisiones mínimas por compraventa de acciones sin "
        "indicar el importe (Actinver, Guía de Servicios de Inversión, versión 26.1.3, vigente desde el 22 de julio de "
        "2026, §6.4). La comisión mínima de 200 pesos + IVA de la misma guía corresponde al servicio asesorado de la "
        "casa de bolsa (§6.2). El importe aplicable a Actinver Trade se confirma con la plataforma.\n"
        "  - **Webull México:** su guía de servicios (Vifaru Casa de Bolsa) sólo describe reportos de deuda "
        "gubernamental sin comisión; según su sitio, los valores listados en EE. UU. se operan por medio de Webull "
        "Financial LLC, sin NAFTRAC ni IVVPESO, y el costo de cambio de divisas no se publica como cifra.\n"
        "  - **Kuspit y Revolut México:** sin documento oficial de tarifas accesible. Las cifras que sólo aparecen en "
        "sitios comparativos no se utilizan.")

    st.subheader("Recomendaciones")
    tb = _e32d_table()
    if tb is not None:
        st.markdown("**Combinación por plazo con los valores de ejemplo** (E32d: Cetesdirecto y la tarifa publicada "
                    "por GBM+, 1,000 pesos por quincena, aportaciones de 2004 a 2026; rendimiento real acumulado en el "
                    "plazo). Con otros costos, la combinación se recalcula en «Inversión por metas».")
        st.dataframe(tb.drop(columns=["_peor", "_peor_deuda"]).style.format({"Renta variable elegida": "{:.0%}", "Cuantil 5% (mal caso)": "{:+.1%}",
                                      "Mediana": "{:+.1%}", "Periodos sobre la inflación": "{:.0%}",
                                      "Cuantil 5% · sólo Cetesdirecto": "{:+.1%}",
                                      "Mediana · sólo Cetesdirecto": "{:+.1%}"}), hide_index=True, width="stretch")
        debt = tb.loc[tb["Renta variable elegida"] == 0, "Plazo"].tolist()
        mix = tb[tb["Renta variable elegida"] > 0]
        eq = mix["Plazo"].tolist()
        better_med = mix.loc[mix["Mediana"] > mix["Mediana · sólo Cetesdirecto"], "Plazo"].tolist()
        recs = []
        if debt:
            recs.append(f"- **Deuda gubernamental en Cetesdirecto** en los plazos {', '.join(debt)}: la regla de "
                        "seguridad primero (Kataoka, 1963) no asigna renta variable, pues ésta empeora el cuantil 5%.")
        if eq:
            recs.append(f"- **Combinación con renta variable** en los plazos {', '.join(eq)}: la parte en "
                        "acciones mejora el cuantil 5% frente a sólo deuda"
                        + (f" y también la mediana en {', '.join(better_med)}" if better_med else "") + ".")
            worse = mix[mix["_peor"] < mix["_peor_deuda"] - 0.01]
            if len(worse):
                recs.append("- **Contrapartida:** la peor ventana observada empeora en " + ", ".join(
                    f"{r['Plazo']} ({r['_peor']:+.1%} frente a {r['_peor_deuda']:+.1%} con sólo deuda)"
                    for _, r in worse.iterrows()) + "; a plazos largos hay pocas ventanas independientes (§27).")
        st.markdown("\n".join(recs))
    st.markdown(
        "- **Costos.** Con los valores de ejemplo, una compra y su venta cuestan ≈ 0.58% del monto (0.29% cada una), "
        "sin cuota de plataforma; una comisión mínima por operación eleva ese costo en las compras pequeñas y puede "
        "llevar la recomendación a sólo deuda. En Cetesdirecto no hay comisiones por invertir, retirar ni vender antes "
        "del vencimiento.\n"
        "- **Uso de los pronósticos.** Sólo los mercados con estado «activo» presentan pronósticos; sus señales "
        "provienen de un ordenamiento relativo con evidencia fuera de muestra y no garantizan rendimientos.\n"
        "- **Revisión periódica.** La validación se repite cada semana; un cambio de estado de un mercado o de la "
        "combinación por plazo se refleja en esta página.\n"
        "- La información es de uso académico y educativo y no constituye asesoría de inversión.")

    if not PUBLIC:
        items = _pending_items()
        if items:
            st.subheader("Pendientes internos (sólo versión local)")
            st.caption("Tareas sin concluir de `docs/PENDIENTES.md`; no se muestran en la versión publicada.")
            for sec, its in items.items():
                st.markdown(f"**{sec}**\n" + "\n".join(f"- {i}" for i in its))


INICIO_PASOS = (
    "Abrir **Inversión por metas** en el menú superior y seguir sus pasos:\n\n"
    "- **Paso 1 (opcional).** Cargar el archivo con la cartera guardada la quincena anterior.\n"
    "- **Paso 2.** Indicar cuánto se invierte esta quincena y, para cada meta, el plazo y el porcentaje del dinero "
    "(por ejemplo, metas a 1, 3 y 5 años).\n"
    "- **Paso 3.** Indicar las comisiones de la plataforma donde se compran las acciones, o dejar los valores de "
    "ejemplo. La sección explica dónde encontrarlas.\n"
    "- **Paso 4.** Revisar la recomendación de cada meta: qué parte va a deuda del gobierno, qué parte a acciones y "
    "qué resultado habría tenido en el pasado en un escenario desfavorable y en uno típico.\n"
    "- **Paso 5.** Si ya se tienen inversiones, indicar el valor actual de cada una.\n"
    "- **Paso 6.** Revisar la compra de esta quincena: instrumento, plataforma, número de títulos y monto.\n"
    "- **Paso 7.** Guardar la cartera en un archivo para cargarla la siguiente quincena.")
INICIO_SECCIONES = (
    "| Sección | Contenido |\n|---|---|\n"
    "| Inversión por metas | Qué parte del ahorro va a deuda del gobierno y qué parte a acciones, para cada meta y con "
    "las comisiones de la plataforma elegida. Incluye la compra de cada quincena y el archivo para guardar la cartera. |\n"
    "| Análisis de mercados | Pronósticos por mercado: qué acciones o instrumentos podrían rendir más o menos que el "
    "resto. Sólo se muestran en los mercados donde el modelo pasó la prueba con datos que no usó para aprender. Incluye "
    "indicadores económicos, noticias y preguntas sobre cada instrumento. |\n"
    "| Preguntas | Respuestas sobre el uso de la herramienta, conceptos básicos (ETF, CETES, FIBRA), el ahorro por "
    "metas, el origen de los datos y la lectura de los resultados, con la fuente de cada respuesta. Al escribir unas "
    "letras se sugieren preguntas. |\n"
    "| Metodología y alcance | Detalle técnico: cómo se calcula, supuestos, límites, referencias y pruebas "
    "realizadas. |")
INICIO_TERMINOS = (
    "- **CETES:** deuda del gobierno federal a plazos de 28 a 364 días. Se compran en Cetesdirecto desde 100 pesos y "
    "sin comisiones.\n"
    "- **Renta variable:** inversión en acciones de empresas, aquí mediante fondos que cotizan en bolsa (ETF). Su "
    "precio sube y baja con el mercado.\n"
    "- **Rendimiento real:** lo que se gana después de descontar la inflación.\n"
    "- **Escenario desfavorable (cuantil 5%):** un resultado malo pero posible; sólo 5 de cada 100 periodos del "
    "pasado tuvieron un resultado peor.\n"
    "- **Escenario central (mediana):** el resultado típico; la mitad de los periodos del pasado tuvo un resultado "
    "mejor y la otra mitad, peor.")


VARIANTES = "Variantes del universo"


def variantes_tab():
    """Resultados de E37 (PREREGISTRO §45): variantes del universo de acciones, neutralidad sectorial, todos los
    instrumentos disponibles e instrumentos nuevos en la inversión por metas; se recalculan cada semana."""
    f = pipeline.artifacts_dir("cartera_total") / "research_E37.json"
    if not f.exists():
        st.info("Los resultados de las variantes del universo se incorporan después de su primera evaluación semanal.")
        return
    R = json.loads(f.read_text())
    st.markdown("Otras listas de acciones de México y EE. UU. y un universo con todos los instrumentos disponibles, "
                "evaluados con las mismas reglas que las especificaciones vigentes (PREREGISTRO §45). Una variante "
                "emite señales sólo si alcanza el estado «activo» (evidencia en 3 de 4 evaluaciones semanales). "
                f"Última actualización: {R.get('generado', '–')[:10]}.")
    hl_ = {"5": "1 semana", "10": "2 semanas", "21": "1 mes"}
    rows = []
    for k, v in R["mercados"].items():
        row = {"Mercado": v["nombre"], "Estado": experiments.STATUS_LABEL.get(v["estado"], v["estado"] or "–")}
        for h, lbl in hl_.items():
            c = v["horizontes"].get(h)
            if not c:
                row[lbl] = "–"
                continue
            if v["solo_compra"] and c.get("ir_long_only") is not None:
                med = f"razón de información {c['ir_long_only']:.2f}"
            else:
                med = f"Sharpe {c['sharpe_long_short']:.2f}" if c.get("sharpe_long_short") is not None else ""
            row[lbl] = f"{c.get('evidence', '–')} · IC {c['ic']:.3f} · {med}"
        rows.append(row)
    st.subheader("Evidencia por variante y horizonte")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption("Nivel de evidencia de la selección anidada fuera de muestra, con costos y operación al día siguiente. "
               "En México y en el universo de todos los instrumentos, la medida es la razón de información de la "
               "cartera sólo de compra frente al promedio del universo; en EE. UU., el Sharpe long-short. Las dos "
               "primeras filas corresponden a las especificaciones vigentes.")
    c = R.get("E37c")
    if c:
        rows = []
        for k, v in c["mercados"].items():
            name = R["mercados"].get(k, {}).get("nombre", k)
            if not v.get("evaluado"):
                rows.append({"Mercado": name, "Horizonte": "–", "Vigente": "–", "Neutral por sector": "–",
                             "Adoptada": "no evaluada"})
                continue
            for h, r in v["horizontes"].items():
                fmt = lambda x: (f"{x['medida']:.2f}" if x.get("medida") is not None else "–") + \
                    (" (evidencia)" if x["evidencia"] else "")
                rows.append({"Mercado": name, "Horizonte": hl_.get(h, h), "Vigente": fmt(r["vigente"]),
                             "Neutral por sector": fmt(r["neutral"]), "Adoptada": "sí" if v["adoptada"] else "no"})
        st.subheader("Neutralidad sectorial (E37c)")
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption("Misma predicción, ordenada dentro de cada sector (a cada pronóstico se le resta la mediana de su "
                   "sector en la fecha). Medida: razón de información sólo de compra en México; Sharpe long-short en "
                   "EE. UU. Las variantes sin comparación completa no superaron la prueba preliminar.")
    d = R.get("E23_todos")
    if d:
        st.subheader("Todos los instrumentos a plazos de 3 a 24 meses (E37d)")
        st.dataframe(pd.DataFrame([{"Señal": r["senal"], "IC": r.get("ic"), "Rendimiento anual": r.get("rendimiento_anual"),
                                    "Caída máxima": r.get("caida_maxima"),
                                    "Razón de información frente al universo": r.get("ir_frente_universo"),
                                    "p (Holm)": r.get("p_ir_holm"), "Decisión": r.get("decision")} for r in d["rows"]]),
                     hide_index=True, width="stretch",
                     column_config={"Rendimiento anual": st.column_config.NumberColumn(format="percent"),
                                    "Caída máxima": st.column_config.NumberColumn(format="percent")})
    e = R.get("E37e")
    if e:
        st.subheader("Instrumentos nuevos en la inversión por metas (E37e)")
        st.dataframe(pd.DataFrame([{"Plazo": PLAZO_LABEL.get(int(h), h), "Pruebas elegibles": v["elegibles"],
                                    "Cumplen las condiciones 1 a 4": ", ".join(v["cumplen_1_a_4"]) or "ninguno",
                                    "Adoptados": ", ".join(v["adoptados"]) or "ninguno"}
                                   for h, v in e["adopcion"].items()]), hide_index=True, width="stretch")
        st.caption("Procedimiento de E35 sobre la combinación vigente: un instrumento se adopta si mejora el escenario "
                   "desfavorable con toda la muestra, con datos previos a 2015 y desde 2015, con corrección de Holm. Las "
                   "acciones individuales son informativas por el sesgo de supervivencia.")


def inicio_section():
    """Sección inicial: descripción de la herramienta, procedimiento de uso, contenido de las secciones y términos."""
    st.title("Inversión quincenal por metas y análisis de mercados")
    st.markdown("La herramienta tiene dos usos:\n"
                "- **Inversión por metas (uso principal).** Propone cómo invertir el ahorro de cada quincena, en "
                "pesos, para metas de 1 mes a 5 años. La deuda del gobierno se compra en Cetesdirecto y las acciones, "
                "en la plataforma que se elija.\n"
                "- **Análisis de mercados.** Muestra qué acciones o instrumentos podrían rendir más o menos que el "
                "resto, sólo en los mercados donde el modelo pasó la prueba con datos que no usó para aprender.")
    b1, b2, _ = st.columns([1, 1, 2])
    b1.button("Ir a «Inversión por metas»", type="primary", on_click=_go, args=("Inversión por metas",),
              width="stretch")
    b2.button("Ir a «Análisis de mercados»", on_click=_go, args=("Análisis de mercados",), width="stretch")
    st.subheader("Pasos para usar la inversión por metas")
    st.markdown(INICIO_PASOS)
    st.subheader("Contenido de las secciones")
    st.markdown(INICIO_SECCIONES)
    st.subheader("Términos principales")
    st.markdown(INICIO_TERMINOS)
    st.subheader("Alcance")
    from stockcast.plazos import START
    st.markdown(f"- Los resultados vienen de simulaciones con datos desde {START[:4]}. Lo que pasó antes no garantiza lo que "
                "pasará después.\n"
                "- La herramienta no compra ni vende por el usuario y no es asesoría de inversión."
                + (f"\n- Datos al {PUB.get('datos_hasta') or 'sin fecha'}. Se actualizan de lunes a viernes, por la "
                   "tarde." if PUBLIC else ""))
    st.caption("Desarrollo: Ignacio David Vázquez Pérez. Créditos y referencias: sección «Metodología y alcance».")


if seccion == "Inicio":
    inicio_section()
    st.stop()
if seccion == "Inversión por metas":
    st.title("Inversión quincenal por metas")
    if GOALS_MK and HAS_CARTERA:
        mi_cartera()
    else:
        st.info("La inversión por metas requiere el mercado «Cartera total en pesos», que no está disponible en esta "
                "copia de los datos.")
    st.stop()
if seccion == "Preguntas":
    st.title("Preguntas")
    preguntas_section()
    st.stop()
if seccion == "Metodología y alcance":
    st.title("Metodología y alcance")
    st.caption(f"Las partes específicas de un mercado corresponden a «{M.name}», el último consultado en «Análisis de "
               "mercados».")
    _mt = st.tabs(["Metodología", MEJORAS, VARIANTES, "Mercados y estados"])
    with _mt[0]:
        metodologia_tab()
    with _mt[1]:
        mejoras_tab()
    with _mt[2]:
        variantes_tab()
    with _mt[3]:
        markets_guide()
    st.stop()

# ---------------- análisis de mercados ----------------
CARTERA_TAB = HAS_CARTERA and not PUBLIC   # en la versión publicada, la inversión por metas tiene su propia sección
TAB_DESC = {
    "Pronósticos": "Orden de las acciones o instrumentos según su rendimiento esperado frente al promedio, en cada "
                   "plazo, con su nivel de evidencia.",
    "Análisis": "Precio, indicadores técnicos, pronóstico y contexto de una emisora o instrumento.",
    "Entorno macrofinanciero": "Tasas de política monetaria, indicadores de estrés financiero e incertidumbre.",
    "Noticias": "Noticias recientes y su tono, por emisora o sector.",
    "Validación del modelo": "Resultados con datos que el modelo no usó para aprender, criterios de evidencia y registro de pruebas.",
    "Mi cartera": "Cartera objetivo y operaciones para alcanzarla (versión local).",
}

if A["forecasts"].empty:
    # ficha de los mercados sin reestimación diaria (cualquier estado distinto de «activo»): estado, motivo, última
    # validación y, si existe, «Mi cartera», que no depende del modelo de pronóstico
    st.title(M.name)
    e = REG.get(mk, {})
    _status = e.get("status") or INFO.get("status")
    _g = CFG["gate"]
    st.info(f"**Estado: {experiments.STATUS_LABEL.get(_status, _status or 'sin evaluación')}.** "
            f"{(e.get('reason') or 'Sin evaluación registrada').rstrip('.')}. Sólo los mercados con estado «activo» se "
            "reestiman y "
            "presentan pronósticos. Los mercados principales, los del panel y las referencias se reevalúan cada semana; "
            f"un mercado se activa con evidencia en {_g.get('activate_k', 3)} de las últimas "
            f"{_g.get('activate_window', 4)} evaluaciones."
            + (f" Última evaluación: {e['updated'][:10]}." if e.get("updated") else ""))
    # todos los resultados de la evaluación semanal (sin pronósticos vigentes ni reestimación diaria)
    _view = ("Instrumentos" if mk in CFG["gate"].get("panel_markets", []) else "Acciones") + " del mercado"
    _names = [_view] + (["Mi cartera"] if CARTERA_TAB else []) + ["Validación del modelo", "Entorno macrofinanciero"]
    _tabs = dict(zip(_names, st.tabs(_names)))
    with _tabs[_view]:
        market_view(mk)
    if CARTERA_TAB:
        with _tabs["Mi cartera"]:
            st.caption(TAB_DESC["Mi cartera"])
            mi_cartera()
    with _tabs["Validación del modelo"]:
        st.caption(TAB_DESC["Validación del modelo"])
        validation_tab()
    with _tabs["Entorno macrofinanciero"]:
        st.caption(TAB_DESC["Entorno macrofinanciero"])
        entorno_tab()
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
_fem = mk not in CFG["gate"].get("panel_markets", [])          # acciones (femenino) o instrumentos
_items, _art, _cada, _rest, _cands = (("acciones", "las", "cada una", "las demás", "Candidatas") if _fem else
                                      ("instrumentos", "los", "cada uno", "los demás", "Candidatos"))
_n = M.pit_top_n or len(M.tickers)
_strat = ("se compra el 20% con mejor pronóstico y su resultado se compara con el promedio del grupo" if M.long_only
          else "se compra el 20% con mejor pronóstico y se vende en corto el 20% con peor pronóstico (la venta en "
               "corto gana cuando el precio baja)")
st.markdown(f"**Contenido**\n"
            f"- Ordena {_art} {_n} {_items} de este mercado según lo que se espera que gane {_cada} en comparación "
            "con el promedio del grupo, en el plazo que se elija.\n"
            f"- No pronostica si la bolsa en general sube o baja; señala cuáles podrían rendir más o menos que {_rest}.\n"
            f"- Comprobación del pronóstico: {_strat}.")
if M.caveat:
    st.warning(f"**Advertencia metodológica.** {M.caveat}")
if M.pit_top_n:
    _cand = "S&P 500 y Nasdaq-100" if M.universe else "lista del mercado"
    _crit = (f"las {M.pit_top_n} con mayor valor en bolsa (precio por número de acciones en circulación, según los "
             "reportes a la SEC; promedio de 21 días)" if M.pit_rank_by == "market_cap" else
             f"las {M.pit_top_n} con más dinero negociado en la bolsa (precio por número de títulos negociados; mediana, "
             f"es decir, el valor típico, de los últimos {round(M.pit_window / 21)} meses)")
    st.markdown(f"**Selección de {_art} {M.pit_top_n} {_items}**\n"
                f"- {_cands}: {len(M.tickers)} {_items} ({_cand}).\n"
                f"- Se eligen {_crit}.\n"
                "- La lista se actualiza cada día con la información del día anterior.")

# mercados de instrumentos (ETF, deuda, FIBRAs): «clase» e «instrumento» en lugar de «sector» y «emisora»
INSTR = mk in CFG["gate"].get("panel_markets", [])
L_SEC, L_ITEM = ("Clase", "Instrumento") if INSTR else ("Sector", "Emisora")
TAB_NAMES = ["Pronósticos", f"Análisis por {L_ITEM.lower()}", "Entorno macrofinanciero", "Noticias",
             "Validación del modelo"] + (["Mi cartera"] if CARTERA_TAB else [])
tabs = st.tabs(TAB_NAMES)


# =====================================================================
# 1. SEÑALES
# =====================================================================
with tabs[0]:
    st.caption(TAB_DESC["Pronósticos"])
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
                help=("Plazos en los que, con datos que el modelo no usó para aprender, el orden de las acciones fue "
                      "mejor que uno al azar y la estrategia fue rentable después de costos. «Fuerte»: además "
                      "resiste la corrección por haber hecho muchas pruebas."))
    c[3].metric(f"Diferencial esperado · {hl(h_sig)}", f"{spread * 100:+.2f} pp",
                help=("Diferencia entre el rendimiento esperado (mediana) del 20% con mejor pronóstico y el del 20% "
                      "con peor pronóstico; en los mercados sólo de compra, frente al promedio del grupo. Es la "
                      "ganancia que busca la estrategia, antes de costos."))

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
            txt += (f" Prueba con datos que el modelo no usó para aprender: IC {g['ic']:.3f} (p = {g['p_value_ic']:.3f}), "
                    f"Sharpe {g['sharpe_long_short']:.2f} después de costos"
                    + (f", Deflated Sharpe {dsr:.0%}" if dsr is not None else "") + ".")
        st.markdown(txt)
        if not is_valid:
            st.error(("**Sin señal:** en este plazo el orden del modelo no fue mejor que uno al azar. Los "
                      "pronósticos se muestran sólo como referencia."))
        elif evidence(h_sig) == "fuerte":
            st.success(("✅ **Evidencia fuerte:** el resultado se mantiene después de corregir por haber hecho muchas "
                        "pruebas."))
        else:
            st.warning(("🟡 **Evidencia moderada:** el orden y la rentabilidad fueron significativos, pero no "
                        "resisten por completo la corrección por muchas pruebas (Deflated Sharpe menor que 95%). Se "
                        "sugiere una exposición reducida o practicar con simulación (*paper trading*)."))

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
    st.caption(("El número principal es el **rendimiento esperado relativo**: lo que se espera de la acción menos el "
                "promedio del grupo, en puntos porcentuales. Una acción del 20% con peor pronóstico puede tener un "
                "rendimiento esperado positivo; lo importante es que se espera que rinda menos que las demás."))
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
    how_to(("Promedio por sector del rendimiento esperado relativo. Verde: sector favorecido; rojo: desfavorecido; "
            "entre paréntesis, el número de acciones. Muestra hacia qué sectores se inclina el modelo (por ejemplo, "
            "defensivos como consumo básico y salud, frente a cíclicos como tecnología y materiales)."))

    # --- tabla completa ---
    st.subheader("Universo completo")
    f1, f2 = st.columns(2)
    sectors = sorted(cur["sector"].unique())
    sec_sel = f1.multiselect(L_SEC, sectors, placeholder="Todas las clases" if INSTR else "Todos los sectores")
    sig_opts = ["COMPRA", "VENTA EN CORTO", "NEUTRAL", "SIN SEÑAL"]
    sig_sel = f2.multiselect("Señal", sig_opts, placeholder="Todas las señales")
    view = cur.copy()
    if sec_sel:
        view = view[view["sector"].isin(sec_sel)]
    if sig_sel:
        view = view[view["signal"].isin(sig_sel)]
    other = FC.pivot(index="ticker", columns="horizon", values="ret_q0.5")
    table = pd.DataFrame({
        L_SEC: view["sector"], "Señal": view["signal"], "Precio": view["close"],
        "Relativo (pp)": view["rel"] * 100, f"Esperado {hl(h_sig)}": view["ret_q0.5"], "Pesimista (p10)": view["ret_q0.1"],
        "Optimista (p90)": view["ret_q0.9"],
        **{f"Esperado {hl(h)}": other.loc[view.index, h] for h in hs if h != h_sig},
    })
    sig_color = {"COMPRA": "background-color: rgba(30,158,90,.22)", "VENTA EN CORTO": "background-color: rgba(208,69,58,.22)"}
    pcols = [c for c in table.columns if c not in (L_SEC, "Señal", "Precio", "Relativo (pp)")]
    st.dataframe(table.style.format({"Precio": "{:,.2f}", "Relativo (pp)": "{:+.2f}", **{c: "{:+.2%}" for c in pcols}})
                 .map(lambda v: sig_color.get(v, ""), subset=["Señal"])
                 .background_gradient(cmap="RdYlGn", subset=["Relativo (pp)"], vmin=-1.5, vmax=1.5),
                 width="stretch", height=min(45 + 35 * len(table), 640))
    st.caption(f"{len(table)} {'instrumentos' if INSTR else 'emisoras'}. Generación de órdenes: `stockcast orders --market {mk} --horizon {h_sig}`.")

    # --- rango ---
    with st.expander(f"Intervalos de predicción · {hl(h_sig)}"):
        rng = view.sort_values("ret_q0.5")
        _cut = 20
        if len(rng) > 2 * _cut:
            rng = pd.concat([rng.head(_cut), rng.tail(_cut)])
            st.caption(f"Se muestran las {_cut} con mayor y las {_cut} con menor rendimiento esperado; con el filtro "
                       "por sector se ven las demás.")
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
    st.caption(TAB_DESC["Análisis"])
    s1, s2 = st.columns([1, 3])
    sec_pick = s1.selectbox(L_SEC, ["Todos"] + sorted(FC["sector"].unique()))
    opts = sorted(FC.loc[FC["sector"] == sec_pick, "ticker"].unique()) if sec_pick != "Todos" else sorted(FC["ticker"].unique())
    tick = s2.selectbox(L_ITEM, opts)
    px_all = load_market_prices(mk) if (M.requires == "banxico" or M.fx_convert) else load_prices(tuple(M.tickers))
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
        ("Momentum 6 meses", pct(ret6m), ("Tendencia de los rendimientos de 3 a 12 meses: lo que subió suele seguir "
                                          "subiendo por un tiempo (Jegadeesh y Titman, 1993).")),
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
        from stockcast.data.banxico import GOV as _GOV
        nd = pd.DataFrame() if tick in _GOV else load_news(tick, mk)   # deuda gubernamental: sin titulares propios
        if nd.empty:
            st.caption("No hay notas disponibles.")
        else:
            st.caption(f"Tono promedio {nd['sentiment'].mean():+.2f} (−1 negativo · +1 positivo). "
                       "Información de contexto; el modelo no la usa para pronosticar.")
            for _, r in nd.head(8).iterrows():
                icon = "🟢" if r["sentiment"] > 0.15 else "🔴" if r["sentiment"] < -0.15 else "⚪"
                when = r["published"].strftime("%d-%b") if pd.notna(r["published"]) else ""
                st.markdown(f"{icon} [{r['title']}]({r['url']}) <span style='color:{GRAY};font-size:0.8em'>"
                            f"· {r['source']} · {when}</span>", unsafe_allow_html=True)
    with right:
        st.subheader("Ventaja competitiva (moat)")
        if tick.endswith("-USD"):
            st.caption("No aplica a criptomonedas.")
        elif INSTR:
            st.caption(("No aplica a ETF, deuda del gobierno ni FIBRAs: el cálculo usa estados financieros de "
                        "empresas."))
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
                _fs = REG.get("us_fund", {}).get("status")
                st.caption(
                    "Cálculo (Jiménez-Preciado et al., 2022), con el último reporte anual (10-K) presentado a la SEC:\n"
                    "- **Deuda LP / Utilidad neta:** cuántos años de utilidad costaría pagar la deuda de largo plazo. "
                    f"Menos de {fundamentals.MOAT_DEBT_NI:.0f} indica ventaja.\n"
                    "- **D&A / Utilidad bruta:** parte de la utilidad bruta que se va en depreciación y amortización "
                    f"(desgaste de equipo e instalaciones). Menos de {fundamentals.MOAT_DA_GP:.0%} indica ventaja.\n"
                    "- **Moat probable:** se cumplen las dos condiciones; la empresa tendría una ventaja competitiva "
                    "duradera.\n\n"
                    "Información de contexto: el modelo de pronóstico de este mercado no la usa. Como variables del "
                    "modelo se prueban en el mercado «EE. UU. (12 emisoras) con fundamentales SEC»"
                    + (f", hoy {experiments.STATUS_LABEL.get(_fs, _fs).lower()}" if _fs else "") + ".")
            else:
                st.caption("Sin datos para esta emisora. Los cocientes de Jiménez-Preciado et al. (2022) se calculan "
                           "con los reportes anuales que las empresas de EE. UU. presentan a la SEC; la herramienta no "
                           "incorpora una fuente de estados financieros de las emisoras mexicanas.")

    st.subheader(f"Preguntas sobre {tick}")
    instrument_chat(tick)


# =====================================================================
# 3. ENTORNO ECONÓMICO
# =====================================================================
with tabs[2]:
    st.caption(TAB_DESC["Entorno macrofinanciero"])
    entorno_tab()


# =====================================================================
# 4. NOTICIAS (por sector → acción)
# =====================================================================
with tabs[3]:
    st.caption(TAB_DESC["Noticias"])
    st.info("Las noticias son **información contextual** y no forman parte del conjunto de predictores: las fuentes "
            "gratuitas no ofrecen historia suficiente para validarlas. Se almacenan diariamente; con ~1 año de "
            "historia se evaluará su contribución marginal, siguiendo a Zúñiga-Cedillo et al. (2025) para el mercado "
            "mexicano.")
    sec_n = st.selectbox(L_SEC, sorted(FC["sector"].unique()), key="news_sector")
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
    st.caption(TAB_DESC["Validación del modelo"])
    validation_tab(h_sig)


# =====================================================================
# 6. MI CARTERA (versión local: rebalanceo hacia una cartera objetivo; E20)
# =====================================================================
if CARTERA_TAB:
    with tabs[TAB_NAMES.index("Mi cartera")]:
        st.caption(TAB_DESC["Mi cartera"])
        mi_cartera()
