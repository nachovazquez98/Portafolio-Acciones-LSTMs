"""Candado entre procesos para ejecuciones de alto costo (línea de comandos, temporizador diario y panel)."""
from __future__ import annotations

import logging

from stockcast import config


class RunLock:
    """Candado entre procesos: impide que dos ejecuciones de alto costo (p. ej., la programada y una manual)
    compitan por los núcleos, lo que multiplica decenas de veces el tiempo de estimación de LightGBM."""

    def __init__(self):
        self.path = config.path("data") / ".stockcast.lock"
        self.fh = None

    def __enter__(self):
        try:
            import fcntl
        except ImportError:  # Windows: sin candado
            return self
        self.fh = open(self.path, "w")
        try:
            fcntl.flock(self.fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            logging.getLogger("stockcast").info("Otra ejecución de stockcast está en curso; en espera de que concluya")
            fcntl.flock(self.fh, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        if self.fh:
            self.fh.close()
