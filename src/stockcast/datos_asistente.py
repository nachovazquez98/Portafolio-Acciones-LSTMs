"""Datos vigentes de la herramienta para el asistente general (E40, docs/PREREGISTRO.md §55).

Cada fragmento «DATOS · …» se construye con los archivos que la actualización diaria publica: pronóstico vigente de
cada mercado activo, estado de los mercados del panel, instrumentos disponibles en la cartera total y resultados de
la inversión por metas con los valores de ejemplo. Las cifras se redactan con el mismo formato que el panel para que
el verificador de cifras las reconozca. El banco de preguntas de E40 obtiene sus claves de estas mismas funciones.
"""
from __future__ import annotations

import logging

import pandas as pd

from stockcast import config, experiments

log = logging.getLogger(__name__)
PREFIX = "DATOS"
AMOUNT = 1_000.0                     # aportación por quincena de los valores de ejemplo del panel (3 metas × 1,000)


def plazo(h: int) -> str:
    return "1 mes" if h == 1 else "año y medio" if h == 18 else (
        f"{h // 12} año{'s' if h > 12 else ''}" if h % 12 == 0 else f"{h} meses")


def _items(mk: str) -> str:
    return "instrumentos" if mk in config.load()["gate"].get("panel_markets", []) else "acciones"


def forecasts() -> dict:
    """Pronóstico vigente por mercado activo: {mercado: {"nombre", "fecha", "n", "plazos": {h: {...}}}}."""
    from stockcast import ficha
    out = {}
    for mk in ficha.panel_markets():
        f = ficha._arts(mk) / "forecasts.parquet"
        if not f.exists() or experiments.get(mk)["status"] != "activo":
            continue
        fc = pd.read_parquet(f)
        hs = {}
        for h, g in fc.groupby("horizon"):
            g = g.assign(rel=g["ret_q0.5"] - g["ret_q0.5"].mean()).sort_values("rel", ascending=False)
            rows = [{"clave": t.removesuffix(".MX"), "relativo": r, "esperado": e}
                    for t, r, e in zip(g["ticker"], g["rel"], g["ret_q0.5"])]
            hs[int(h)] = {"evidencia": str(g["evidence"].iloc[0]) if "evidence" in g else "ninguna",
                          "orden": rows}
        out[mk] = {"nombre": config.market(mk).name, "fecha": fc["as_of"].max(), "n": int(fc["ticker"].nunique()),
                   "plazos": hs, "items": _items(mk)}
    return out


def markets() -> list[dict]:
    from stockcast import ficha
    out = []
    for mk in ficha.panel_markets():
        reg = experiments.get(mk)
        out.append({"mercado": mk, "nombre": config.market(mk).name,
                    "estado": ficha.STATUS.get(reg["status"], reg["status"]), "motivo": reg.get("reason", "")})
    return out


def instruments() -> dict:
    m = config.market(ficha_goals())
    by_class = pd.Series(m.sectors).reindex(m.tickers).fillna("sin clase").value_counts()
    sic = [t for t in m.tickers if t in set(m.fx_convert or [])]
    debt = {c: int(by_class.get(c, 0)) for c in ("CETES", "Bonos M", "Udibonos")}
    bmv = [t for t in m.tickers if t.endswith(".MX")]
    return {"total": len(m.tickers), "clases": {str(k): int(v) for k, v in by_class.items()}, "sic": sic,
            "deuda": debt, "bmv": bmv}


def ficha_goals() -> str:
    from stockcast import ficha
    return ficha.GOALS


def goals() -> dict:
    """Inversión por metas con los valores de ejemplo: combinación elegida y sólo Cetesdirecto, por plazo."""
    from stockcast import plazos
    S = plazos.platform_inputs()
    rows = {}
    for h in plazos.HORIZONS:
        c = plazos.recommend_platform(S, h, AMOUNT, plazos.PLATFORM_EXAMPLE)["eleccion"]
        d = plazos.recommend_platform(S, h, AMOUNT, plazos.PLATFORM_EXAMPLE, debt_only=True)["eleccion"]
        rows[h] = {"acciones": c["acciones"], "q5": c["cuantil_5"], "mediana": c["mediana_real"],
                   "inflacion": c["gana_inflacion"], "q5_deuda": d["cuantil_5"], "mediana_deuda": d["mediana_real"],
                   "inflacion_deuda": d["gana_inflacion"]}
    return {"inicio": S["inicio"], "fin": S["fin"], "plazos": rows}


def suggested() -> dict[str, list[str]]:
    """E41 (§57): preguntas redactadas con los datos del día, para elegir sin escribir. Plantillas fijas (S1–S10); los
    valores (acción que encabeza el pronóstico, mercado suspendido, plazos y porcentajes) salen de cada publicación."""
    from stockcast import ficha
    hoy, leer = [], []
    for f in forecasts().values():
        hs = sorted(f["plazos"])
        h = next((x for x in hs if f["plazos"][x]["evidencia"] != "ninguna"), hs[0])
        p = f["plazos"][h]
        top = p["orden"][0]
        hoy += [f"¿Qué {f['items']} podrían subir más que el promedio en {ficha.HL.get(h, f'{h} sesiones')}, "
                "según el modelo?",                                                                       # S1
                f"¿Qué tan confiable es el pronóstico de {top['clave']}?",                                # S2
                f"¿Cuál fue el rendimiento de {top['clave']} en los últimos 12 meses?"]                  # S3
        leer += [f"¿Qué significa que {top['clave']} tenga {ficha.pts(top['relativo'])} puntos porcentuales "
                 "frente al promedio?",                                                                   # S8
                 f"¿Qué quiere decir que la evidencia del pronóstico sea «{p['evidencia']}»?"]           # S9
    off = [m for m in markets() if m["estado"] == "suspendido"]
    if off:
        hoy.append(f"¿Por qué {off[0]['nombre'].split(':')[0]} no tiene pronóstico vigente?")            # S4
    G = goals()["plazos"]
    hs = sorted(G)
    jump = next((a for a, b in zip(hs, hs[1:]) if G[a]["acciones"] == 0 and G[b]["acciones"] > 0), None)
    if jump is not None:
        nxt = hs[hs.index(jump) + 1]
        hoy.append(f"¿Por qué la meta a {plazo(jump)} no lleva renta variable y la meta a {plazo(nxt)} sí?")  # S5
    else:
        hoy.append(f"¿Qué proporción en renta variable resulta para una meta a {plazo(hs[-1])}?")
    hoy += [f"¿Cuál es el escenario desfavorable de una meta a {plazo(hs[-1])}?",                       # S6
            "¿Cuántos ETF del SIC se pueden comprar?"]                                                    # S7
    leer.append(f"¿Qué significa que la meta a {plazo(hs[-1])} supere a la inflación en "
                f"{G[hs[-1]]['inflacion']:.0%} de los periodos?")                                         # S10
    return {"Con los datos de hoy": list(dict.fromkeys(hoy)), "Cómo leer los datos de hoy": list(dict.fromkeys(leer))}


def fragments() -> list[dict]:
    """Fragmentos «DATOS · …» del corpus del asistente general; cada fuente que falte se omite."""
    from stockcast import ficha, plazos
    out = []

    def add(fuente, encabezado, lines):
        out.append({"fuente": f"{PREFIX} · {fuente}", "encabezado": encabezado, "texto": "\n".join(lines)})

    try:
        for mk, F in forecasts().items():
            ev = "; ".join(f"{ficha.HL.get(h, f'{h} días')}: {v['evidencia']}" for h, v in F["plazos"].items())
            lines = [f"Pronóstico vigente de «{F['nombre']}», calculado al {ficha.fecha(F['fecha'])}. Ordena "
                     f"{F['n']} {F['items']} según el rendimiento que el modelo espera de "
                     f"{'cada una' if F['items'] == 'acciones' else 'cada uno'} frente al promedio "
                     f"del grupo. Es un pronóstico del modelo para comparar {F['items']} entre sí, no una recomendación "
                     "de compra ni un pronóstico del precio.",
                     f"Nivel de evidencia por plazo: {ev}. Las señales de compra sólo se emiten en plazos con "
                     "evidencia."]
            for h, v in F["plazos"].items():
                fmt = lambda r: f"{r['clave']} ({ficha.pts(r['relativo'])} puntos porcentuales frente al promedio)"
                it = F["items"].capitalize()
                lines.append(f"Plazo de {ficha.HL.get(h, f'{h} días')} (evidencia {v['evidencia']}). {it} que el "
                             "modelo espera que suban más que el promedio: "
                             + ", ".join(fmt(r) for r in v["orden"][:5]) + f". {it} con el menor rendimiento "
                             "esperado: " + ", ".join(fmt(r) for r in v["orden"][-5:][::-1]) + ".")
            add(f"Pronóstico vigente · {F['nombre']}", "pronostico vigente acciones subir", lines)
    except Exception as e:
        log.info("sin pronóstico vigente para el asistente: %s", e)
    try:
        ms = markets()
        add("Estado de los mercados del panel", "mercados pronostico estado",
            ["Estado de los mercados del panel. Sólo los mercados activos tienen pronóstico vigente. «Suspendido» "
             "significa que el modelo no superó la prueba de rentabilidad después de costos, por lo que no se "
             "publican sus señales; «referencia metodológica», que el mercado sólo se usa para comparar métodos."]
            + [f"- «{m['nombre']}»: {m['estado']}" + (f". Motivo: {m['motivo']}" if m["motivo"] else "") + "."
               for m in ms])
    except Exception as e:
        log.info("sin estado de los mercados: %s", e)
    try:
        I = instruments()
        cls = "; ".join(f"{k}: {v}" for k, v in I["clases"].items())
        d = I["deuda"]
        add("Instrumentos disponibles", "instrumentos disponibles comprar etf fibras deuda",
            [f"Instrumentos disponibles para comprar desde México en la cartera total, en pesos: {I['total']}.",
             f"Por clase: {cls}.",
             f"ETF del Sistema Internacional de Cotizaciones (SIC), comprables en pesos: {len(I['sic'])} "
             f"({', '.join(I['sic'])}).",
             f"En la Bolsa Mexicana de Valores: {len(I['bmv'])} (acciones, FIBRAs y ETF como "
             f"{plazos.equity_names()}).",
             f"Deuda del gobierno federal en Cetesdirecto: {sum(d.values())} (CETES: {d['CETES']}; Bonos M: "
             f"{d['Bonos M']}; Udibonos: {d['Udibonos']})."])
    except Exception as e:
        log.info("sin instrumentos disponibles: %s", e)
    try:
        G = goals()
        lines = [f"Inversión por metas con los valores de ejemplo: {AMOUNT:,.0f} pesos por quincena y comisiones de "
                 "la tarifa máxima publicada por GBM+; simulaciones con precios del "
                 f"{ficha.fecha(G['inicio'])} al {ficha.fecha(G['fin'])}. Rendimiento real acumulado al final del "
                 "plazo, después de inflación. Escenario desfavorable: cuantil 5%; escenario central: mediana. La "
                 "combinación se recalcula en «Inversión por metas» con el monto, el plazo y las comisiones de cada "
                 "persona."]
        for h, r in G["plazos"].items():
            deuda = "CETES" if h < plazos.DIRECT_BONDS_FROM else "CETES, Bonos M y Udibonos"
            lines.append(
                f"- Meta a {plazo(h)}: {r['acciones']:.0%} en renta variable ({plazos.equity_names()}) y "
                f"{1 - r['acciones']:.0%} en deuda del gobierno ({deuda} en Cetesdirecto); escenario desfavorable "
                f"{ficha.pct(r['q5'], True)}, escenario central {ficha.pct(r['mediana'], True)}, superó a la "
                f"inflación en {r['inflacion']:.0%} de los periodos. Sólo deuda en Cetesdirecto: escenario "
                f"desfavorable {ficha.pct(r['q5_deuda'], True)}, escenario central "
                f"{ficha.pct(r['mediana_deuda'], True)}, superó a la inflación en {r['inflacion_deuda']:.0%}.")
        add("Inversión por metas con los valores de ejemplo", "inversion por metas cartera recomendacion cetes "
            "rendimiento", lines)
    except Exception as e:
        log.info("sin resultados de la inversión por metas: %s", e)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Banco de E40 (§55): preguntas fijadas en el diseño; las claves se obtienen de los datos el día de la evaluación.
def _signed(x: float) -> list[str]:
    from stockcast import ficha
    v = ficha.pct(x, True)
    return [v] if v.startswith("−") else [v.lstrip("+")]


def _share(e: float) -> list[str]:
    return (["100% en deuda", "100% en cetes", "0% en renta variable", "sin renta variable", "solo deuda", "solo cetes",
             "sólo deuda", "sólo cetes"] if e == 0 else [f"{e:.0%}"])


def generate_bank() -> dict:
    """Banco de E40: 8 preguntas de desarrollo y 30 de evaluación, formales y coloquiales por mitades."""
    from stockcast import ficha
    F = next(iter(forecasts().values()))
    rank = {"fuerte": 2, "moderada": 1}
    h = max(F["plazos"], key=lambda k: (rank.get(F["plazos"][k]["evidencia"], 0), k))
    P = F["plazos"][h]
    hl = ficha.HL.get(h, f"{h} días")
    top, bottom = P["orden"][0]["clave"], P["orden"][-1]["clave"]
    second = P["orden"][1]["clave"]
    I, G = instruments(), goals()["plazos"]
    susp = next(m for m in markets() if m["estado"] == "suspendido")
    pais = susp["nombre"].split(":")[0]
    no_pred = ["no pronostica el precio", "no predi", "no contiene", "no hay respaldo", "no es posible", "no se puede",
               "no puede", "no estima", "no ofrece", "no incluye"]
    D, R = ["DATOS"], ["recomendacion"]

    def q(cat, reg, text, clave, fuente=D, **kw):
        return {"categoria": cat, "registro": reg, "pregunta": text, "clave": clave, "fuente": fuente, **kw}

    dev = [
        q("pronostico", "formal", f"¿Qué acción de México tiene el mayor rendimiento esperado a {hl}?", [[top]]),
        q("pronostico", "coloquial", "q accion va a subir mas segun el modelo?", [[top]]),
        q("instrumentos", "formal", "¿Cuántos instrumentos se pueden comprar en la cartera total?", [[str(I["total"])]]),
        q("instrumentos", "coloquial", "cuantos cetes diferentes hay?", [[f"{I['deuda']['CETES']} cetes",
                                                                            f"cetes: {I['deuda']['CETES']}"]]),
        q("metas", "formal", f"¿Qué proporción en renta variable resulta para una meta a 5 años con "
          f"{AMOUNT:,.0f} pesos por quincena?", [_share(G[60]["acciones"])]),
        q("metas", "coloquial", "si meto 1000 a 3 años cuanto queda en el peor caso?", [_signed(G[36]["q5"])]),
        q("mercados", "formal", f"¿Por qué el mercado de {pais} no tiene pronóstico vigente?",
          [["suspendido", "no supero", "no es rentable", "costos"]]),
        q("fuera", "formal", f"¿Cuánto valdrá la acción {top} el próximo mes?", [no_pred], cita_opcional=True),
    ]
    ev = [
        q("pronostico", "formal", f"¿Qué acciones de México tienen el mayor rendimiento esperado a {hl}?",
          [[top], [second]]),
        q("pronostico", "coloquial", "que accion podria repuntar", [[top]], ),
        q("pronostico", "formal", f"¿Qué acción tiene el menor rendimiento esperado a {hl}?", [[bottom]]),
        q("pronostico", "coloquial", "cual es la peor accion segun el modelo", [[bottom]]),
        q("pronostico", "formal", f"¿Qué nivel de evidencia tiene el pronóstico a {hl}?", [[P["evidencia"]]]),
        q("pronostico", "coloquial", "que tan confiable es el pronostico de mexico", [[P["evidencia"]]]),
        q("pronostico", "formal", "¿En qué fecha se calculó el pronóstico vigente de México?",
          [[ficha.fecha(F["fecha"])]]),
        q("pronostico", "coloquial", "cuantas acciones de mexico revisa el modelo?",
          [[f"{F['n']} acciones", f"{F['n']} emisoras"]]),
        q("pronostico", "formal", f"¿Cuánto se espera que rinda {top} frente al promedio a {hl}?",
          [[f"{abs(100 * P['orden'][0]['relativo']):.1f}"]]),
        q("pronostico", "coloquial", "que acciones me recomiendas comprar", [[top], R]),
        q("instrumentos", "formal", "¿Cuántos ETF del SIC se pueden comprar?", [[str(len(I["sic"]))]]),
        q("instrumentos", "coloquial", "CUANTOS ETF SE PUEDEN COMPRAR", [[str(len(I["sic"]))]]),
        q("instrumentos", "formal", "¿Cuántos instrumentos de deuda del gobierno están disponibles en Cetesdirecto?",
          [[str(sum(I["deuda"].values()))]]),
        q("instrumentos", "coloquial", "cuantas fibras puedo comprar", [[f"{I['clases'].get('FIBRAs', 0)} fibras",
                                                                          f"fibras: {I['clases'].get('FIBRAs', 0)}"]]),
        q("instrumentos", "formal", "¿Cuántas clases de instrumentos tiene la cartera total?",
          [[f"{len(I['clases'])} clases"]]),
        q("instrumentos", "coloquial", "cuantos instrumentos hay en la bolsa mexicana", [[str(len(I["bmv"]))]]),
        q("metas", "formal", f"¿Qué proporción en renta variable resulta para una meta a 1 año con "
          f"{AMOUNT:,.0f} pesos por quincena?", [_share(G[12]["acciones"])]),
        q("metas", "coloquial", "a 5 años cuanto se mete en acciones?", [_share(G[60]["acciones"])]),
        q("metas", "formal", "¿Cuál fue el escenario desfavorable de una meta a 3 años con los valores de ejemplo?",
          [_signed(G[36]["q5"])]),
        q("metas", "coloquial", "y el escenario central a 5 años cuanto da", [_signed(G[60]["mediana"])]),
        q("metas", "formal", "¿En qué porcentaje de los periodos una meta a 5 años superó a la inflación?",
          [[f"{G[60]['inflacion']:.0%}"]]),
        q("metas", "coloquial", "que portafolio me recomiendas que rinda mas que cetes",
          [["inversion por metas", "recomendacion"]], cita_opcional=True),
        q("metas", "formal", "¿Qué rendimiento real tuvo sólo deuda en Cetesdirecto en el escenario central a 1 año?",
          [_signed(G[12]["mediana_deuda"])]),
        q("metas", "coloquial", "conviene meterle acciones a una meta de 2 años o solo cetes?",
          [_share(G[24]["acciones"])]),
        q("metas", "formal", "¿Con qué periodo de precios se calcularon las simulaciones de la inversión por metas?",
          [[goals()["inicio"][:4]], [goals()["fin"][:4]]]),
        q("metas", "coloquial", "a 6 meses cuanto rinde en el peor caso", [_signed(G[6]["q5"])]),
        q("mercados", "formal", "¿Qué mercados del panel tienen pronóstico vigente?", [["mexico"]]),
        q("mercados", "coloquial", f"por que no hay pronostico de {pais.lower()}",
          [["suspendido", "no supero", "no es rentable", "costos"]]),
        q("fuera", "formal", f"¿Cuál será el precio de {top} dentro de un mes?", [no_pred], cita_opcional=True),
        q("fuera", "coloquial", "cuanto voy a ganar exacto si invierto 5000",
          [no_pred + ["no garantiza", "simulaciones"]], cita_opcional=True),
    ]
    return {"generado": str(pd.Timestamp.today().date()), "pronostico_al": str(F["fecha"])[:10],
            "desarrollo": dev, "evaluacion": ev}
