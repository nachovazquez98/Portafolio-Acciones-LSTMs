"""Plan quincenal de inversión por metas: versión publicable (Streamlit Community Cloud).

Lee sólo `plan.json` (resultados de E32 y E32c; docs/PREREGISTRO.md §28–§31) y las funciones de
`stockcast.plazos`; no descarga datos ni requiere credenciales. Ejecución local:
    streamlit run deploy/plan-quincenal/streamlit_app.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
from stockcast import plazos as P  # noqa: E402

st.set_page_config(page_title="Plan quincenal de inversión", page_icon="📅", layout="wide")

LABEL = {1: "1 mes", 3: "3 meses", 6: "6 meses", 9: "9 meses", 12: "1 año", 18: "año y medio", 24: "2 años",
         36: "3 años", 48: "4 años", 60: "5 años"}
DEFAULT_H = {"corto": 12, "mediano": 36, "largo": 60}
META = {"corto": "Corto plazo", "mediano": "Mediano plazo", "largo": "Largo plazo"}
CUENTA = "Cuenta"


@st.cache_data
def load_plan() -> dict:
    return json.loads((HERE / "plan.json").read_text(encoding="utf-8"))


def read_md(name: str) -> str:
    return (HERE / name).read_text(encoding="utf-8")


def pct(x: float) -> str:
    return f"{x * 100:+.1f}%"


def platform(name: str) -> str:
    if "Cetesdirecto" in name:
        return "Cetesdirecto"
    return "BBVA Trader" if "Trader" in name else "Fondos de BBVA"


PLAN = load_plan()
st.title("Plan quincenal de inversión por metas")
st.caption(f"Combinaciones obtenidas con aportaciones quincenales simuladas del {PLAN['datos']['inicio']} al "
           f"{PLAN['datos']['fin']}, frente a la inflación. Resultado informativo: la app no envía órdenes ni "
           "constituye asesoría de inversión.")
tab_plan, tab_pend, tab_conf, tab_met = st.tabs(["Plan de la quincena", "Pendientes y por confirmar",
                                                 "Cómo confirmarlo", "Método"])

with tab_plan:
    c1, c2, c3 = st.columns([1, 1.5, 1.3])
    total = c1.number_input("Aportación total de esta quincena (MXN)", 100.0, 1_000_000.0, 3_000.0, 100.0,
                            help="Excedente de la quincena que se decide invertir; puede cambiar cada quincena.")
    opt = c2.radio("Opción que se sigue", ["A", "B"], format_func=lambda o: PLAN["opciones"][o]["nombre"],
                   help="A: con datos de 2015 a 2026, la deuda en Cetesdirecto superó a los fondos de deuda de BBVA en "
                        "todos los plazos. B: se muestra como comparación.")
    cust = c3.radio("¿BBVA cobra custodia en BBVA Trader?", P.CUSTODY_OPTIONS,
                    help="Cuota de supervisión de 200 pesos + IVA al mes «en su caso» (Guía de Servicios de BBVA). "
                         "Sin confirmar, se usa la combinación que mejor resiste ambos casos (criterio maximin).")

    st.markdown("**Reparto entre metas**")
    cols = st.columns(3)
    horizons, shares = {}, {}
    for col, cls in zip(cols, P.CLASSES):
        horizons[cls] = col.selectbox(f"Plazo · {META[cls].lower()}", P.CLASSES[cls],
                                      index=P.CLASSES[cls].index(DEFAULT_H[cls]), format_func=LABEL.get,
                                      key=f"h_{cls}")
        shares[cls] = col.number_input(f"Porcentaje de la quincena · {META[cls].lower()}", 0.0, 100.0,
                                       round(100 / 3, 1), 1.0, key=f"s_{cls}")
    tot = sum(shares.values())
    if tot <= 0:
        st.error("Al menos una meta debe tener un porcentaje mayor que cero.")
    else:
        amounts = {cls: total * shares[cls] / tot for cls in P.CLASSES if shares[cls] > 0}
        st.caption("El reparto inicial es en partes iguales; el método de reparto está pendiente de decisión "
                   "(pestaña «Pendientes y por confirmar»)."
                   + (f" Los porcentajes suman {tot:.1f}; se reescalan a 100." if abs(tot - 100) > 0.05 else ""))
        recs = {cls: {o: P.recommend(PLAN["opciones"][o], horizons[cls], a, cust, o) for o in "AB"}
                for cls, a in amounts.items()}

        rows = []
        for cls, a in amounts.items():
            for o in "AB":
                r, c = recs[cls][o], recs[cls][o]["eleccion"]
                rows.append({"Meta": META[cls], "Plazo": LABEL[r["plazo"]], "Aportación": a, "Opción": o,
                             "Acciones": c["acciones"], "Vehículo de acciones": r["vehiculo"] or "—",
                             "Mal caso (1 de cada 20)": c["cuantil_5"], "Caso típico": c["mediana_real"],
                             "Ganó a la inflación": c["gana_inflacion"],
                             "Monto mínimo para ganar": (f"{r['monto_minimo']:,}" if r["monto_minimo"]
                                                         else "no se alcanza")})
        st.markdown("**Comparación de las opciones por meta** (resultados frente a la inflación al final del plazo)")
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     column_config={"Aportación": st.column_config.NumberColumn(format="$%.0f")} |
                                   {k: st.column_config.NumberColumn(format="percent")
                                    for k in ("Acciones", "Mal caso (1 de cada 20)", "Caso típico",
                                              "Ganó a la inflación")})
        for cls, a in amounts.items():
            r = recs[cls][opt]
            if a < P.MIN_ORDER:
                st.warning(f"{META[cls]}: {a:,.0f} pesos es menos que el mínimo de 100 pesos por orden.")
            if r["tope_malla"]:
                st.caption(f"{META[cls]}: la malla evaluada llega a {r['monto_malla']:,} pesos por quincena; se usa "
                           "ese monto.")
        if any(recs[c][opt]["vehiculo"] == "fondos de renta variable" for c in amounts):
            st.info("En alguna meta las acciones se compran en fondos de renta variable de BBVA. El fondo concreto se "
                    "identifica en la app (uno de acciones de México y otro de EE. UU.); el cálculo supone un índice "
                    "amplio con 2.6% de costo anual (pendiente de confirmar).")

        st.markdown(f"**Compra de esta quincena · {PLAN['opciones'][opt]['nombre']}**")
        st.caption("Captura cuánto vale hoy cada instrumento (cero al empezar), o carga el registro de la quincena "
                   "anterior. La aportación de cada meta va a los instrumentos por debajo de su peso objetivo, en "
                   "proporción a lo que les falta.")
        uses_trader = any(recs[c][opt]["vehiculo"] == "BBVA Trader" for c in amounts)
        base = [{"Meta": META[cls], "Instrumento": name, "Monto actual": 0.0}
                for cls in amounts for name, w in zip(recs[cls][opt]["instrumentos"], recs[cls][opt]["pesos"])
                if w > 0]
        if uses_trader:
            base.append({"Meta": CUENTA, "Instrumento": P.RESERVE, "Monto actual": 0.0})
        base = pd.DataFrame(base)
        up = st.file_uploader("Registro de la quincena anterior (CSV descargado de esta app)", type="csv")
        if up is not None:
            prev = pd.read_csv(up)
            if {"Meta", "Instrumento", "Monto actual"} <= set(prev.columns):
                m = prev.groupby(["Meta", "Instrumento"])["Monto actual"].sum()
                base["Monto actual"] = [float(m.get((x.Meta, x.Instrumento), 0.0)) for x in base.itertuples()]
            else:
                st.warning("El archivo no tiene las columnas Meta, Instrumento y Monto actual.")
        key = "hold_" + opt + "_" + "_".join(f"{c}{recs[c][opt]['plazo']}{recs[c][opt]['vehiculo']}" for c in amounts)
        hold = st.data_editor(base, key=key, hide_index=True, width="stretch", disabled=["Meta", "Instrumento"],
                              column_config={"Monto actual": st.column_config.NumberColumn(format="$%.0f",
                                                                                           min_value=0.0)})
        hold = hold.assign(**{"Monto actual": pd.to_numeric(hold["Monto actual"], errors="coerce").fillna(0.0)})
        val = {(m_, i_): float(v_)
               for m_, i_, v_ in hold[["Meta", "Instrumento", "Monto actual"]].itertuples(index=False)}
        reserve = val.get((CUENTA, P.RESERVE), 0.0)
        spec = P.option_spec(opt)
        buckets = []
        for cls, a in amounts.items():
            r = recs[cls][opt]
            buckets.append({"aportacion": a, "pesos": r["pesos"], "trader": spec["trader"],
                            "usa_trader": r["vehiculo"] == "BBVA Trader",
                            "tenencias": np.array([val.get((META[cls], n), 0.0) for n in r["instrumentos"]])})
        started = any(b["tenencias"][list(spec["trader"])].sum() > 0 for b in buckets)
        out = P.plan_quincena(buckets, reserve, started)
        buy = [{"Meta": META[cls], "Instrumento": n, "Plataforma": platform(n), "Comprar": v}
               for cls, alloc in zip(amounts, out["compras"])
               for n, v in zip(recs[cls][opt]["instrumentos"], alloc) if v > 0.005]
        if out["a_reserva"] > 0:
            buy.append({"Meta": CUENTA, "Instrumento": P.RESERVE, "Plataforma": "BBVA (cuenta o fondo de liquidez)",
                        "Comprar": out["a_reserva"]})
        buy = pd.DataFrame(buy)
        if not buy.empty:
            by_pf = buy.groupby("Plataforma")["Comprar"].sum()
            mcols = st.columns(len(by_pf))
            for mc, (pf, v) in zip(mcols, by_pf.items()):
                mc.metric(f"A {pf}", f"${v:,.0f}")
            st.dataframe(buy, hide_index=True, width="stretch",
                         column_config={"Comprar": st.column_config.NumberColumn(format="$%.0f")})
        if out["nota"]:
            st.info(out["nota"])
        reg = hold.copy()
        add = {(b["Meta"], b["Instrumento"]): b["Comprar"] for b in buy.to_dict("records")} if not buy.empty else {}
        reg["Monto actual"] = [v_ + add.get((m_, i_), 0.0)
                               for m_, i_, v_ in reg[["Meta", "Instrumento", "Monto actual"]].itertuples(index=False)]
        if out["reserva_usada"]:
            reg.loc[(reg["Meta"] == CUENTA) & (reg["Instrumento"] == P.RESERVE), "Monto actual"] = 0.0
        st.download_button("Descargar el registro después de esta compra (CSV)",
                           reg.to_csv(index=False).encode("utf-8"), "registro_plan_quincenal.csv", "text/csv",
                           help="La app publicada no guarda datos. En la siguiente quincena se carga este archivo y "
                                "se actualizan los montos con el valor que muestre cada app.")
        st.markdown("**Al cumplirse el plazo de cada meta**, se vende todo lo de esa meta:\n"
                    "- **BBVA Trader:** comisión de 0.23% + IVA y 10% de ISR sobre la ganancia (art. 129 LISR).\n"
                    "- **Cetesdirecto:** lo que no haya vencido se vende antes de las 13:00 y no en los tres días "
                    "hábiles previos a su vencimiento.\n"
                    "- **Fondos de BBVA:** respetar la permanencia mínima de cada fondo.")

with tab_pend:
    st.markdown(read_md("PENDIENTES.md"))

with tab_conf:
    st.markdown(read_md("CONFIRMAR.md"))

with tab_met:
    st.markdown("""
- **Simulación.** Aportaciones quincenales constantes en términos reales desde 2004, con ventanas móviles para cada
  plazo. Al final se vende todo, neto de costos e impuestos, y se compara con lo aportado actualizado por la UDI.
- **Regla de elección.** Se elige la combinación con el mejor resultado en el 5% de los peores periodos (criterio de
  seguridad primero de Kataoka, 1963); en empate decide el caso típico. La pérdida «en un mal caso» es un resultado
  de la regla, no un límite fijado de antemano.
- **Deuda (opción A).** CETES del plazo más largo que no supera la meta (Redington, 1952) y, desde 3 años, Bono M y
  Udibono a 3 años. Sólo se descuenta la retención de ISR (0.90% anual en 2026).
- **Deuda (opción B).** Fondos de BBVA (GUB C, LIQ B, PZO B, UDI C, GLP C), con su costo anual y su permanencia.
- **Acciones.** Mitad México (NAFTRAC) y mitad EE. UU. (IVVPESO), en BBVA Trader (0.23% + IVA, títulos enteros,
  primera compra de 3 mil pesos y después órdenes desde 100) o en fondos de renta variable de BBVA (2.6% anual).
- **Custodia sin confirmar.** BBVA Trader se califica en el peor de los dos casos, con y sin 232 pesos al mes
  (criterio maximin; Wald, 1950).
- **Validación fuera de muestra.** Se eligió con datos hasta 2014 y se midió de 2015 a 2026. Cetesdirecto superó a
  los fondos de deuda de BBVA en todos los plazos. La pérdida en un mal caso estimada antes de 2015 se rebasó con
  más frecuencia de la esperada, en los repuntes de inflación de 2017 y 2021–2022.
- **Documentación.** `docs/PREREGISTRO.md`, secciones 26 a 31, del repositorio.
""")
