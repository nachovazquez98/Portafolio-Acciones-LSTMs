"""Versión publicada del panel (Streamlit Community Cloud): copia de datos y resultados en una rama del repositorio.

En el equipo local, después de la ejecución diaria, `build` reúne sólo los archivos que lee el panel (resultados de
los mercados del panel, series macrofinancieras y precios de sus instrumentos) y `scripts/publish_snapshot.sh` los
sube a la rama `datos-publicados`, reemplazando su contenido. En la nube no existe `data/`: el panel descarga esa
rama al iniciar (`ensure`) y vuelve a revisar cada hora si hay una copia nueva.
"""
from __future__ import annotations

import io
import json
import logging
import os
import shutil
import tarfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from stockcast import config

log = logging.getLogger(__name__)
REPO = "nachovazquez98/Portafolio-Acciones-LSTMs"
BRANCH = "datos-publicados"
STAMP = "VERSION.json"
# archivos de datos que lee el panel (medidos al recorrerlo en todos sus mercados), además de los precios, que se
# filtran por instrumento; los titulares se consultan en vivo
DATA_FILES = ("banxico_gubernamentales.parquet", "central_banks.parquet", "fred.parquet", "prices_meta.json")
DATA_GLOBS = ("fred_*.parquet",)
ARTIFACT_ROOT = ("experiments.json",)
PRICE_PARTS = 4
TRACKING = "tracking_summary.parquet"


def _downloaded() -> bool:
    """La carpeta de datos proviene de la copia publicada (existe su marca de versión)."""
    return (config.ROOT / STAMP).exists()


def _local_data() -> bool:
    """Datos propios del equipo (no descargados): nunca se reemplazan."""
    return (config.ROOT / config.load()["paths"]["data"] / "prices.parquet").exists() and not _downloaded()


def is_public() -> bool:
    """Versión publicada: forzada con STOCKCAST_PUBLIC=1, o cuando no hay datos propios (nube)."""
    return os.environ.get("STOCKCAST_PUBLIC") == "1" or not _local_data()


def panel_markets() -> list[str]:
    groups = config.load().get("panel", {}).get("groups", {})
    return list(dict.fromkeys(mk for mks in groups.values() for mk in mks))


def _tickers(markets: list[str]) -> set[str]:
    """Instrumentos cuyos precios lee el panel: los de cada mercado (con variables, referencia y tipo de cambio), su
    cotización local en México (cartera simplificada) y los que aparecen en los resultados guardados (p. ej.,
    instrumentos retirados del universo que siguen en carteras anteriores)."""
    from stockcast import simplified
    out = set()
    for mk in markets:
        m = config.market(mk)
        own = set(m.tickers) | set(m.macro) | {m.benchmark} | set(m.fx_convert or []) | \
            ({m.fx_ticker} if m.fx_ticker else set())
        out |= own | set(simplified.local_quotes(own).values())
        for f in (config.path("artifacts") / mk).glob("*.parquet"):
            try:
                df = pd.read_parquet(f)
            except Exception:
                continue
            if "ticker" in df.columns:
                out |= set(df["ticker"].dropna().astype(str))
            elif "ticker" in (df.index.names or []):
                out |= set(df.index.get_level_values("ticker").astype(str))
    return {t for t in out if t}


def _tracking(mk: str, src: Path, out: Path) -> None:
    """Seguimiento en tiempo real (pronósticos vencidos frente al retorno realizado), calculado con los precios
    locales: la copia publicada no incluye los precios de los mercados sin pronósticos vigentes."""
    from stockcast import tracking
    try:
        gate = json.loads((src / "metrics.json").read_text()).get("gate", {}) if (src / "metrics.json").exists() else {}
        expected = {int(h): float(v.get("ic", 0.0)) for h, v in gate.get("horizons", {}).items()}
        summ = tracking.summary(mk, expected)
    except Exception as e:   # sin historial o sin precios: la sección se presenta sin datos
        log.warning("Seguimiento de %s sin calcular: %s", mk, e)
        return
    if not summ.empty:
        summ.to_parquet(out / TRACKING, index=False)


def build(dest: Path) -> dict:
    """Copia publicable en `dest` (data/ y artifacts/), con la marca de versión."""
    data, arts = config.path("data"), config.path("artifacts")
    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "data").mkdir(parents=True)
    (dest / "artifacts").mkdir(parents=True)
    markets = panel_markets()
    # precios sólo de los mercados que el panel presenta con datos: con pronósticos (estado «activo») o con carteras
    # vigentes («Mi cartera», carteras balanceadas); el resto se presenta con su ficha (pipeline.run)
    shown = [mk for mk in markets if (arts / mk / "forecasts.parquet").exists() or config.market(mk).allocation]
    keep = _tickers(shown)
    px = pd.read_parquet(data / "prices.parquet")
    px = px[px["ticker"].isin(keep)]
    # GitHub rechaza archivos de más de 100 MB: los precios se dividen por instrumento y se unen al descargarlos
    tick = sorted(px["ticker"].unique())
    for i in range(PRICE_PARTS):
        part = set(tick[i::PRICE_PARTS])
        px[px["ticker"].isin(part)].to_parquet(dest / "data" / f"prices_part{i}.parquet", index=False)
    for name in DATA_FILES:
        if (data / name).exists():
            shutil.copy2(data / name, dest / "data" / name)
    for pat in DATA_GLOBS:
        for f in data.glob(pat):
            if f.is_file():
                shutil.copy2(f, dest / "data" / f.name)
    if (data / "universe").is_dir():   # integrantes de índices (S&P 500, Nasdaq-100) en caché
        shutil.copytree(data / "universe", dest / "data" / "universe")
    for name in ARTIFACT_ROOT:
        if (arts / name).exists():
            shutil.copy2(arts / name, dest / "artifacts" / name)
    for mk in markets:
        src = arts / mk
        if src.exists():
            # todos los resultados de la evaluación (validación, simulaciones, importancia, ablación), sin modelos,
            # copias fechadas ni tenencias capturadas (rebalanceo*.csv); el historial de pronósticos se sustituye por
            # su seguimiento ya calculado en los mercados cuyos precios no se publican
            pats = ["*.joblib", "*.pkl", "rebalanceo*.csv", "snapshots", "models"]
            if mk not in shown:
                pats.append("forecast_history.parquet")
            shutil.copytree(src, dest / "artifacts" / mk, ignore=shutil.ignore_patterns(*pats))
            _tracking(mk, src, dest / "artifacts" / mk)
    last = str(px["date"].max())[:10] if len(px) else None
    stamp = {"creado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "datos_hasta": last,
             "mercados": markets, "con_datos": shown}
    (dest / STAMP).write_text(json.dumps(stamp, ensure_ascii=False, indent=1))
    size = sum(f.stat().st_size for f in dest.rglob("*") if f.is_file()) / 1e6
    log.info("Copia publicable en %s: %.1f MB, datos hasta %s", dest, size, last)
    return {**stamp, "mb": round(size, 1)}


def _get(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "stockcast-panel"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def local_stamp() -> dict:
    f = config.ROOT / STAMP
    return json.loads(f.read_text()) if f.exists() else {}


def ensure() -> dict:
    """En la versión publicada: descarga la rama de datos si cambió su marca de versión. Devuelve la marca vigente."""
    current = local_stamp()
    if _local_data():   # protección: los datos propios del equipo no se sustituyen por la copia publicada
        return current
    try:
        remote = json.loads(_get(f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{STAMP}", 20))
    except Exception as e:   # sin red: se usa la copia descargada, si existe
        log.warning("No se pudo consultar la copia publicada: %s", e)
        return current
    if remote.get("creado") == current.get("creado") and (config.ROOT / "artifacts").exists():
        return current
    blob = _get(f"https://codeload.github.com/{REPO}/tar.gz/refs/heads/{BRANCH}", 300)
    tmp = config.ROOT / ".publicado_tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tf:
        tf.extractall(tmp, filter="data")
    top = next(tmp.iterdir())
    for d in ("data", "artifacts"):
        target = config.ROOT / config.load()["paths"][d]
        if target.exists():
            shutil.rmtree(target)
        shutil.move(str(top / d), str(target))
    shutil.move(str(top / STAMP), str(config.ROOT / STAMP))
    shutil.rmtree(tmp)
    join_prices(config.ROOT / config.load()["paths"]["data"])
    return remote


def join_prices(data: Path) -> None:
    """Une las partes de precios de la copia publicada en prices.parquet (el archivo que lee market.load_prices)."""
    parts = sorted(Path(data).glob("prices_part*.parquet"))
    if parts:
        pd.concat([pd.read_parquet(f) for f in parts], ignore_index=True).to_parquet(Path(data) / "prices.parquet",
                                                                                      index=False)
        for f in parts:
            f.unlink()
