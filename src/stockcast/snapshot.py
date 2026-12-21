"""Copias fechadas de los datos de entrada de cada evaluación (docs/PREREGISTRO.md §15, hallazgo de reproducibilidad).

Los precios de Yahoo Finance se ajustan de forma retroactiva por dividendos y divisiones, y las series de Banxico y
FRED se revisan; por ello una cifra calculada con la caché de una fecha no se reproduce con la de otra. Cada copia
reproduce el directorio de datos con sólo lo que el mercado usa:

  data/snapshots/<mercado>/<AAAA-MM-DD>/
    prices.parquet          precios del mercado (activos, variables de mercado, referencia, tipo de cambio y
                            cotizaciones locales `.MX` de los ETF del SIC), comprimidos con zstd
    prices_meta.json        inicio de la descarga de cada emisora
    *.parquet, *.json       series de Banxico, FRED, bancos centrales, SEC y titulares (archivos pequeños)
    manifest.json           huella SHA-256 de cada archivo, huella conjunta y versión del código (git)

Reproducción de una cifra documentada: `STOCKCAST_DATA_DIR=data/snapshots/<mercado>/<fecha> stockcast research ...`
o `with snapshot.use(mercado, fecha): ...`. Se conservan las `snapshots.keep` copias más recientes por mercado.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import os
import shutil
import subprocess
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from stockcast import config

log = logging.getLogger(__name__)
SKIP = {"prices.parquet", "prices_meta.json", "prices_split_adjusted.parquet", ".stockcast.lock"}
MAX_SMALL = 5 * 2**20     # archivos auxiliares de hasta 5 MB se copian completos


def root() -> Path:
    """Directorio de las copias, anclado a la caché principal (no a STOCKCAST_DATA_DIR)."""
    return config.ROOT / config.load()["paths"]["data"] / "snapshots"


def active() -> str | None:
    """Copia en uso (STOCKCAST_DATA_DIR dentro de data/snapshots), o None si se usa la caché principal."""
    d = os.environ.get("STOCKCAST_DATA_DIR")
    if not d:
        return None
    p = Path(d).resolve()
    return str(p.relative_to(root().resolve())) if p.is_relative_to(root().resolve()) else str(p)


def _tickers(m) -> list[str]:
    from stockcast.data import banxico
    t = set(m.tickers) | set(m.macro) | {m.benchmark}
    if m.fx_ticker:
        t.add(m.fx_ticker)
    t |= {f"{x}.MX" for x in m.fx_convert}     # liquidez local de los ETF del SIC (E25)
    if m.asset_area:
        from stockcast.data import central_banks
        t |= {central_banks.FX_QUOTE[a][0] for a in set(m.asset_area.values()) if a in central_banks.FX_QUOTE}
    return sorted(x for x in t if x not in banxico.GOV)


def _used(name: str, m) -> bool:
    """Archivo auxiliar que el mercado usa: FRED (común y propio), bancos centrales, Banxico, SEC y titulares."""
    if name.startswith("fred"):
        return name in ("fred.parquet", f"fred_{m.key}.parquet")
    if name.startswith("banxico"):
        return m.requires == "banxico" or bool(m.allocation)
    if name.startswith("sec"):
        return "sec" in (m.fundamentals, m.earnings) or m.pit_rank_by == "market_cap"
    if name.startswith("news"):
        return m.news
    return True


def _sha(f: Path) -> str:
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(2**20), b""):
            h.update(chunk)
    return h.hexdigest()


def _git() -> dict:
    try:
        rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=config.ROOT, capture_output=True, text=True,
                             check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=config.ROOT,
                                    capture_output=True, text=True).stdout.strip())
        return {"commit": rev, "cambios_sin_registrar": dirty}
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "cambios_sin_registrar": None}


def save(market_key: str, day: str | None = None) -> dict:
    """Copia de los datos de `market_key` con fecha `day` (hoy por omisión). Si ya existe una copia con la misma huella
    se reutiliza; si los datos cambiaron dentro del mismo día, la nueva se guarda como `<fecha>_<hhmmss>`, de modo que
    toda huella registrada en un resultado conserve su copia. Dentro de una copia en uso (reproducción) no se crea
    otra: se devuelve el manifiesto de la copia en uso."""
    if active():
        f = config.path("data") / "manifest.json"
        return json.loads(f.read_text()) if f.exists() else {"copia": active(), "huella": None}
    src = config.path("data")
    m = config.market(market_key)
    day = day or date.today().isoformat()
    dest = root() / market_key / day
    tmp = dest.with_name(day + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    tickers = _tickers(m)
    prices = pd.read_parquet(src / "prices.parquet", filters=[("ticker", "in", tickers)])
    prices.sort_values(["ticker", "date"]).to_parquet(tmp / "prices.parquet", index=False, compression="zstd")
    meta_f = src / "prices_meta.json"
    meta = json.loads(meta_f.read_text()) if meta_f.exists() else {}
    (tmp / "prices_meta.json").write_text(json.dumps({t: v for t, v in meta.items() if t in set(tickers)}))
    if m.pit_rank_by == "market_cap" and (src / "prices_split_adjusted.parquet").exists():
        shutil.copy2(src / "prices_split_adjusted.parquet", tmp / "prices_split_adjusted.parquet")
    for f in src.iterdir():
        if f.is_file() and f.name not in SKIP and f.stat().st_size <= MAX_SMALL and _used(f.name, m):
            shutil.copy2(f, tmp / f.name)
        elif f.is_dir() and (f.name == "french" or (f.name == "universe" and m.universe)):
            shutil.copytree(f, tmp / f.name)
    files = {f.relative_to(tmp).as_posix(): _sha(f) for f in sorted(tmp.rglob("*")) if f.is_file()}
    joint = hashlib.sha256("".join(f"{k}:{v}\n" for k, v in files.items()).encode()).hexdigest()
    for prev in sorted((root() / market_key).glob(f"{day}*")):
        mf = prev / "manifest.json"
        if prev != tmp and mf.exists() and json.loads(mf.read_text()).get("huella") == joint:
            shutil.rmtree(tmp)
            return json.loads(mf.read_text())
    if dest.exists():
        dest = dest.with_name(f"{day}_{datetime.now():%H%M%S}")
    manifest = {"mercado": market_key, "fecha": day, "copia": f"{market_key}/{dest.name}", "huella": joint,
                "emisoras": int(prices["ticker"].nunique()),
                "ultimo_precio": str(pd.Timestamp(prices["date"].max()).date()) if len(prices) else None,
                "codigo": _git(), "archivos": files}
    (tmp / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
    tmp.rename(dest)
    prune(market_key)
    size = sum(f.stat().st_size for f in dest.rglob("*") if f.is_file()) / 2**20
    log.info("[%s] copia de datos %s: %d emisoras, %.1f MB, huella %s", market_key, day, manifest["emisoras"], size,
             joint[:12])
    return manifest


def prune(market_key: str, keep: int | None = None) -> None:
    keep = keep or int(config.load().get("snapshots", {}).get("keep", 8))
    d = root() / market_key
    days = sorted(p for p in d.iterdir() if (p / "manifest.json").exists()) if d.exists() else []
    for p in days[:-keep] if keep > 0 else []:
        shutil.rmtree(p)


def available(market_key: str) -> list[str]:
    d = root() / market_key
    return sorted(p.name for p in d.iterdir() if (p / "manifest.json").exists()) if d.exists() else []


@contextlib.contextmanager
def use(market_key: str, day: str):
    """Ejecuta el bloque con los datos de la copia `day` de `market_key` (sin descargas: usar refresh=False)."""
    d = root() / market_key / day
    if not (d / "manifest.json").exists():
        raise FileNotFoundError(f"Sin copia de datos {market_key}/{day}; disponibles: {available(market_key)}")
    prev = os.environ.get("STOCKCAST_DATA_DIR")
    os.environ["STOCKCAST_DATA_DIR"] = str(d)
    try:
        yield json.loads((d / "manifest.json").read_text())
    finally:
        if prev is None:
            os.environ.pop("STOCKCAST_DATA_DIR", None)
        else:
            os.environ["STOCKCAST_DATA_DIR"] = prev


def stamp(market_key: str) -> dict:
    """Referencia breve de los datos de un resultado: copia, huella y versión del código."""
    man = save(market_key)
    return {"copia": man.get("copia"), "huella": man.get("huella"), "codigo": man.get("codigo")}
