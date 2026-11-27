"""stockcast: estimación de retornos esperados de corte transversal con información de mercado, macrofinanciera
y de política monetaria."""
__version__ = "0.2.0"

import warnings as _w

# yfinance emplea `inplace=` (obsoleto en pandas 3.x); se silencia la advertencia, sin efecto en los resultados.
_w.filterwarnings("ignore", message=".*inplace keyword.*")
_w.filterwarnings("ignore", category=FutureWarning, module="yfinance")
_w.filterwarnings("ignore", message="An input array is constant")
