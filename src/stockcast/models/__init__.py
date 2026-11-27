"""Especificaciones de pronóstico con interfaz común: fit(X, y, horizon) / predict(X) -> DataFrame de cuantiles."""
from __future__ import annotations

from stockcast.models.baselines import NaiveModel
from stockcast.models.gbm import QuantileGBM, RankGBM
from stockcast.models.linear import EnsembleModel, MomentumModel, RidgeModel

ENGINES = ["naive", "momentum", "ridge", "lightgbm", "ensemble", "lgbm_rank"]


def make_model(engine: str, quantiles: list[float], params: dict | None = None):
    params = params or {}
    if engine == "lightgbm":
        return QuantileGBM(quantiles, **params)
    if engine == "lgbm_rank":
        return RankGBM(quantiles, **params)
    if engine == "naive":
        return NaiveModel(quantiles)
    if engine == "momentum":
        return MomentumModel(quantiles)
    if engine == "ridge":
        return RidgeModel(quantiles, **params)
    if engine == "ensemble":
        return EnsembleModel(quantiles, [QuantileGBM(quantiles, **params.get("lightgbm", {})),
                                         RidgeModel(quantiles, **params.get("ridge", {}))])
    raise ValueError(f"Especificación desconocida: {engine}. Opciones: {ENGINES}")
