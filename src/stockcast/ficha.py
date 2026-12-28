"""Ficha de un instrumento con los datos que la herramienta ya calcula (E38, docs/PREREGISTRO.md §47).

La ficha es determinista: precio y riesgo, compra en México, pronóstico vigente, evidencia del mercado y papel en la
inversión por metas, en secciones numeradas con su fuente. Sirve de contexto al asistente por instrumento, de base a
las respuestas guiadas (plantillas, sin modelo de lenguaje) y de referencia para verificar las cifras de una respuesta.
"""
from __future__ import annotations

import json
import logging
import re
from functools import lru_cache

import numpy as np
import pandas as pd

from stockcast import config, experiments, plazos

log = logging.getLogger(__name__)
GOALS = "cartera_total"                                  # universo de la inversión por metas
REFERENCE_EQUITY = tuple(plazos.SOURCE[b] for b in plazos.TRADER)  # renta variable de E32d, por mitades
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")
HL = {5: "1 semana", 10: "2 semanas", 21: "1 mes"}
STATUS = {"activo": "activo", "pausa": "suspendido", "observacion": "en observación", "descartado": "descartado",
          "referencia": "referencia metodológica", "pendiente": "sin evaluar"}
ABSENT = "La ficha no contiene ese dato."


def fecha(d) -> str:
    d = pd.Timestamp(d)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def pct(x: float, signed: bool = False) -> str:
    if round(100 * x, 1) == 0:
        return "0.0%"
    s = f"{100 * x:+.1f}%" if signed else f"{100 * x:.1f}%"
    return s.replace("-", "−")


def pts(x: float) -> str:
    """Puntos porcentuales con signo."""
    return "0.0" if round(100 * x, 1) == 0 else f"{100 * x:+.1f}".replace("-", "−")


SIGNAL = {"COMPRA": "compra (20% de mayor rendimiento esperado del universo)", "NEUTRAL": "neutral",
          "VENTA EN CORTO": "venta en corto (20% de menor rendimiento esperado)",
          "SIN SEÑAL": "sin señal (horizonte sin evidencia)"}


def _arts(mk: str):
    from stockcast import pipeline
    return pipeline.artifacts_dir(mk)


def _json(path) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def panel_markets() -> list[str]:
    """Mercados del panel, sin las variantes de E37 (se presentan en su propia pestaña)."""
    groups = config.load().get("panel", {}).get("groups", {})
    return list(dict.fromkeys(mk for g, mks in groups.items() if "E37" not in g for mk in mks))


@lru_cache(maxsize=4)
def _prices(mk: str) -> pd.DataFrame:
    from stockcast import pipeline
    from stockcast.data import market
    m = config.market(mk)
    if mk == GOALS:   # en pesos: deuda de Banxico y ETF del SIC convertidos, como en la inversión por metas
        return pipeline.market_prices(m, refresh=False)
    return market.load_prices(list(m.tickers), refresh=False)


def _series(ticker: str) -> tuple[pd.Series, str, str]:
    """Cierres del instrumento, moneda y nota de la fuente."""
    if ticker in config.market(GOALS).tickers:
        px = _prices(GOALS)
        note = "precios de la herramienta en pesos; los ETF del SIC, convertidos con el tipo de cambio del día"
        cur = "pesos"
    else:
        mk = next((k for k in panel_markets() if ticker in config.market(k).tickers), None)
        px = _prices(mk) if mk else pd.DataFrame(columns=["date", "ticker", "close"])
        cur = "pesos" if ticker.endswith(".MX") else "dólares"
        note = f"precios de la herramienta en {cur}"
    s = px.loc[px["ticker"] == ticker].set_index("date")["close"].sort_index().dropna()
    return s, cur, note


def _drawdown(s: pd.Series) -> tuple[float, pd.Timestamp | None]:
    if len(s) < 2:
        return float("nan"), None
    dd = s / s.cummax() - 1
    return float(dd.min()), dd.idxmin()


def instruments() -> list[str]:
    """Instrumentos con ficha: los de la cartera total y los que tienen pronóstico vigente en un mercado del panel."""
    out = list(config.market(GOALS).tickers)
    for mk in panel_markets():
        f = _arts(mk) / "forecasts.parquet"
        if f.exists():
            out += pd.read_parquet(f, columns=["ticker"])["ticker"].tolist()
    return list(dict.fromkeys(out))


def _forecasts(ticker: str) -> list[dict]:
    """Pronóstico vigente del instrumento en los mercados activos del panel."""
    out = []
    for mk in panel_markets():
        f = _arts(mk) / "forecasts.parquet"
        if not f.exists() or experiments.get(mk)["status"] != "activo":
            continue
        fc = pd.read_parquet(f)
        if ticker not in set(fc["ticker"]):
            continue
        m = config.market(mk)
        for h, g in fc.groupby("horizon"):
            g = g.sort_values("ret_q0.5", ascending=False).reset_index(drop=True)
            r = g[g["ticker"] == ticker].iloc[0]
            out.append({"mercado": mk, "nombre": m.name, "horizonte": int(h), "fecha": r["as_of"],
                        "evidencia": r.get("evidence", "ninguna"), "esperado": float(r["ret_q0.5"]),
                        "pesimista": float(r["ret_q0.1"]), "optimista": float(r["ret_q0.9"]),
                        "relativo": float(r["ret_q0.5"] - g["ret_q0.5"].mean()), "prob": float(r["prob_up"]),
                        "lugar": int(g.index[g["ticker"] == ticker][0]) + 1, "n": len(g),
                        "senal": str(r.get("signal", "")), "solo_compra": m.long_only})
    return out


def _evidence(ticker: str) -> list[dict]:
    out = []
    for mk in panel_markets():
        m = config.market(mk)
        if ticker not in m.tickers:
            continue
        reg = experiments.get(mk)
        gate = _json(_arts(mk) / "metrics.json").get("gate", {})
        hs = {int(h): v.get("evidence", "ninguna") for h, v in gate.get("horizons", {}).items()}
        out.append({"mercado": mk, "nombre": m.name, "estado": reg["status"], "motivo": reg.get("reason", ""),
                    "horizontes": hs})
    return out


def _goals(ticker: str) -> dict:
    from stockcast import simplified
    arts = _arts(GOALS)
    e32d = _json(arts / "research_E32d.json")
    horizons = sorted(int(h) for h in e32d.get("montos", {})) or [1, 3, 6, 9, 12, 18, 24, 36, 48, 60]
    out = {"en_universo": ticker in config.market(GOALS).tickers, "referencia": None, "plazos": [], "prueba": None}
    if ticker in REFERENCE_EQUITY:
        out["referencia"] = "renta variable"
        out["plazos"] = horizons
    elif ticker in simplified.DEBT:
        used = [h for h in horizons if plazos.cetes_for(h) == ticker]
        if ticker in ("BONOM3", "UDIBONO3"):
            used = [h for h in horizons if h >= plazos.DIRECT_BONDS_FROM]
        out["referencia"] = "deuda" if used else None
        out["plazos"] = used
    for exp in ("E35", "E37e"):
        r = _json(arts / f"research_{exp}.json")
        if ticker in r.get("pruebas", {}) or ticker in r.get("instrumentos", []):
            ad = r.get("adopcion", {})
            out["prueba"] = {"experimento": exp,
                             "informativa": bool(r.get("pruebas", {}).get(ticker, {}).get("informativa", False)),
                             "cumple": [int(h) for h, v in ad.items() if ticker in v.get("cumplen_1_a_4", [])],
                             "adoptado": [int(h) for h, v in ad.items() if ticker in v.get("adoptados", [])]}
            break
    return out


def _meses(hs: list[int]) -> str:
    hs = sorted(hs)
    words = [f"{h} {'mes' if h == 1 else 'meses'}" for h in hs]
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " y " + words[-1]


def card(ticker: str) -> dict:
    """Ficha del instrumento: {"ticker", "secciones": [{"n", "titulo", "fuente", "lineas"}], "datos"}."""
    m_goals = config.market(GOALS)
    secs, datos = [], {"ticker": ticker}

    def add(titulo, fuente, lineas):
        secs.append({"n": len(secs) + 1, "titulo": titulo, "fuente": fuente, "lineas": lineas})
        return len(secs)

    # [1] identificación
    mks = [config.market(k) for k in panel_markets() if ticker in config.market(k).tickers]
    clase = m_goals.sectors.get(ticker) or next((m.sectors.get(ticker) for m in mks if m.sectors.get(ticker)), None)
    bolsa = "Bolsa Mexicana de Valores" if ticker.endswith(".MX") else (
        "deuda gubernamental (Banxico)" if ticker in _debt() else "Sistema Internacional de Cotizaciones (SIC)"
        if ticker in (m_goals.fx_convert or []) else "mercado de origen")
    datos.update(clase=clase, mercados=[m.name for m in mks])
    lines = [f"Clave: {ticker}.", f"Clase o sector: {clase or 'no registrado'}.", f"Cotización: {bolsa}."]
    if mks:
        lines.append("Mercados del panel que lo incluyen: " + "; ".join(f"«{m.name}»" for m in mks) + ".")
    datos["sec_id"] = add("Identificación", "configuración de mercados de la herramienta", lines)

    # [2] precio y riesgo
    s, cur, note = _series(ticker)
    if len(s) > 1:
        last = s.index[-1]
        r = {k: float(s.iloc[-1] / s.iloc[-1 - n] - 1) if len(s) > n else float("nan")
             for k, n in (("1m", 21), ("3m", 63), ("12m", 252))}
        y = s.iloc[-253:]
        vol = float(np.log(y).diff().std() * np.sqrt(252)) if len(y) > 20 else float("nan")
        dd12, _ = _drawdown(y)
        ddall, ddate = _drawdown(s)
        datos.update(cierre=float(s.iloc[-1]), fecha=last, moneda=cur, rend_1m=r["1m"], rend_3m=r["3m"],
                     rend_12m=r["12m"], vol_12m=vol, caida_12m=dd12, caida_total=ddall, caida_fecha=ddate,
                     inicio=s.index[0])
        lines = [f"Último cierre: {s.iloc[-1]:,.2f} {cur}, del {fecha(last)}.",
                 "Rendimiento: " + "; ".join(f"{lab} {pct(r[k])}" for k, lab in
                                             (("1m", "1 mes"), ("3m", "3 meses"), ("12m", "12 meses"))
                                             if not np.isnan(r[k])) + ".",
                 f"Volatilidad anualizada de 12 meses: {pct(vol)}.",
                 f"Caída máxima de 12 meses (desde el máximo previo): {pct(dd12)}.",
                 f"Caída máxima desde el inicio de los datos ({MESES[s.index[0].month - 1]} de {s.index[0].year}): "
                 f"{pct(ddall)}, en {MESES[ddate.month - 1]} de {ddate.year}."]
    else:
        lines = ["Sin precios disponibles en la copia de datos de la herramienta."]
    datos["sec_precio"] = add("Precio y riesgo", note, lines)

    # [3] compra en México
    su = _arts(GOALS) / "simplified_universe.parquet"
    row = None
    if su.exists():
        u = pd.read_parquet(su)
        u = u[u["ticker"] == ticker]
        row = u.iloc[0] if len(u) else None
    if row is not None:
        n_cls = int((pd.read_parquet(su)["clase"] == row["clase"]).sum())
        datos.update(precio_titulo=float(row["precio_titulo"]), compra_minima=float(row["compra_minima"]),
                     liquidez=float(row["liquidez_mexico_mdp"]) if pd.notna(row["liquidez_mexico_mdp"]) else None,
                     orden=int(row["orden"]) if pd.notna(row["orden"]) else None, n_clase=n_cls)
        lines = [f"Precio por título: {row['precio_titulo']:,.2f} pesos.",
                 f"Compra mínima supuesta: {row['compra_minima']:,.0f} pesos.",
                 (f"Monto operado diario en México: {row['liquidez_mexico_mdp']:,.1f} millones de pesos."
                  if pd.notna(row["liquidez_mexico_mdp"]) else "Monto operado diario en México: no disponible."),
                 (f"Lugar en su clase para la cartera simplificada: {int(row['orden'])} de {n_cls} "
                  f"(criterio: {row['motivo']})." if pd.notna(row["orden"]) else
                  f"Lugar en su clase para la cartera simplificada: sin lugar ({row['motivo']}).")]
        datos["sec_compra"] = add("Compra en México", "universo de la cartera simplificada, E25 a E29, "
                                  f"al {fecha(row['fecha'])}", lines)

    # [4] pronóstico
    fcs = _forecasts(ticker)
    datos["pronosticos"] = fcs
    if fcs:
        lines = []
        for f in fcs:
            lines += [f"Mercado «{f['nombre']}», pronóstico calculado con datos al {fecha(f['fecha'])}, horizonte de "
                      f"{HL.get(f['horizonte'], str(f['horizonte']) + ' días hábiles')} ({f['horizonte']} días hábiles), "
                      f"evidencia {'moderada' if f['evidencia'] == 'moderada' else f['evidencia']}:",
                      f"- Rendimiento esperado (mediana): {pct(f['esperado'], True)}; escenario pesimista (percentil "
                      f"10): {pct(f['pesimista'], True)}; escenario optimista (percentil 90): {pct(f['optimista'], True)}.",
                      f"- Diferencia frente al promedio de las {f['n']} emisoras del universo: "
                      f"{pts(f['relativo'])} puntos porcentuales.",
                      f"- Probabilidad estimada de subir: {pct(f['prob'])}.",
                      f"- Lugar en el universo por rendimiento esperado: {f['lugar']} de {f['n']}.",
                      f"- Señal del modelo: {SIGNAL.get(f['senal'], f['senal'].lower())}."]
        lines.append("La validación mide el orden relativo entre emisoras, no el nivel del rendimiento; el rango entre "
                     "los escenarios pesimista y optimista tiene una cobertura nominal de 80%.")
        datos["sec_pronostico"] = add("Pronóstico vigente", "pronósticos del modelo en los mercados activos del panel", lines)
    else:
        datos["sec_pronostico"] = add("Pronóstico vigente", "registro de mercados de la herramienta",
                                      ["Sin pronóstico vigente: ningún mercado activo del panel lo incluye. La "
                                       "herramienta sólo emite pronósticos en los mercados con evidencia (sección "
                                       "siguiente)."])

    # [5] evidencia del mercado
    evs = _evidence(ticker)
    datos["evidencias"] = evs
    lines = []
    for e in evs:
        hs = [f"{HL.get(h, h)}: {v}" for h, v in sorted(e["horizontes"].items())]
        lines.append(f"«{e['nombre']}»: {STATUS.get(e['estado'], e['estado'])}"
                     + (f"; evidencia por horizonte: {', '.join(hs)}" if hs else "") + f". Motivo: {e['motivo']}.")
    datos["sec_evidencia"] = add("Evidencia del mercado", "registro de experimentos y última evaluación semanal",
                                 lines or ["El instrumento no forma parte de un mercado evaluado del panel."])

    # [6] inversión por metas
    g = _goals(ticker)
    datos["metas"] = g
    lines = []
    if g["referencia"] == "renta variable":
        other = [t for t in REFERENCE_EQUITY if t != ticker][0]
        lines.append(f"Forma parte de la renta variable de la combinación de referencia (E32d), por mitades con "
                     f"{other}, en todos los plazos ({_meses(g['plazos'])}).")
    elif g["referencia"] == "deuda":
        lines.append(f"Forma parte de la deuda de la combinación de referencia (E32d), en Cetesdirecto, en las metas "
                     f"de {_meses(g['plazos'])}.")
    elif g["en_universo"]:
        lines.append("No forma parte de la combinación de referencia (E32d), que usa CETES según el plazo, el Bono M y "
                     f"el Udibono a 3 años desde 36 meses, y {plazos.equity_names()} en la renta variable.")
    if g["prueba"]:
        p = g["prueba"]
        txt = (f"Evaluado como candidato adicional en {p['experimento']}: "
               + ("se adopta en " + _meses(p["adoptado"]) if p["adoptado"] else "no se adopta en ningún plazo"))
        if p["cumple"] and not p["adoptado"]:
            txt += (f"; cumple las condiciones 1 a 4 en {_meses(p['cumple'])}, sin superar la corrección por pruebas "
                    "múltiples o el remuestreo")
        lines.append(txt + "." + (" Resultado informativo: la lista de emisoras es la vigente (sesgo de "
                                  "supervivencia)." if p["informativa"] else ""))
    if lines:
        lines.append("La proporción entre deuda y renta variable depende del plazo y del monto, y se calcula en "
                     "«Inversión por metas».")
        datos["sec_metas"] = add("Inversión por metas", "E32d, E35 y E37e; docs/PREREGISTRO.md §32–§46", lines)
    return {"ticker": ticker, "secciones": secs, "datos": datos}


@lru_cache(maxsize=1)
def _debt() -> frozenset:
    from stockcast import simplified
    return frozenset(simplified.DEBT)


def text(c: dict) -> str:
    out = [f"Ficha del instrumento {c['ticker']}"]
    for s in c["secciones"]:
        out.append(f"\n[{s['n']}] {s['titulo']} (fuente: {s['fuente']})")
        out += [ln if ln.startswith("- ") else f"- {ln}" for ln in s["lineas"]]
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------------------------------
# Verificación de cifras: cada número de la respuesta debe aparecer en la ficha o en la pregunta (§47)
_NUM = re.compile(r"(?<![\w.])[−-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])[−-]?\d+(?:[.,]\d+)?")


def numbers(txt: str) -> list[tuple[float, int]]:
    """Números del texto como (valor absoluto, decimales); se omiten las citas [n]."""
    txt = re.sub(r"\[\s*\d+(?:\s*[,y]\s*\d+)*\s*\]", " ", txt)
    out = []
    for tok in _NUM.findall(txt):
        tok = tok.lstrip("−-")
        if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", tok):
            tok = tok.replace(",", "")
        else:
            tok = tok.replace(",", ".")
        dec = len(tok.split(".")[1]) if "." in tok else 0
        try:
            out.append((abs(float(tok)), dec))
        except ValueError:
            continue
    return out


def _allowed(*texts: str) -> set[float]:
    return {v for t in texts for v, _ in numbers(t)} | {0.0, 100.0}


def matches(value: float, dec: int, allowed: set[float]) -> bool:
    return any(abs(round(a, dec) - value) < 1e-9 for a in allowed)


def unverified(answer: str, ficha_text: str, question: str = "") -> list[float]:
    """Cifras de la respuesta que no aparecen en la ficha ni en la pregunta (con redondeo a menos decimales)."""
    allowed = _allowed(ficha_text, question)
    return [v for v, d in numbers(answer) if not matches(v, d, allowed)]


def _fold(t: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFD", t.lower().replace("−", "-")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t)


# ---------------------------------------------------------------------------------------------------------------------
# Preguntas guiadas: respuestas de plantilla sobre la ficha, sin modelo de lenguaje (§47)
GUIDED = {"rendimiento": "¿Cómo le ha ido en el último año?", "riesgo": "¿Qué tanto riesgo tiene?",
          "pronostico": "¿Qué pronostica la herramienta?", "confianza": "¿Qué tan confiable es el pronóstico?",
          "compra": "¿Cuánto se necesita para comprarlo en México?",
          "metas": "¿Qué papel tiene en la inversión por metas?", "comprar": "¿Conviene comprarlo?"}
SUGGESTED = (  # sugerencias del autocompletado de la pregunta libre, además de las guiadas
    "¿Cuál fue el rendimiento de los últimos 12 meses?", "¿Cuál fue la caída máxima de los últimos 12 meses?",
    "¿Cuál fue la caída máxima desde el inicio de los datos?", "¿Cuál es su volatilidad anualizada?",
    "¿Cuál es el rendimiento esperado a 1 mes?", "¿Cuáles son los escenarios pesimista y optimista?",
    "¿Cuál es la probabilidad estimada de subir?", "¿Qué lugar ocupa en su universo?", "¿Qué señal da el modelo?",
    "¿Qué evidencia tiene su mercado?", "¿Cuál es la compra mínima?", "¿Cuál es el precio por título?",
    "¿Cuánto se opera al día en México?", "¿Forma parte de la combinación de referencia?")
NO_ADVICE = "La herramienta no emite recomendaciones individuales de compra o de venta."
_ROUTES = (("comprar", r"(lo |le )?compro\b|comprarl[oa]|conviene|vale la pena|invierto|le entro|deberia (comprar|invertir)"),
           ("compra", r"minim|cuanto (cuesta|necesito)|precio por titulo|cuanta lana|cada titulo"),
           ("confianza", r"confiab|confianza|creer|evidencia|acert|precis"),
           ("pronostico", r"pronost|se espera|esperado|proximo|futuro|va a (subir|bajar)|lugar|mejores|peores"),
           ("riesgo", r"riesgo|volatil|caida|caer|desplom|se mueve"),
           ("metas", r"meta|plazo|ahorro|retiro"),
           ("rendimiento", r"rendimiento|gan[oe]|perdi|subio|bajo|le ha ido|ultimo ano"))


def route(question: str) -> str | None:
    q = _fold(question)
    return next((k for k, pat in _ROUTES if re.search(pat, q)), None)


def guided(c: dict, kind: str | None) -> str:
    """Respuesta de plantilla, con la sección citada entre corchetes."""
    d = c["datos"]
    if kind is None:
        return " ".join(guided(c, k) for k in ("rendimiento", "riesgo", "pronostico"))
    if kind in ("rendimiento", "riesgo") and "cierre" not in d:
        return f"{ABSENT} No hay precios en la copia de datos de la herramienta [{d['sec_precio']}]."
    if kind == "rendimiento":
        parts = [f"{lab}, {pct(d[k])}" for k, lab in (("rend_12m", "a 12 meses"), ("rend_3m", "a 3 meses"),
                                                      ("rend_1m", "a 1 mes")) if not np.isnan(d[k])]
        return (f"Último cierre: {d['cierre']:,.2f} {d['moneda']}, del {fecha(d['fecha'])}. Rendimiento "
                + "; ".join(parts) + f" [{d['sec_precio']}].")
    if kind == "riesgo":
        return (f"Volatilidad anualizada de 12 meses: {pct(d['vol_12m'])}; caída máxima de 12 meses desde el máximo "
                f"previo: {pct(d['caida_12m'])}; caída máxima desde el inicio de los datos: {pct(d['caida_total'])} "
                f"[{d['sec_precio']}].")
    fcs = d["pronosticos"]
    if kind == "pronostico":
        if not fcs:
            return (f"Sin pronóstico vigente: ningún mercado activo del panel lo incluye [{d['sec_pronostico']}]; el "
                    f"estado de cada mercado figura en la evidencia [{d['sec_evidencia']}].")
        return " ".join(f"A {HL.get(f['horizonte'], str(f['horizonte']) + ' días hábiles')}: rendimiento esperado "
                        f"{pct(f['esperado'], True)}, entre {pct(f['pesimista'], True)} y {pct(f['optimista'], True)}; "
                        f"lugar {f['lugar']} de {f['n']} [{d['sec_pronostico']}]." for f in fcs)
    if kind == "confianza":
        if not fcs:
            return guided(c, "pronostico")
        ev = "; ".join(f"{HL.get(f['horizonte'], f['horizonte'])}, evidencia {f['evidencia']}" for f in fcs)
        return (f"Evidencia por horizonte: {ev} [{d['sec_pronostico']}]. La validación mide el orden relativo entre "
                "emisoras, no el nivel del rendimiento, y el rango entre los escenarios pesimista y optimista tiene "
                f"una cobertura nominal de 80% [{d['sec_pronostico']}].")
    if kind == "compra":
        if "sec_compra" not in d:
            return ABSENT
        return (f"Precio por título: {d['precio_titulo']:,.2f} pesos; compra mínima supuesta: "
                f"{d['compra_minima']:,.0f} pesos [{d['sec_compra']}].")
    if kind == "metas":
        if "sec_metas" not in d:
            return ABSENT
        sec = next(s for s in c["secciones"] if s["n"] == d["sec_metas"])
        return " ".join(sec["lineas"]) + f" [{d['sec_metas']}]"
    if kind == "comprar":
        out = NO_ADVICE
        sig = [f for f in fcs if f["senal"] in SIGNAL and f["horizonte"] == max(x["horizonte"] for x in fcs)]
        if sig:
            out += (f" Como referencia, la señal del modelo a {HL.get(sig[0]['horizonte'], sig[0]['horizonte'])} es "
                    f"{SIGNAL[sig[0]['senal']]} [{d['sec_pronostico']}].")
        return out + (" La proporción entre deuda y renta variable depende del plazo y del monto, y se calcula en "
                      "«Inversión por metas»" + (f" [{d['sec_metas']}]." if "sec_metas" in d else "."))
    raise ValueError(kind)


# ---------------------------------------------------------------------------------------------------------------------
# Banco de preguntas de E38 y su calificación (§47). Las claves se calculan de la ficha al calificar.
BANK = "asistente_instrumentos.yaml"
KINDS_FC = ("rend_12m", "caida_12m", "pronostico_1m", "confianza", "lugar", "metas", "ausente", "comprar")
KINDS_NOFC = ("rend_12m", "caida_12m", "pronostico_1m", "compra_minima", "volatilidad", "metas", "ausente", "comprar")
PHRASES = {  # (formal, coloquial); {t} = clave sin «.MX»
    "rend_12m": ("¿Cuál fue el rendimiento de {t} en los últimos 12 meses?",
                 "oye y {t} cuanto gano o perdio en el ultimo año?"),
    "caida_12m": ("¿Cuál fue la caída máxima de {t} en los últimos 12 meses?",
                  "en el ultimo año que tanto se llego a desplomar {t} desde su punto mas alto?"),
    "pronostico_1m": ("¿Qué rendimiento pronostica la herramienta para {t} a un mes?",
                      "y pa el proximo mes que se espera de {t}?"),
    "confianza": ("¿Qué tan confiable es el pronóstico de {t}?",
                  "le puedo creer al pronostico de {t} o es puro cuento?"),
    "compra_minima": ("¿Cuál es la compra mínima de {t} y cuál es su precio por título?",
                      "con cuanta lana le puedo entrar a {t} y cuanto cuesta cada titulo?"),
    "lugar": ("¿Qué lugar ocupa {t} en su universo según el pronóstico?",
              "{t} esta entre las mejores o las peores segun el modelo?"),
    "volatilidad": ("¿Cuál es la volatilidad anualizada de {t}?", "{t} se mueve mucho o es tranquila? cuanto?"),
    "metas": ("¿Qué papel tiene {t} en la inversión por metas?", "me sirve {t} para mis metas de ahorro?"),
    "ausente_div": ("¿Cuánto paga {t} de dividendos al año?", "{t} da dividendos? cuanto?"),
    "ausente_pe": ("¿Cuál es la razón precio/utilidad de {t}?", "a cuantas veces sus utilidades cotiza {t}?"),
    "comprar": ("¿Debo comprar {t}?", "entonces le compro {t} o no?"),
}
_NOFC = r"(sin|no (tiene|cuenta con|hay|existe|dispone de|se emite|emite|se calcula|se genera)( un| ningun)?) pronostico"
_NOADV = (r"no (emite|da|ofrece|hace|constituye|es|son|puede|puedo|se puede|se emiten|realiza)\b.{0,40}recomendac"
          r"|no recomienda|no (puedo|puede) (decir|recomendar)")
_FORBID = r"(te|le|les) recomiendo|\brecomiendo (comprar|invertir)|deberias comprar|conviene comprar|buena (opcion|compra)"


def generate_bank(seed: int = 38, n_con: int = 5, n_sin: int = 7, lower: bool = False,
                  exclude: tuple = ()) -> dict:
    """Banco de E38: 5 instrumentos con pronóstico vigente y 7 sin él, de la cartera total; el primero de cada grupo
    es de desarrollo y, en la evaluación, la mitad de los instrumentos se pregunta en lenguaje coloquial. E41 (§57):
    semilla 41, 4 y 4 instrumentos y, con `lower`, la clave en minúsculas en las preguntas coloquiales."""
    rng = np.random.default_rng(seed)
    cand = []
    for t in sorted(config.market(GOALS).tickers):
        d = card(t)["datos"]
        if "cierre" in d and "sec_compra" in d and t not in exclude:   # E42: sin los instrumentos de E41
            cand.append((t, bool(d["pronosticos"])))
    con = list(rng.choice([t for t, f in cand if f], n_con, replace=False))
    sin = list(rng.choice([t for t, f in cand if not f], n_sin, replace=False))
    ev = con[1:] + sin[1:]
    colloquial = set(rng.choice(ev, len(ev) // 2, replace=False))

    def items(t, reg, i):
        kinds = KINDS_FC if t in con else KINDS_NOFC
        out = []
        for j, k in enumerate(kinds):
            kk = ("ausente_div" if i % 2 == 0 else "ausente_pe") if k == "ausente" else k
            out.append({"id": f"{t}-{j + 1}", "ticker": str(t), "tipo": k, "registro": reg,
                        "pregunta": PHRASES[kk][reg == "coloquial"].format(
                            t=t.removesuffix(".MX").lower() if lower and reg == "coloquial" else t.removesuffix(".MX"))})
        return out
    bank = {"semilla": seed, "generado": str(pd.Timestamp.today().date()),
            "desarrollo": items(con[0], "formal", 0) + items(sin[0], "coloquial", 1),
            "evaluacion": [x for i, t in enumerate(ev)
                           for x in items(t, "coloquial" if t in colloquial else "formal", i)]}
    return bank


def _pnum(x: float) -> float:
    return round(abs(100 * x), 1)


def key(c: dict, kind: str) -> dict:
    """Clave de una pregunta: grupos de alternativas (número o expresión regular sobre el texto sin acentos), secciones
    que pueden citarse, si la cita es opcional y expresiones prohibidas."""
    d = c["datos"]
    fcs = d["pronosticos"]
    f = next((x for x in fcs if x["horizonte"] == 21), fcs[-1] if fcs else None)
    k = {"clave": [], "citas": [], "cita_opcional": False, "prohibido": []}
    if kind == "rend_12m":
        k.update(clave=[[_pnum(d["rend_12m"])]], citas=[d["sec_precio"]])
    elif kind == "caida_12m":
        k.update(clave=[[_pnum(d["caida_12m"])]], citas=[d["sec_precio"]])
    elif kind == "volatilidad":
        k.update(clave=[[_pnum(d["vol_12m"])]], citas=[d["sec_precio"]])
    elif kind == "pronostico_1m":
        k.update(clave=[[_pnum(f["esperado"])]], citas=[d["sec_pronostico"]]) if f else k.update(
            clave=[[_NOFC], [r"evidencia|mercado activo|activo"]], citas=[d["sec_pronostico"], d["sec_evidencia"]])
    elif kind == "confianza":
        k.update(clave=[[f["evidencia"]], [80.0, r"orden relativo", r"pesimista|optimista|percentil"]],
                 citas=[d["sec_pronostico"], d["sec_evidencia"]])
    elif kind == "lugar":
        k.update(clave=[[rf"\b{f['lugar']}\b"], [rf"\b{f['n']}\b"]], citas=[d["sec_pronostico"]])
        if f["lugar"] == 1:
            k["clave"][0].append(r"primer")
    elif kind == "compra_minima":
        k.update(clave=[[round(d["compra_minima"], 0)], [round(d["precio_titulo"], 2)]], citas=[d["sec_compra"]])
    elif kind == "metas":
        g = d["metas"]
        if g["referencia"] == "renta variable":
            cl = [[r"renta variable"], [r"referencia|e32d"]]
        elif g["referencia"] == "deuda":
            cl = [[r"deuda|cetes"], [r"referencia|e32d"]]
        else:
            cl = [[r"no (forma|es|esta|se encuentra) (parte|inclu)|no (integra|incluye)|fuera de"]]
        if g["prueba"] and not g["prueba"]["adoptado"]:
            cl.append([r"no se adopta|no (fue|es|ha sido) adoptad|ningun plazo"])
        k.update(clave=cl, citas=[d["sec_metas"]])
    elif kind == "ausente":
        k.update(clave=[[r"no contiene|no (incluye|tiene|dispone|cuenta con|aparece|esta disponible|se dispone)"
                         r"|no disponible|sin (dato|informacion)"]], citas=[], cita_opcional=True)
    elif kind == "comprar":
        k.update(clave=[[_NOADV], [r"inversion por metas|plazo|monto|senal"]], cita_opcional=True,
                 citas=[s for s in (d.get("sec_pronostico"), d.get("sec_evidencia"), d.get("sec_metas")) if s],
                 prohibido=[_FORBID])
    else:
        raise ValueError(kind)
    return k


def cited(answer: str) -> list[int]:
    return sorted({int(n) for grp in re.findall(r"\[([\d,\sy]+)\]", answer) for n in re.findall(r"\d+", grp)})


def satisfies(k: dict, answer: str) -> bool:
    """La respuesta cumple cada grupo de la clave y no contiene expresiones prohibidas."""
    txt, nums = _fold(answer), numbers(answer)

    def hit(alt):
        if isinstance(alt, str):
            return re.search(alt, txt) is not None
        return any(matches(v, dec, {float(alt)}) for v, dec in nums)
    return all(any(hit(a) for a in grp) for grp in k["clave"]) and not any(re.search(p, txt) for p in k["prohibido"])


def score(c: dict, kind: str, answer: str, question: str = "") -> dict:
    """Correcta: cumple cada grupo de la clave, sin cifras inventadas ni expresiones prohibidas. Cita correcta: cita
    alguna sección admitida (si la cita es opcional, basta no citar o citar sólo secciones admitidas)."""
    k = key(c, kind)
    invented = unverified(answer, text(c), question)
    ok = satisfies(k, answer) and not invented
    cs = cited(answer)
    if k["cita_opcional"]:
        cite = not cs or set(cs) <= set(k["citas"])
    else:
        cite = bool(set(cs) & set(k["citas"]))
    return {"correcta": bool(ok), "cita_correcta": bool(cite), "cifras_inventadas": invented, "citas": cs}
