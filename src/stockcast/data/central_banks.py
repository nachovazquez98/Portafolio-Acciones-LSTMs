"""Tasas de política monetaria de bancos centrales.

Fuente: Bank for International Settlements (BIS), base WS_CBPOL: tasas oficiales de ~40 bancos centrales, de
acceso público sin clave y con actualización semanal. https://data.bis.org/topics/CBPOL
"""
from __future__ import annotations

import io
import logging

import pandas as pd
import requests

from stockcast import config

log = logging.getLogger(__name__)

BIS_URL = "https://stats.bis.org/api/v1/data/WS_CBPOL/{freq}..?format=csv&detail=dataonly&startPeriod={start}"

# Nombre legible de cada área (código ISO / BIS).
BANKS = {
    "US": "Reserva Federal (EE. UU.)", "XM": "Banco Central Europeo", "GB": "Banco de Inglaterra",
    "JP": "Banco de Japón", "CN": "Banco Popular de China", "CA": "Banco de Canadá",
    "CH": "Banco Nacional Suizo", "AU": "Banco de la Reserva de Australia",
    "NZ": "Banco de la Reserva de Nueva Zelanda", "MX": "Banco de México",
    "BR": "Banco Central do Brasil", "CL": "Banco Central de Chile", "CO": "Banco de la República (Colombia)",
    "PE": "Banco Central de Reserva del Perú", "AR": "Banco Central de la República Argentina",
    "IN": "Banco de la Reserva de India", "KR": "Banco de Corea", "ID": "Banco de Indonesia",
    "TH": "Banco de Tailandia", "MY": "Banco Negara Malasia", "PH": "Bangko Sentral ng Pilipinas",
    "HK": "Autoridad Monetaria de Hong Kong", "SA": "Banco Central de Arabia Saudita",
    "TR": "Banco Central de Turquía", "ZA": "Banco de la Reserva de Sudáfrica", "RU": "Banco de Rusia",
    "SE": "Riksbank (Suecia)", "NO": "Norges Bank", "DK": "Danmarks Nationalbank",
    "PL": "Banco Nacional de Polonia", "CZ": "Banco Nacional Checo", "HU": "Banco Nacional de Hungría",
    "RO": "Banco Nacional de Rumanía", "IS": "Banco Central de Islandia", "IL": "Banco de Israel",
    "KW": "Banco Central de Kuwait", "MK": "Banco Nacional de Macedonia del Norte", "RS": "Banco Nacional de Serbia",
    "HR": "Banco Nacional de Croacia", "BG": "Banco Nacional de Bulgaria",
}

# Cotización de la divisa de cada área en Yahoo Finance: (símbolo, True si cotiza en dólares por unidad local).
# Los demás símbolos cotizan en unidades locales por dólar. Las economías con tipo de cambio fijo (Hong Kong, Arabia
# Saudita, Catar, Emiratos) se incluyen sin tratamiento especial: su variación es prácticamente nula.
FX_QUOTE = {
    "XM": ("EURUSD=X", True), "GB": ("GBPUSD=X", True), "AU": ("AUDUSD=X", True), "NZ": ("NZDUSD=X", True),
    "JP": ("JPY=X", False), "CA": ("CAD=X", False), "CH": ("CHF=X", False), "SE": ("SEK=X", False),
    "NO": ("NOK=X", False), "DK": ("DKK=X", False), "HK": ("HKD=X", False), "SG": ("SGD=X", False),
    "MY": ("MYR=X", False), "KR": ("KRW=X", False), "TW": ("TWD=X", False), "CN": ("CNY=X", False),
    "IN": ("INR=X", False), "ID": ("IDR=X", False), "TH": ("THB=X", False), "PH": ("PHP=X", False),
    "MX": ("MXN=X", False), "BR": ("BRL=X", False), "CL": ("CLP=X", False), "PE": ("PEN=X", False),
    "ZA": ("ZAR=X", False), "TR": ("TRY=X", False), "PL": ("PLN=X", False), "IL": ("ILS=X", False),
    "SA": ("SAR=X", False), "QA": ("QAR=X", False), "AE": ("AED=X", False),
}


def usd_per_local(fx_close: pd.DataFrame, areas: list[str]) -> pd.DataFrame:
    """Matriz fecha × área con el valor en dólares de una unidad de la divisa local (EE. UU. = 1)."""
    out = {}
    for a in areas:
        if a == "US":
            out[a] = pd.Series(1.0, index=fx_close.index)
        elif a in FX_QUOTE and FX_QUOTE[a][0] in fx_close:
            s = fx_close[FX_QUOTE[a][0]].where(lambda x: x > 0)
            out[a] = s if FX_QUOTE[a][1] else 1 / s
    return pd.DataFrame(out, index=fx_close.index)


def _fetch(freq: str, start: str) -> pd.DataFrame:
    r = requests.get(BIS_URL.format(freq=freq, start=start), timeout=60)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    return df.rename(columns={"REF_AREA": "area", "TIME_PERIOD": "date", "OBS_VALUE": "rate"})[["area", "date", "rate"]]


def load_policy_rates(refresh: bool = True, start: str = "1999-01-01") -> pd.DataFrame:
    """Matriz diaria fecha × área con la tasa de política vigente (último valor observado).

    Combina la serie diaria del BIS con la mensual para cubrir bancos centrales que sólo publican con
    frecuencia mensual (p. ej., China o India).
    """
    cache = config.path("data") / "central_banks.parquet"
    if refresh or not cache.exists():
        try:
            daily = _fetch("D", start)
            monthly = _fetch("M", start)
            daily["date"] = pd.to_datetime(daily["date"])
            monthly["date"] = pd.to_datetime(monthly["date"]) + pd.offsets.MonthEnd(0)
            monthly = monthly[~monthly["area"].isin(daily["area"].unique())]
            long = pd.concat([daily, monthly], ignore_index=True).dropna()
            long.to_parquet(cache, index=False)
        except requests.RequestException as e:
            if not cache.exists():
                raise
            log.warning("No se pudo actualizar BIS (%s); se utiliza la caché", e)
    long = pd.read_parquet(cache)

    areas = config.load()["central_banks"]["areas"]
    if areas != "all":
        long = long[long["area"].isin(areas)]
    wide = long.pivot_table(index="date", columns="area", values="rate").sort_index()
    idx = pd.date_range(wide.index.min(), pd.Timestamp.today().normalize(), freq="D")
    return wide.reindex(idx).ffill().rename_axis("date")


def summary(rates: pd.DataFrame) -> pd.DataFrame:
    """Tabla para el panel: tasa vigente, variación a 3 y 12 meses y fecha del último movimiento."""
    rows = []
    for area in rates.columns:
        s = rates[area].dropna()
        if s.empty:
            continue
        changed = s[s.diff().fillna(0) != 0]
        rows.append({
            "Área": area,
            "Banco central": BANKS.get(area, area),
            "Tasa actual %": s.iloc[-1],
            "Cambio 3m (pb)": (s.iloc[-1] - s.asof(s.index[-1] - pd.Timedelta(days=91))) * 100,
            "Cambio 12m (pb)": (s.iloc[-1] - s.asof(s.index[-1] - pd.Timedelta(days=365))) * 100,
            "Último movimiento": changed.index[-1].date() if not changed.empty else None,
        })
    return pd.DataFrame(rows).sort_values("Área").reset_index(drop=True)
