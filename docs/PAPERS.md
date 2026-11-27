# Fundamento bibliográfico

Revisión de literatura (noviembre de 2026). Cada sección agrupa las referencias por tema e indica el hallazgo
pertinente y la decisión de diseño que se deriva de él, con el módulo en que se implementa. Las referencias completas
figuran en la [bibliografía](#bibliografía).

## 1. Especificación del modelo

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| Gu, Kelly y Xiu (2020) | Los árboles de decisión y las redes neuronales dominan en la predicción de retornos de corte transversal; la mejora proviene de interacciones no lineales entre momentum, liquidez y volatilidad. | Modelo de **panel agrupado** con LightGBM, una estimación por mercado y horizonte (`models/gbm.py`, `features.py`). |
| Ke et al. (2017) | Algoritmo de *gradient boosting* eficiente en memoria y tiempo. | LightGBM como especificación no lineal. |
| Koenker y Bassett (1978) | Regresión cuantil. | Estimación de los cuantiles p10, p50 y p90 del retorno. |
| Hoerl y Kennard (1970) | Regularización de la regresión lineal ante colinealidad. | Regresión Ridge como especificación lineal (`models/linear.py`). |
| Timmermann (2006) | La combinación de pronósticos reduce la varianza del error. | Especificación `ensemble` (promedio de LightGBM y Ridge). |
| Zeng et al. (2023) | Un modelo lineal supera a arquitecturas Transformer; la ventaja reside en el pronóstico directo multihorizonte. | Pronóstico **directo** por horizonte en lugar del recursivo de la versión original. |
| Noguer i Alonso y Pereira Franklin (2026) | Los modelos fundacionales de series de tiempo superan a la caminata aleatoria en pocos casos y por márgenes reducidos. | No se incorporan; toda especificación se contrasta con la caminata aleatoria. |
| Romano, Patterson y Candès (2019) | Intervalos con cobertura garantizada a partir de residuos fuera de muestra. | Calibración conformal del intervalo p10–p90 (`evaluation.conformal_scale`). |

La réplica de la especificación original (LSTM por emisora) con el protocolo vigente no superó a LightGBM ni a Ridge
y se retiró del sistema ([`legacy/RESULTS_LSTM.md`](../legacy/RESULTS_LSTM.md)).

## 2. Validación, sobreajuste y pruebas múltiples

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| López de Prado (2018) | La validación cruzada convencional filtra información en series financieras. | Walk-forward con purga del horizonte (`evaluation.walk_forward_splits`). |
| Harvey, Liu y Zhu (2016) | Al evaluar numerosas variables o estrategias, la mayoría de los hallazgos con p < 0.05 son falsos positivos. | Se contabilizan las especificaciones evaluadas en cada mercado. |
| Bailey y López de Prado (2014) | El Sharpe del mejor de N backtests crece mecánicamente con N. | Deflated Sharpe Ratio; la evidencia fuerte exige un valor ≥ 95%, fijado antes de observar resultados (`evaluation.deflated_sharpe`). |
| Bailey et al. (2017) | Seleccionar la mejor especificación dentro de muestra sesga al alza el desempeño fuera de muestra. | Selección anidada: la especificación de cada bloque se elige sólo con bloques anteriores (`evaluation.nested_selection`). |
| Welch y Goyal (2008) | La prima de mercado agregada es prácticamente impredecible fuera de muestra. | El objeto de estimación es el orden relativo, no la dirección del mercado. |
| McLean y Pontiff (2016) | La rentabilidad de las anomalías disminuye tras su publicación. | Seguimiento en tiempo real de los pronósticos emitidos (`tracking.py`). |
| Brown et al. (1992) | Los universos definidos con supervivientes sobrestiman el desempeño. | Universos punto en el tiempo y experimento E1, que contrasta las 12 emisoras originales con las 12 de mayor liquidez en cada fecha. |
| Grinold y Kahn (2000) | Ley fundamental de la gestión activa: IR ≈ IC × √amplitud. | Experimento E2 (amplitud del universo, N ∈ {12, 25, 50, 100}) y cálculo de potencia del seguimiento en tiempo real. |
| Page (1954) | Gráfica CUSUM para detectar cambios sostenidos en la media de un proceso. | Prueba de ruptura del IC realizado en fechas no traslapadas (`tracking.break_test`). |

**Decisión metodológica.** Entre el S&P 100 (composición actual) y un universo dinámico por liquidez se eligió el
segundo **antes de observar su resultado**, para no seleccionar universos por desempeño.

## 3. Señales de corte transversal

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| Jegadeesh y Titman (1993) | Persistencia de rendimientos relativos a 3–12 meses. | Momentum a 21, 63 y 126 días y momentum relativo al universo; carteras traslapadas en la evaluación. |
| Lehmann (1990) | Reversión de rendimientos a una semana. | Retornos a 1 y 5 días. |
| Ang et al. (2006); Frazzini y Pedersen (2014) | Las emisoras de menor volatilidad obtienen rendimientos ajustados por riesgo superiores. | Volatilidad a 5, 21 y 63 días y ATR. |
| Moskowitz y Grinblatt (1999) | Una parte del momentum individual es momentum sectorial. | Mercado de ETFs sectoriales como control sin sesgo de supervivencia (resultado: descartado, Sharpe 0.27). |

## 4. Costos de transacción, liquidez y frecuencia de rebalanceo

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| Novy-Marx y Velikov (2016) | Los costos eliminan la rentabilidad de las anomalías de alta rotación; deben aplicarse sobre la rotación efectiva. | Costos sobre la rotación neta; eliminación del horizonte de 1 día (Sharpe negativo en seis mercados). |
| Lesmond (2005) | Los costos efectivos en mercados emergentes son sustancialmente mayores. | 25 pb por operación en la BMV. |
| Avramov, Cheng y Metzker (2023) | Las ganancias del aprendizaje automático se concentran en emisoras ilíquidas, difíciles de arbitrar. | Filtro de liquidez punto en el tiempo (≥ 20 M MXN diarios en México) y universo dinámico de EE. UU. por volumen (resultado: descartado). |
| Jiménez-Preciado, Cruz-Aké y Gurrola Ríos (2019); Jiménez-Preciado, Cruz-Aké y Santillán-Salgado (2021) | Los sistemas de baja frecuencia y las reglas técnicas sobre ETFs reducen la rotación sin pérdida sustancial de rendimiento. | Formación semanal de carteras en lugar de rebalanceo diario. |

## 5. Política monetaria

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| Bernanke y Kuttner (2005) | Las sorpresas de política monetaria afectan a los mercados accionarios. | Variación a 30 y 90 días de las tasas de ~40 bancos centrales (BIS) e indicador de difusión global (`data/central_banks.py`). |
| Lucca y Moench (2015) | Una fracción sustancial del exceso de retorno del S&P 500 se concentra antes de los anuncios del FOMC. | Variables del ciclo de la Reserva Federal (`cb_US_chg30`, `cb_US_chg90`). |
| Gürkaynak, Sack y Swanson (2005) | El rendimiento a 2 años resume la trayectoria esperada de la política monetaria. | Variación del rendimiento del Tesoro a 2 años (DGS2). |
| Hanson y Stein (2015) | La política monetaria afecta las tasas reales de largo plazo mediante la prima por plazo. | Tasa real a 10 años (DFII10). |
| Jiménez-Preciado, Durán-Saldivar, Cruz-Aké et al. (2025) | Medición de la postura *hawkish/dovish* de la Reserva Federal mediante procesamiento de lenguaje natural. | Se evaluó una versión léxica sobre comunicados del FOMC y se retiró: los ~12 comunicados disponibles no permiten estimar su contribución. |

**Resultado de la ablación.** Con 8 años de historia, la política monetaria era la familia de mayor contribución en
EE. UU.; con 26 años su contribución es marginal en EE. UU. (ΔSharpe +0.09) y moderada en México (+0.10).

## 6. Estrés financiero e incertidumbre

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| Martínez Ledesma, Jiménez Preciado y Venegas Martínez (2022) | Un mapa térmico de indicadores financieros anticipa episodios de inestabilidad en México. | Familia de indicadores de estrés financiero (`data/fred.py`). |
| Gilchrist y Zakrajšek (2012) | Los diferenciales de crédito anticipan el ciclo económico. | Diferencial corporativo Baa − Tesoro a 10 años (BAA10Y), con historia desde 1986. |
| Estrella y Mishkin (1998) | La pendiente de la curva anticipa recesiones. | Pendiente 10 años − 2 años (T10Y2Y). |
| Baker, Bloom y Davis (2016) | Medición de la incertidumbre de política económica a partir de la prensa. | Índice EPU de EE. UU. (USEPUINDXD). |
| Venegas Martínez y Jiménez-Preciado (2025) | La incertidumbre de política económica permite agrupar economías avanzadas y emergentes en regímenes comunes. | Fundamento para el uso del índice EPU como variable de régimen. |

## 7. Mercado mexicano

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| Santillán Salgado et al. (2018) | El IPC depende de los principales índices bursátiles latinoamericanos. | Bovespa (`^BVSP`) y ETF de México (`EWW`) como variables del mercado mexicano. |
| Jiménez-Preciado, Venegas-Martínez y Ramírez-García (2022) | Los cocientes deuda de largo plazo / utilidad neta y depreciación / utilidad bruta identifican ventajas competitivas duraderas. | Indicadores de ventaja competitiva en la ficha de cada emisora, como información contextual (`data/fundamentals.py`). |

## 8. Sentimiento de prensa

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| Hutto y Gilbert (2014) | Clasificador léxico de sentimiento de bajo costo computacional. | VADER como medida por defecto (`data/news.py`). |
| Araci (2019) | Modelo de lenguaje especializado en textos financieros. | FinBERT como alternativa opcional (`news.sentiment: finbert`). |
| Zúñiga-Cedillo, Jiménez-Preciado, Cruz-Aké et al. (2025) | El sentimiento de prensa se correlaciona con las decisiones de inversión en México. | Titulares en español para emisoras de la BMV (Google News, `hl=es-419`). |

Las fuentes gratuitas sólo ofrecen titulares recientes; se construye un histórico propio y el sentimiento se
incorporará como variable explicativa al cubrir 250 días distintos.

## 9. Renta fija

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| Fama y Bliss (1987); Campbell y Shiller (1991) | La pendiente de la curva anticipa la prima por plazo. | Pendiente 10 años − 3 meses. |
| Cochrane y Piazzesi (2005) | Una combinación de tasas *forward* predice el exceso de retorno de los bonos. | Curva completa del Tesoro (3 meses a 30 años). |
| Litterman y Scheinkman (1991) | Nivel, pendiente y curvatura explican la mayor parte del movimiento de la curva. | Curvatura (2 × 5 años − 1 año − 30 años). |
| Ludvigson y Ng (2009) | Factores macroeconómicos predicen las primas de los bonos. | Inflación implícita a 10 años, índices MOVE y VIX, dólar. |
| Moskowitz, Ooi y Pedersen (2012) | Momentum de serie de tiempo en bonos a 1–12 meses. | Momentum de cada ETF de renta fija. |
| Duffee (2002); Diebold y Li (2006) | La dirección de las tasas es difícil de predecir fuera de muestra. | Resultado propio: la curva de EE. UU. se descartó en la prueba preliminar (IC negativo tras el cambio de régimen de 2022). |

**CETES.** Con datos de Banxico, el ordenamiento de plazos es significativo (IC 0.25 con momentum de tasas a 1 mes),
pero la elección del plazo rinde ≈ +0.4 puntos porcentuales anuales sobre una escalera equiponderada y supone la venta
antes del vencimiento; se descarta como estrategia.

## 10. Líneas no implementadas

| Línea | Motivo |
|---|---|
| Sorpresas de política monetaria (Kuttner, 2001) | Requieren datos de futuros de fondos federales, no disponibles gratuitamente. |
| *Pre-FOMC drift* (Lucca y Moench, 2015) | No existe una fuente gratuita estable del calendario de reuniones. |
| Modelos fundacionales de series de tiempo | Ganancias marginales según Noguer i Alonso y Pereira Franklin (2026). |

## Bibliografía

- Ang, A., Hodrick, R. J., Xing, Y. y Zhang, X. (2006). The cross-section of volatility and expected returns. *Journal of Finance, 61*(1), 259–299.
- Araci, D. (2019). FinBERT: Financial sentiment analysis with pre-trained language models. arXiv:1908.10063.
- Avramov, D., Cheng, S. y Metzker, L. (2023). Machine learning vs. economic restrictions: Evidence from stock return predictability. *Management Science, 69*(5), 2587–2619.
- Bailey, D. H. y López de Prado, M. (2014). The deflated Sharpe ratio: Correcting for selection bias, backtest overfitting, and non-normality. *Journal of Portfolio Management, 40*(5), 94–107.
- Bailey, D. H., Borwein, J. M., López de Prado, M. y Zhu, Q. J. (2017). The probability of backtest overfitting. *Journal of Computational Finance, 20*(4), 39–69.
- Baker, S. R., Bloom, N. y Davis, S. J. (2016). Measuring economic policy uncertainty. *Quarterly Journal of Economics, 131*(4), 1593–1636.
- Bernanke, B. S. y Kuttner, K. N. (2005). What explains the stock market’s reaction to Federal Reserve policy? *Journal of Finance, 60*(3), 1221–1257.
- Brown, S. J., Goetzmann, W., Ibbotson, R. G. y Ross, S. A. (1992). Survivorship bias in performance studies. *Review of Financial Studies, 5*(4), 553–580.
- Campbell, J. Y. y Shiller, R. J. (1991). Yield spreads and interest rate movements: A bird’s eye view. *Review of Economic Studies, 58*(3), 495–514.
- Cochrane, J. H. y Piazzesi, M. (2005). Bond risk premia. *American Economic Review, 95*(1), 138–160.
- Diebold, F. X. y Li, C. (2006). Forecasting the term structure of government bond yields. *Journal of Econometrics, 130*(2), 337–364.
- Duffee, G. R. (2002). Term premia and interest rate forecasts in affine models. *Journal of Finance, 57*(1), 405–443.
- Estrella, A. y Mishkin, F. S. (1998). Predicting U.S. recessions: Financial variables as leading indicators. *Review of Economics and Statistics, 80*(1), 45–61.
- Fama, E. F. y Bliss, R. R. (1987). The information in long-maturity forward rates. *American Economic Review, 77*(4), 680–692.
- Frazzini, A. y Pedersen, L. H. (2014). Betting against beta. *Journal of Financial Economics, 111*(1), 1–25.
- Gilchrist, S. y Zakrajšek, E. (2012). Credit spreads and business cycle fluctuations. *American Economic Review, 102*(4), 1692–1720.
- Grinold, R. C. y Kahn, R. N. (2000). *Active portfolio management* (2.ª ed.). McGraw-Hill.
- Gu, S., Kelly, B. y Xiu, D. (2020). Empirical asset pricing via machine learning. *Review of Financial Studies, 33*(5), 2223–2273.
- Gürkaynak, R. S., Sack, B. y Swanson, E. T. (2005). Do actions speak louder than words? The response of asset prices to monetary policy actions and statements. *International Journal of Central Banking, 1*(1), 55–93.
- Hanson, S. G. y Stein, J. C. (2015). Monetary policy and long-term real rates. *Journal of Financial Economics, 115*(3), 429–448.
- Harvey, C. R., Liu, Y. y Zhu, H. (2016). … and the cross-section of expected returns. *Review of Financial Studies, 29*(1), 5–68.
- Hoerl, A. E. y Kennard, R. W. (1970). Ridge regression: Biased estimation for nonorthogonal problems. *Technometrics, 12*(1), 55–67.
- Hutto, C. J. y Gilbert, E. (2014). VADER: A parsimonious rule-based model for sentiment analysis of social media text. *Proceedings of the International AAAI Conference on Web and Social Media, 8*(1), 216–225.
- Jegadeesh, N. y Titman, S. (1993). Returns to buying winners and selling losers: Implications for stock market efficiency. *Journal of Finance, 48*(1), 65–91.
- Jiménez-Preciado, A. L., Cruz-Aké, S. y Gurrola Ríos, C. (2019). Huelum Trading System: A low-frequency algorithm proposal. *Revista Mexicana de Economía y Finanzas, 14*(4), 651–669.
- Jiménez-Preciado, A. L., Cruz-Aké, S. y Santillán-Salgado, R. J. (2021). Trading strategies for exchange traded funds: An application of technical analysis. *Panorama Económico, 17*(34), 81–102.
- Jiménez-Preciado, A. L., Durán-Saldivar, M. A., Cruz-Aké, S. et al. (2025). Hawkish or dovish? That is the question: Agentic retrieval of FED monetary policy report. *Mathematics, 13*(20), 3255.
- Jiménez-Preciado, A. L., Venegas-Martínez, F. y Ramírez-García, A. (2022). Stock portfolio optimization with competitive advantages (moat): A machine learning approach. *Mathematics, 10*(23), 4449.
- Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q. y Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. *Advances in Neural Information Processing Systems, 30*.
- Koenker, R. y Bassett, G. (1978). Regression quantiles. *Econometrica, 46*(1), 33–50.
- Kuttner, K. N. (2001). Monetary policy surprises and interest rates: Evidence from the Fed funds futures market. *Journal of Monetary Economics, 47*(3), 523–544.
- Lehmann, B. N. (1990). Fads, martingales, and market efficiency. *Quarterly Journal of Economics, 105*(1), 1–28.
- Lesmond, D. A. (2005). Liquidity of emerging markets. *Journal of Financial Economics, 77*(2), 411–452.
- Litterman, R. y Scheinkman, J. (1991). Common factors affecting bond returns. *Journal of Fixed Income, 1*(1), 54–61.
- López de Prado, M. (2018). *Advances in financial machine learning*. Wiley.
- Lucca, D. O. y Moench, E. (2015). The pre-FOMC announcement drift. *Journal of Finance, 70*(1), 329–371.
- Ludvigson, S. C. y Ng, S. (2009). Macro factors in bond risk premia. *Review of Financial Studies, 22*(12), 5027–5067.
- Martínez Ledesma, M. U., Jiménez Preciado, A. L. y Venegas Martínez, F. (2022). Propuesta de mapa térmico del sistema financiero mexicano con alertas tempranas de inestabilidad. *Análisis Económico, 37*(94), 125–142.
- McLean, R. D. y Pontiff, J. (2016). Does academic research destroy stock return predictability? *Journal of Finance, 71*(1), 5–32.
- Moskowitz, T. J. y Grinblatt, M. (1999). Do industries explain momentum? *Journal of Finance, 54*(4), 1249–1290.
- Moskowitz, T. J., Ooi, Y. H. y Pedersen, L. H. (2012). Time series momentum. *Journal of Financial Economics, 104*(2), 228–250.
- Noguer i Alonso, M. y Pereira Franklin, J. (2026). Pretrained time-series foundation models for financial return forecasting. arXiv:2606.27100.
- Novy-Marx, R. y Velikov, M. (2016). A taxonomy of anomalies and their trading costs. *Review of Financial Studies, 29*(1), 104–147.
- Page, E. S. (1954). Continuous inspection schemes. *Biometrika, 41*(1/2), 100–115.
- Romano, Y., Patterson, E. y Candès, E. (2019). Conformalized quantile regression. *Advances in Neural Information Processing Systems, 32*.
- Santillán Salgado, R. J., Gurrola Ríos, C., Jiménez Preciado, A. L. et al. (2018). La dependencia del Índice de Precios y Cotizaciones de la Bolsa Mexicana de Valores (IPC) con respecto a los principales índices bursátiles latinoamericanos. *Contaduría y Administración, 63*(4).
- Timmermann, A. (2006). Forecast combinations. En G. Elliott, C. W. J. Granger y A. Timmermann (Eds.), *Handbook of Economic Forecasting* (Vol. 1, pp. 135–196). Elsevier.
- Venegas Martínez, F. y Jiménez-Preciado, A. L. (2025). Clustering a sample of major and emerging economies regarding their economic policy uncertainty. *EconoQuantum, 22*(1), 57–76.
- Welch, I. y Goyal, A. (2008). A comprehensive look at the empirical performance of equity premium prediction. *Review of Financial Studies, 21*(4), 1455–1508.
- Zeng, A., Chen, M., Zhang, L. y Xu, Q. (2023). Are transformers effective for time series forecasting? *Proceedings of the AAAI Conference on Artificial Intelligence, 37*(9), 11121–11128.
- Zúñiga-Cedillo, S. Y., Jiménez-Preciado, A. L., Cruz-Aké, S. et al. (2025). Behavioral economics and stock market sentiments in investment decisions in Mexico: Web scraping, natural language processing, and Pearson correlation of scores. *International Journal of Economics and Financial Issues, 15*(2), 344–354.
