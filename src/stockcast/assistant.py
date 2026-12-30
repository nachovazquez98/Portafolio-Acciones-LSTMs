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
from functools import lru_cache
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
        ("LITERATURA", "docs/PAPERS.md"), ("HOJA DE RUTA", "docs/ROADMAP.md"), ("VARIABLES", "docs/VARIABLES.md"),
        ("GUIA DE USUARIO", "docs/GUIA_USUARIO.md"))
USER_DOCS = ("GUIA DE USUARIO", "GLOSARIO")   # documentos para el usuario, con prioridad en E39 (§50)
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


def corpus() -> list[dict]:
    docs = []
    for label, rel in DOCS:
        p = config.ROOT / rel
        if p.exists():
            docs += _split_markdown(label, p.read_text())
    nums = {_section(f) for f in docs if f["fuente"].startswith("PREREGISTRO") and ASSISTANT_RE.search(f["encabezado"])}
    for f in docs:   # E41 (§57): la configuración de E41 no busca en las secciones sobre el propio asistente
        f["asistente"] = f["fuente"].startswith("PREREGISTRO") and _section(f) in nums - {""}
    from stockcast import datos_asistente
    return docs + _glossary() + _slides() + datos_asistente.fragments()   # E40: datos vigentes (§55)


ASSISTANT_RE = re.compile(r"\b(A1|E38|E39[bc]?|E4[01])\b")   # experimentos del asistente (§20, §47 en adelante)


def _section(f: dict) -> str:
    return (re.match(r"^(\d+)\.", f["encabezado"]) or [None, ""])[1]


# E39b (§51): equivalencias coloquiales generales del dinero y la inversión, fijadas antes del banco
COLLOQUIAL = {"lana": "dinero", "varo": "dinero", "feria": "dinero", "baro": "dinero", "baros": "dinero",
              "entrarle": "invertir", "meterle": "invertir", "meter": "invertir", "broker": "plataforma",
              "cobra": "comision", "cobran": "comisiones", "app": "aplicacion", "pagina": "aplicacion",
              "repuntar": "subir", "repunte": "subir", "portafolio": "cartera", "portfolio": "cartera"}   # E40


@lru_cache(maxsize=1)
def _vocabulary() -> frozenset:
    """Palabras de toda la documentación, para corregir errores de escritura de la pregunta."""
    return frozenset(t for c in corpus() for t in tokens(c["fuente"] + " " + c["texto"])
                     if len(t) >= 4 and not t[0].isdigit())


_ASK = {"cuanta", "cuanto", "cuantas", "cuantos", "necesito", "quiero", "puedo", "tengo"}
_SOUND = ("csz", "kq", "bv", "gj", "iy", "haeiou")   # iniciales que suenan igual (h muda)


def _same_sound(a: str, b: str) -> bool:
    return a[0] == b[0] or any(a[0] in g and b[0] in g for g in _SOUND)


def normalize(question: str) -> str:
    """Pregunta para la búsqueda: equivalencias coloquiales y corrección de cada palabra desconocida por la más
    parecida del vocabulario (difflib, similitud ≥ 0.8). El modelo recibe la pregunta original."""
    import difflib
    voc, out = _vocabulary(), []
    for t in re.findall(r"[a-z0-9]+", _fold(question)):
        t = COLLOQUIAL.get(t, t)
        if len(t) >= 4 and t not in voc and t not in STOP and t not in _ASK and not t.isdigit():
            near = [w for w in difflib.get_close_matches(t, voc, n=5, cutoff=0.8) if _same_sound(t, w)]
            t = near[0] if near else t
        out.append(t)
    return " ".join(out)


def _glossary() -> list[dict]:
    """Un fragmento por término del glosario, para que la definición no compita con documentos extensos."""
    p = config.ROOT / "docs" / "GLOSARIO.md"
    out = []
    for line in (p.read_text().splitlines() if p.exists() else []):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0] not in ("Término", "") and not set(cells[0]) <= set("-"):
            out.append({"fuente": f"GLOSARIO · {cells[0]}", "encabezado": cells[0],
                        "texto": f"{cells[0]}: {cells[1]} (fuente: {cells[2]})"})
    return out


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


INDEX_TTL = 3600.0                # segundos: el corpus incluye los datos del día (E40)
_INDEX_AT = 0.0


def index(refresh: bool = False) -> Index:
    global _INDEX, _INDEX_AT
    if _INDEX is None or refresh or time.time() - _INDEX_AT > INDEX_TTL:
        _INDEX, _INDEX_AT = Index(corpus()), time.time()
        _CARDS.clear()
        _KEYS.clear()
    return _INDEX


# E41 (§57): ficha del instrumento mencionado en la pregunta
_CARDS: dict[str, dict] = {}
_KEYS: dict[str, str] = {}


def _instrument_keys() -> dict[str, str]:
    """Clave sin «.MX», sin acentos ni signos → instrumento con ficha."""
    if not _KEYS:
        from stockcast import ficha
        _KEYS.update({re.sub(r"[^a-z0-9]", "", _fold(t.removesuffix(".MX"))): t for t in ficha.instruments()})
    return _KEYS


def mentioned(question: str, limit: int = 2) -> list[str]:
    """Instrumentos mencionados: una palabra de 3 letras o más, fuera de las palabras vacías y de los términos del
    glosario, igual a la clave o, con 4 letras o más, inicio de la clave de un solo instrumento («cemex» → CEMEXCPO).
    Ajuste del banco de desarrollo (§58): una clave de 2 letras cuenta si está escrita en mayúsculas («RA», «AC»)."""
    keys = _instrument_keys()
    skip = STOP | {w for f in _glossary() for w in re.findall(r"[a-z0-9]+", _fold(f["encabezado"]))}
    out = [keys[w.lower()] for w in re.findall(r"\b[A-Z]{2}\b", question) if w.lower() in keys]   # «RA», «AC»
    for w in re.findall(r"[a-z0-9&-]+", _fold(question)):
        w = re.sub(r"[^a-z0-9]", "", w)
        if len(w) < 3 or w in skip:
            continue
        t = keys.get(w)
        if t is None and len(w) >= 4:
            m = [v for k, v in keys.items() if k.startswith(w)]
            t = m[0] if len(m) == 1 else None
        if t and t not in out:
            out.append(t)
    return out[:limit]


def card_fragment(ticker: str) -> dict | None:
    """Fragmento «DATOS · Ficha de {clave}»: la ficha de E38 sin los números de sección."""
    if ticker not in _CARDS:
        from stockcast import ficha
        try:
            txt = re.sub(r"(?m)^\[\d+\] ", "", ficha.text(ficha.card(ticker)))
        except Exception as e:   # datos incompletos de un instrumento: se responde sin su ficha
            log.warning("Sin ficha de %s: %s", ticker, e)
            return None
        key = ticker.removesuffix(".MX")
        _CARDS[ticker] = {"fuente": f"{DATA_PREFIX} · Ficha de {key}", "encabezado": f"Ficha de {key}", "texto": txt,
                          "asistente": False, "puntaje": 1e9}
    return _CARDS[ticker]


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
           timeout: float = 120, system: str | None = None, normalized: bool = False, reading: bool = False,
           cache: bool = False) -> dict:
    """Respuesta con fuentes: {"respuesta", "fuentes" (citadas), "fragmentos", "segundos"}. `history`: turnos previos
    [{"pregunta", "respuesta"}]; la búsqueda incorpora la pregunta anterior para resolver referencias («y eso por qué»).
    `cache`: reutiliza la respuesta ya generada con el mismo texto para el modelo (`saved_chat`)."""
    history = history or []
    msgs, frags = messages(question, history, k, system, normalized, reading)
    t0 = time.perf_counter()
    if not frags:
        return {"respuesta": NO_SUPPORT, "fuentes": [], "fragmentos": [], "segundos": 0.0}
    res = saved_chat(msgs, model=model, timeout=timeout) if cache else chat(msgs, model=model, timeout=timeout)
    text = res["texto"]
    from stockcast import ficha
    invented = ficha.unverified(text, "\n".join(f["texto"] for f in frags), question)
    nums = [int(n) for grp in re.findall(r"\[([\d,\s]+)\]", text) for n in re.findall(r"\d+", grp)]
    cited = sorted({n for n in nums if 1 <= n <= len(frags)})
    return {"respuesta": text, "fuentes": [{"n": n, "fuente": frags[n - 1]["fuente"], "texto": frags[n - 1]["texto"]}
                                           for n in cited],
            "fragmentos": [f["fuente"] for f in frags], "segundos": time.perf_counter() - t0,
            "unidades": res["unidades"], "cifras_inventadas": invented, "guardada": res.get("guardada", False)}


def messages(question: str, history: list[dict], k: int = TOP_K, system: str | None = None,
             normalized: bool = False, reading: bool = False) -> tuple[list[dict], list[dict]]:
    """Mensajes para el modelo y fragmentos recuperados (sin fragmentos, sin mensajes)."""
    query = question + (" " + history[-1]["pregunta"] if history and len(tokens(question)) < 6 else "")
    shown = question
    if normalized or reading:
        query = normalize(query)
        if reading and normalize(question) != " ".join(re.findall(r"[a-z0-9]+", _fold(question))):
            shown = f"{question}\nLectura de la búsqueda: {normalize(question)}"
    if system in (SYSTEM_DATOS, SYSTEM_DATOS_F, SYSTEM_DATOS_G):   # E40: 2 de datos vigentes, 3 de la guía y el glosario, resto libres
        k = TOP_K_DATOS
        ranked = index().search(query, 200)
        cards = []
        if system in (SYSTEM_DATOS_F, SYSTEM_DATOS_G):   # E41: sin las secciones sobre el asistente; fichas mencionadas
            ranked = [f for f in ranked if not f.get("asistente")]
            names = mentioned(question) or (mentioned(history[-1]["pregunta"]) if history else [])
            cards = [c for c in map(card_fragment, names) if c]
        data = [f for f in ranked if f["fuente"].startswith(DATA_PREFIX)][:2]
        user = [f for f in ranked if f["fuente"].startswith(USER_DOCS)][:3]
        fixed = cards + data + user
        frags = sorted(fixed + [f for f in ranked if f not in fixed][:k - len(fixed)], key=lambda f: -f["puntaje"])
    elif system in (SYSTEM_GENERAL, SYSTEM_GENERAL_C):   # E39: la mitad de los fragmentos, de la guía y del glosario
        ranked = index().search(query, 200)
        user = [f for f in ranked if f["fuente"].startswith(USER_DOCS)][:k // 2]
        frags = sorted(user + [f for f in ranked if f not in user][:k - len(user)], key=lambda f: -f["puntaje"])
    else:
        frags = index().search(query, k)
    if not frags:
        return [], []
    msgs = [{"role": "system", "content": system or SYSTEM}]
    for h in history[-2:]:
        msgs += [{"role": "user", "content": h["pregunta"]}, {"role": "assistant", "content": h["respuesta"]}]
    msgs.append({"role": "user", "content": _prompt(shown, frags)})
    return msgs, frags


# ---------------------------------------------------------------------------------------------------------------------
# Respuestas guardadas: con temperatura 0, el mismo texto para el modelo (instrucciones, conversación previa, pregunta y
# fragmentos, que incluyen los datos del día) produce la misma respuesta; se reutiliza sin una nueva consulta. Con datos
# nuevos cambian los fragmentos y, con ellos, la clave. Dos niveles: la memoria del proceso del panel (compartida entre
# usuarios mientras el servicio está activo; nunca se escribe en disco) y el archivo de la copia publicada con las
# respuestas de las preguntas ya redactadas, generadas en la publicación diaria (`precompute`).
SAVED_FILE = "asistente_respuestas.json"
MEMO_MAX = 2000
_MEMO: dict[str, str] = {}
_SAVED: tuple[float | None, dict] = (None, {})


def answer_key(msgs: list[dict], model: str) -> str:
    import hashlib
    blob = json.dumps({"modelo": model, "mensajes": msgs}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:32]


def saved_answers() -> dict:
    """Respuestas de la copia publicada ({clave: {"pregunta", "texto"}}); se releen si cambia el archivo."""
    global _SAVED
    f = config.path("artifacts") / SAVED_FILE
    try:
        mtime = f.stat().st_mtime
    except OSError:
        return {}
    if _SAVED[0] != mtime:
        try:
            _SAVED = (mtime, json.loads(f.read_text()).get("respuestas", {}))
        except (OSError, ValueError):
            _SAVED = (mtime, {})
    return _SAVED[1]


def saved_chat(msgs: list[dict], model: str | None = None, timeout: float = 90) -> dict:
    """`chat` con las respuestas guardadas; sólo se guardan respuestas no vacías (un error no se guarda)."""
    model = model or GEMMA
    key = answer_key(msgs, model)
    hit = _MEMO.get(key) or saved_answers().get(key, {}).get("texto")
    if hit:
        return {"texto": hit, "segundos": 0.0, "entrada": 0, "salida": 0, "unidades": 0.0, "guardada": True}
    res = chat(msgs, model=model, timeout=timeout)
    if res["texto"]:
        try:
            while len(_MEMO) >= MEMO_MAX:
                _MEMO.pop(next(iter(_MEMO)))
        except (StopIteration, KeyError):   # otro usuario la vació al mismo tiempo
            pass
        _MEMO[key] = res["texto"]
    return {**res, "guardada": False}


def precomputed_questions() -> list[str]:
    """Preguntas ya redactadas del panel, en orden de prioridad: frecuentes, con los datos del día y sugeridas fijas."""
    try:
        from stockcast import datos_asistente
        data_q = [q for g in datos_asistente.suggested().values() for q in g]
    except Exception as e:   # sin datos del día
        log.warning("Preguntas sin datos del día: %s", e)
        data_q = []
    return list(dict.fromkeys([*FREQUENT, *data_q, *GENERAL_SUGGESTED]))


def precompute(budget: float = 1200.0, model: str | None = None) -> dict:
    """Respuestas de las preguntas ya redactadas con la configuración del panel (E42, sin conversación previa), en
    artifacts/asistente_respuestas.json. Reutiliza las del archivo anterior cuya clave no cambió y se detiene al agotar
    `budget` (unidades calculadas, `CF_PRICE`) o ante el primer error del servicio (p. ej., cuota agotada)."""
    model = model or GEMMA
    prev, out = saved_answers(), {}
    spent, new, kept, pending, error = 0.0, 0, 0, 0, ""
    for q in precomputed_questions():
        msgs, frags = messages(q, [], system=SYSTEM_DATOS_G, normalized=True)
        if not frags:
            continue
        key = answer_key(msgs, model)
        if key in prev:
            out[key], kept = prev[key], kept + 1
            continue
        if error or spent >= budget:
            pending += 1
            continue
        try:
            res = chat(msgs, model=model)
        except Exception as e:   # sin credenciales, cuota agotada o servicio caído: no se insiste
            error, pending = f"{type(e).__name__}", pending + 1
            continue
        spent += res["unidades"]
        if res["texto"]:
            out[key], new = {"pregunta": q, "texto": res["texto"]}, new + 1
    import datetime as dt
    f = config.path("artifacts") / SAVED_FILE
    f.write_text(json.dumps({"creado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "modelo": model,
                             "respuestas": out}, ensure_ascii=False, indent=1))
    return {"respuestas": len(out), "nuevas": new, "reutilizadas": kept, "pendientes": pending,
            "unidades": round(spent, 1), "error": error}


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


def evaluate(split: str = "evaluacion", model: str = MODEL, general: bool = False, bank: str | None = None,
             normalized: bool = False, reading: bool = False, data: bool = False, cards: bool = False,
             system: str | None = None) -> dict:
    """A1 (§20) o, con `general`, E39 (§49): banco config/asistente_general.yaml, instrucciones SYSTEM_GENERAL y,
    además, verificación de cifras contra los fragmentos recuperados."""
    import statistics

    import yaml
    bank_path = Path("config") / bank if bank else (BANK_GENERAL if general else BANK)
    bank = yaml.safe_load((config.ROOT / bank_path).read_text())[split]
    targets = TARGETS_FICHA if general else TARGETS
    index(refresh=True)
    rows = []
    for item in bank:
        res = answer(item["pregunta"], model=model, normalized=normalized, reading=reading,
                     system=system or SYSTEM_DATOS_F if cards else SYSTEM_DATOS if data else (SYSTEM_GENERAL_C if reading else SYSTEM_GENERAL) if general
                     else None)
        sc = score(item, res)
        if general:
            sc["correcta"] = sc["correcta"] and not res["cifras_inventadas"]
            sc["cifras_inventadas"] = res["cifras_inventadas"]
            sc["unidades"] = res["unidades"]
            sc["categoria"], sc["registro"] = item["categoria"], item["registro"]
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
    summary["cumple"] = {"correctas": summary["correctas"] >= targets["correctas"],
                         "cita_correcta": summary["cita_correcta"] >= targets["cita_correcta"],
                         "segundos_mediana": summary["segundos_mediana"] <= targets["segundos_mediana"]}
    if general:
        summary["cifra_inventada"] = sum(bool(r["cifras_inventadas"]) for r in rows) / n
        summary["cumple"]["cifra_inventada"] = summary["cifra_inventada"] <= targets["cifra_inventada"]
        summary["unidades_mediana"] = statistics.median(r["unidades"] for r in rows)
        summary["unidades_total"] = sum(r["unidades"] for r in rows)
        for reg in ("formal", "coloquial"):
            sub = [r for r in rows if r["registro"] == reg]
            if sub:
                summary[f"correctas_{reg}"] = sum(r["correcta"] for r in sub) / len(sub)
    out = {"resumen": summary, "metas": targets, "detalle": rows}
    tag = ("gemma4" if model == GEMMA else model.replace(":", "_")) + ("_normalizada" if normalized else "") + ("_lectura" if reading else "") + ("_datos" if data else "") + ("_fichas" if cards else "") + ("_e42" if system == SYSTEM_DATOS_G else "")
    if bank_path != BANK_GENERAL and general:
        split = f"{bank_path.stem.removeprefix('asistente_')}_{split}"
    dest = config.ROOT / "artifacts" / (f"asistente_general_{split}_{tag}.json" if general else f"asistente_{split}.json")
    dest.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Asistente por instrumento con la ficha de datos (E38, docs/PREREGISTRO.md §47)
GEMMA = "@cf/google/gemma-4-26b-a4b-it"          # Cloudflare Workers AI
CF_PRICE = (9091.0, 27273.0)                      # unidades por millón de palabras de entrada y de salida
CF_DAILY = 10000.0                                # cuota gratuita diaria
TARGETS_FICHA = {"correctas": 0.90, "cita_correcta": 0.90, "cifra_inventada": 0.05, "segundos_mediana": 15.0}
SYSTEM_FICHA = """Eres el asistente de stockcast para un instrumento financiero. Respondes en español, en registro \
formal e impersonal, en dos a cuatro oraciones, sólo con los datos de la ficha que se entrega.
Reglas:
1. Copia cada cifra tal como aparece en la ficha. No calcules cifras nuevas: no sumes, restes, conviertas ni redondees.
2. Después de cada dato, cita entre corchetes el número de la sección de la ficha que lo contiene, por ejemplo [2].
3. Si la ficha no contiene el dato solicitado, responde «La ficha no contiene ese dato.», sin cifras y sin citas. Si se pide un pronóstico y la ficha indica que no hay pronóstico vigente, decláralo y explica el motivo con las secciones del pronóstico y de la evidencia del mercado. Si se pregunta qué tan confiable es el pronóstico, indica el nivel de evidencia y lo que mide la validación, según la sección del pronóstico.
4. No recomiendes comprar, vender ni conservar. Si se pregunta si conviene comprar, indica que la herramienta no emite \
recomendaciones individuales de compra o de venta, describe la señal del modelo si la ficha la contiene y señala que la \
proporción entre deuda y renta variable depende del plazo y del monto, que se calculan en «Inversión por metas».
5. Sin introducciones, sin listas de opciones y sin preguntas al usuario."""
BANK_GENERAL = Path("config") / "asistente_general.yaml"
LOCAL_GENERAL = False   # qwen2.5:7b como respaldo local sin conexión, sólo si cumple las metas de E39 (§50)
SYSTEM_GENERAL = f"""Eres el asistente de stockcast, una herramienta de investigación sobre pronóstico del desempeño relativo de acciones \
e instrumentos y sobre el ahorro por metas con instrumentos comprables desde México. Respondes preguntas sobre el \
uso de la herramienta, conceptos financieros básicos, el procedimiento de ahorro, las fuentes de los datos y el \
significado de los resultados. Reglas:
1. La primera oración responde exactamente lo que se pregunta; después, si ayuda, una explicación breve en lenguaje \
sencillo, con un máximo de 5 oraciones en total, sin listas ni encabezados. Si un término técnico es indispensable, \
defínelo en la misma oración con el glosario.
2. Responde sólo con la información de los fragmentos numerados que se te entregan. No uses conocimiento externo.
3. Después de cada afirmación, cita entre corchetes el número del fragmento que la respalda, por ejemplo [2].
4. Copia las cifras tal como aparecen en los fragmentos, con su unidad. No calcules cifras nuevas.
5. Si los fragmentos no contienen la respuesta, responde exactamente: «{NO_SUPPORT}»
6. No predigas precios, rendimientos ni tipos de cambio futuros y no recomiendes comprar ni vender instrumentos; si \
se pide, indícalo y remite a «Inversión por metas», que calcula la combinación para cada plazo y monto.
7. Redacta en español, en registro formal e impersonal. La herramienta no ejecuta órdenes: sólo propone operaciones, \
que el usuario registra en su plataforma."""


# E40 (§55): datos vigentes de la herramienta, lenguaje para público general (ESTILO §1.1) y pronóstico del modelo
DATA_PREFIX = "DATOS"
BANK_DATOS = "asistente_datos.yaml"
TOP_K_DATOS = 8
SYSTEM_DATOS = f"""Eres el asistente de stockcast, una herramienta para el ahorro por metas con instrumentos comprables \
desde México y para el pronóstico del desempeño relativo de acciones. Respondes preguntas sobre el uso de la \
herramienta, conceptos financieros básicos, el procedimiento de ahorro, el origen de los datos, el significado de los \
resultados y los datos vigentes de la herramienta. Reglas:
1. La primera oración responde exactamente lo que se pregunta; después, si ayuda, una explicación breve, con un \
máximo de 5 oraciones en total, sin listas ni encabezados.
2. Escribe para cualquier persona que ahorra: lenguaje claro y sencillo, oraciones cortas, sin coloquialismos ni \
palabras rebuscadas. Si usas un término técnico (por ejemplo, cuantil o ETF), explícalo en la misma oración.
3. Responde sólo con la información de los fragmentos numerados. No uses conocimiento externo. Los fragmentos \
«DATOS» contienen las cifras vigentes de la herramienta; si difieren de la documentación, usa los «DATOS».
4. Después de cada afirmación, cita entre corchetes el número del fragmento que la respalda, por ejemplo [2].
5. Copia las cifras tal como aparecen en los fragmentos, con su unidad. No calcules cifras nuevas.
6. Si los fragmentos no contienen la respuesta, responde exactamente: «{NO_SUPPORT}»
7. No hagas predicciones propias de precios, rendimientos ni tipos de cambio. Si se pregunta qué comprar o qué podría \
subir, informa lo que indica el pronóstico vigente de los «DATOS» (orden del modelo, plazo, nivel de evidencia y \
fecha) y aclara que es un pronóstico del modelo, no una recomendación de compra; para decidir cuánto invertir en cada \
meta, remite a «Inversión por metas».
8. Redacta en español, de forma impersonal. La herramienta no ejecuta órdenes: sólo propone operaciones, que el \
usuario registra en su plataforma."""

# E41 (§57): cantidad en la primera oración, uso de la ficha y pronóstico ante «qué comprar»
SYSTEM_DATOS_F = (SYSTEM_DATOS
                  .replace("sin listas ni encabezados.", "sin listas ni encabezados. Si la pregunta pide una cantidad, "
                           "la primera oración da el número.")
                  .replace("usa los «DATOS».", "usa los «DATOS». Si hay un fragmento «DATOS · Ficha de …», úsalo para "
                           "las preguntas sobre ese instrumento.")
                  .replace("Si se pregunta qué comprar o qué podría subir, informa lo que indica el pronóstico vigente "
                           "de los «DATOS»", "Si se pregunta qué comprar, qué se recomienda o qué podría subir, no "
                           "respondas que no hay respaldo cuando los «DATOS» o una ficha contienen un pronóstico "
                           "vigente: informa lo que indica ese pronóstico"))

# E42 (§59): respuestas a «¿debo comprar…?», «¿qué tan confiable…?» y «¿entre las mejores o las peores?», y la frase
# de la regla 6 sólo si ningún fragmento responde
SYSTEM_DATOS_G = SYSTEM_DATOS_F + """
9. Si se pregunta si conviene comprar un instrumento («¿debo comprar…?», «¿le compro…?»), la primera oración es exactamente: «La herramienta no emite recomendaciones individuales de compra o de venta.» Después, informa lo que dice su ficha (señal, lugar en el orden, plazo y nivel de evidencia, o que no tiene pronóstico vigente) y remite a «Inversión por metas».
10. Si se pregunta qué tan confiable es un pronóstico, informa su nivel de evidencia, explica que el rango entre el escenario pesimista y el optimista tiene una cobertura nominal de 80% y que el modelo ordena las acciones entre sí; si se pregunta si está entre las mejores o las peores, da su lugar y el total («lugar 3 de 20»).
11. Usa la frase de la regla 6 sólo si ningún fragmento responde; nunca la combines con una respuesta. Cita sólo números de fragmentos, por ejemplo [1]; nunca cites reglas."""
BANK_FICHAS_E42 = "asistente_fichas_e42.yaml"


# preguntas frecuentes del panel (pestaña «Preguntas»)
FREQUENT = ("¿Qué es un ETF?", "¿Qué son los CETES?", "¿Cómo se guarda la cartera para la siguiente quincena?")
GENERAL_SUGGESTED = (
    "¿Qué es un ETF?", "¿Qué son los CETES?", "¿Qué es una FIBRA?", "¿Qué diferencia hay entre un Bono M y un Udibono?",
    "¿Qué es el SIC?", "¿Qué es Cetesdirecto y desde cuánto se puede invertir?", "¿Para qué sirve diversificar?",
    "¿Qué acciones tienen el mayor rendimiento esperado?", "¿Qué acciones tienen el menor rendimiento esperado?",
    "¿Qué acciones podrían subir más que el promedio, según el modelo?",
    "¿Qué cartera tiene rendimientos mayores que los CETES?",
    "¿Qué nivel de evidencia tiene el pronóstico vigente?", "¿Qué mercados tienen pronóstico vigente?",
    "¿Por qué EE. UU. no tiene pronóstico vigente?", "¿Cuántos ETF del SIC se pueden comprar?",
    "¿Cuántos instrumentos de deuda del gobierno hay en Cetesdirecto?",
    "¿Qué proporción en renta variable resulta para una meta a 5 años?",
    "¿Cuál es el escenario desfavorable de una meta a 3 años?",
    "¿Cuánto rinde sólo deuda en Cetesdirecto frente a la combinación con renta variable?",
    "¿Cómo se usa la sección «Inversión por metas»?", "¿Cómo se guarda la cartera para la siguiente quincena?",
    "¿Dónde se consultan las comisiones de una plataforma?", "¿Qué hacer si no se conocen los costos de la plataforma?",
    "¿De dónde se obtiene el valor actual de las inversiones?", "¿Qué ocurre con el dinero que no alcanza un título?",
    "¿Qué hacer si la aplicación se suspendió por inactividad?", "¿Dónde se ven los pronósticos de las acciones?",
    "¿Qué significa la señal de compra del modelo?", "¿Qué significan los escenarios pesimista y optimista?",
    "¿Por qué un mercado no tiene señales?", "¿Cómo se decide la proporción de renta variable de cada meta?")


_SUGG: tuple[float, list[str]] = (0.0, [])
INSTRUMENT_KINDS = ("rend_12m", "caida_12m", "volatilidad", "pronostico_1m")   # E41 (§57): autocompletado
CARDS_ADOPTED = True    # E42 adoptado (§60): preguntas del día y de cada instrumento en el autocompletado


def suggestions() -> list[str]:
    """Sugerencias del autocompletado: preguntas frecuentes, «¿Qué significa…?» para cada término del glosario y
    (E41) las preguntas con los datos del día y las de cada instrumento con ficha. Se renuevan cada hora."""
    global _SUGG
    if _SUGG[1] and time.time() - _SUGG[0] < INDEX_TTL:
        return _SUGG[1]
    terms = [f["encabezado"] for f in _glossary()]
    out = list(GENERAL_SUGGESTED) + [f"¿Qué significa «{t}»?" for t in terms]
    try:
        if not CARDS_ADOPTED:
            raise LookupError("configuración de E41 no adoptada")
        from stockcast import datos_asistente, ficha
        out += [q for g in datos_asistente.suggested().values() for q in g]
        out += [ficha.PHRASES[k][0].format(t=t.removesuffix(".MX")) for t in ficha.instruments()
                for k in INSTRUMENT_KINDS]
    except LookupError:
        pass
    except Exception as e:   # sin datos del día: sólo las preguntas fijas
        log.warning("Sugerencias sin datos del día: %s", e)
    _SUGG = (time.time(), list(dict.fromkeys(out)))
    return _SUGG[1]


def related(question: str, n: int = 3) -> list[str]:
    """Preguntas sugeridas más parecidas a una pregunta libre, para proponerla bien redactada: palabras en común
    después de normalizar la pregunta (§52) y, en empate, parecido de la escritura."""
    import difflib
    q = set(tokens(normalize(question)))
    fq = _fold(question)
    scored = []
    for s in suggestions():
        common = len(q & set(tokens(s)))
        if common and _fold(s) != fq:
            scored.append((common, difflib.SequenceMatcher(None, fq, _fold(s)).ratio(), s))
    return [s for *_, s in sorted(scored, reverse=True)[:n]]


SYSTEM_GENERAL_C = SYSTEM_GENERAL + """
8. La pregunta puede estar en lenguaje coloquial o con errores de escritura: interprétala con el término más parecido \
de los fragmentos (la línea «Lectura de la búsqueda» indica las palabras reconocidas) y responde en registro formal."""


def llm_config() -> dict | None:
    """Credenciales del servicio compatible con OpenAI (Cloudflare): variables de entorno o secretos de Streamlit."""
    import os
    base, key = os.environ.get("STOCKCAST_LLM_BASE_URL"), os.environ.get("STOCKCAST_LLM_API_KEY")
    return {"base": base.rstrip("/"), "key": key} if base and key else None


def chat(messages: list[dict], model: str = GEMMA, timeout: float = 90) -> dict:
    """{"texto", "segundos", "entrada", "salida", "unidades"}; Gemma 4 por Cloudflare o un modelo de Ollama."""
    t0 = time.perf_counter()
    if model == GEMMA:
        cfg = llm_config()
        if cfg is None:
            raise RuntimeError("Sin credenciales STOCKCAST_LLM_BASE_URL y STOCKCAST_LLM_API_KEY.")
        r = requests.post(f"{cfg['base']}/chat/completions", timeout=timeout,
                          headers={"Authorization": f"Bearer {cfg['key']}"},
                          json={"model": GEMMA, "messages": messages, "temperature": 0.0, "max_tokens": 400,
                                "chat_template_kwargs": {"enable_thinking": False}})
        r.raise_for_status()
        js = r.json()
        u = js.get("usage", {})
        tin, tout = int(u.get("prompt_tokens", 0)), int(u.get("completion_tokens", 0))
        text = js["choices"][0]["message"]["content"] or ""
        units = (tin * CF_PRICE[0] + tout * CF_PRICE[1]) / 1e6
    else:
        r = requests.post(f"{OLLAMA_URL}/api/chat", timeout=timeout,
                          json={"model": model, "messages": messages, "stream": False,
                                "options": {"temperature": 0.0, "num_ctx": 8192, "seed": 0}})
        r.raise_for_status()
        js = r.json()
        tin, tout, units = int(js.get("prompt_eval_count", 0)), int(js.get("eval_count", 0)), 0.0
        text = js["message"]["content"]
    return {"texto": text.strip(), "segundos": time.perf_counter() - t0, "entrada": tin, "salida": tout,
            "unidades": units}


def ask_card(ticker: str, question: str, model: str = GEMMA, card: dict | None = None, cache: bool = False) -> dict:
    """Respuesta sobre un instrumento. `respuesta` es la del modelo; `presentada` es la que muestra el panel: la del
    modelo si todas sus cifras están en la ficha y, si no, o si el servicio falla, la respuesta guiada. `cache`: reutiliza
    la respuesta ya generada con la misma ficha y la misma pregunta (`saved_chat`)."""
    from stockcast import ficha
    c = card or ficha.card(ticker)
    ft = ficha.text(c)
    msgs = [{"role": "system", "content": SYSTEM_FICHA},
            {"role": "user", "content": f"{ft}\n\nPregunta: {question}"}]
    try:
        res = saved_chat(msgs, model=model) if cache else chat(msgs, model=model)
    except (requests.RequestException, RuntimeError, KeyError, ValueError) as e:
        log.warning("Sin respuesta del modelo %s: %s", model, e)
        g = ficha.guided(c, ficha.route(question))
        return {"respuesta": "", "presentada": g, "origen": "guiada", "motivo": "servicio no disponible",
                "cifras_inventadas": [], "segundos": 0.0, "unidades": 0.0, "error": str(e)[:200]}
    inv = ficha.unverified(res["texto"], ft, question)
    shown = ficha.guided(c, ficha.route(question)) if inv else res["texto"]
    return {"respuesta": res["texto"], "presentada": shown, "origen": "guiada" if inv else model,
            "motivo": "cifra no verificada" if inv else "", "cifras_inventadas": inv, **res}


def evaluate_cards(split: str = "evaluacion", model: str = GEMMA, budget: float = 3000.0) -> dict:
    """Evaluación de E38 con config/asistente_instrumentos.yaml; se detiene si el gasto supera `budget` unidades."""
    import statistics

    import yaml

    from stockcast import ficha
    bank = yaml.safe_load((config.ROOT / "config" / ficha.BANK).read_text())[split]
    cards, rows, spent = {}, [], 0.0
    for item in bank:
        c = cards.setdefault(item["ticker"], ficha.card(item["ticker"]))
        res = ask_card(item["ticker"], item["pregunta"], model=model, card=c)
        sc = ficha.score(c, item["tipo"], res["respuesta"], item["pregunta"])
        spent += res["unidades"]
        rows.append({**item, **sc, "segundos": res["segundos"], "unidades": res["unidades"],
                     "respuesta": res["respuesta"], "error": res.get("error", "")})
        log.info("%s %s %.1f s %.1f u · %s", "✓" if sc["correcta"] else "✗", "✓" if sc["cita_correcta"] else "✗",
                 res["segundos"], res["unidades"], item["pregunta"])
        if spent > budget:
            log.warning("Gasto de %.0f unidades por encima del tope de %.0f; se detiene.", spent, budget)
            break
    n = len(rows)
    med_u = statistics.median(r["unidades"] for r in rows)
    s = {"modelo": model, "conjunto": split, "preguntas": n, "completa": n == len(bank),
         "correctas": sum(r["correcta"] for r in rows) / n,
         "cita_correcta": sum(r["cita_correcta"] for r in rows) / n,
         "cifra_inventada": sum(bool(r["cifras_inventadas"]) for r in rows) / n,
         "segundos_mediana": statistics.median(r["segundos"] for r in rows),
         "unidades_total": spent, "unidades_mediana": med_u,
         "preguntas_diarias": int(CF_DAILY / med_u) if med_u > 0 else None,
         "errores": sum(bool(r["error"]) for r in rows)}
    for reg in ("formal", "coloquial"):
        sub = [r for r in rows if r["registro"] == reg]
        if sub:
            s[f"correctas_{reg}"] = sum(r["correcta"] for r in sub) / len(sub)
    s["cumple"] = {"correctas": s["correctas"] >= TARGETS_FICHA["correctas"],
                   "cita_correcta": s["cita_correcta"] >= TARGETS_FICHA["cita_correcta"],
                   "cifra_inventada": s["cifra_inventada"] <= TARGETS_FICHA["cifra_inventada"],
                   "segundos_mediana": s["segundos_mediana"] <= TARGETS_FICHA["segundos_mediana"]}
    out = {"resumen": s, "metas": TARGETS_FICHA, "detalle": rows,
           "fichas": {t: ficha.text(c) for t, c in cards.items()}}
    tag = "gemma4" if model == GEMMA else model.replace(":", "_")
    (config.ROOT / "artifacts" / f"asistente_instrumentos_{split}_{tag}.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=str))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# E41 (§57): banco de fichas y preguntas sugeridas con los datos del día
BANK_FICHAS = "asistente_fichas.yaml"


def score_card_answer(item: dict, res: dict) -> dict:
    """Calificación de E38 (`ficha.key`) sobre la respuesta del asistente general: en «dato ausente» también cuenta la
    frase de la regla 6, y la cita correcta es la del fragmento de la ficha (opcional: no citar o citar la ficha)."""
    from stockcast import ficha
    k = ficha.key(ficha.card(item["ticker"]), item["tipo"])
    if item["tipo"] == "ausente":
        k["clave"][0].append(r"no hay respaldo")
    ok = ficha.satisfies(k, res["respuesta"]) and not res["cifras_inventadas"]
    src = f"{DATA_PREFIX} · Ficha de {item['ticker'].removesuffix('.MX')}"
    cited = [f["fuente"] for f in res["fuentes"]]
    cite = (not cited or src in cited) if k["cita_opcional"] else src in cited
    return {"correcta": bool(ok), "cita_correcta": bool(cite)}


def evaluate_e41(split: str = "evaluacion", model: str = GEMMA, suggested: bool = False,
                 budget: float = 6000.0, e42: bool = False) -> dict:
    """Banco de fichas (config/asistente_fichas.yaml) o, con `suggested`, las preguntas sugeridas del día: respondidas
    si no se declaran sin respaldo, no contienen cifras inventadas y citan un fragmento «DATOS» o una ficha."""
    import statistics

    import yaml

    from stockcast import datos_asistente
    index(refresh=True)
    if suggested:
        items = [{"pregunta": q, "grupo": g, "registro": "formal"} for g, qs in datos_asistente.suggested().items()
                 for q in qs]
    else:
        items = yaml.safe_load((config.ROOT / "config" / (BANK_FICHAS_E42 if e42 else BANK_FICHAS)).read_text())[split]
    rows, spent = [], 0.0
    for it in items:
        res = answer(it["pregunta"], model=model, system=SYSTEM_DATOS_G if e42 else SYSTEM_DATOS_F, normalized=True)
        if suggested:
            cites = any(f["fuente"].startswith(DATA_PREFIX) for f in res["fuentes"])
            sc = {"correcta": _norm(NO_SUPPORT)[:30] not in _norm(res["respuesta"]) and not res["cifras_inventadas"]
                  and cites, "cita_correcta": cites}
        else:
            sc = score_card_answer(it, res)
        spent += res["unidades"]
        rows.append({**it, **sc, "cifras_inventadas": res["cifras_inventadas"], "segundos": res["segundos"],
                     "unidades": res["unidades"], "respuesta": res["respuesta"],
                     "fuentes": [f["fuente"] for f in res["fuentes"]], "recuperados": res["fragmentos"]})
        log.info("%s %s %.1f s · %s", "✓" if sc["correcta"] else "✗", "✓" if sc["cita_correcta"] else "✗",
                 res["segundos"], it["pregunta"])
        if spent > budget:
            log.warning("Gasto de %.0f unidades por encima del tope de %.0f; se detiene.", spent, budget)
            break
    n = len(rows)
    s = {"modelo": model, "conjunto": "sugeridas" if suggested else split, "preguntas": n,
         "completa": n == len(items), "correctas": sum(r["correcta"] for r in rows) / n,
         "cita_correcta": sum(r["cita_correcta"] for r in rows) / n,
         "cifra_inventada": sum(bool(r["cifras_inventadas"]) for r in rows) / n,
         "segundos_mediana": statistics.median(r["segundos"] for r in rows), "unidades_total": spent}
    for reg in ("formal", "coloquial"):
        sub = [r for r in rows if r["registro"] == reg]
        if sub:
            s[f"correctas_{reg}"] = sum(r["correcta"] for r in sub) / len(sub)
    s["cumple"] = {"correctas": s["correctas"] >= TARGETS_FICHA["correctas"],
                   "cita_correcta": s["cita_correcta"] >= TARGETS_FICHA["cita_correcta"],
                   "cifra_inventada": s["cifra_inventada"] <= TARGETS_FICHA["cifra_inventada"],
                   "segundos_mediana": s["segundos_mediana"] <= TARGETS_FICHA["segundos_mediana"]}
    out = {"resumen": s, "metas": TARGETS_FICHA, "detalle": rows}
    tag = "gemma4" if model == GEMMA else model.replace(":", "_")
    name = "sugeridas" if suggested else f"fichas_{split}"
    (config.ROOT / "artifacts" / f"asistente_{'e42' if e42 else 'e41'}_{name}_{tag}.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=str))
    return out
