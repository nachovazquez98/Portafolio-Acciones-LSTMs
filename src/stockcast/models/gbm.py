"""LightGBM con regresión cuantil: un modelo de panel para todas las emisoras del mercado.

Fundamento: en la literatura (Gu, Kelly y Xiu, 2020; competencias M5), los árboles con *gradient boosting*
igualan o superan a las redes recurrentes en datos tabulares financieros, se estiman en segundos en CPU y no
requieren escalamiento ni GPU. La estimación de panel multiplica las observaciones respecto de un modelo por
emisora y reduce el sobreajuste.
"""
from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd
from joblib import cpu_count

# LightGBM recomienda tantos hilos como núcleos físicos: con hyper-threading (16 hilos lógicos en 8 núcleos)
# y, sobre todo, con dos procesos simultáneos, OpenMP se sobresuscribe y un ajuste de 9 s puede tardar 10 min.
# El valor puede fijarse con `model.lightgbm.n_jobs` en la configuración.
PHYSICAL_CORES = max(cpu_count(only_physical_cores=True), 1)


class QuantileGBM:
    name = "lightgbm"

    def __init__(self, quantiles: list[float], **params):
        self.quantiles = quantiles
        self.params = {"verbosity": -1, "n_jobs": PHYSICAL_CORES, "force_col_wise": True, **params}
        self.models: dict[float, lgb.LGBMRegressor] = {}

    def fit(self, X: pd.DataFrame, y: pd.Series, horizon: int = 1) -> "QuantileGBM":
        self.columns = list(X.columns)
        for q in self.quantiles:
            m = lgb.LGBMRegressor(objective="quantile", alpha=q, **self.params)
            m.fit(X, y)
            self.models[q] = m
        return self

    def predict(self, X: pd.DataFrame) -> pd.DataFrame:
        preds = np.column_stack([self.models[q].predict(X[self.columns]) for q in self.quantiles])
        preds.sort(axis=1)  # evita el cruce de cuantiles
        return pd.DataFrame(preds, index=X.index, columns=[f"q{q}" for q in self.quantiles])

    def feature_importance(self) -> pd.Series:
        m = self.models[0.5] if 0.5 in self.models else next(iter(self.models.values()))
        imp = m.booster_.feature_importance(importance_type="gain")
        return pd.Series(imp, index=self.columns).sort_values(ascending=False)


class RankGBM:
    """LightGBM con objetivo de ordenamiento directo (LambdaRank) por fecha (experimento E15).

    Optimiza el orden relativo de las emisoras en cada fecha en lugar del error del rendimiento (Burges, 2010;
    aplicación a carteras de corte transversal: Poh, Lim, Zohren y Roberts, 2021). Relevancia: quintil del
    rendimiento futuro dentro de la fecha (0 = peor, 4 = mejor). Sin intervalo de predicción: los tres «cuantiles»
    devueltos son la misma puntuación, que sólo se usa para ordenar."""
    name = "lgbm_rank"

    def __init__(self, quantiles: list[float], **params):
        self.quantiles = quantiles
        base = {k: v for k, v in params.items() if k not in ("objective",)}
        self.params = {"verbosity": -1, "n_jobs": PHYSICAL_CORES, "force_col_wise": True, **base}

    def fit(self, X: pd.DataFrame, y: pd.Series, horizon: int = 1) -> "RankGBM":
        self.columns = list(X.columns)
        order = np.argsort(X.index.get_level_values("date").to_numpy(), kind="stable")
        Xs, ys = X.iloc[order], y.iloc[order]
        dates = Xs.index.get_level_values("date")
        rel = ys.groupby(dates).rank(pct=True).to_numpy()
        label = np.minimum((rel * 5).astype(int), 4)
        groups = pd.Series(dates).groupby(dates, sort=False).size().to_numpy()
        self.model = lgb.LGBMRanker(objective="lambdarank", **self.params)
        self.model.fit(Xs, label, group=groups)
        return self

    def predict(self, X: pd.DataFrame) -> pd.DataFrame:
        s = self.model.predict(X[self.columns])
        return pd.DataFrame({f"q{q}": s for q in self.quantiles}, index=X.index)
