"""Carga de configuración (config/settings.yaml) con rutas resueltas respecto a la raíz del repo."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(os.environ.get("STOCKCAST_ROOT", Path(__file__).resolve().parents[2]))
CONFIG_PATH = Path(os.environ.get("STOCKCAST_CONFIG", ROOT / "config" / "settings.yaml"))


@dataclass(frozen=True)
class Market:
    key: str
    name: str
    currency: str
    benchmark: str
    tickers: list[str]
    macro: list[str]
    news_lang: dict[str, str]
    universe: list[str] = field(default_factory=list)  # índices cuyo universo se expande (data/universe.py)
    min_dollar_volume: float = 0.0                       # filtro de liquidez
    news: bool = True                                    # descarga de titulares en cada ejecución
    top_k: int | None = None                             # emisoras por pata de la cartera (None = valor global)
    sectors: dict[str, str] = field(default_factory=dict)  # emisora -> sector (agrupación en el panel)
    # Universo punto en el tiempo: en cada fecha se incluyen las `pit_top_n` emisoras de mayor monto operado
    # (mediana de los `pit_window` días anteriores), sin selección manual ni basada en resultados.
    pit_top_n: int | None = None
    pit_window: int = 126
    pit_per_sector: int | None = None    # alternativa: las k de mayor monto operado dentro de cada sector
    pit_rank_by: str = "liquidity"       # "liquidity" (monto operado) | "market_cap" (capitalización, SEC)
    pit_min_dollar_volume: float = 0.0   # monto operado mínimo punto en el tiempo (moneda local)
    cost_bps: float | None = None        # costo por operación propio del mercado (None = backtest.cost_bps)
    fred_extra: list[str] = field(default_factory=list)  # series FRED adicionales propias del mercado
    long_only: bool = False              # sólo posiciones largas (p. ej., CETES: sin venta en corto)
    requires: str | None = None          # fuente que requiere credencial (p. ej., "banxico")
    feature_groups: list[str] = field(default_factory=list)  # restringe las familias de variables (vacío = todas)
    fundamentals: str | None = None      # "sec": cocientes punto en el tiempo de la SEC (sólo EE. UU.)
    trial_family: str | None = None      # mercados que comparten emisoras: sus pruebas se suman en el Deflated Sharpe
    earnings: str | None = None          # "sec": sorpresa de utilidades punto en el tiempo (experimento E16)
    reference: bool = False              # referencia metodológica: se evalúa, nunca emite señales
    liquidity_features: bool = False     # familia de liquidez y volumen (lq_; experimento E12)
    caveat: str | None = None            # advertencia metodológica que el panel muestra con las señales
    # activo -> área del BIS (p. ej., EWW -> MX): variables del banco central y de la divisa propios (familia oa_,
    # experimento E17)
    asset_area: dict[str, str] = field(default_factory=dict)
    # comparaciones de carteras balanceadas que se recalculan tras cada comparación (p. ej., [E18, E19] o [E20])
    allocation: list[str] = field(default_factory=list)
    fx_convert: list[str] = field(default_factory=list)  # activos en dólares convertidos a la moneda del mercado
    fx_ticker: str | None = None         # tipo de cambio de la conversión (p. ej., MXN=X: pesos por dólar)
    # dónde se compra cada instrumento (regla de disponibilidad, docs/PREREGISTRO.md §5): {clase o activo: canal}
    venue: dict[str, str] = field(default_factory=dict)
    cost_bps_by_class: dict[str, float] = field(default_factory=dict)  # costo por clase de activo (cartera en pesos)


@lru_cache(maxsize=1)
def load() -> dict[str, Any]:
    """Configuración; en el nombre de cada mercado, {n} se sustituye por pit_top_n y {total} por el número de
    instrumentos de la lista, para que el nombre refleje la especificación vigente."""
    with open(CONFIG_PATH, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    for m in (cfg.get("markets") or {}).values():
        if isinstance(m, dict) and "{" in str(m.get("name", "")):
            m["name"] = m["name"].format(n=m.get("pit_top_n"), total=len(m.get("tickers") or []))
    return cfg


def path(name: str) -> Path:
    """Directorio de `name` (data, artifacts). STOCKCAST_DATA_DIR sustituye el de datos, p. ej., por una copia fechada
    de una evaluación anterior (stockcast.snapshot) para reproducir sus cifras."""
    override = os.environ.get("STOCKCAST_DATA_DIR") if name == "data" else None
    p = Path(override) if override else ROOT / load()["paths"][name]
    p.mkdir(parents=True, exist_ok=True)
    return p


def market(key: str) -> Market:
    m = dict(load()["markets"][key])
    if m.get("universe"):
        from stockcast.data.universe import resolve, sp500_sectors
        m["tickers"] = resolve(m["universe"], m.get("tickers", []))
        if not m.get("sectors"):
            sec = sp500_sectors()
            m["sectors"] = {t: sec.get(t, "Otro") for t in m["tickers"]}
    return Market(key=key, **m)


def markets() -> list[str]:
    return list(load()["markets"])
