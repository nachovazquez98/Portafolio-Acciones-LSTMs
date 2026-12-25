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
| Bailey y López de Prado (2014) | El Sharpe de la mejor de N simulaciones históricas crece mecánicamente con N. | Deflated Sharpe Ratio; la evidencia fuerte exige un valor ≥ 95%, fijado antes de observar resultados (`evaluation.deflated_sharpe`). |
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

## 10. Asignación entre clases de activo e instrumentos comprables desde México

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| Brinson, Hood y Beebower (1986); Ibbotson y Kaplan (2000) | La política de asignación entre clases explica la mayor parte de la variación del rendimiento de una cartera. | Cartera única en pesos con presupuesto de riesgo por clase (E20) y módulo de rebalanceo. |
| DeMiguel, Garlappi y Uppal (2009) | La cartera 1/N es difícil de superar fuera de muestra. | 1/N como referencia exigente en E18–E20. Resultado propio: la inclinación del modelo no la supera. |
| Maillard, Roncalli y Teïletche (2010); Asness, Frazzini y Pedersen (2012) | La paridad de riesgo iguala la contribución al riesgo; sin apalancamiento se concentra en bonos. | Paridad de riesgo como cartera base. Resultado propio: en 2019–2026 su Sharpe en dólares fue de 0.03 a 0.11, por el alza de tasas de 2022. |
| Faber (2007); Moskowitz, Ooi y Pedersen (2012) | La regla de tendencia reduce las caídas. | Cartera de tendencia. Resultado propio: la menor caída máxima en dólares (−8.0%) y en la cartera única (−2.9%). E36a: regla de tendencia de 10 meses en la inversión por metas; mejora el cuantil 5% antes de 2015 y lo empeora desde 2015 en todos los plazos desde 3 meses (PREREGISTRO §43–§44). |
| Bernanke y Kuttner (2005); Koijen, Moskowitz, Pedersen y Vrugt (2018) | Las acciones responden a la política monetaria propia; el diferencial de tasas (carry) predice rendimientos entre países. | Familia «área propia» en E17. Resultado propio: la de mayor aporte en la ablación, sin rentabilidad neta. |
| Asness, Moskowitz y Pedersen (2013); Bhojraj y Swaminathan (2006) | Momentum y valor en índices de países. | Universo de 39 ETF de países listados en el SIC. |
| Donohue y Yip (2003); Masters (2003) | Las bandas de tolerancia reducen costos de rebalanceo sin alejar la cartera de su objetivo. | Banda de 2 puntos porcentuales por activo en el rebalanceo. |
| Evans y Archer (1968); Statman (1987) | La reducción del riesgo por diversificación decrece rápidamente con el número de activos. | E25: número de instrumentos por clase (k = 1, 2, 3) frente a la cartera completa. |
| Campbell, Lettau, Malkiel y Xu (2001); Goetzmann y Kumar (2008) | Una emisora individual conserva riesgo idiosincrásico elevado; los inversionistas individuales diversifican de menos. | E26: prioridad estricta del ETF amplio (NAFTRAC, MEXTRAC, FIBRATC14) sobre emisoras individuales en la cartera simplificada. |
| Amihud (2002) | La iliquidez se mide con el monto operado y encarece la operación. | E25: liquidez en México (monto operado en la BMV o el SIC) como criterio de selección dentro de cada clase. |
| Politis y Romano (1994) | El remuestreo estacionario por bloques conserva la dependencia temporal de las series. | E25: intervalos de la diferencia de rendimiento entre carteras. |
| Schuirmann (1987) | La equivalencia se demuestra con dos pruebas unilaterales frente a un margen fijado de antemano. | E25: criterio de equivalencia de la cartera simplificada (margen de −1 punto anual). |
| Hoffstein, Faber y Braun (2020) | Dos estrategias idénticas que sólo difieren en la fecha de rebalanceo pueden divergir más de 1 punto anual («azar del calendario de rebalanceo»). | E25: sensibilidad con las 21 fases de la rejilla mensual (la cartera completa de igual peso rinde de 7.3% a 9.6% anual según la fase). |
| Elton y Gruber (1977); Domian, Louton y Racine (2007) | El riesgo de una cartera de igual peso decrece con el número de activos hacia la covarianza media; con emisoras individuales se requieren muchas más que con vehículos amplios. | E28: número dinámico de instrumentos por clase (error de seguimiento ex ante ≤ 5% frente a la clase completa). Resultado propio: 24.9 instrumentos en promedio, de 1 en CETES a 6 en ETF de países, con equivalencia demostrada. |
| Elton, Gruber, Comer y Li (2002) | Un ETF rinde menos que su índice por comisión, retraso en la reinversión de dividendos y costo de réplica. | E27: entre ETF del mismo índice, costo neto medido como diferencia de rendimiento en pesos. Resultado propio: con 6 observaciones, el costo pasado no anticipa el siguiente año. |
| Lewis et al. (2020); Robertson y Zaragoza (2009) | La generación aumentada con recuperación responde con documentos recuperados y reduce las afirmaciones sin respaldo; BM25 ordena los documentos por afinidad de términos. | Asistente de preguntas (A1): fragmentos de la documentación recuperados con BM25 y respuesta citada con un modelo local. Resultado propio: 83% de respuestas correctas y 83% con cita correcta. |
| Brunnermeier, Nagel y Pedersen (2008) | Las monedas con tasas de interés altas se deprecian de forma abrupta cuando aumenta la aversión al riesgo («riesgo de caída» del carry). | E34: dólar sin rendimiento como candidato para la inversión por metas, con diferencial cambiario e ISR sobre la ganancia cambiaria (PREREGISTRO §39). Resultado propio: correlación mensual de −0.48 entre el FIX y NAFTRAC, pero variación real del dólar de −1.7% anual (2004–2026); fuera de muestra, los dólares empeoran el cuantil 5% y no se adoptan (§40). |
| Baur y Lucey (2010) | El oro funciona como refugio en los días de caídas extremas de las acciones, no de forma permanente. | E35: oro y plata como candidatos de la inversión por metas (PREREGISTRO §41). Resultado propio: el oro mejora el cuantil 5% con toda la muestra a 18, 24 y 60 meses, pero no con su rendimiento real ajustado a cero (§42). |
| Erb y Harvey (2013) | El rendimiento real del oro a largo plazo es bajo y un precio real alto anticipa rendimientos menores. | E35: condición de adopción con el rendimiento real del oro ajustado a cero (§41). |
| Politis y Romano (1992) | El remuestreo circular por bloques conserva la dependencia temporal de series estacionarias. | E35: valor p de la mejora del cuantil 5% con ventanas traslapadas (§41). |
| Cheng y Madhavan (2009) | Los ETF apalancados e inversos reajustan su exposición cada día; a plazos mayores, su rendimiento difiere del múltiplo del índice y se deteriora con la volatilidad. | E36: ETF inversos (SH, PSQ, DOG) como candidatos de protección (PREREGISTRO §43). Resultado propio: real anual en pesos de −11.4% a −17.4% de 2006 a 2026; no forman parte de la elección en ningún plazo (§44). |
| Holm (1979) | Corrección secuencial de valores p para pruebas múltiples. | E18–E25: familias de pruebas por mercado y experimento. |

**Disponibilidad.** Sólo se analizan instrumentos comprables desde México: deuda gubernamental (Cetesdirecto), BMV
(acciones, FIBRAs, NAFTRAC) y ETF del SIC. De 57 ETF candidatos, 55 cotizan en el SIC; DBC y NORW se retiraron y GCC
sustituyó a DBC. Corrección del 1 de diciembre de 2026: GCC tampoco está listado en el SIC (la clave «GCC» de la BMV es
Grupo Cementos de Chihuahua); se sustituye por COMT en todo el proyecto (multiactivo, cartera única y cartera total; PREREGISTRO §15 y §16). Yahoo
Finance no publica CETES, Bonos M, Udibonos ni los TRACs de deuda; se reconstruyen con las tasas de subasta de Banxico.

## 11. Implementación: retraso de ejecución, venta en corto y costos de plataforma

| Cita | Hallazgo | Decisión de diseño |
|---|---|---|
| Perold (1988) | La diferencia entre la cartera en papel y la ejecutada es un costo real de implementación. | Variable dependiente con un día de retraso de ejecución. |
| Jegadeesh (1990); Lehmann (1990); Lo y MacKinlay (1990) | La reversión de muy corto plazo se asocia en parte con rebote de precios y negociación asíncrona. | Resultado propio (D8): la señal semanal de México se degrada con el retraso; la de ETF, no. |
| Miller (1977); Israel y Moskowitz (2013) | Las restricciones a la venta en corto limitan la parte aprovechable de una anomalía al lado largo. | Criterio de evidencia sólo de compra en los mercados operados desde México. |
| De Bondt y Thaler (1985); Jegadeesh y Titman (1993) | Momentum de 3 a 12 meses y reversión a 3–5 años. | Plazos de 3 a 24 meses y combinación de plazos (E23). |

## 12. Líneas no implementadas

| Línea | Motivo |
|---|---|
| Sorpresas de política monetaria (Kuttner, 2001) | Requieren datos de futuros de fondos federales, no disponibles gratuitamente. |
| *Pre-FOMC drift* (Lucca y Moench, 2015) | No existe una fuente gratuita estable del calendario de reuniones. |
| Modelos fundacionales de series de tiempo | Ganancias marginales según Noguer i Alonso y Pereira Franklin (2026). |

## Bibliografía

- Amihud, Y. (2002). Illiquidity and stock returns: Cross-section and time-series effects. *Journal of Financial Markets, 5*(1), 31–56.
- Ang, A., Hodrick, R. J., Xing, Y. y Zhang, X. (2006). The cross-section of volatility and expected returns. *Journal of Finance, 61*(1), 259–299.
- Araci, D. (2019). FinBERT: Financial sentiment analysis with pre-trained language models. arXiv:1908.10063.
- Asness, C. S., Frazzini, A. y Pedersen, L. H. (2012). Leverage aversion and risk parity. *Financial Analysts Journal, 68*(1), 47–59.
- Asness, C. S., Moskowitz, T. J. y Pedersen, L. H. (2013). Value and momentum everywhere. *Journal of Finance, 68*(3), 929–985.
- Avramov, D., Cheng, S. y Metzker, L. (2023). Machine learning vs. economic restrictions: Evidence from stock return predictability. *Management Science, 69*(5), 2587–2619.
- Bailey, D. H. y López de Prado, M. (2014). The deflated Sharpe ratio: Correcting for selection bias, backtest overfitting, and non-normality. *Journal of Portfolio Management, 40*(5), 94–107.
- Bailey, D. H., Borwein, J. M., López de Prado, M. y Zhu, Q. J. (2017). The probability of backtest overfitting. *Journal of Computational Finance, 20*(4), 39–69.
- Baker, S. R., Bloom, N. y Davis, S. J. (2016). Measuring economic policy uncertainty. *Quarterly Journal of Economics, 131*(4), 1593–1636.
- Bernanke, B. S. y Kuttner, K. N. (2005). What explains the stock market’s reaction to Federal Reserve policy? *Journal of Finance, 60*(3), 1221–1257.
- Bhojraj, S. y Swaminathan, B. (2006). Macromomentum: Returns predictability in international equity indices. *Journal of Business, 79*(1), 429–451.
- Brinson, G. P., Hood, L. R. y Beebower, G. L. (1986). Determinants of portfolio performance. *Financial Analysts Journal, 42*(4), 39–44.
- Brown, S. J., Goetzmann, W., Ibbotson, R. G. y Ross, S. A. (1992). Survivorship bias in performance studies. *Review of Financial Studies, 5*(4), 553–580.
- Campbell, J. Y., Lettau, M., Malkiel, B. G. y Xu, Y. (2001). Have individual stocks become more volatile? An empirical exploration of idiosyncratic risk. *Journal of Finance, 56*(1), 1–43.
- Campbell, J. Y. y Shiller, R. J. (1991). Yield spreads and interest rate movements: A bird’s eye view. *Review of Economic Studies, 58*(3), 495–514.
- Cochrane, J. H. y Piazzesi, M. (2005). Bond risk premia. *American Economic Review, 95*(1), 138–160.
- De Bondt, W. F. M. y Thaler, R. (1985). Does the stock market overreact? *Journal of Finance, 40*(3), 793–805.
- DeMiguel, V., Garlappi, L. y Uppal, R. (2009). Optimal versus naive diversification: How inefficient is the 1/N portfolio strategy? *Review of Financial Studies, 22*(5), 1915–1953.
- Diebold, F. X. y Li, C. (2006). Forecasting the term structure of government bond yields. *Journal of Econometrics, 130*(2), 337–364.
- Domian, D. L., Louton, D. A. y Racine, M. D. (2007). Diversification in portfolios of individual stocks: 100 stocks are not enough. *Financial Review, 42*(4), 557–570.
- Donohue, C. y Yip, K. (2003). Optimal portfolio rebalancing with transaction costs. *Journal of Portfolio Management, 29*(4), 49–63.
- Duffee, G. R. (2002). Term premia and interest rate forecasts in affine models. *Journal of Finance, 57*(1), 405–443.
- Elton, E. J. y Gruber, M. J. (1977). Risk reduction and portfolio size: An analytical solution. *Journal of Business, 50*(4), 415–437.
- Elton, E. J., Gruber, M. J., Comer, G. y Li, K. (2002). Spiders: Where are the bugs? *Journal of Business, 75*(3), 453–472.
- Estrella, A. y Mishkin, F. S. (1998). Predicting U.S. recessions: Financial variables as leading indicators. *Review of Economics and Statistics, 80*(1), 45–61.
- Evans, J. L. y Archer, S. H. (1968). Diversification and the reduction of dispersion: An empirical analysis. *Journal of Finance, 23*(5), 761–767.
- Faber, M. T. (2007). A quantitative approach to tactical asset allocation. *Journal of Wealth Management, 9*(4), 69–79.
- Fama, E. F. y Bliss, R. R. (1987). The information in long-maturity forward rates. *American Economic Review, 77*(4), 680–692.
- Frazzini, A. y Pedersen, L. H. (2014). Betting against beta. *Journal of Financial Economics, 111*(1), 1–25.
- Gilchrist, S. y Zakrajšek, E. (2012). Credit spreads and business cycle fluctuations. *American Economic Review, 102*(4), 1692–1720.
- Goetzmann, W. N. y Kumar, A. (2008). Equity portfolio diversification. *Review of Finance, 12*(3), 433–463.
- Grinold, R. C. y Kahn, R. N. (2000). *Active portfolio management* (2.ª ed.). McGraw-Hill.
- Gu, S., Kelly, B. y Xiu, D. (2020). Empirical asset pricing via machine learning. *Review of Financial Studies, 33*(5), 2223–2273.
- Gürkaynak, R. S., Sack, B. y Swanson, E. T. (2005). Do actions speak louder than words? The response of asset prices to monetary policy actions and statements. *International Journal of Central Banking, 1*(1), 55–93.
- Hanson, S. G. y Stein, J. C. (2015). Monetary policy and long-term real rates. *Journal of Financial Economics, 115*(3), 429–448.
- Harvey, C. R., Liu, Y. y Zhu, H. (2016). … and the cross-section of expected returns. *Review of Financial Studies, 29*(1), 5–68.
- Hoerl, A. E. y Kennard, R. W. (1970). Ridge regression: Biased estimation for nonorthogonal problems. *Technometrics, 12*(1), 55–67.
- Hoffstein, C., Faber, N. y Braun, S. (2020). Rebalance timing luck: The (dumb) luck of smart beta. *SSRN Working Paper* 3673910. https://doi.org/10.2139/ssrn.3673910
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics, 6*(2), 65–70.
- Hutto, C. J. y Gilbert, E. (2014). VADER: A parsimonious rule-based model for sentiment analysis of social media text. *Proceedings of the International AAAI Conference on Web and Social Media, 8*(1), 216–225.
- Ibbotson, R. G. y Kaplan, P. D. (2000). Does asset allocation policy explain 40, 90, or 100 percent of performance? *Financial Analysts Journal, 56*(1), 26–33.
- Israel, R. y Moskowitz, T. J. (2013). The role of shorting, firm size, and time on market anomalies. *Journal of Financial Economics, 108*(2), 275–301.
- Jegadeesh, N. (1990). Evidence of predictable behavior of security returns. *Journal of Finance, 45*(3), 881–898.
- Jegadeesh, N. y Titman, S. (1993). Returns to buying winners and selling losers: Implications for stock market efficiency. *Journal of Finance, 48*(1), 65–91.
- Jiménez-Preciado, A. L., Cruz-Aké, S. y Gurrola Ríos, C. (2019). Huelum Trading System: A low-frequency algorithm proposal. *Revista Mexicana de Economía y Finanzas, 14*(4), 651–669.
- Jiménez-Preciado, A. L., Cruz-Aké, S. y Santillán-Salgado, R. J. (2021). Trading strategies for exchange traded funds: An application of technical analysis. *Panorama Económico, 17*(34), 81–102.
- Jiménez-Preciado, A. L., Durán-Saldivar, M. A., Cruz-Aké, S. et al. (2025). Hawkish or dovish? That is the question: Agentic retrieval of FED monetary policy report. *Mathematics, 13*(20), 3255.
- Jiménez-Preciado, A. L., Venegas-Martínez, F. y Ramírez-García, A. (2022). Stock portfolio optimization with competitive advantages (moat): A machine learning approach. *Mathematics, 10*(23), 4449.
- Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q. y Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. *Advances in Neural Information Processing Systems, 30*.
- Koenker, R. y Bassett, G. (1978). Regression quantiles. *Econometrica, 46*(1), 33–50.
- Koijen, R. S. J., Moskowitz, T. J., Pedersen, L. H. y Vrugt, E. B. (2018). Carry. *Journal of Financial Economics, 127*(2), 197–225.
- Kuttner, K. N. (2001). Monetary policy surprises and interest rates: Evidence from the Fed funds futures market. *Journal of Monetary Economics, 47*(3), 523–544.
- Lehmann, B. N. (1990). Fads, martingales, and market efficiency. *Quarterly Journal of Economics, 105*(1), 1–28.
- Lesmond, D. A. (2005). Liquidity of emerging markets. *Journal of Financial Economics, 77*(2), 411–452.
- Litterman, R. y Scheinkman, J. (1991). Common factors affecting bond returns. *Journal of Fixed Income, 1*(1), 54–61.
- Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S. y Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems, 33*, 9459–9474.
- Lo, A. W. y MacKinlay, A. C. (1990). When are contrarian profits due to stock market overreaction? *Review of Financial Studies, 3*(2), 175–205.
- López de Prado, M. (2018). *Advances in financial machine learning*. Wiley.
- Lucca, D. O. y Moench, E. (2015). The pre-FOMC announcement drift. *Journal of Finance, 70*(1), 329–371.
- Ludvigson, S. C. y Ng, S. (2009). Macro factors in bond risk premia. *Review of Financial Studies, 22*(12), 5027–5067.
- Maillard, S., Roncalli, T. y Teïletche, J. (2010). The properties of equally weighted risk contribution portfolios. *Journal of Portfolio Management, 36*(4), 60–70.
- Martínez Ledesma, M. U., Jiménez Preciado, A. L. y Venegas Martínez, F. (2022). Propuesta de mapa térmico del sistema financiero mexicano con alertas tempranas de inestabilidad. *Análisis Económico, 37*(94), 125–142.
- Masters, S. J. (2003). Rebalancing. *Journal of Portfolio Management, 29*(3), 52–57.
- McLean, R. D. y Pontiff, J. (2016). Does academic research destroy stock return predictability? *Journal of Finance, 71*(1), 5–32.
- Miller, E. M. (1977). Risk, uncertainty, and divergence of opinion. *Journal of Finance, 32*(4), 1151–1168.
- Moskowitz, T. J. y Grinblatt, M. (1999). Do industries explain momentum? *Journal of Finance, 54*(4), 1249–1290.
- Moskowitz, T. J., Ooi, Y. H. y Pedersen, L. H. (2012). Time series momentum. *Journal of Financial Economics, 104*(2), 228–250.
- Noguer i Alonso, M. y Pereira Franklin, J. (2026). Pretrained time-series foundation models for financial return forecasting. arXiv:2606.27100.
- Novy-Marx, R. y Velikov, M. (2016). A taxonomy of anomalies and their trading costs. *Review of Financial Studies, 29*(1), 104–147.
- Page, E. S. (1954). Continuous inspection schemes. *Biometrika, 41*(1/2), 100–115.
- Perold, A. F. (1988). The implementation shortfall: Paper versus reality. *Journal of Portfolio Management, 14*(3), 4–9.
- Politis, D. N. y Romano, J. P. (1994). The stationary bootstrap. *Journal of the American Statistical Association, 89*(428), 1303–1313.
- Robertson, S. y Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval, 3*(4), 333–389.
- Romano, Y., Patterson, E. y Candès, E. (2019). Conformalized quantile regression. *Advances in Neural Information Processing Systems, 32*.
- Santillán Salgado, R. J., Gurrola Ríos, C., Jiménez Preciado, A. L. et al. (2018). La dependencia del Índice de Precios y Cotizaciones de la Bolsa Mexicana de Valores (IPC) con respecto a los principales índices bursátiles latinoamericanos. *Contaduría y Administración, 63*(4).
- Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics, 15*(6), 657–680.
- Statman, M. (1987). How many stocks make a diversified portfolio? *Journal of Financial and Quantitative Analysis, 22*(3), 353–363.
- Timmermann, A. (2006). Forecast combinations. En G. Elliott, C. W. J. Granger y A. Timmermann (Eds.), *Handbook of Economic Forecasting* (Vol. 1, pp. 135–196). Elsevier.
- Venegas Martínez, F. y Jiménez-Preciado, A. L. (2025). Clustering a sample of major and emerging economies regarding their economic policy uncertainty. *EconoQuantum, 22*(1), 57–76.
- Welch, I. y Goyal, A. (2008). A comprehensive look at the empirical performance of equity premium prediction. *Review of Financial Studies, 21*(4), 1455–1508.
- Zeng, A., Chen, M., Zhang, L. y Xu, Q. (2023). Are transformers effective for time series forecasting? *Proceedings of the AAAI Conference on Artificial Intelligence, 37*(9), 11121–11128.
- Zúñiga-Cedillo, S. Y., Jiménez-Preciado, A. L., Cruz-Aké, S. et al. (2025). Behavioral economics and stock market sentiments in investment decisions in Mexico: Web scraping, natural language processing, and Pearson correlation of scores. *International Journal of Economics and Financial Issues, 15*(2), 344–354.
