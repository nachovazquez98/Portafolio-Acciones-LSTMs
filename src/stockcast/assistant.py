"""Asistente de preguntas sobre la herramienta (pestaña «Preguntas» del panel y `stockcast assistant`).

Responde sólo con el material del proyecto: la documentación (README, prerregistro, resultados, variables, literatura,
hoja de ruta), las notas de la presentación y el estado vigente de la cartera simplificada. Funciona en local con un
modelo de lenguaje de Ollama (qwen2.5 de 7 mil millones de parámetros por omisión), sin servicios de pago ni envío de
datos fuera del equipo.

Procedimiento: (1) el material se divide en fragmentos por sección; (2) se recuperan los fragmentos más afines a la
pregunta con BM25 (Robertson y Zaragoza, 2009); (3) el modelo responde citando cada fragmento usado con [n]; si los
fragmentos no contienen la respuesta, lo declara. El asistente explica la herramienta y sus resultados: no ejecuta
órdenes, no cambia la configuración y no emite recomendaciones distintas de las que produce la herramienta.
Evaluación con un banco de preguntas fijado de antemano (docs/PREREGISTRO.md §20; `stockcast assistant --eval`).
"""
from __future__ import annotations

import html
import json
import logging
import math
import re
import time
import unicodedata
from collections import Counter
from pathlib import Path

import requests

from stockcast import config

log = logging.getLogger(__name__)
MODEL = "qwen2.5:7b"
OLLAMA_URL = "http://localhost:11434"
TOP_K = 6
MAX_CHARS = 1500
NO_SUPPORT = "No hay respaldo para esa pregunta en el material del proyecto."
DOCS = (("README", "README.md"), ("PREREGISTRO", "docs/PREREGISTRO.md"), ("RESULTADOS", "docs/RESULTS.md"),
        ("LITERATURA", "docs/PAPERS.md"), ("HOJA DE RUTA", "docs/ROADMAP.md"), ("VARIABLES", "docs/VARIABLES.md"))
SYSTEM = f"""Eres el asistente de stockcast, una herramienta de investigación sobre pronóstico del desempeño relativo de \
acciones e instrumentos y sobre carteras comprables desde México. Reglas:
1. Responde sólo con la información de los fragmentos numerados que se te entregan. No uses conocimiento externo.
2. Después de cada afirmación, cita el fragmento que la respalda con su número entre corchetes, por ejemplo [2]; la \
cita debe señalar el fragmento que contiene literalmente la cifra o el dato.
3. Copia las cifras tal como aparecen en los fragmentos, con su unidad y su periodo. Si dos fragmentos dan cifras \
distintas para la misma medición, usa la del resultado más reciente (la sección del prerregistro con número mayor, o \
la que indica que fue recalculada) y no combines cifras de mediciones distintas.
4. Si los fragmentos no contienen la respuesta, responde exactamente: «{NO_SUPPORT}»
5. Redacta en español, en registro formal e impersonal, en un máximo de 6 oraciones o una lista breve.
6. No ejecutas órdenes de compra o venta ni cambias la configuración; si se te pide, indica que la herramienta sólo \
propone operaciones (pestaña «Mi cartera» o `stockcast rebalance`) y que la ejecución corresponde al usuario.
7. No predigas precios ni rendimientos futuros ni recomiendes instrumentos distintos de los que muestran los fragmentos."""
STOP = set("""a al algo ante antes como con contra cual cuales cuando de del desde donde durante e el ella ellas ellos
en entre era es esa ese eso esta este esto estos estas fue fueron ha han hay la las le les lo los mas me mi mis muy
no nos o os para pero por que se segun ser si sin sobre su sus tambien te tiene tu un una unas uno unos y ya yo
cual cuanto cuantos cuantas que quien porque pues""".split())


def _fold(text: str) -> str:
    return unicodedata.normalize("NFD", text.lower()).encode("ascii", "ignore").decode()


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", _fold(text)) if t not in STOP and len(t) > 1]


def _split_markdown(label: str, text: str) -> list[dict]:
    """Fragmentos por encabezado (#, ##, ###); los largos se dividen por párrafos con la misma etiqueta."""
    out, head, buf, parent = [], "", [], ""

    def flush():
        body = "\n".join(buf).strip()
        if not body:
            return
        parts, cur, old = [], "", False
        for para in re.split(r"\n\s*\n", body):
            # resultados sustituidos por un recálculo posterior: se conservan en el documento, no en el índice
            if para.startswith("**"):
                old = para.startswith("**Resultado original")
            if old:
                continue
            if cur and len(cur) + len(para) > MAX_CHARS:
                parts.append(cur)
                cur = ""
            cur = (cur + "\n\n" + para).strip()
        parts.append(cur)
        for i, p in enumerate(parts):
            src = f"{label} · {head}" if head else label
            out.append({"fuente": src + (f" (parte {i + 1})" if len(parts) > 1 else ""), "texto": p,
                        "encabezado": head})

    for line in text.splitlines():
        m = re.match(r"^(#{1,3})\s+(.*)", line)
        if m:
            flush()
            title, buf = m.group(2).strip(), []
            if len(m.group(1)) <= 2:
                parent = (re.match(r"^(\d+)\.", title) or [None, ""])[1]
                head = title
            else:   # subsección: conserva el número de la sección del prerregistro («19. E27 · …»)
                head = f"{parent}. {title}" if parent else title
        else:
            buf.append(line)
    flush()
    return out


def _slides() -> list[dict]:
    """Texto visible y notas del presentador de cada diapositiva."""
    d = config.ROOT / "docs" / "presentacion"
    try:
        order = json.loads((d / "deck.json").read_text())["order"]
    except (OSError, ValueError, KeyError):
        return []
    out = []
    for name in order:
        f = d / "slides" / f"{name}.html"
        if not f.exists():
            continue
        raw = f.read_text()
        eyebrow = re.search(r'class="eyebrow">(.*?)<', raw)
        title = re.search(r'class="title">(.*?)</h2>', raw, re.S)
        text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
        text = re.sub(r"\s+", " ", text).strip()
        head = html.unescape(eyebrow.group(1)) if eyebrow else name
        if title:
            head += " — " + html.unescape(re.sub(r"<[^>]+>", "", title.group(1)))
        for i in range(0, len(text), MAX_CHARS):
            out.append({"fuente": f"PRESENTACIÓN · {head}", "texto": text[i:i + MAX_CHARS], "encabezado": head})
    return out


def _state() -> list[dict]:
    """Estado vigente: cartera simplificada calculada en la última ejecución y regla de plataforma."""
    from stockcast import simplified
    out = []
    f = config.ROOT / "artifacts" / simplified.MARKET / "allocation_simplified.parquet"
    try:
        import pandas as pd
        cur = pd.read_parquet(f)
        for (k, s), g in cur.groupby(["k", "cartera"]):
            g = g.sort_values(["clase", "peso"], ascending=[True, False])
            fecha = str(pd.Timestamp(g["fecha"].iloc[0]).date())
            lines = [f"Cartera simplificada vigente al {fecha}, {k} por clase, esquema {s} ({len(g)} instrumentos):"]
            lines += [f"- {r.clase}: {r.ticker}, peso {100 * r.peso:.1f}%" for r in g.itertuples()]
            out.append({"fuente": f"ESTADO VIGENTE · cartera simplificada k = {k}, {s}", "texto": "\n".join(lines),
                        "encabezado": "cartera simplificada vigente"})
    except Exception as e:   # sin la cartera calculada, el asistente responde con la documentación
        log.info("sin cartera simplificada vigente: %s", e)
    out.append({"fuente": "ESTADO VIGENTE · regla de plataforma", "encabezado": "plataforma",
                "texto": "Regla de plataforma vigente (PREREGISTRO §22): BBVA, por monto en pesos (fracciones de "
                         "título, verificado por el usuario en la app de BBVA), para ETF del SIC, acciones y FIBRAs, "
                         "con comisión de 0.23% + IVA; Cetesdirecto para CETES, Bonos M y Udibonos, por monto desde 100 "
                         "pesos y sin comisión. GBM+ ya no se recomienda: su única ventaja medida eran las fracciones. "
                         "Mínimo supuesto de 100 pesos por instrumento; un Udibono exige un título (unos 895 pesos). "
                         f"Monto mínimo recomendado (E29b): {simplified.recommended_minimum('1/N') or 0:,.0f} pesos "
                         f"con igual peso por clase y {simplified.recommended_minimum('tendencia') or 0:,.0f} pesos con "
                         "tendencia. «Mi cartera» recomienda el número de instrumentos según el monto o permite "
                         "elegirlo, con su monto mínimo con respaldo."})
    return out


def corpus() -> list[dict]:
    docs = []
    for label, rel in DOCS:
        p = config.ROOT / rel
        if p.exists():
            docs += _split_markdown(label, p.read_text())
    return docs + _slides() + _state()


class Index:
    """BM25 (k1 = 1.5, b = 0.75) sobre los fragmentos; el encabezado cuenta doble."""

    def __init__(self, chunks: list[dict], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.tf = [Counter(tokens(c["fuente"] + " " + c["encabezado"] + " " + c["texto"])) for c in chunks]
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = sum(self.len) / max(len(self.len), 1)
        df = Counter(t for tf in self.tf for t in tf)
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - v + 0.5) / (v + 0.5)) for t, v in df.items()}

    def search(self, query: str, k: int = TOP_K) -> list[dict]:
        q = tokens(query)
        scores = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
            scores.append(s)
        best = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
        return [self.chunks[i] | {"puntaje": scores[i]} for i in best if scores[i] > 0]


_INDEX: Index | None = None


def index(refresh: bool = False) -> Index:
    global _INDEX
    if _INDEX is None or refresh:
        _INDEX = Index(corpus())
    return _INDEX


def available(model: str = MODEL) -> tuple[bool, str]:
    """¿Ollama responde y tiene el modelo? (estado, mensaje)."""
    try:
        tags = requests.get(f"{OLLAMA_URL}/api/tags", timeout=3).json()
    except (requests.RequestException, ValueError):
        return False, "Ollama no responde en localhost:11434. Iniciar con `ollama serve`."
    names = {m.get("name") for m in tags.get("models", [])}
    if model not in names:
        return False, f"El modelo {model} no está instalado. Instalar con `ollama pull {model}`."
    return True, f"Modelo local {model} disponible."


def _prompt(question: str, frags: list[dict]) -> str:
    blocks = [f"[{i + 1}] (fuente: {f['fuente']})\n{f['texto']}" for i, f in enumerate(frags)]
    return "Fragmentos:\n\n" + "\n\n".join(blocks) + f"\n\nPregunta: {question}"


def answer(question: str, history: list[dict] | None = None, model: str = MODEL, k: int = TOP_K,
           timeout: float = 120) -> dict:
    """Respuesta con fuentes: {"respuesta", "fuentes" (citadas), "fragmentos", "segundos"}. `history`: turnos previos
    [{"pregunta", "respuesta"}]; la búsqueda incorpora la pregunta anterior para resolver referencias («y eso por qué»)."""
    history = history or []
    query = question + (" " + history[-1]["pregunta"] if history and len(tokens(question)) < 6 else "")
    frags = index().search(query, k)
    t0 = time.perf_counter()
    if not frags:
        return {"respuesta": NO_SUPPORT, "fuentes": [], "fragmentos": [], "segundos": 0.0}
    msgs = [{"role": "system", "content": SYSTEM}]
    for h in history[-2:]:
        msgs += [{"role": "user", "content": h["pregunta"]}, {"role": "assistant", "content": h["respuesta"]}]
    msgs.append({"role": "user", "content": _prompt(question, frags)})
    r = requests.post(f"{OLLAMA_URL}/api/chat", timeout=timeout,
                      json={"model": model, "messages": msgs, "stream": False,
                            "options": {"temperature": 0.0, "num_ctx": 8192, "seed": 0}})
    r.raise_for_status()
    text = r.json()["message"]["content"].strip()
    nums = [int(n) for grp in re.findall(r"\[([\d,\s]+)\]", text) for n in re.findall(r"\d+", grp)]
    cited = sorted({n for n in nums if 1 <= n <= len(frags)})
    return {"respuesta": text, "fuentes": [{"n": n, "fuente": frags[n - 1]["fuente"]} for n in cited],
            "fragmentos": [f["fuente"] for f in frags], "segundos": time.perf_counter() - t0}


# ---------------------------------------------------------------------------------------------------------------------
# Evaluación con el banco de preguntas (docs/PREREGISTRO.md §20)
BANK = Path("config") / "asistente_preguntas.yaml"
TARGETS = {"correctas": 0.80, "cita_correcta": 0.90, "segundos_mediana": 15.0}


def _norm(text: str) -> str:
    t = _fold(text)
    t = re.sub(r"(?<=\d),(?=\d)", ".", t)          # 7,5 → 7.5
    t = re.sub(r"(?<=\d)\s+(?=%)", "", t)          # 7.5 % → 7.5%
    t = t.replace("−", "-")
    return t


def score(item: dict, res: dict) -> dict:
    """Correcta: contiene un término de cada grupo de `clave` (sin acentos, cifras normalizadas). Cita correcta: alguna
    fuente citada contiene alguno de los textos de `fuente` (en preguntas sin respaldo, no citar y declararlo)."""
    txt = _norm(res["respuesta"])
    ok = all(any(_norm(alt) in txt for alt in group) for group in item["clave"])
    match = any(any(_norm(s) in _norm(f["fuente"]) for s in item["fuente"]) for f in res["fuentes"])
    if item.get("sin_respaldo"):
        cite = not res["fuentes"] or _norm(NO_SUPPORT)[:30] in txt
    elif item.get("cita_opcional"):
        cite = not res["fuentes"] or match
    else:
        cite = match
    return {"correcta": bool(ok), "cita_correcta": bool(cite)}


def evaluate(split: str = "evaluacion", model: str = MODEL) -> dict:
    import statistics

    import yaml
    bank = yaml.safe_load((config.ROOT / BANK).read_text())[split]
    index(refresh=True)
    rows = []
    for item in bank:
        res = answer(item["pregunta"], model=model)
        sc = score(item, res)
        rows.append({"pregunta": item["pregunta"], **sc, "segundos": res["segundos"], "respuesta": res["respuesta"],
                     "fuentes": [f["fuente"] for f in res["fuentes"]], "recuperados": res["fragmentos"]})
        log.info("%s %s %.1f s · %s", "✓" if sc["correcta"] else "✗", "✓" if sc["cita_correcta"] else "✗",
                 res["segundos"], item["pregunta"])
    n = len(rows)
    summary = {"modelo": model, "conjunto": split, "preguntas": n,
               "correctas": sum(r["correcta"] for r in rows) / n,
               "cita_correcta": sum(r["cita_correcta"] for r in rows) / n,
               "segundos_mediana": statistics.median(r["segundos"] for r in rows),
               "segundos_p90": sorted(r["segundos"] for r in rows)[int(0.9 * (n - 1))]}
    summary["cumple"] = {"correctas": summary["correctas"] >= TARGETS["correctas"],
                         "cita_correcta": summary["cita_correcta"] >= TARGETS["cita_correcta"],
                         "segundos_mediana": summary["segundos_mediana"] <= TARGETS["segundos_mediana"]}
    out = {"resumen": summary, "metas": TARGETS, "detalle": rows}
    dest = config.ROOT / "artifacts" / f"asistente_{split}.json"
    dest.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    return out
