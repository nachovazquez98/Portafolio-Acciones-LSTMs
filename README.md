# stockcast

**Estimación de retornos esperados de corte transversal con aprendizaje automático, información macrofinanciera y
de política monetaria.** Sistema de ejecución local, sin servicios de pago.

En cada fecha, el sistema ordena las emisoras de un mercado según su retorno esperado relativo a 1 semana, 2 semanas
y 1 mes, y emite señales (largo en el quintil superior, corto en el inferior) **sólo** en los horizontes cuya
capacidad predictiva fue validada fuera de muestra, neta de costos y corregida por pruebas múltiples.

> Proyecto académico y educativo. No constituye recomendación de inversión.

## Contenido

1. [Objetivo de investigación](#objetivo-de-investigación)
2. [Datos](#datos)
3. [Metodología](#metodología)
4. [Resultados](#resultados)
5. [Uso](#uso)
6. [Estructura del repositorio](#estructura-del-repositorio)
7. [Documentación complementaria](#documentación-complementaria)

## Objetivo de investigación

Determinar si las variables de mercado, macrofinancieras y de política monetaria contienen información sobre el
**orden relativo** de los rendimientos futuros de las emisoras de un mismo mercado, y si esa información es
explotable una vez descontados los costos de transacción, el sesgo de selección del universo y el derivado de
evaluar múltiples especificaciones.

El objeto de estimación no es el nivel del precio ni la dirección del mercado agregado, cuya predictibilidad fuera de
muestra es notoriamente débil (Welch y Goyal, 2008), sino la **prima relativa** entre activos.

## Datos

Muestra 2000–2026, frecuencia diaria. Todas las fuentes son públicas y gratuitas.

| Información | Fuente |
|---|---|
| Precios OHLCV, índices, VIX, divisas y materias primas | Yahoo Finance (`yfinance`) |
| Tasas de política monetaria de ~40 bancos centrales | Bank for International Settlements, base WS_CBPOL |
| Diferencial Baa, curva de rendimientos, tasa real, incertidumbre de política económica | Federal Reserve Bank of St. Louis (FRED) |
| Rendimientos de CETES a 28, 91, 182 y 364 días | Banco de México, SIE (requiere token gratuito) |
| Acciones en circulación, utilidades y estados financieros (punto en el tiempo) | SEC, API XBRL (requiere `SEC_USER_AGENT`) |
| Factores de Fama y French y momentum (atribución) | Biblioteca de Kenneth French |
| Titulares de prensa (contexto, no predictor) | Google News RSS |

**Especificaciones principales.** México: las 20 emisoras de mayor liquidez en cada fecha, de una lista de 26 del
IPC. EE. UU.: las 12 de mayor capitalización en cada fecha (acciones en circulación de la SEC), del S&P 500 y el
Nasdaq-100. Referencias metodológicas sin señales: la lista fija de 26 emisoras mexicanas y la lista original de 12
emisoras de EE. UU. Mercados de contraste: Reino Unido, Alemania y Japón, sectores SPDR, curva del Tesoro y CETES.

## Metodología

| Etapa | Especificación | Referencia |
|---|---|---|
| Variable dependiente | Retorno logarítmico a *h* = 5, 10 y 21 días hábiles; pronóstico directo por horizonte | — |
| Predictores | Momentum y reversión, riesgo, indicadores técnicos, mercado y macro, política monetaria, estrés financiero; todos con información disponible al cierre de *t* | Jegadeesh y Titman (1993); Ang et al. (2006); Gilchrist y Zakrajšek (2012) |
| Modelo | Panel agrupado por mercado; regresión cuantil (p10, p50, p90) con LightGBM, regresión Ridge y su ensamble | Gu, Kelly y Xiu (2020); Koenker y Bassett (1978) |
| Validación | Walk-forward con purga, 4 bloques sobre el 40% final de la muestra | López de Prado (2018) |
| Hipótesis nula | Prueba de permutación (300 réplicas) del IC y del Sharpe | — |
| Cartera | Long-short de 3 emisoras por pata con rebalanceo semanal y banda de no operación (una posición se conserva mientras siga entre las 6 mejores); costos sobre rotación neta (10 pb; BMV 25 pb) y préstamo de valores (50 pb anuales) | Gârleanu y Pedersen (2013); Novy-Marx y Velikov (2016) |
| Selección de modelo | Selección anidada: la especificación de cada bloque se elige sólo con bloques anteriores | Bailey et al. (2017) |
| Pruebas múltiples | Deflated Sharpe Ratio | Bailey y López de Prado (2014); Harvey, Liu y Zhu (2016) |
| Intervalos | Calibración conformal del intervalo p10–p90 | Romano, Patterson y Candès (2019) |
| Variables | Seis familias más liquidez y volumen; la ablación por familia es descriptiva (la exclusión automática se retiró por ser una selección no anidada) | Amihud (2002); Datar, Naik y Radcliffe (1998) |
| Diagnóstico | Atribución a factores (Newey y West), bootstrap estacionario, SPA y Romano-Wolf, probabilidad de sobreajuste, validación cruzada combinatoria purgada | Hansen (2005); Romano y Wolf (2005); Bailey et al. (2017); López de Prado (2018) |

**Criterio de evidencia por horizonte.**

| Nivel | Condiciones |
|---|---|
| Fuerte | IC ≥ 0.02 con p < 0.05; Sharpe long-short ≥ 0.3 con p < 0.10 (mercados núcleo) o p < 0.05 (candidatos); Deflated Sharpe ≥ 95% |
| Moderada | Las dos primeras condiciones, con Deflated Sharpe < 95% |
| Ninguna | Incumple alguna de las dos primeras; el horizonte no emite señales |

**Evaluación por etapas.** Cada semana, una prueba preliminar (Ridge, 100 permutaciones) descarta los mercados sin
capacidad de ordenamiento; sólo los que la superan pasan a la evaluación completa (todas las especificaciones,
ablación y criterio de evidencia). Los mercados descartados se reevalúan cada 180 días. La ejecución diaria
reestima únicamente los horizontes con evidencia (36 segundos el 24 de noviembre de 2026, incluida la descarga de datos).

## Resultados

Validación fuera de muestra con selección anidada y cartera con banda de no operación, evaluación del 27 de
noviembre de 2026. Registro completo de experimentos (E1–E16), diagnósticos (D1–D7) y decisiones en
[`docs/PREREGISTRO.md`](docs/PREREGISTRO.md); tabla por especificación en [`docs/RESULTS.md`](docs/RESULTS.md).

| Especificación | Sharpe neto: 1 sem · 2 sem · 1 mes | Intervalo de 90% (bootstrap) | Deflated Sharpe | Estado |
|---|---|---|---|---|
| México: 20 de mayor liquidez en cada fecha | 0.85 · 0.80 · 0.66 (p = 0.003) | excluye el cero en los tres horizontes | 86% · 82% · 71% (45 pruebas) | En observación |
| México: lista fija de 26 (referencia) | 0.50 · 0.80 · 0.35 | — | 59% · 86% · 42% | Referencia |
| EE. UU.: 12 de mayor capitalización en cada fecha | −0.03 · 0.27 · 0.47 (no significativo) | incluye el cero | ≤ 1% (117 pruebas) | Suspendido |
| EE. UU.: lista original de 12 (referencia) | 0.85 · 0.61 · 0.49 | — | ≤ 4% | Referencia |

Reino Unido, Japón y Alemania, con lista fija o con las 20 de mayor liquidez, no superan el criterio salvo en un
horizonte aislado; sectores SPDR, curva del Tesoro y CETES, descartados.

**Hallazgos principales.**

1. **El ordenamiento superior al azar es frecuente; la ganancia neta y robusta, no.** El IC es significativo en la
   mayoría de los mercados, pero ninguna especificación alcanza evidencia fuerte.
2. **La ventaja de la lista original de EE. UU. proviene de su selección ex post.** Con la misma regla aplicada en
   cada fecha y en el mismo periodo, el Sharpe a 1 semana pasa de 0.65 a 0.26 y deja de ser significativo (E1b); la estrategia sólo larga pasa de una razón de
   información de 0.73 a −0.16 (E9). El momentum de 6 meses ordena bien en la lista actual (IC 0.023) y mal en la de
   cada fecha (−0.017); comprar y mantener las 11 acciones actuales multiplicó la inversión por 5.2 desde mayo de
   2020, frente a 3.0 de las 12 mayores conocidas en mayo de 2020 (sesgo de supervivencia; Brown et al., 1992).
3. **La operación importa más que la señal.** Con la misma señal, la banda de no operación elevó el Sharpe neto en
   los 9 casos evaluados (E14); en México a 1 semana los costos (19.3% anual) superaban la ganancia bruta (16.4%).
4. **Liquidez.** Restringir el universo a las emisoras más líquidas en cada fecha (E7) y añadir variables de
   liquidez y volumen (E12) mejoran el resultado de México y su estabilidad (E10, D7).
5. **México supera las pruebas individuales, no las de familia.** Intervalos que excluyen el cero, alfa tras
   factores de 8.5–8.9% anual (t ≈ 2.0) y Sharpe positivo en las 5 trayectorias combinatorias; pero SPA p = 0.13 y
   probabilidad de sobreajuste de 0.73 entre 45 variantes. La especificación se definió tras observar resultados:
   su validación debe ser prospectiva.
6. **Resultados negativos.** Descartar emisoras por su historial (E8), LambdaRank (E15), índices de riesgo
   adicionales (E11) y la elección anidada del tamaño del universo (E13) no mejoran el resultado.
7. **La dirección del mercado no es predecible** y el horizonte de 1 día no es explotable por costos.

**Potencia del seguimiento en tiempo real.** Con n emisoras, el IC de una fecha tiene una desviación de ≈ 1/√(n−1).
Detectar un IC de 0.04 con 95% de confianza y 80% de potencia exige ~350 semanas independientes con 12 emisoras
(~155 con 26). El seguimiento opera como prueba de ruptura, no como confirmación.

**Comparación con la especificación original.** El LSTM por emisora sobre niveles de precio
([`legacy/`](legacy/README.md)) obtuvo en EE. UU. a 5 días un IC de 0.007 (p = 0.29) y un Sharpe long-short de −0.08,
con un costo computacional de ~50–80 s en GPU, frente a un IC de 0.062 (p = 0.003) del ensamble LightGBM + Ridge en
~4–8 s en CPU (evaluación con 8 años de historia).

## Uso

```bash
make install        # entorno virtual (Python 3.12) e instalación del paquete
make app            # panel en http://localhost:8501
make schedule       # ejecución diaria con systemd (opcional)
```

| Comando | Función |
|---|---|
| `stockcast evaluate --market all` | Evaluación por etapas y actualización del registro de experimentos (semanal) |
| `stockcast run --market all --no-eval` | Reestimación y pronóstico de los horizontes activos (diario) |
| `stockcast compare --market us` | Comparación de especificaciones fuera de muestra y frente al azar |
| `stockcast ablation --market us` | Contribución marginal por familia de variables |
| `stockcast research --market mx --exp E14` | Experimentos sobre los pronósticos fuera de muestra (E8–E10, E13–E15) |
| `stockcast diagnose --market mx` | Diagnóstico de la señal (D1–D7) |
| `stockcast report` | Genera `docs/RESULTS.md` y `docs/VARIABLES.md` |
| `stockcast predict --market mx` | Pronóstico con los modelos almacenados, sin reestimar |
| `stockcast orders --market us --capital 10000` | Órdenes de la cartera en CSV; `--submit` las envía a Alpaca en modo simulado |
| `stockcast data` / `stockcast news` | Actualización de datos o de titulares |

**Cómputo paralelo.** Los horizontes y las variantes de ablación se ejecutan en procesos paralelos que se reparten
los núcleos físicos (`compute.workers`; variable `STOCKCAST_WORKERS`), con resultados idénticos a la ejecución
secuencial: la comparación de EE. UU. pasa de 63 s a 34 s y la ablación, de 104 s a 40 s. La GPU no aporta
ganancia a esta escala (véase `docs/ROADMAP.md`).

**Fundamentales y capitalización (SEC).** Requieren `SEC_USER_AGENT` (nombre y correo de contacto, exigido por la
SEC) en `~/.config/stockcast.env`.

**Control de calidad de la capitalización (`data/capitalization.py`, `data/sec.py`).** (1) Precios ajustados sólo
por splits y acciones de la SEC llevadas a la misma base mediante el historial de splits (sin esta corrección, Apple
aparece en 2010 con US$5.8 mil millones en lugar de ~US$190 mil millones). (2) Historia de CIK predecesores para
emisoras reorganizadas (Alphabet, Exxon, Disney, Medtronic, BlackRock, Cigna, Broadcom, Eaton, Apache). (3)
Descarte de reportes con error de escala frente a la mediana móvil de 13 reportes. (4) Una sola serie por emisora
(GOOG/GOOGL). (5) Promedio ponderado de acciones como respaldo cuando la portada sólo se reporta por clase (Meta,
Mastercard). (6) Vigencia máxima de 15 meses por reporte. Berkshire Hathaway y Visa carecen de datos utilizables en
la API gratuita y quedan excluidas. Validación: correlación de rangos liquidez–capitalización de 0.86 (2010–2026).

**CETES.** Requiere un token gratuito de Banxico
(<https://www.banxico.org.mx/SieAPIRest/service/v1/token>), almacenado fuera del repositorio en
`~/.config/stockcast.env` (`BANXICO_TOKEN=...`, permisos 600), que el servicio de systemd lee automáticamente.

## Estructura del repositorio

```
config/settings.yaml     mercados, horizontes, costos, criterio de evidencia e hiperparámetros
src/stockcast/
  data/                  descarga y caché: precios, BIS, FRED, Banxico, SEC, noticias, fundamentales, universos;
                         capitalization.py: capitalización punto en el tiempo con control de calidad
  features.py            construcción del panel fecha × emisora
  models/                caminata aleatoria, momentum, Ridge, LightGBM cuantil, ensamble, LambdaRank (E15)
  evaluation.py          walk-forward, carteras (banda de no operación), permutación, selección anidada, Deflated Sharpe
  compare.py · gate.py   comparación de especificaciones y criterio de evidencia
  experiments.py         registro de experimentos y evaluación por etapas
  ablation.py            contribución marginal por familia de variables (descriptiva)
  research.py            experimentos sobre pronósticos fuera de muestra (E8–E10, E13–E15)
  diagnostics.py         diagnóstico de la señal (D1–D7): factores, bootstrap, SPA, Romano-Wolf, PBO, CPCV
  pipeline.py            reestimación y pronóstico
  parallel.py            ejecución paralela de tareas independientes
  signals.py · tracking.py   señales, órdenes y seguimiento en tiempo real
app/                     panel en Streamlit y textos metodológicos
scripts/                 ejecución diaria (systemd)
deploy/                  marco de despliegue en la nube (inactivo) y alternativa con cron
docs/                    registro de experimentos, resultados, variables, literatura, hoja de ruta y presentación
legacy/                  versión LSTM original (referencia histórica)
tests/                   pruebas sin red (pytest)
```

Los datos (`data/`), modelos y resultados (`artifacts/`) y bitácoras (`logs/`) se generan localmente y no se versionan.

## Documentación complementaria

| Documento | Contenido |
|---|---|
| [`docs/PREREGISTRO.md`](docs/PREREGISTRO.md) | Registro de experimentos (E1–E16), diagnósticos (D1–D7) y decisiones |
| [`docs/RESULTS.md`](docs/RESULTS.md) | Resultados por mercado, horizonte y especificación |
| [`docs/presentacion/`](docs/presentacion/README.md) | Fuente de la presentación del proyecto |
| [`docs/VARIABLES.md`](docs/VARIABLES.md) | Diccionario de variables |
| [`docs/PAPERS.md`](docs/PAPERS.md) | Fundamento bibliográfico por tema y bibliografía completa |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Opciones de despliegue y trabajo futuro |
| [`docs/ESTILO.md`](docs/ESTILO.md) | Guía de redacción y terminología |
| [`deploy/README.md`](deploy/README.md) | Archivos de despliegue (inactivos) |
| [`legacy/README.md`](legacy/README.md) | Versión original con LSTM y motivo de su retiro |

**Autoría.** Ignacio David Vázquez Pérez.
