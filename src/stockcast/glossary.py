"""Diccionario de variables: nombre y definición de cada variable explicativa del modelo.

Se emplea en las gráficas del panel y para generar docs/VARIABLES.md (`stockcast report`).
"""
from __future__ import annotations

import re

import pandas as pd

from stockcast import config
from stockcast.data.central_banks import BANKS

TECH = {
    "ret_1": ("Retorno de 1 día", "Cambio porcentual (logarítmico) del precio respecto al cierre anterior."),
    "vol_ratio": ("Volatilidad reciente vs. trimestral",
                  "Volatilidad de 5 días dividida entre la de 63 días. > 1: volatilidad reciente superior a la habitual."),
    "bb_pos": ("Posición en Bandas de Bollinger",
               "Posición del precio dentro de las bandas de 20 días: -1 = banda inferior, 0 = media, +1 = superior."),
    "sma50_ratio": ("Distancia a la media de 50 días",
                    "Precio / media móvil de 50 días − 1. Positivo: cotiza por encima de su tendencia de ~2 meses."),
    "sma200_ratio": ("Distancia a la media de 200 días",
                     "Precio / media móvil de 200 días − 1. Tendencia de largo plazo (~10 meses)."),
    "rsi_14": ("RSI 14 días", "Índice de fuerza relativa (0–100). > 70 sobrecompra, < 30 sobreventa."),
    "macd_hist": ("Histograma MACD", "MACD (EMA 12 − EMA 26) menos su señal de 9 días, dividido entre el precio. "
                                     "Mide si el impulso de corto plazo se acelera o se frena."),
    "stoch_k": ("Estocástico %K", "Posición del cierre dentro del rango máximo-mínimo de 14 días (0–100)."),
    "atr_pct": ("Rango verdadero promedio (%)", "ATR de 14 días dividido entre el precio: tamaño típico del movimiento diario."),
    "dist_52w_high": ("Distancia al máximo de 52 semanas", "Precio / máximo del último año − 1. 0 = en máximos."),
    "volume_z": ("Volumen anormal", "Volumen de hoy en desviaciones estándar respecto a su promedio de 20 días."),
    "news_sent": ("Sentimiento de noticias", "Promedio del sentimiento (-1 a +1) de las noticias del día."),
    "news_count": ("Número de noticias", "Cantidad de noticias publicadas ese día sobre la acción."),
    "fa_debt_ni": ("Deuda de largo plazo / utilidad neta",
                   "Último 10-K presentado a la SEC (fecha de presentación). Menor = mayor ventaja competitiva "
                   "(Jiménez-Preciado et al., 2022)."),
    "fa_da_gp": ("Depreciación y amortización / utilidad bruta",
                 "Último 10-K presentado a la SEC. Menor = menor intensidad de capital (Jiménez-Preciado et al., 2022)."),
    "fa_ni_neg": ("Utilidad neta negativa", "1 si el último ejercicio reportado tuvo pérdida neta."),
    "er_sue": ("Sorpresa de utilidades estandarizada", "Cambio de la utilidad por acción frente al mismo trimestre del "
               "año anterior, entre la desviación de los 8 cambios previos (Bernard y Thomas, 1989)."),
    "er_days": ("Días desde el reporte", "Días transcurridos desde la presentación del último reporte a la SEC."),
    "lq_dv21": ("Monto operado", "Logaritmo de la mediana de precio × volumen en 21 días."),
    "lq_amihud21": ("Iliquidez de Amihud", "Logaritmo del promedio de |rendimiento| / monto operado en 21 días "
                    "(Amihud, 2002)."),
    "lq_turn_chg": ("Cambio de actividad", "Volumen medio de 21 días frente al de 126 días, en logaritmo "
                    "(Datar, Naik y Radcliffe, 1998)."),
    "lq_cs21": ("Diferencial de compra-venta estimado", "Estimador de máximos y mínimos de Corwin y Schultz (2012), "
                "promedio de 21 días."),
    "lq_dv21_rank": ("Liquidez relativa", "Percentil del monto operado entre las emisoras del mercado en la fecha."),
    "lq_amihud21_rank": ("Iliquidez relativa", "Percentil de la iliquidez de Amihud entre las emisoras del mercado."),
    "oa_cb_chg30": ("Tasa del banco central propio, variación a 30 días", "Variación en puntos base de la tasa de "
                    "política del país del activo (BIS)."),
    "oa_cb_chg90": ("Tasa del banco central propio, variación a 90 días", "Fase de alzas o recortes del banco central "
                    "del país del activo (BIS)."),
    "oa_carry": ("Diferencial de tasas frente a la Fed", "Tasa de política del país menos la de la Reserva Federal, en "
                 "puntos porcentuales (Koijen et al., 2018)."),
    "oa_carry_chg90": ("Variación del diferencial de tasas", "Cambio a 90 días del diferencial frente a la Fed, en pb."),
    "oa_carry_rank": ("Diferencial de tasas relativo", "Percentil del diferencial frente a la Fed entre los activos "
                      "del mercado en la fecha."),
    "oa_fx_ret21": ("Divisa propia frente al dólar, 1 mes", "Apreciación logarítmica de la divisa del país frente al "
                    "dólar en ~21 días hábiles."),
    "oa_fx_ret63": ("Divisa propia frente al dólar, 3 meses", "Apreciación logarítmica de la divisa del país frente al "
                    "dólar en ~63 días hábiles."),
}

MACRO_NAMES = {
    "GSPC": "S&P 500", "VIX": "VIX (volatilidad esperada del S&P 500)", "TNX": "Tasa del Tesoro de EE. UU. a 10 años",
    "IRX": "Tasa del Tesoro a 3 meses", "FVX": "Tasa del Tesoro a 5 años", "DXYNYB": "Índice del dólar (DXY)",
    "CLF": "Petróleo WTI", "GCF": "Oro", "MXX": "IPC (Bolsa Mexicana)", "MXNX": "Tipo de cambio USD/MXN",
    "BVSP": "Bovespa (Brasil)", "EWW": "ETF de México (EWW)", "GDAXI": "DAX (Alemania)", "STOXX50E": "Euro Stoxx 50",
    "EURUSDX": "Tipo de cambio EUR/USD", "N225": "Nikkei 225 (Japón)", "JPYX": "Tipo de cambio USD/JPY",
    "HSI": "Hang Seng (Hong Kong)", "FTSE": "FTSE 100 (Reino Unido)", "GBPUSDX": "Tipo de cambio GBP/USD",
    "URTH": "MSCI World (ETF)", "NDX": "Nasdaq-100", "MOVE": "MOVE (volatilidad esperada de bonos del Tesoro)",
    "TIP": "Bonos ligados a inflación (ETF TIP)", "EEM": "Mercados emergentes (ETF EEM)",
}

FRED_LEVEL_NOTE = {
    "USEPUINDXD": "Promedio de 30 días; más alto = más incertidumbre de política económica",
    "BAA10Y": "Más alto = más estrés crediticio (inversionistas exigen más premio por riesgo)",
}


def describe(col: str) -> dict:
    """{'variable', 'nombre', 'descripcion', 'grupo'} para una columna del panel."""
    from stockcast.ablation import GROUPS, group_of

    group = GROUPS.get(group_of(col), group_of(col)).split(" (")[0]
    name, desc = col, ""

    if col in TECH:
        name, desc = TECH[col]
    elif m := re.fullmatch(r"ret_(\d+)", col):
        n = int(m[1])
        name = f"Momentum {n} días"
        desc = f"Retorno logarítmico de la acción en los últimos {n} días hábiles (~{round(n / 21, 1)} meses)."
    elif m := re.fullmatch(r"vol_(\d+)", col):
        name = f"Volatilidad {m[1]} días"
        desc = f"Desviación estándar anualizada de los retornos diarios de los últimos {m[1]} días."
    elif m := re.fullmatch(r"rel_ret_(\d+)", col):
        name = f"Momentum relativo {m[1]} días"
        desc = (f"Retorno de {m[1]} días de la acción menos el promedio de todas las acciones del mercado ese día. "
                "Positivo: desempeño superior al promedio del universo.")
    elif m := re.fullmatch(r"m_([A-Z0-9]+?)(_ret5|_ret21|_chg21)?", col):
        base = MACRO_NAMES.get(m[1], m[1])
        suffix = m[2] or ""
        if suffix == "_ret5":
            name, desc = f"{base}: retorno 1 semana", f"Retorno logarítmico de {base} en los últimos 7 días naturales."
        elif suffix == "_ret21":
            name, desc = f"{base}: retorno 1 mes", f"Retorno logarítmico de {base} en los últimos 30 días naturales."
        elif suffix == "_chg21":
            name, desc = f"{base}: cambio 1 mes", f"Cambio en puntos de {base} en los últimos 30 días naturales."
        else:
            name, desc = f"{base}: nivel", f"Valor actual de {base}."
    elif m := re.fullmatch(r"cb_([A-Z]{2})_chg(\d+)", col):
        bank = BANKS.get(m[1], m[1])
        name = f"{bank}: cambio de tasa {m[2]} d"
        desc = (f"Cambio de la tasa de política de {bank} en {m[2]} días, en puntos base. "
                "Negativo = recortes (política más laxa), positivo = alzas.")
    elif col == "cb_breadth":
        name = "Ciclo monetario global"
        desc = ("(Bancos centrales que recortaron − los que subieron) / total, en 90 días. "
                "+1 = todos recortando, -1 = todos subiendo.")
    elif m := re.fullmatch(r"cb_spread_([A-Z]{2})_US", col):
        bank = BANKS.get(m[1], m[1])
        name = f"Diferencial de tasas: {bank} − Fed"
        desc = f"Tasa de {bank} menos la de la Fed (puntos porcentuales). Afecta tipo de cambio y flujos de capital."
    elif m := re.fullmatch(r"f_(slope_10y3m|curvature)(_chg30)?", col):
        base = ("Pendiente de la curva (10 años − 3 meses)" if m[1] == "slope_10y3m"
                else "Curvatura de la curva (2×5a − 1a − 30a)")
        name = base + (": cambio 30 d" if m[2] else "")
        desc = ("Diferencia entre tasas largas y cortas: anticipa la prima por plazo (Fama y Bliss, 1987)."
                if m[1] == "slope_10y3m" else
                "Grado de curvatura de la estructura de plazos; resume expectativas de política a mediano plazo "
                "(Litterman y Scheinkman, 1991).") + (" Cambio en 30 días." if m[2] else "")
    elif m := re.fullmatch(r"f_([A-Z0-9]+?)(_chg30)?", col):
        cfgd = config.load()
        label = cfgd.get("fred", {}).get(m[1]) or cfgd.get("fred_labels", {}).get(m[1], m[1])
        if m[2]:
            name, desc = f"{label}: cambio 30 d", f"Cambio en 30 días de «{label}» (FRED, serie {m[1]})."
        else:
            note = FRED_LEVEL_NOTE.get(m[1], "")
            name, desc = f"{label}: nivel", f"Valor actual de «{label}» (FRED, serie {m[1]}). {note}".strip()
    return {"variable": col, "nombre": name, "descripcion": desc, "grupo": group}


def label(col: str) -> str:
    return describe(col)["nombre"]


def table(cols) -> pd.DataFrame:
    return pd.DataFrame([describe(c) for c in cols])


def write_markdown(cols, path=None) -> str:
    df = table(sorted(set(cols))).sort_values(["grupo", "variable"])
    lines = ["# Diccionario de variables", "",
             "Variables explicativas disponibles. Cada mercado excluye las familias sin contribución marginal fuera de "
             "muestra (pestaña *Validación empírica* del panel o `stockcast ablation`). Todas se construyen "
             "exclusivamente con información disponible al cierre de cada fecha.", ""]
    for g, sub in df.groupby("grupo", sort=False):
        lines += [f"## {g}", "", "| Código | Nombre | Definición |", "|---|---|---|"]
        lines += [f"| `{r.variable}` | {r.nombre} | {r.descripcion} |" for r in sub.itertuples()]
        lines.append("")
    text = "\n".join(lines)
    (path or config.ROOT / "docs" / "VARIABLES.md").write_text(text, encoding="utf-8")
    return text
