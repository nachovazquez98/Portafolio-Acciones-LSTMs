# stockcast

**Estimación de retornos esperados de corte transversal con aprendizaje automático, información macrofinanciera y
de política monetaria.** Sistema de ejecución local, sin servicios de pago, con una versión publicada que se
actualiza en servicios gratuitos de la nube (GitHub Actions y Streamlit Community Cloud; [`deploy/README.md`](deploy/README.md)).

**Versión publicada:** <https://portafolio-inversiones.streamlit.app/> · guía de uso:
[`docs/GUIA_USUARIO.md`](docs/GUIA_USUARIO.md). Tras 12 horas sin visitas, Streamlit suspende la aplicación; el botón
«Yes, get this app back up!» la reactiva en alrededor de un minuto.

En cada fecha, el sistema ordena las emisoras de un mercado según su retorno esperado relativo a 1 semana, 2 semanas
y 1 mes, y emite señales (largo en el quintil superior, corto en el inferior) **sólo** en los horizontes cuya
capacidad predictiva fue validada fuera de muestra, neta de costos y corregida por pruebas múltiples. Para la
inversión quincenal en pesos, el panel propone además, por plazo de la meta, la combinación de deuda gubernamental y
renta variable con el mejor rendimiento real en el 5% de los periodos más desfavorables (E30–E37).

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
muestra es débil (Welch y Goyal, 2008), sino la **prima relativa** entre activos.

## Datos

Muestra 2000–2026, frecuencia diaria. Todas las fuentes son públicas y gratuitas.

| Información | Fuente |
|---|---|
| Precios OHLCV, índices, VIX, divisas y materias primas | Yahoo Finance (`yfinance`) |
| Tasas de política monetaria de ~40 bancos centrales | Bank for International Settlements, base WS_CBPOL |
| Diferencial Baa, curva de rendimientos, tasa real, incertidumbre de política económica | Federal Reserve Bank of St. Louis (FRED) |
| Tasas de subasta de CETES (28, 91, 182 y 364 días), Bonos M (3 a 30 años), Udibonos (3 a 30 años) y valor de la UDI | Banco de México, SIE (requiere token gratuito) |
| ETF del SIC (39 países; acciones, bonos, crédito, oro, plata, materias primas y bienes raíces), NAFTRAC, FIBRAs y tipos de cambio de 31 divisas | Yahoo Finance (`yfinance`) |
| Acciones en circulación, utilidades y estados financieros (punto en el tiempo) | SEC, API XBRL (requiere `SEC_USER_AGENT`) |
| Factores de Fama y French y momentum (atribución) | Biblioteca de Kenneth French |
| Titulares de prensa (contexto, no predictor) | Google News RSS |

**Especificaciones principales.** México: las 20 emisoras de mayor liquidez en cada fecha, de una lista de 26 del
IPC. EE. UU.: las 12 de mayor capitalización en cada fecha (acciones en circulación de la SEC), del S&P 500 y el
Nasdaq-100. Referencias metodológicas sin señales: la lista fija de 26 emisoras mexicanas y la lista original de 12
emisoras de EE. UU. Mercados de contraste: Reino Unido, Alemania y Japón, sectores SPDR, curva del Tesoro y CETES.
Otros instrumentos, todos comprables desde México (regla de disponibilidad): índices de 39 países con el banco
central y la divisa de cada uno (E17); 17 ETF de acciones, bonos, crédito y activos reales (E18, E19); y una cartera
única en pesos con CETES, Bonos M y Udibonos (Cetesdirecto), NAFTRAC y FIBRAs (BMV) y ETF del SIC (E20); y la cartera
total de 104 instrumentos comprables (E24), con módulo de rebalanceo y cartera simplificada de 3 instrumentos por clase
(E25).

## Metodología

| Etapa | Especificación | Referencia |
|---|---|---|
| Variable dependiente | Retorno logarítmico ejecutable: del cierre de *t* + 1 al de *t* + 1 + *h* (*h* = 5, 10 y 21 días hábiles), pues la señal se calcula al cierre de *t*; pronóstico directo por horizonte | Diagnóstico D8 |
| Predictores | Momentum y reversión, riesgo, indicadores técnicos, mercado y macro, política monetaria, estrés financiero; todos con información disponible al cierre de *t* | Jegadeesh y Titman (1993); Ang et al. (2006); Gilchrist y Zakrajšek (2012) |
| Modelo | Panel agrupado por mercado; regresión cuantil (p10, p50, p90) con LightGBM, regresión Ridge y su ensamble | Gu, Kelly y Xiu (2020); Koenker y Bassett (1978) |
| Validación | Walk-forward con purga, 4 bloques sobre el 40% final de la muestra | López de Prado (2018) |
| Hipótesis nula | Prueba de permutación (300 réplicas) del IC y del Sharpe | — |
| Cartera | Long-short de 3 emisoras por pata con rebalanceo semanal y banda de no operación (una posición se conserva mientras siga entre las 6 mejores); costos sobre rotación neta (EE. UU. 10 pb; BMV 25 pb; ETF del SIC y cartera en pesos 30 pb, por la comisión de GBM+ y BBVA Trader con IVA; deuda en Cetesdirecto 5 pb) y préstamo de valores (50 pb anuales) | Gârleanu y Pedersen (2013); Novy-Marx y Velikov (2016) |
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

**Evaluación por etapas.** Cada semana, una prueba preliminar (Ridge y, si no la supera, LightGBM; 100 permutaciones) descarta los mercados sin
capacidad de ordenamiento; sólo los que la superan pasan a la evaluación completa (todas las especificaciones,
ablación y criterio de evidencia). Los mercados descartados se reevalúan cada 180 días. La ejecución diaria
reestima únicamente los horizontes con evidencia (36 segundos el 24 de noviembre de 2026, incluida la descarga de datos).

## Resultados

Validación fuera de muestra con selección anidada, ejecución al cierre de la sesión siguiente a la señal, costos de
las plataformas (GBM+, BBVA Trader) y banda de no operación; evaluación del 28 de noviembre de 2026 (multiactivo y
carteras en pesos, recalculados el 1 de diciembre con COMT en lugar de GCC, no listado en el SIC). En los mercados
operados desde México la cartera evaluada es sólo de compra, porque la venta en corto no está documentada para
personas físicas. Registro completo de experimentos (E1–E42), diagnósticos (D1–D8) y decisiones en
[`docs/PREREGISTRO.md`](docs/PREREGISTRO.md); tabla por especificación en [`docs/RESULTS.md`](docs/RESULTS.md).

| Especificación | Orden (IC): 1 sem · 2 sem · 1 mes | Cartera operable: 1 sem · 2 sem · 1 mes | Estado |
|---|---|---|---|
| México: 20 de mayor liquidez en cada fecha | 0.056 · 0.064 · 0.048 | Sólo compra, razón de información −0.06 · −0.11 · **0.33** (p = 0.003) | En observación (1 mes) |
| EE. UU.: 12 de mayor capitalización en cada fecha | 0.022 · 0.038 · 0.004 | Long-short 0.19 · 0.28 · −0.07 (no significativo) | Suspendido |
| Multiactivo: 17 ETF del SIC | 0.072 · 0.046 · 0.023 | Sólo compra −1.12 · −0.14 · −0.31 | Suspendido |
| Índices de 39 países (E17) | 0.018 · 0.007 · 0.031 | Sólo compra −1.67 · −1.39 · −0.21 | Suspendido |
| Cartera única en pesos: 36 instrumentos | 0.049 · 0.011 · 0.013 | Sólo compra −1.43 · −0.30 · 0.24 | Para asignación y rebalanceo |
| Cartera total en pesos: 104 instrumentos comprables (E24) | 0.015 · 0.012 · 0.044 | Sólo compra −1.53 · −0.90 · −0.05 | Universo de la inversión por metas |
| EE. UU.: lista original de 12 (referencia) | 0.054 · 0.031 · 0.045 | Long-short 1.32 · 0.70 · 0.46 | Referencia del sesgo |
| México: lista fija de 26 (referencia) | 0.034 · 0.020 · 0.031 | Sólo compra −0.51 · −0.12 · 0.46 | Referencia |

Reino Unido, Japón, Alemania, sectores SPDR, curva del Tesoro y CETES no superan el criterio.

**Variantes del universo (E37, 25 de diciembre de 2026).** Con las mismas reglas de activación se evaluaron 13
variantes: 10, 20 y 30 de 81 emisoras de la BMV (26 vigentes y 55 adicionales), todas las de monto operado diario de
al menos 20 millones de pesos y 20 con índices de riesgo; 25, 50 y 100 emisoras de EE. UU. por capitalización, con y
sin todas las familias de variables (fundamentales, resultados trimestrales e índices de riesgo); y 186 instrumentos
en pesos. Ninguna sustituye a las listas vigentes: en México, la razón de información de las listas ampliadas no
alcanza 0.30 en ningún horizonte; en EE. UU., 25 y 100 emisoras con todas las familias tienen evidencia moderada a 2
semanas (Sharpe de 0.72 y 0.39; p de 0.030 y 0.033; Deflated Sharpe de 0.06 y 0.01) y quedan en observación, frente
a alrededor de 2 resultados positivos esperados por azar en 39 pruebas. La neutralidad sectorial (E37c) no mejora la
construcción vigente en el horizonte con evidencia. Las variantes se reevalúan cada semana, también en la versión
publicada (`.github/workflows/variantes-e37.yml`); el panel las presenta en «Metodología y alcance».

**Asistente de preguntas (E38–E42, diciembre de 2026).** Dos asistentes con Gemma 4 (Google, 26 mil millones de
parámetros, en la cuota gratuita de Cloudflare Workers AI), evaluados con bancos de preguntas fijados de antemano. (1)
Por instrumento, en «Análisis por emisora»: explica la ficha de datos que calcula la herramienta (precio, riesgo,
compra en México, pronóstico, evidencia y papel en la inversión por metas); 97.5% de respuestas correctas en 80
preguntas, 100% con la sección correcta y ninguna cifra inventada; toda cifra se verifica contra la ficha y, si no
figura, se presenta la respuesta de plantilla. (2) General, en la sección «Preguntas»: uso del panel, conceptos básicos
con un [glosario](docs/GLOSARIO.md) de 27 términos con fuente, ahorro por metas, obtención de los datos y lectura de los
resultados; desde E40 consulta también los datos vigentes de la herramienta (pronóstico de cada mercado activo,
estado de los mercados, instrumentos disponibles e inversión por metas con los valores de ejemplo), que se actualizan
con cada publicación diaria: 90.0% de respuestas correctas en 30 preguntas sobre esos datos, 96.7% con la fuente
correcta y ninguna cifra inventada, y 93.3% en las 30 preguntas de E39. Desde E42 reconoce el instrumento mencionado en la pregunta (por su clave o el inicio de ella) y usa su ficha: 92.2% de respuestas correctas en 64 preguntas sobre 8 instrumentos, 100% con la ficha citada y ninguna cifra inventada, con 93.3% y 96.7% en los controles de E40 y E39; además propone preguntas redactadas con los datos de cada publicación. En preguntas coloquiales con errores de escritura, entre 75% y 80% (E39b–E39c), por lo que el panel propone preguntas bien
redactadas al escribir unas letras. qwen2.5:7b local no alcanzó las metas (82.5% y 80.0%). Cada pregunta consume
alrededor de 12 a 35 de las 10,000 unidades gratuitas diarias (PREREGISTRO §47–§60).

**Plazos largos (E23; sólo compra, mensual).** Superan la regla con corrección de Holm: México con la combinación de
plazos (razón de información 0.73); países a 3, 6, 9 y 24 meses (0.43 a 0.56); cartera total de 104 instrumentos a 6,
9 y 12 meses (0.44 a 0.71; 12.9% a 13.9% anual, con caídas de −18.5% a −25.2%); cartera única en pesos, sólo la
combinación de plazos (0.02). Con COMT y datos actualizados, el multiactivo deja de tener candidatos (antes, todos los
plazos). Ninguno se activa: pasan a seguimiento prospectivo frente a SPY, NAFTRAC y CETES 28.

**Carteras balanceadas y perfiles de BBVA (E18–E22).** La inclinación del modelo no mejora ninguna cartera, en línea
con DeMiguel, Garlappi y Uppal (2009). En la cartera total en pesos, con rebalanceo mensual (diciembre de 2018 a
octubre de 2026), igual peso por clase rindió 9.5% anual (caída −9.1%) y la regla de tendencia 7.9% (−6.0%), frente a
8.9% (−14.2%) de la 60/40 local y 7.9% de CETES 28. Reconstruidos con instrumentos comprables y medidos con el valor
diario de la cartera en las fechas exactas del reporte de BBVA (2 de octubre de 2026), los perfiles de BBVA Invest
rindieron a 12 meses 7.1% (tradicional, CETES 28 directo; BBVA 4.0%), 3.5% (conservador; BBVA 5.9%), 5.8% (moderado;
6.9%) y 7.9% (agresivo; 7.9%); BBVA descuenta impuestos y la reconstrucción no.

**Cartera simplificada (E25, E26).** Con 3 instrumentos por clase (29 en total, elegidos por vehículo diversificado,
liquidez en México y plazo), el rendimiento y la caída máxima son equivalentes a los de la cartera completa de ~100
instrumentos en 2016–2026 (prueba de dos unilaterales con margen de −1 punto anual; igual peso 7.5% frente a 7.3%,
tendencia 6.4% frente a 6.2%); en la historia desde 2000 rinde 0.8 puntos menos al año, por lo que la evidencia es
moderada. Elegir por liquidez no mejora el rendimiento frente a una selección al azar; su justificación es la
ejecución. Con títulos enteros en BBVA, la compra se aleja 33% de la cartera objetivo con 50 mil pesos y 2% con 1
millón; con fracciones de ETF del SIC en GBM+, 5% y 0.1% (regla de plataforma sustituida por la compra por monto en
BBVA; véase E29). Dar prioridad estricta a NAFTRAC y MEXTRAC sobre las emisoras (E26) no se adopta: elevó la volatilidad de
Acciones México de 16.3% a 21.2%. Las cifras absolutas dependen del día de rebalanceo: según la fase de la rejilla
mensual, la cartera completa de igual peso rinde de 7.3% a 9.6% anual (Hoffstein, Faber y Braun, 2020); la
equivalencia se sostiene en 18 de 21 fases (igual peso) y en las 21 (tendencia).

**Número y selección de instrumentos (E27, E28).** Dejar un solo ETF por índice (no SPY, CSPX e IVVPESO juntos; no NAFTRAC
y MEXTRAC juntos) no se adopta: el lugar liberado lo ocupa el siguiente instrumento más líquido (IWM, CEMEX), la
caída de la cartera de igual peso queda 2.6 puntos peor que la completa y la equivalencia se sostiene en 6 de 21
fases. El número de instrumentos se evaluó de 1 a 30 por clase y con un número dinámico por clase: cada enero, el
menor número cuyo error de seguimiento ex ante frente a la clase completa no supera 5% anual (Elton y Gruber, 1977).
El dinámico usa 24.9 instrumentos en promedio (22 hoy), cumple la equivalencia en igual peso y tendencia, en 20 de 21
fases, y desde 2000 rinde 0.46 y 0.15 puntos menos que la completa (k = 3: 0.85 y 0.78). Usa 1 instrumento en CETES y
crédito, 1 a 2 en bonos y Udibonos, unos 3 en FIBRAs y activos reales, y de 5 a 6 en promedio en emisoras de México y
ETF de países, como anticipa la literatura (Domian, Louton y Racine, 2007). Con un solo ETF en su clase, la compra en
títulos enteros en BBVA queda dentro de la banda desde 2 millones de pesos (1 millón con k = 3).

**Montos reducidos (E29).** El caso de uso considera montos inferiores a 50 mil pesos. BBVA permite comprar ETF, acciones y
FIBRAs por monto en pesos (verificado en la app; no aparece en sus documentos públicos) y Cetesdirecto vende deuda
desde 100 pesos, de modo que en E29 la plataforma de renta variable es BBVA y la de deuda, Cetesdirecto. En la
inversión por plazo, la plataforma de renta variable es la que elige el usuario, con los costos que él mismo captura
(§38). El
límite pasa a ser el mínimo de 100 pesos por instrumento (un Udibono cuesta unos 895 pesos). Con
tendencia, 1 instrumento por clase (unas 10 compras) es equivalente a la cartera completa desde 1 mil pesos; con igual
peso por clase se requieren el número dinámico (23 a 25 instrumentos) y al menos 9 mil pesos, el monto desde el que cabe
un Udibono (E29b, malla de 1 mil pesos). El panel presenta ese monto mínimo como parte de la recomendación. En la versión local, la pestaña «Mi cartera»
muestra todas las opciones de cada clase con su lugar en la regla, precio por título, compra mínima, liquidez y
rendimiento de 12 meses, y ofrece dos modos para el número de instrumentos: recomendado según el monto y el esquema,
o elegido por el usuario con la indicación de si está respaldado (E28 y E29).

**Inversión quincenal por plazo (E30–E37).** Para una aportación quincenal en pesos y una meta de 1 mes a 5 años,
se elige la combinación con el mayor cuantil 5% del rendimiento real acumulado (seguridad primero; Kataoka, 1963),
con todas las ventanas desde enero de 2004. La deuda es el CETE de plazo más largo que no excede la meta y, desde 36
meses, también Bonos M y Udibonos a 3 años (Redington, 1952); la renta variable, NAFTRAC e IVVPESO en partes iguales,
de 0 a 100% en pasos de 10 puntos. La deuda se adquiere en Cetesdirecto, sin comisiones. La renta variable se
adquiere en la plataforma que elige el usuario, quien captura sus costos: comisión por compra y por venta, comisión
mínima por operación, cuota mensual, orden mínima, primera compra mínima y compra en fracciones o en títulos
completos. El panel recalcula la elección con esos costos y explica cómo obtenerlos (§38). La simulación descuenta
además el ISR de 10% sobre la ganancia en bolsa y la retención anual de 0.90% sobre el capital en deuda. Los valores
de ejemplo son la tarifa publicada por GBM+ (0.29% por operación con IVA, títulos completos), con la que la elección
coincide con E32d. Con esos valores y 1,000 pesos por
quincena, la elección es sólo deuda de 1 a 12 meses y de 10 a 50% en renta variable de 18 a 60 meses; en esos plazos,
la renta variable mejora el cuantil 5% (de −3.2% a −0.4% a 60 meses) y la mediana (de +3.4% a +8.9%), a cambio de
una peor ventana más desfavorable a 48 y 60 meses (−15.1% y −9.5%). Ampliar la renta variable con EFA, EEM y VNQ del
SIC no mejora la elección, tampoco con una regla de compra que acumula efectivo hasta reunir un título (E32e,
E32f). Una parte en dólares sin rendimiento, al tipo de cambio FIX de Banxico y sin costos, tampoco la mejora: el
dólar tiende a subir cuando caen las acciones mexicanas (correlación mensual de −0.48), pero de 2004 a 2026 perdió
1.7% anual de poder adquisitivo y, fuera de muestra, empeora el cuantil 5% (E34). Tampoco se adopta ninguno de los
89 ETF y acciones restantes de la cartera total, evaluados uno por uno y en canastas por clase con corrección por
pruebas múltiples (E35): el oro mejora el cuantil 5% con toda la muestra, pero no cuando su rendimiento real se
ajusta a cero (Erb y Harvey, 2013), y los bonos del Tesoro de largo plazo empeoran el resultado posterior a 2015. Sin
venta en corto, que no está documentada para personas físicas, una regla de tendencia sobre la renta variable mejora
el cuantil 5% antes de 2015 y lo empeora después, y los ETF inversos de EE. UU. (SH, PSQ y DOG) pierden de 11% a
17% real anual en pesos; ninguno se adopta (E36). Con el mismo procedimiento que E35, tampoco se adopta
ninguno de 81 instrumentos adicionales: 55 acciones de la BMV, 8 FIBRAs y ETF sectoriales, de bonos del Tesoro de
EE. UU. e inversos (E37e). En la validación de E32, entre 11% y 32% de las ventanas posteriores a 2015
quedaron por debajo del cuantil estimado con datos previos, frente al 5% esperado, y a 48 y 60 meses hay menos de seis
ventanas independientes; por ello la cifra presentada usa toda la muestra.

**Hallazgos principales.**

1. **La capacidad de ordenamiento es frecuente; la rentabilidad operable, no.** El IC es significativo en la mayoría de
   los mercados, pero ninguna especificación alcanza evidencia fuerte y sólo México a 1 mes tiene evidencia operable.
2. **La ejecución realista cambia el resultado.** Con la operación al día siguiente de la señal, el long-short de
   México a 1 semana pasa de 0.87 a 0.46 (D8): parte de la señal de corto plazo es rebote de precios en emisoras poco
   líquidas (Jegadeesh, 1990; Lehmann, 1990). Los plazos de 1 mes en adelante son los robustos.
3. **La ventaja de la lista original de EE. UU. proviene de su selección ex post.** En el mismo periodo, a 1 semana,
   la lista elegida hoy obtiene 1.15 y la regla aplicada en cada fecha 0.23 (E1b); sólo de compra, 1.06 frente a
   0.06 (E9). Comprar y mantener las 11 acciones actuales multiplicó la inversión por 5.2 desde mayo de 2020, frente a
   3.0 de las 12 mayores conocidas entonces (Brown et al., 1992).
4. **La regla de operación tiene más efecto que la señal.** La banda de no operación mejora los 9 casos evaluados (E14).
5. **México supera algunas pruebas, no todas.** Con ejecución al día siguiente, su intervalo de confianza incluye el
   cero y el alfa tras factores no es significativo; la probabilidad de sobreajuste bajó de 0.73 a 0.37. Su
   validación debe ser prospectiva.
6. **Plazos largos.** De 3 a 24 meses el orden mejora en ETF y países, en línea con el momentum de mediano plazo
   (Jegadeesh y Titman, 1993; Asness, Moskowitz y Pedersen, 2013), pero en el periodo de prueba no superó a mantener
   sólo acciones de EE. UU.
7. **En la asignación, el pronóstico no mejora una cartera diversificada con rebalanceo** (E18–E22). Comprar CETES
   directamente rindió más que el perfil tradicional de BBVA Invest (E22), y unos 25
   instrumentos, con un número distinto por clase, bastan para replicar la cartera completa (E25, E28).
8. **Resultados negativos.** Descartar emisoras por su historial (E8), LambdaRank (E15), índices de riesgo
   adicionales (E11), la elección anidada del tamaño del universo (E13), la inclinación del modelo en carteras
   balanceadas (E18–E20) y las listas ampliadas de México y EE. UU. (E37) no mejoran el resultado.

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
| `stockcast research --market mx --exp E14` | Experimentos sobre los pronósticos fuera de muestra (E8–E10, E13–E15) y plazos largos con combinación de plazos (`--exp E23`) |
| `stockcast research --market multiactivo --exp E18` | Carteras balanceadas en dólares (E18), en pesos con CETES (E19) o en la cartera única en pesos (`--market cartera_mx --exp E20`); se recalculan tras cada comparación del mercado |
| `stockcast diagnose --market mx` | Diagnóstico de la señal (D1–D7) |
| `stockcast report` | Genera `docs/RESULTS.md` y `docs/VARIABLES.md` |
| `stockcast predict --market mx` | Pronóstico con los modelos almacenados, sin reestimar |
| `stockcast rebalance --cartera mi_cartera.csv --esquema "1/N" --k 3` | Operaciones para llevar la cartera actual (CSV: activo, monto en pesos) a una cartera objetivo de la cartera total, con banda de tolerancia de 2 pp. Con `--k`, cartera simplificada de k instrumentos por clase (E25), en títulos enteros o fracciones y con la plataforma de cada operación; también en la pestaña «Mi cartera» del panel |
| `stockcast assistant --ficha AC.MX "¿Qué tan confiable es el pronóstico?"` | Pregunta sobre un instrumento con su ficha de datos y Gemma 4 (requiere `STOCKCAST_LLM_BASE_URL` y `STOCKCAST_LLM_API_KEY` de Cloudflare); `--eval-fichas evaluacion` repite E38, `--eval-general evaluacion --normalizar` repite E39b, `--modelo qwen2.5:7b` usa el modelo local y `"pregunta"` sin opciones, el asistente de A1 (PREREGISTRO §21) |
| `stockcast research --market cartera_total --exp E25` | Cartera simplificada por clase, liquidez y plataforma (E25), prioridad del vehículo diversificado (`--exp E26`), un vehículo por índice (`--exp E27`) número de instrumentos por clase (`--exp E28`) montos de hasta 50 mil pesos (`--exp E29`) y monto mínimo recomendado (`--exp E29b`) |
| `stockcast research --market cartera_total --exp E32d` | Inversión quincenal por plazo con Cetesdirecto y la tarifa de GBM+ (E32d, referencia de los valores de ejemplo del panel); con BBVA, `--exp E32` y `--exp E32c`; renta variable ampliada con ETF del SIC, `--exp E32e`; dólar como candidato, `--exp E34`; todos los ETF y acciones, `--exp E35`; regla de tendencia y ETF inversos, `--exp E36`; 81 instrumentos adicionales, `--exp E37e` |
| `stockcast research --market cartera_total --exp E37` | Resumen de las variantes del universo (E37), tras `stockcast evaluate` de los 13 mercados del grupo «Variantes del universo (E37)»; neutralidad sectorial, `--exp E37c`; plazos largos de los 186 instrumentos, `--market todos_instrumentos --exp E23` |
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

**Reproducibilidad de los datos (`snapshot.py`).** Yahoo Finance ajusta los precios de forma retroactiva y Banxico y
FRED revisan sus series, por lo que una cifra calculada con la caché de una fecha puede no reproducirse con la de otra.
Cada evaluación semanal y cada experimento guardan una copia fechada de los datos del mercado en
`data/snapshots/<mercado>/<fecha>/`, con la huella SHA-256 de cada archivo y la versión del código; el resultado del
experimento (`research_*.json`) registra la copia usada. Para reproducir una cifra:
`STOCKCAST_DATA_DIR=data/snapshots/cartera_total/2026-12-01 stockcast research --market cartera_total --exp E26`. Se
conservan las 8 copias más recientes por mercado (`snapshots.keep`).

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
  research.py            experimentos sobre pronósticos fuera de muestra (E8–E10, E13–E15, E23), carteras balanceadas (E18–E22), cartera simplificada (E25–E29), inversión por plazo (E30–E36) y variantes del universo (E37)
  rebalance.py           rebalanceo de la cartera del usuario hacia una cartera objetivo
  plazos.py              inversión quincenal por plazo: simulación por ventanas, regla de Kataoka y compra de la quincena (E30–E36)
  publication.py         copia de datos de la versión publicada: construcción y descarga en la nube
  simplified.py          cartera simplificada: regla de selección por clase, número dinámico, compra por monto y plataforma (E25–E29)
  assistant.py           asistente de preguntas local: fragmentos de la documentación, búsqueda BM25 y respuesta citada (Ollama)
  snapshot.py            copias fechadas de los datos de cada evaluación (reproducibilidad)
  diagnostics.py         diagnóstico de la señal (D1–D7): factores, bootstrap, SPA, Romano-Wolf, PBO, CPCV
  pipeline.py            reestimación y pronóstico
  parallel.py            ejecución paralela de tareas independientes
  signals.py · tracking.py   señales, órdenes y seguimiento en tiempo real
app/                     panel en Streamlit y textos metodológicos
scripts/                 ejecución diaria (systemd)
.github/workflows/       actualización diaria de la versión publicada (GitHub Actions)
deploy/                  documentación de la versión publicada y alternativas de despliegue
docs/                    registro de experimentos, resultados, variables, literatura, hoja de ruta y presentación
legacy/                  versión LSTM original (referencia histórica)
tests/                   pruebas sin red (pytest)
```

Los datos (`data/`), modelos y resultados (`artifacts/`) y bitácoras (`logs/`) se generan localmente y no se versionan.

## Documentación complementaria

| Documento | Contenido |
|---|---|
| [`docs/GUIA_USUARIO.md`](docs/GUIA_USUARIO.md) | Guía de uso del panel: inversión quincenal por metas, datos requeridos, archivo de la cartera y términos |
| [`docs/GLOSARIO.md`](docs/GLOSARIO.md) | Definición y fuente de 27 instrumentos, medidas y conceptos; fuente del asistente de preguntas |
| [`docs/PREREGISTRO.md`](docs/PREREGISTRO.md) | Registro de experimentos (E1–E42), diagnósticos (D1–D8), restricciones operativas y decisiones; plataforma configurable (§38) |
| [`docs/RESULTS.md`](docs/RESULTS.md) | Resultados por mercado, horizonte y especificación |
| [`docs/presentacion/`](docs/presentacion/README.md) | Fuente de la presentación del proyecto |
| [`docs/VARIABLES.md`](docs/VARIABLES.md) | Diccionario de variables |
| [`docs/PAPERS.md`](docs/PAPERS.md) | Fundamento bibliográfico por tema y bibliografía completa |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Opciones de despliegue y trabajo futuro |
| [`docs/ESTILO.md`](docs/ESTILO.md) | Guía de redacción y terminología |
| [`deploy/README.md`](deploy/README.md) | Versión publicada (GitHub Actions y Streamlit Community Cloud) y alternativas de despliegue |
| [`legacy/README.md`](legacy/README.md) | Versión original con LSTM y motivo de su retiro |

**Autoría.** Ignacio David Vázquez Pérez.
