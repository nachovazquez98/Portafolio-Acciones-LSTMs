"""Ejecución paralela de tareas independientes (horizontes, variantes de ablación) en un grupo de procesos.

Con conjuntos de datos de decenas de miles de filas, un ajuste de LightGBM aprovecha mal los 8 núcleos; distribuir
tareas independientes entre procesos, cada uno con una fracción de los núcleos, utiliza mejor la CPU. Los procesos
se crean con `fork` y heredan en memoria los datos compartidos (`SHARED`) sin serializarlos.

Configuración: `compute.workers` (0 = automático) en config/settings.yaml o variable STOCKCAST_WORKERS. Con 1
trabajador, ejecución secuencial. Cada proceso recibe núcleos físicos / procesos hilos (mínimo 1), de modo que el
total nunca excede los núcleos disponibles (la sobresuscripción de OpenMP multiplica el tiempo de LightGBM).
Los resultados son idénticos a la ejecución secuencial (verificado en EE. UU.: diferencia máxima 0.0).
"""
from __future__ import annotations

import multiprocessing as mp
import os
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Callable, Iterable

from stockcast import config

SHARED: dict[str, Any] = {}


def _physical_cores() -> int:
    from stockcast.models import gbm
    return gbm.PHYSICAL_CORES


def n_workers(n_tasks: int) -> int:
    cfg = config.load().get("compute", {})
    w = int(os.environ.get("STOCKCAST_WORKERS") or cfg.get("workers", 0) or 0)
    if w <= 0:   # automático: un proceso por hilo lógico (medido: 2.6 veces más rápido en la ablación)
        w = max(1, os.cpu_count() or 1)
    if os.name != "posix":
        w = 1                               # sin fork (Windows): ejecución secuencial
    return max(1, min(w, n_tasks))


def _init(threads: int) -> None:
    """Asigna a cada proceso su fracción de núcleos (LightGBM y bibliotecas de álgebra lineal)."""
    from stockcast.models import gbm
    gbm.PHYSICAL_CORES = threads
    try:
        from threadpoolctl import threadpool_limits
        threadpool_limits(threads)
    except ImportError:
        pass


def _call(task):
    return SHARED["__fn__"](task)


def _child():
    fn, args, kwargs = SHARED.pop("__child__")
    fn(*args, **kwargs)


def in_child(fn: Callable, *args, **kwargs) -> None:
    """Ejecuta `fn` en un proceso hijo creado por `fork` y espera a que termine (el resultado se descarta).

    Para ajustes de LightGBM en un proceso que después crea más procesos por `fork` (p. ej., `stockcast evaluate`
    con varios mercados): si OpenMP se inicializa en el proceso principal, los procesos creados después pueden
    quedar bloqueados (LightGBM, FAQ, pregunta 11). Reproducido el 24 de diciembre de 2026 (con un ajuste previo en
    el proceso principal, la primera ronda de procesos se bloquea; sin él, 15 de 15 rondas terminan); coincide con
    las evaluaciones semanales detenidas del 7 y del 21 de diciembre. Las excepciones del hijo se propagan."""
    if os.name != "posix":
        fn(*args, **kwargs)
        return
    SHARED["__child__"] = (fn, args, kwargs)
    try:
        with ProcessPoolExecutor(1, mp_context=mp.get_context("fork")) as ex:
            ex.submit(_child).result()
    finally:
        SHARED.pop("__child__", None)


def map_tasks(fn: Callable, tasks: Iterable, shared: dict | None = None) -> list:
    """Aplica `fn` a cada tarea, en paralelo si hay más de un trabajador; conserva el orden de las tareas.

    `fn` puede ser una función anidada: los procesos la heredan por `fork` y no se serializa."""
    tasks = list(tasks)
    SHARED.clear()
    SHARED.update(shared or {})
    if n_workers(len(tasks) + 1) == 1:   # ejecución secuencial configurada (o sin fork)
        return [fn(t) for t in tasks]
    # con una sola tarea también en un proceso hijo: LightGBM no debe inicializarse en el proceso principal (in_child)
    workers = n_workers(len(tasks))
    SHARED["__fn__"] = fn
    threads = max(1, _physical_cores() // workers)
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("fork"), initializer=_init,
                             initargs=(threads,)) as ex:
        return list(ex.map(_call, tasks))
