# Archivo histórico: versión LSTM (2025)

Material de la primera versión del proyecto, conservado como referencia. **No forma parte del sistema vigente**
ni es importado por ningún módulo de `src/`.

| Archivo | Contenido |
|---|---|
| `informe_lstm_2025.pdf` / `.docx` | Informe original: pronóstico de series temporales con LSTM multicapa y optimización de hiperparámetros (Optuna). |
| `notebooks/multi-rnn-lstm-us-stocks.ipynb` | Implementación original para 12 emisoras de EE. UU. |
| `notebooks/multi-rnn-lstm-mx-stocks.ipynb` | Implementación original para emisoras de la BMV. |
| `img/` | Capturas del panel de la versión original (julio de 2025). |
| `RESULTS_LSTM.md` | Réplica del LSTM (original y mejorado) evaluada con el protocolo de validación vigente. |

## Motivo del retiro

La especificación original estimaba un LSTM por emisora sobre **niveles de precio** con pronóstico recursivo. Al
evaluarla con el protocolo vigente (walk-forward con purga, prueba de permutación y cartera long-short neta de
costos), su coeficiente de información no fue distinguible del azar (IC 0.007, p = 0.29, EE. UU. a 5 días) y su
costo computacional fue un orden de magnitud mayor que el de las especificaciones de panel (LightGBM y Ridge). Ver
`RESULTS_LSTM.md`.

Los pesos entrenados (`.pth`, `.joblib`, `.pkl`) y la exportación HTML del notebook se eliminaron del árbol de
trabajo; permanecen en el historial de git.
