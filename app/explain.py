"""Textos metodológicos del panel, separados del código de la interfaz."""

INTRO = """
**stockcast** estima retornos esperados de corte transversal: en cada fecha ordena las emisoras de un mismo
mercado según su retorno esperado relativo en el horizonte seleccionado. El objeto de estimación no es el nivel
del precio ni la dirección del mercado, sino la **prima relativa** entre activos, explotable mediante una cartera
*long-short* (largo en el quintil superior, corto en el inferior) neutral al mercado.
"""

HOW_TO_READ_SIGNALS = """
- **COMPRA**: la emisora pertenece al quintil superior de retorno esperado del mercado en ese horizonte.
- **VENTA EN CORTO**: pertenece al quintil inferior. La señal es **relativa**: indica un desempeño esperado
  inferior al del resto del universo, no necesariamente un rendimiento negativo. Su interpretación correcta es
  como la pata corta de una cartera long-short; aislada, en un mercado alcista, puede generar pérdidas.
- **NEUTRAL**: quintiles intermedios; sin ventaja esperada significativa.
- **SIN SEÑAL**: en ese horizonte el modelo no superó, fuera de muestra, a la hipótesis nula de ordenamiento
  aleatorio. Los pronósticos se presentan sólo con fines descriptivos.
- **Nivel de evidencia del horizonte**: ✅ *fuerte* = la rentabilidad ajustada por riesgo y costos se mantiene tras
  la corrección por pruebas múltiples (Deflated Sharpe ≥ 95%). 🟡 *moderada* = el ordenamiento es superior al
  azar y la cartera fue rentable fuera de muestra, pero no se descarta que la rentabilidad obedezca al número de
  especificaciones evaluadas (Deflated Sharpe < 95%). Con evidencia moderada se recomienda exposición reducida o
  simulación (*paper trading*).
- **Retorno esperado**: mediana condicional del pronóstico (cuantil 0.5).
- **Intervalo p10 – p90**: intervalo de predicción al 80%, calibrado de forma conformal; en la validación, el 80%
  de los retornos observados cayó dentro de él. Su amplitud refleja la incertidumbre del pronóstico.
"""

HOW_TO_READ_RANGE = """
Cada punto representa la **mediana condicional** del retorno y el segmento el **intervalo de predicción p10 – p90**.
- Un punto a la derecha de 0 implica un escenario central de rendimiento positivo.
- La amplitud del segmento aproxima la volatilidad condicional de la emisora.
- La información relevante es la **posición relativa** en el ordenamiento, no el nivel absoluto del pronóstico.
"""

HOW_TO_READ_STOCK_CHART = """
- **Velas**: rango diario de apertura, máximo, mínimo y cierre. Verde: cierre superior a la apertura; rojo: inferior.
- **Media móvil de 50 días** (naranja) y **de 200 días** (morada): tendencia de mediano y largo plazo. Un precio
  por encima de ambas se asocia con una tendencia alcista.
- **Abanico azul**: pronóstico del modelo. La línea discontinua es la mediana condicional y la zona sombreada el
  intervalo p10 – p90, que se amplía con el horizonte porque la varianza del retorno acumulado crece con él.
- **RSI (14)**: razón entre la magnitud de las alzas y de las bajas recientes (escala 0 – 100). Valores superiores a
  70 indican sobrecompra; inferiores a 30, sobreventa.
"""

HOW_TO_READ_RATES = """
Cada serie es la **tasa de política monetaria** fijada por el banco central (costo del dinero a un día).
- **Alzas** (postura restrictiva): elevan la tasa de descuento y endurecen las condiciones financieras; tienden a
  presionar las valuaciones, en particular de emisoras de crecimiento (mayor duración de sus flujos) y apalancadas.
- **Recortes** (postura expansiva): abaratan el financiamiento y tienden a favorecer a los activos de riesgo.
- Los precios de los activos reaccionan principalmente al **cambio** de la tasa y a la **dirección del ciclo**,
  más que a su nivel; por ello el modelo emplea la variación a 90 días.
"""

HOW_TO_READ_CYCLE = """
Indicador de difusión del ciclo monetario global:
**(bancos que recortaron − bancos que subieron) / total**, en los últimos 90 días.
- **Positivo**: predominan los recortes; expansión de la liquidez global, entorno favorable a activos de riesgo.
- **Negativo**: predominan las alzas (p. ej., 2022); endurecimiento monetario sincronizado.
- **Cercano a 0**: posturas divergentes o pausa generalizada.
"""

FRED_SERIES = {
    "USEPUINDXD": {
        "titulo": "Incertidumbre de política económica (EE. UU.)",
        "que_es": "Índice de Baker, Bloom y Davis (2016), construido a partir de la frecuencia de términos de "
                  "incertidumbre económica y de política (aranceles, impuestos, regulación) en la prensa. Promedio "
                  "móvil de 30 días.",
        "alto": "Incertidumbre elevada: posposición de decisiones de inversión y mayor prima de riesgo exigida; "
                "suele coincidir con caídas y aumentos de volatilidad.",
        "bajo": "Incertidumbre reducida: entorno más predecible, normalmente favorable para la renta variable.",
    },
    "BAA10Y": {
        "titulo": "Diferencial corporativo Baa − Tesoro a 10 años",
        "que_es": "Prima que pagan los bonos corporativos calificados Baa (el escalón inferior del grado de "
                  "inversión) sobre el bono del Tesoro a 10 años, en puntos porcentuales. Indicador estándar de "
                  "estrés crediticio y del ciclo financiero (Gilchrist y Zakrajšek, 2012).",
        "alto": "Diferencial amplio: mayor probabilidad percibida de incumplimiento; históricamente asociado con "
                "recesiones y mercados bajistas (2008, 2020).",
        "bajo": "Diferencial estrecho: condiciones crediticias holgadas y apetito por riesgo; niveles muy bajos "
                "pueden reflejar una valuación complaciente del riesgo.",
    },
    "T10Y2Y": {
        "titulo": "Pendiente de la curva de rendimientos (10 años − 2 años)",
        "que_es": "Diferencia entre los rendimientos del Tesoro a 10 y a 2 años. En condiciones normales es positiva, "
                  "por la prima por plazo.",
        "alto": "Pendiente positiva y pronunciada: expectativas de crecimiento; típica de fases de recuperación.",
        "bajo": "Curva **invertida** (negativa): el mercado descuenta recortes ante una desaceleración. Ha antecedido "
                "a casi todas las recesiones de EE. UU. desde 1970, con 6 a 24 meses de anticipación "
                "(Estrella y Mishkin, 1998).",
    },
    "DGS2": {
        "titulo": "Rendimiento del Tesoro a 2 años",
        "que_es": "Resume la trayectoria esperada de la tasa de fondos federales en los dos años siguientes "
                  "(Gürkaynak, Sack y Swanson, 2005). El modelo emplea su variación.",
        "alto": "Alza acelerada: el mercado anticipa una política más restrictiva; presión sobre emisoras de "
                "crecimiento.",
        "bajo": "Caída acelerada: el mercado anticipa recortes, con frecuencia por expectativas de desaceleración.",
    },
    "DFII10": {
        "titulo": "Tasa real a 10 años (TIPS)",
        "que_es": "Rendimiento del bono indexado a la inflación a 10 años; aproxima el costo real del capital a "
                  "largo plazo.",
        "alto": "Tasa real elevada: mayor tasa de descuento, lo que reduce el valor presente de los flujos, en "
                "particular de emisoras de larga duración (tecnología, crecimiento).",
        "bajo": "Tasa real baja o negativa: sostiene valuaciones elevadas de renta variable y del oro.",
    },
}

METHOD = """
### 1. Objeto de estimación

El sistema estima **retornos esperados de corte transversal**: en cada fecha *t* ordena las emisoras de un mismo
mercado según su rendimiento esperado en los *h* días hábiles siguientes (*h* = 5, 10 o 21). No se intenta
pronosticar la dirección del mercado agregado (*market timing*), cuya predictibilidad fuera de muestra es
notoriamente débil (Welch y Goyal, 2008), sino la **prima relativa** entre activos, fundamento de las carteras
*long-short*.

### 2. Variable dependiente

Para cada emisora *i* y fecha *t*, la variable dependiente es el **retorno logarítmico futuro**
`y(i,t) = ln(P(i,t+h) / P(i,t))`. Se modelan retornos y no niveles de precio porque estos últimos son no
estacionarios: un pronóstico que reproduce el último precio observado minimiza el error de nivel sin contener
información alguna sobre el retorno.

### 3. Variables explicativas

Todas se construyen **exclusivamente con información disponible al cierre de *t*** (sin sesgo de anticipación):

| Familia | Ejemplos | Fundamento económico |
|---|---|---|
| **Momentum y reversión** | retornos a 1, 5, 21, 63 y 126 días; momentum relativo al mercado | Persistencia de rendimientos a 3–12 meses (Jegadeesh y Titman, 1993) y reversión de corto plazo (Lehmann, 1990). |
| **Riesgo** | volatilidad a 5/21/63 días, ATR, distancia al máximo anual | Anomalía de baja volatilidad (Ang et al., 2006; Frazzini y Pedersen, 2014). |
| **Indicadores técnicos** | RSI, MACD, bandas de Bollinger, estocástico, volumen anormal | Presión de órdenes de corto plazo y sobrerreacción. |
| **Mercado y macro** | índice de referencia, VIX, tasa a 10 años, dólar, petróleo, tipo de cambio; para México, Bovespa y EWW | Exposiciones heterogéneas (betas) a choques comunes; el modelo aprende qué emisoras se benefician en cada régimen. Para el IPC se incorporan los índices latinoamericanos con los que muestra dependencia (Santillán Salgado et al., 2018). |
| **Política monetaria** | variación de la tasa de ~40 bancos centrales (BIS), ciclo global, diferenciales contra la Fed | Canal de tasas y de liquidez: el costo del capital modifica el valor presente de los flujos y la tolerancia al riesgo. |
| **Estrés financiero** | diferencial Baa, pendiente 10a–2a, tasa real, incertidumbre de política | Indicadores adelantados de inestabilidad (Martínez Ledesma, Jiménez-Preciado y Venegas-Martínez, 2022; Baker, Bloom y Davis, 2016; Venegas-Martínez y Jiménez-Preciado, 2025): en episodios de estrés las emisoras defensivas superan a las cíclicas. |

A estas familias se añade la de **liquidez y volumen** (monto operado, iliquidez de Amihud, 2002; cambio de rotación,
Datar, Naik y Radcliffe, 1998; diferencial relativo de Corwin y Schultz, 2012). La contribución de cada familia se
mide con un análisis de ablación de carácter descriptivo: la exclusión automática de familias se retiró porque
elegía con los mismos pronósticos con que después se evaluaba (selección no anidada).

### 4. Especificación

- **Panel agrupado** (*pooled panel*): un solo modelo por mercado y horizonte, estimado con todas las emisoras,
  como en Gu, Kelly y Xiu (2020). Se gana eficiencia estadística respecto a modelos individuales por emisora.
- **Regresión cuantil** (Koenker y Bassett, 1978) para p10, p50 y p90, mediante *gradient boosting* (LightGBM;
  Ke et al., 2017), que captura no linealidades e interacciones (p. ej., momentum condicionado al régimen de
  volatilidad), y **regresión Ridge** (Hoerl y Kennard, 1970) como especificación lineal regularizada. Se evalúan también su **ensamble** (promedio) y dos referencias: caminata
  aleatoria y momentum simple.
- La especificación de cada mercado y horizonte se elige mediante **selección anidada** (sección 5).

### 5. Validación

- **Walk-forward con purga**: estimación con información pasada y evaluación en un periodo posterior no observado,
  con una separación de *h* días que impide el traslape entre la variable dependiente de entrenamiento y la de
  prueba (López de Prado, 2018). Cuatro bloques sobre el 40% final de una muestra 2000–2026.
- **Prueba de permutación**: los pronósticos se permutan aleatoriamente entre emisoras dentro de cada fecha (300
  réplicas). Se exige que el coeficiente de información (IC) y el Sharpe de la cartera superen a la distribución
  bajo la hipótesis nula de ordenamiento aleatorio (p < 0.05).
- **Cartera simulada con costos**: 3 emisoras largas y 3 cortas con rebalanceo semanal y **banda de no
  operación**: una posición se conserva mientras siga entre las 6 mejores (o peores), lo que reduce la rotación sin
  cambiar la señal (Gârleanu y Pedersen, 2013; Jiménez-Preciado, Cruz-Aké y Gurrola Ríos, 2019). En el experimento
  E14 elevó el Sharpe neto en los 9 casos evaluados. Se descuentan los costos de transacción de cada mercado
  (10 pb; BMV 25 pb) sobre la **rotación neta** (Novy-Marx y Velikov, 2016) y 50 pb anuales por préstamo de
  valores.
- **Selección anidada** (*nested walk-forward*): la especificación evaluada en cada bloque se elige sólo con los
  bloques anteriores; el desempeño reportado corresponde al **procedimiento de selección**, no a la mejor
  especificación identificada *ex post*.
- **Corrección por pruebas múltiples**: dado el número de especificaciones evaluadas (modelos × horizontes), se
  calcula el **Deflated Sharpe Ratio** (Bailey y López de Prado, 2014), en línea con Harvey, Liu y Zhu (2016).
- **Criterio de activación**: un horizonte emite señales sólo si el IC es significativo (p < 0.05, IC ≥ 0.02) y la
  cartera long-short obtiene un Sharpe ≥ 0.3 significativamente superior al azar.
- **Intervalos conformales** (*conformalized quantile regression*; Romano, Patterson y Candès, 2019): se reescala
  el intervalo p10 – p90 para que su cobertura empírica sea del 80%.

### 6. Otros instrumentos y cartera única

Sólo se analizan instrumentos que un inversionista en México puede comprar: deuda gubernamental en Cetesdirecto,
acciones, FIBRAs y ETF locales en la BMV, y ETF extranjeros listados en el SIC (mediante una casa de bolsa, como
GBM+).

- **Índices de países** (39 ETF): cada país recibe la tasa de su propio banco central, su diferencial frente a la Fed
  y su divisa (Bernanke y Kuttner, 2005; Koijen et al., 2018).
- **Multiactivo** (17 ETF): acciones, bonos del Tesoro e internacionales, crédito, oro, plata, materias primas y
  bienes raíces.
- **Cartera única en pesos** (36 instrumentos): CETES, Bonos M y Udibonos reconstruidos con las tasas de subasta de
  Banxico, NAFTRAC, FIBRAs y los ETF del SIC convertidos a pesos.

Cinco carteras de referencia, todas sólo largas: 1/N (DeMiguel, Garlappi y Uppal, 2009), paridad de riesgo
(Maillard, Roncalli y Teïletche, 2010), 60/40, tendencia sobre la media de 200 días (Faber, 2007) y paridad de riesgo
con la inclinación del modelo. En la cartera única, el presupuesto de riesgo se reparte por clase de activo y CETES
28 es el activo seguro. En la versión local, la pestaña «Mi cartera» compara la cartera actual con la objetivo y propone las operaciones,
con una banda de tolerancia que evita operar por diferencias pequeñas (Donohue y Yip, 2003).

### 7. Limitaciones

- **La dirección del mercado no es predecible con este sistema**: ninguna especificación supera a la regla
  "siempre sube" en tasa de acierto direccional. El valor se concentra en el **ordenamiento relativo**.
- **Magnitud del efecto**: un IC de 0.03 – 0.07 es económicamente relevante, pero implica que el ordenamiento
  acierta sólo marginalmente más que el azar en cada fecha; la rentabilidad proviene de la repetición y la
  diversificación.
- **Sesgo de selección del universo** (Brown et al., 1992): la lista original de 12 emisoras de EE. UU. se eligió con
  su capitalización actual; con la misma regla aplicada en cada fecha, el Sharpe a 1 semana cae de 0.65 a 0.26 en el mismo periodo. Por
  ello la especificación principal de EE. UU. define el universo en cada fecha y la lista original se conserva sólo
  como referencia. Las candidatas de México parten de la composición actual del IPC, sin emisoras deslistadas.
- **Sobreajuste de la familia de pruebas**: la especificación principal de México supera las pruebas individuales
  (intervalo de confianza, atribución a factores, validación combinatoria), pero la prueba SPA de la familia
  (p = 0.13) y la probabilidad de sobreajuste (0.73; Bailey et al., 2017) indican que su validación debe ser
  prospectiva. Registro completo en docs/PREREGISTRO.md.
- **Potencia del seguimiento en tiempo real**: con 12 emisoras, confirmar un IC de 0.04 exige ~350 semanas
  independientes; el seguimiento opera como prueba de ruptura (CUSUM; Page, 1954), no como confirmación.
- **Inestabilidad de régimen**: las relaciones estimadas pueden dejar de operar, en particular tras su publicación
  (McLean y Pontiff, 2016). La validación se repite
  semanalmente y los pronósticos emitidos se contrastan con los retornos realizados (seguimiento en vivo).
- **Universos reducidos** (12 y 20 emisoras en cada fecha): pocas posiciones por pata, lo que incrementa la
  varianza de los resultados.
- **Deuda gubernamental mexicana**: Banxico publica la tasa de cada plazo de Bonos M y Udibonos sólo en su subasta;
  entre subastas el índice sólo devenga, lo que subestima su volatilidad. Las decisiones de la cartera única se toman
  a 1 mes. El rebalanceo no impone montos mínimos ni títulos enteros.
- Uso académico y educativo; **no constituye recomendación de inversión**.
"""

CONCEPTS = {
    "IC (coeficiente de información)": "Correlación de rangos de Spearman entre el retorno pronosticado y el "
        "observado entre las emisoras de una misma fecha, promediada en el tiempo. 0 = ordenamiento sin "
        "información; 1 = ordenamiento perfecto. Un IC sostenido de 0.03 – 0.10 se considera económicamente "
        "relevante (Grinold y Kahn, 2000).",
    "Razón de Sharpe": "Retorno medio de la cartera dividido entre su desviación estándar, anualizado. Mide el "
        "rendimiento por unidad de riesgo total.",
    "Cartera long-short": "Posición larga en las emisoras con mayor retorno esperado y corta, por el mismo monto, en "
        "las de menor. Su rendimiento depende del diferencial entre ambas patas y no de la dirección del mercado.",
    "Venta en corto": "Venta de un valor obtenido en préstamo, con la obligación de recomprarlo posteriormente. "
        "Genera ganancia si el precio disminuye (o, dentro de una cartera long-short, si aumenta menos que la pata "
        "larga). Implica un costo de préstamo.",
    "p-valor": "Probabilidad de observar un resultado al menos tan favorable bajo la hipótesis nula (aquí, "
        "ordenamiento aleatorio). Valores inferiores a 0.05 se consideran evidencia contra la hipótesis nula.",
    "Mediana / p10 / p90": "Cuantiles condicionales del retorno: escenario central, inferior y superior. El "
        "intervalo p10 – p90 tiene una cobertura nominal del 80%.",
    "Walk-forward": "Esquema de validación que reproduce el uso en tiempo real: estimar con el pasado y evaluar en "
        "el periodo inmediato siguiente, avanzando secuencialmente en el tiempo.",
    "Punto base (pb)": "Una centésima de punto porcentual (0.01%). Un alza de 25 pb equivale a +0.25 puntos "
        "porcentuales.",
    "Drawdown máximo": "Mayor pérdida acumulada desde un máximo previo de la cartera; aproxima el riesgo de cola "
        "experimentado por el inversionista.",
    "Ablación": "Ejercicio que reestima el modelo excluyendo una familia de variables para medir su contribución "
        "marginal fuera de muestra.",
    "Deflated Sharpe Ratio": "Probabilidad de que el Sharpe verdadero sea positivo, corrigiendo por el número de "
        "especificaciones evaluadas y por la no normalidad de los rendimientos (Bailey y López de Prado, 2014). Al "
        "evaluar muchas estrategias, la mejor exhibe un Sharpe elevado aun cuando ninguna tenga valor; el DSR "
        "corrige ese sesgo de selección.",
    "Selección anidada": "Elección de la especificación utilizando únicamente información anterior al periodo de "
        "evaluación, repetida en cada bloque. Elimina el sesgo de seleccionar *ex post* la especificación ganadora.",
    "Universo punto en el tiempo": "Conjunto de emisoras elegible en cada fecha con la información disponible en "
        "ese momento (aquí, las 50 de mayor volumen operado en los seis meses previos), en lugar de la composición "
        "actual del índice.",
    "Rotación neta": "Fracción de la cartera que efectivamente se compra o vende en cada rebalanceo, Σ|w(t) − "
        "w(t−1)|. Los costos de transacción se aplican sólo sobre ella.",
}


CREDITS = """
**Desarrollo:** Ignacio David Vázquez Pérez ·
[github.com/nachovazquez98/Portafolio-Acciones-LSTMs](https://github.com/nachovazquez98/Portafolio-Acciones-LSTMs)

**Fundamento académico.** La selección de variables y del sistema de alertas se apoya en la línea de investigación
de A. L. Jiménez-Preciado, F. Venegas-Martínez, S. Cruz-Aké y coautores (Escuela Superior de Economía, IPN) sobre
ventajas competitivas, estrés financiero, incertidumbre de política económica, sentimiento de mercado en México y
sistemas de *trading* de baja frecuencia. Su incorporación concreta se documenta en `docs/PAPERS.md`.

**Fuentes de datos (públicas y gratuitas):** Yahoo Finance (precios, vía `yfinance`); Bank for International
Settlements, base WS_CBPOL (tasas de política monetaria); Federal Reserve Bank of St. Louis, FRED (tasas,
diferenciales e incertidumbre); Banco de México, SIE (CETES); Google News RSS (titulares).

**Software:** LightGBM, scikit-learn, pandas, NumPy, SciPy, Streamlit, Plotly y VADER.
"""

# Referencias citadas en el panel (formato APA).
REFERENCES = [
    "Ang, A., Hodrick, R. J., Xing, Y. y Zhang, X. (2006). The cross-section of volatility and expected returns. *Journal of Finance, 61*(1), 259–299.",
    "Asness, C. S., Frazzini, A. y Pedersen, L. H. (2012). Leverage aversion and risk parity. *Financial Analysts Journal, 68*(1), 47–59.",
    "Asness, C. S., Moskowitz, T. J. y Pedersen, L. H. (2013). Value and momentum everywhere. *Journal of Finance, 68*(3), 929–985.",
    "Bailey, D. H. y López de Prado, M. (2014). The deflated Sharpe ratio: Correcting for selection bias, backtest overfitting, and non-normality. *Journal of Portfolio Management, 40*(5), 94–107.",
    "Bailey, D. H., Borwein, J. M., López de Prado, M. y Zhu, Q. J. (2017). The probability of backtest overfitting. *Journal of Computational Finance, 20*(4), 39–69.",
    "Baker, S. R., Bloom, N. y Davis, S. J. (2016). Measuring economic policy uncertainty. *Quarterly Journal of Economics, 131*(4), 1593–1636.",
    "Bernanke, B. S. y Kuttner, K. N. (2005). What explains the stock market's reaction to Federal Reserve policy? *Journal of Finance, 60*(3), 1221–1257.",
    "Bhojraj, S. y Swaminathan, B. (2006). Macromomentum: Returns predictability in international equity indices. *Journal of Business, 79*(1), 429–451.",
    "Brinson, G. P., Hood, L. R. y Beebower, G. L. (1986). Determinants of portfolio performance. *Financial Analysts Journal, 42*(4), 39–44.",
    "Brown, S. J., Goetzmann, W., Ibbotson, R. G. y Ross, S. A. (1992). Survivorship bias in performance studies. *Review of Financial Studies, 5*(4), 553–580.",
    "DeMiguel, V., Garlappi, L. y Uppal, R. (2009). Optimal versus naive diversification: How inefficient is the 1/N portfolio strategy? *Review of Financial Studies, 22*(5), 1915–1953.",
    "Donohue, C. y Yip, K. (2003). Optimal portfolio rebalancing with transaction costs. *Journal of Portfolio Management, 29*(4), 49–63.",
    "Estrella, A. y Mishkin, F. S. (1998). Predicting U.S. recessions: Financial variables as leading indicators. *Review of Economics and Statistics, 80*(1), 45–61.",
    "Faber, M. T. (2007). A quantitative approach to tactical asset allocation. *Journal of Wealth Management, 9*(4), 69–79.",
    "Frazzini, A. y Pedersen, L. H. (2014). Betting against beta. *Journal of Financial Economics, 111*(1), 1–25.",
    "Gilchrist, S. y Zakrajšek, E. (2012). Credit spreads and business cycle fluctuations. *American Economic Review, 102*(4), 1692–1720.",
    "Grinold, R. C. y Kahn, R. N. (2000). *Active portfolio management* (2.ª ed.). McGraw-Hill.",
    "Gu, S., Kelly, B. y Xiu, D. (2020). Empirical asset pricing via machine learning. *Review of Financial Studies, 33*(5), 2223–2273.",
    "Gürkaynak, R. S., Sack, B. y Swanson, E. T. (2005). Do actions speak louder than words? The response of asset prices to monetary policy actions and statements. *International Journal of Central Banking, 1*(1), 55–93.",
    "Harvey, C. R., Liu, Y. y Zhu, H. (2016). … and the cross-section of expected returns. *Review of Financial Studies, 29*(1), 5–68.",
    "Hoerl, A. E. y Kennard, R. W. (1970). Ridge regression: Biased estimation for nonorthogonal problems. *Technometrics, 12*(1), 55–67.",
    "Hutto, C. J. y Gilbert, E. (2014). VADER: A parsimonious rule-based model for sentiment analysis of social media text. *Proceedings of the International AAAI Conference on Web and Social Media, 8*(1), 216–225.",
    "Ibbotson, R. G. y Kaplan, P. D. (2000). Does asset allocation policy explain 40, 90, or 100 percent of performance? *Financial Analysts Journal, 56*(1), 26–33.",
    "Jegadeesh, N. y Titman, S. (1993). Returns to buying winners and selling losers: Implications for stock market efficiency. *Journal of Finance, 48*(1), 65–91.",
    "† Jiménez-Preciado, A. L., Cruz-Aké, S. y Gurrola Ríos, C. (2019). Huelum Trading System: A low-frequency algorithm proposal. *Revista Mexicana de Economía y Finanzas, 14*(4), 651–669.",
    "† Jiménez-Preciado, A. L., Cruz-Aké, S. y Santillán-Salgado, R. J. (2021). Trading strategies for exchange traded funds: An application of technical analysis. *Panorama Económico, 17*(34), 81–102.",
    "† Jiménez-Preciado, A. L., Durán-Saldivar, M. A., Cruz-Aké, S. et al. (2025). Hawkish or dovish? That is the question: Agentic retrieval of FED monetary policy report. *Mathematics, 13*(20), 3255.",
    "† Jiménez-Preciado, A. L., Venegas-Martínez, F. y Ramírez-García, A. (2022). Stock portfolio optimization with competitive advantages (moat): A machine learning approach. *Mathematics, 10*(23), 4449.",
    "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q. y Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. *Advances in Neural Information Processing Systems, 30*.",
    "Koenker, R. y Bassett, G. (1978). Regression quantiles. *Econometrica, 46*(1), 33–50.",
    "Koijen, R. S. J., Moskowitz, T. J., Pedersen, L. H. y Vrugt, E. B. (2018). Carry. *Journal of Financial Economics, 127*(2), 197–225.",
    "Lehmann, B. N. (1990). Fads, martingales, and market efficiency. *Quarterly Journal of Economics, 105*(1), 1–28.",
    "López de Prado, M. (2018). *Advances in financial machine learning*. Wiley.",
    "Maillard, S., Roncalli, T. y Teïletche, J. (2010). The properties of equally weighted risk contribution portfolios. *Journal of Portfolio Management, 36*(4), 60–70.",
    "† Martínez Ledesma, M. U., Jiménez Preciado, A. L. y Venegas Martínez, F. (2022). Propuesta de mapa térmico del sistema financiero mexicano con alertas tempranas de inestabilidad. *Análisis Económico, 37*(94), 125–142.",
    "Masters, S. J. (2003). Rebalancing. *Journal of Portfolio Management, 29*(3), 52–57.",
    "McLean, R. D. y Pontiff, J. (2016). Does academic research destroy stock return predictability? *Journal of Finance, 71*(1), 5–32.",
    "Novy-Marx, R. y Velikov, M. (2016). A taxonomy of anomalies and their trading costs. *Review of Financial Studies, 29*(1), 104–147.",
    "Romano, Y., Patterson, E. y Candès, E. (2019). Conformalized quantile regression. *Advances in Neural Information Processing Systems, 32*.",
    "† Santillán Salgado, R. J., Gurrola Ríos, C., Jiménez Preciado, A. L. et al. (2018). La dependencia del Índice de Precios y Cotizaciones de la Bolsa Mexicana de Valores (IPC) con respecto a los principales índices bursátiles latinoamericanos. *Contaduría y Administración, 63*(4).",
    "† Venegas Martínez, F. y Jiménez-Preciado, A. L. (2025). Clustering a sample of major and emerging economies regarding their economic policy uncertainty. *EconoQuantum, 22*(1), 57–76.",
    "Welch, I. y Goyal, A. (2008). A comprehensive look at the empirical performance of equity premium prediction. *Review of Financial Studies, 21*(4), 1455–1508.",
    "† Zúñiga-Cedillo, S. Y., Jiménez-Preciado, A. L., Cruz-Aké, S. et al. (2025). Behavioral economics and stock market sentiments in investment decisions in Mexico: Web scraping, natural language processing, and Pearson correlation of scores. *International Journal of Economics and Financial Issues, 15*(2), 344–354.",
]


# Guía de los mercados del selector: composición y uso (el estado vigente proviene del registro de experimentos).
MARKET_GUIDE = {
    "cartera_total": "Todos los instrumentos comprables desde México con datos públicos: deuda gubernamental (Cetesdirecto), "
                     "las emisoras del IPC, NAFTRAC, MEXTRAC, FIBRAs y ETF de la BMV, y los ETF del SIC de clases "
                     "de activo y de 38 países, en pesos. Universo de la sección «Inversión por metas».",
    "us": "Especificación principal de EE. UU. En cada fecha, las 12 empresas de mayor tamaño del S&P 500 y el "
          "Nasdaq-100 (acciones en circulación reportadas a la SEC por precio), con la información disponible ese día. "
          "Corrige el sesgo de la lista original.",
    "mx": "Especificación principal de México. De 26 emisoras del IPC, las 20 con mayor monto operado en los 126 días "
          "previos, con indicadores de liquidez y volumen y banda de no operación.",
    "cartera_mx": "Cartera única en pesos con 36 instrumentos comprables: CETES, Bonos M y Udibonos (Cetesdirecto), NAFTRAC "
                  "y FIBRAs (BMV) y los mismos 17 ETF del multiactivo, convertidos a pesos. Su uso principal es la "
                  "asignación entre clases de activo y el rebalanceo de la cartera propia (versión local, pestaña «Mi cartera»).",
    "multiactivo": "17 ETF listados en el SIC: acciones de EE. UU., desarrolladas y emergentes; bonos del Tesoro e "
                   "internacionales; crédito; oro, plata, materias primas y bienes raíces. Ordena estos ETF entre sí, en "
                   "dólares, con compra de los mejores y venta en corto de los peores: evidencia moderada, pero la venta "
                   "en corto no suele estar disponible para personas físicas. La versión sólo de compra supera al promedio "
                   "de los 17 ETF porque casi siempre compra SPY, y rinde menos que mantener sólo SPY (E21).",
    "paises": "39 ETF de índices accionarios de países listados en el SIC. Cada país recibe la tasa de su propio banco "
              "central, su diferencial frente a la Fed y su divisa.",
    "us_lista12": "Las mismas acciones grandes de EE. UU., pero con la lista original de 11 acciones y bitcoin elegida con "
                  "la información de hoy. Documenta el sesgo de selección: su ventaja se reduce al definir la lista en cada "
                  "fecha.",
    "mx_lista26": "Las mismas emisoras de México sin el filtro de liquidez: la lista fija de 26 del IPC. Se conserva para "
                  "comparar con la de 20; su resultado es frágil ante pequeños recortes de la muestra.",
    "us_cap25": "Variante de EE. UU. (E37a): en cada fecha, las 25 empresas de mayor tamaño del S&P 500 y el Nasdaq-100, con las variables de la especificación principal.",
    "us_cap50": "Variante de EE. UU. (E37a): en cada fecha, las 50 empresas de mayor tamaño del S&P 500 y el Nasdaq-100, con las variables de la especificación principal.",
    "us_cap100": "Variante de EE. UU. (E37a): en cada fecha, las 100 empresas de mayor tamaño del S&P 500 y el Nasdaq-100, con las variables de la especificación principal.",
    "us_todo12": "Variante de EE. UU. (E37a): las 12 empresas de mayor tamaño en cada fecha, con todas las familias de variables disponibles: fundamentales y sorpresa de utilidades de la SEC, índices de riesgo e indicadores de liquidez.",
    "us_todo25": "Variante de EE. UU. (E37a): las 25 empresas de mayor tamaño en cada fecha, con todas las familias de variables disponibles: fundamentales y sorpresa de utilidades de la SEC, índices de riesgo e indicadores de liquidez.",
    "us_todo50": "Variante de EE. UU. (E37a): las 50 empresas de mayor tamaño en cada fecha, con todas las familias de variables disponibles: fundamentales y sorpresa de utilidades de la SEC, índices de riesgo e indicadores de liquidez.",
    "us_todo100": "Variante de EE. UU. (E37a): las 100 empresas de mayor tamaño en cada fecha, con todas las familias de variables disponibles: fundamentales y sorpresa de utilidades de la SEC, índices de riesgo e indicadores de liquidez.",
    "mx_amp10": "Variante de México (E37b): de las 81 acciones de la BMV con datos públicos, las 10 con mayor monto operado en los 126 días previos. Sólo emisoras vigentes.",
    "mx_amp20": "Variante de México (E37b): de las 81 acciones de la BMV con datos públicos, las 20 con mayor monto operado en los 126 días previos. Sólo emisoras vigentes.",
    "mx_amp30": "Variante de México (E37b): de las 81 acciones de la BMV con datos públicos, las 30 con mayor monto operado en los 126 días previos. Sólo emisoras vigentes.",
    "mx_amp_todas": "Variante de México (E37b): todas las acciones de la BMV con datos públicos y monto operado mediano de al menos 20 millones de pesos diarios en cada fecha. Sólo emisoras vigentes.",
    "mx_amp20_todo": "Variante de México (E37b): las 20 acciones de la BMV de mayor monto operado, con los índices de riesgo adicionales (MOVE, VVIX, SKEW, VIX a 3 meses, OVX, NFCI y STLFSI4).",
    "todos_instrumentos": "Todos los instrumentos con datos disponibles en pesos (E37d): los de la cartera total, las acciones adicionales de la BMV, FIBRAs, ETF sectoriales y del Tesoro de EE. UU., ETF inversos y bitcoin (informativo). Ordenamiento sólo de compra.",
}

GROUP_GUIDE = {
    "Acciones: señales": "Ordenamiento de acciones dentro de cada bolsa; las especificaciones vigentes de México y EE. UU.",
    "Instrumentos y cartera en pesos": "ETF, deuda gubernamental y FIBRAs comprables desde México; asignación entre clases "
                                       "de activo y rebalanceo de la cartera propia.",
    "Referencias metodológicas": "Listas fijas de las mismas acciones, conservadas sólo para medir el sesgo de selección "
                                 "y la fragilidad; nunca emiten señales.",
    "Variantes del universo (E37)": "Otras listas de acciones de México y EE. UU. y un universo con todos los "
                                    "instrumentos disponibles, evaluados con las mismas reglas que las especificaciones "
                                    "vigentes; emiten señales sólo si alcanzan el estado «activo».",
}

STATUS_GUIDE = {
    "✅ activo": "Evidencia en 3 de las últimas 4 evaluaciones semanales: emite señales y permite generar órdenes.",
    "🔎 en observación": "Evidencia en la evaluación más reciente; pronósticos informativos, sin órdenes hasta reunir 3 de 4 "
                        "semanas con evidencia.",
    "⏸️ suspendido": "Sin evidencia suficiente después de costos; pronósticos informativos y reevaluación cada semana.",
    "📎 referencia": "Se evalúa sólo para comparar; nunca emite señales.",
}
