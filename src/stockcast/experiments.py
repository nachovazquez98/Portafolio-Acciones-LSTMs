"""Registro de experimentos: estado de cada mercado (activo, suspendido, descartado o pendiente) y su motivo.

La evaluación se realiza por etapas, con detención temprana de las configuraciones poco prometedoras
(*successive halving* e Hyperband; Jamieson y Talwalkar, 2016; Li et al., 2018):

  1. Prueba preliminar: Ridge y 100 permutaciones. Si ningún horizonte presenta un ordenamiento superior al
     azar, el mercado se descarta sin estimar LightGBM ni realizar la ablación.
  2. Evaluación completa (comparación y ablación) sólo para los mercados que superan la etapa 1.
  3. El criterio de evidencia fija el nivel por horizonte. Sin horizontes con evidencia, el mercado se
     suspende: no se reestima a diario y, si es núcleo, se reevalúa cada semana.

Histéresis (estabilidad del registro): un mercado se activa sólo con evidencia en `gate.activate_k` de las
últimas `gate.activate_window` evaluaciones; mientras tanto queda «en observación», sin emitir señales. Un fallo
lo suspende y lo mantiene en evaluación semanal; sólo `gate.deactivate_k` fallos consecutivos lo descartan.

Los mercados descartados se reevalúan cada `gate.recheck_days` días. El estado se almacena en
artifacts/experiments.json.
"""
from __future__ import annotations

import json
from datetime import date, datetime

from stockcast import config

STATUS_LABEL = {"activo": "✅ activo", "observacion": "🔎 en observación", "referencia": "📎 referencia (sin señales)", "pausa": "⏸️ suspendido",
                "descartado": "🗑️ descartado", "pendiente": "🕒 pendiente"}
HISTORY_LEN = 8


def _path():
    return config.path("artifacts") / "experiments.json"


def load() -> dict:
    p = _path()
    return json.loads(p.read_text()) if p.exists() else {}


def save(reg: dict) -> None:
    _path().write_text(json.dumps(reg, indent=2, ensure_ascii=False, default=str))


def record(market_key: str, status: str, reason: str, stage: str, **extra) -> dict:
    reg = load()
    history = reg.get(market_key, {}).get("history")
    reg[market_key] = {"status": status, "reason": reason, "stage": stage,
                       "updated": datetime.now().isoformat(timespec="seconds"), **extra}
    if history is not None and "history" not in extra:
        reg[market_key]["history"] = history
    save(reg)
    return reg[market_key]


def transition(market_key: str, evidence_now: bool, core: bool) -> tuple[str, list[bool]]:
    """Estado resultante de una evaluación completa, con histéresis. Devuelve (estado, historial actualizado).

    El historial previo de un mercado activo sin registro se inicializa como evidencia sostenida."""
    g = config.load()["gate"]
    k_on, window, k_off = g.get("activate_k", 3), g.get("activate_window", 4), g.get("deactivate_k", 2)
    prev = load().get(market_key, {})
    hist = list(prev.get("history") or ([True] * (k_on - 1) if prev.get("status") == "activo" else []))
    # una observación por semana: una reevaluación en la misma semana reemplaza a la anterior
    same_week = (prev.get("history") and prev.get("updated")
                 and datetime.fromisoformat(prev["updated"]).isocalendar()[:2] == date.today().isocalendar()[:2])
    if same_week:
        hist = hist[:-1]
    hist = (hist + [bool(evidence_now)])[-HISTORY_LEN:]
    if evidence_now:
        status = "activo" if sum(hist[-window:]) >= k_on else "observacion"
    elif len(hist) >= k_off and not any(hist[-k_off:]):
        status = "pausa" if core else "descartado"
    else:
        status = "pausa"
    return status, hist


def get(market_key: str) -> dict:
    return load().get(market_key, {"status": "pendiente", "reason": "aún no evaluado", "stage": "-"})


def due_for_evaluation(market_key: str) -> bool:
    """Indica si corresponde evaluar el mercado: siempre para activos y suspendidos; para descartados, tras recheck_days."""
    e = load().get(market_key)
    if not e or e["status"] != "descartado":
        return True
    days = (date.today() - datetime.fromisoformat(e["updated"]).date()).days
    return days >= config.load()["gate"].get("recheck_days", 180)


def summary_table():
    import pandas as pd
    reg = load()
    rows = []
    for mk in config.markets():
        e = reg.get(mk, {"status": "pendiente", "reason": "aún no evaluado", "stage": "-", "updated": None})
        rows.append({"Mercado": config.load()["markets"][mk]["name"], "Estado": STATUS_LABEL.get(e["status"], e["status"]),
                     "Etapa": e.get("stage", "-"), "Motivo": e.get("reason", ""),
                     "Actualizado": (e.get("updated") or "")[:10]})
    return pd.DataFrame(rows)
