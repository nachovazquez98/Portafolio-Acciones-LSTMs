# Registro de experimentos y decisiones

Registro de cada experimento evaluado (E1–E20): fecha de definición, hipótesis, especificación, regla de decisión y
resultado. Todas las variantes, incluidas las descartadas, forman parte de la familia de pruebas de su mercado y
cuentan en el Deflated Sharpe, en la prueba SPA y en la probabilidad de sobreajuste. Las especificaciones y los
umbrales se fijaron en `config/settings.yaml` antes de cada estimación; cuando una decisión se tomó después de
observar resultados, se indica de forma explícita.

Criterio de evidencia (sin cambios): IC ≥ 0.02 con p < 0.05; Sharpe long-short neto ≥ 0.3 con p < 0.10 (mercados
candidatos: p < 0.05); evidencia fuerte con Deflated Sharpe ≥ 95%. Activación con evidencia en 3 de las últimas 4
evaluaciones semanales.

## 1. Experimentos sobre el universo y las variables

Sharpe long-short neto de la selección anidada a 1 semana, 2 semanas y 1 mes. Construcción traslapada salvo
indicación de banda.

| Id | Definición | Hipótesis y especificación | Resultado | Decisión |
|---|---|---|---|---|
| E1 | 24-nov-2026 | Las 12 de mayor liquidez en cada fecha reproducen la ventaja de la lista de 12 | −0.49 · −0.28 · −0.03 | Rechazada |
| E1b | 24-nov-2026; datos corregidos el 26-nov (divisiones de acciones, CIK predecesores, Visa y Berkshire) | Regla original del universo: las 12 de mayor capitalización en cada fecha (SEC) | Con banda, oct-2021–nov-2026: 0.26 · 0.16 · 0.44 (no significativo a 1 semana, p = 0.13); lista actual en el mismo periodo: 0.65 · 0.35 · −0.05 | La ventaja de corto plazo de la lista actual depende de su selección ex post |
| E2 | 24-nov-2026 | Mayor amplitud (25, 50 y 100 por liquidez) aumenta el cociente de información (Grinold y Kahn, 2000) | Entre −0.78 y 0.07 | Rechazada |
| E3 | 24-nov-2026 | Dos emisoras por sector | IC 0.014 (prueba preliminar) | Rechazada |
| E4 | 24-nov-2026 | Sólo variables técnicas (20 de 86) | Equivalente al modelo completo | Sin cambio |
| E5 | 24-nov-2026 | México con emisoras deslistadas | Sin fuente gratuita | No realizable |
| E6 | 24-nov-2026 | Fundamentales punto en el tiempo de la SEC (Jiménez-Preciado et al., 2022) | Sin mejora | No adoptada |
| E7 | 26-nov-2026 | Misma regla en todos los mercados: las 20 de mayor liquidez en cada fecha | México 0.77 · 0.40 · 0.42; Reino Unido y Japón sólo a 1 mes (0.33 y 0.37); Alemania sin ordenamiento | Insumo de la especificación principal de México |
| E8 | 26-nov-2026 | Descartar emisoras con peor historial de acierto (dos años, sólo información pasada) | Empeora en EE. UU. (100 emisoras) en los tres horizontes; mixto en México | Rechazada |
| E9 | 26-nov-2026 | Cartera sólo larga frente al universo (razón de información) | Lista actual de EE. UU. 0.73 · 0.60 · 0.97; lista de cada fecha −0.16 · 0.35 · 0.35; México 0.13 · 0.42 · 0.55 | Documenta el efecto de la lista en la estrategia sólo de compra |
| E10 | 26-nov-2026 | Estabilidad frente a recortes de 0 a 63 días del final de la muestra | Lista fija de México: 1 semana entre −0.20 y 0.61; 20 de mayor liquidez: 2 semanas entre 0.40 y 0.85 | Lista fija reemplazada |
| E11 | 26-nov-2026 | Índices de riesgo adicionales: MOVE, VVIX, SKEW, VIX a 3 meses, OVX, VXN, NFCI, STLFSI4 | EE. UU. 0.80 · 0.73 · 0.97 (lista actual); México 0.24 · 0.09 · 0.57 | No adoptada: mejora sólo sobre la lista sesgada |
| E12 | 26-nov-2026 | Familia de liquidez y volumen: Amihud (2002), rotación (Datar et al., 1998), Corwin y Schultz (2012) | IC de EE. UU. de 0.036 · 0.033 · 0.049 a 0.049 · 0.053 · 0.075; México 0.55 · 0.68 · 0.42 frente a 0.24 · 0.27 · 0.30 | Adoptada en ambas especificaciones principales |
| E13 | 26-nov-2026 | Número de emisoras por liquidez elegido de forma anidada | México 0.48 · 0.16 · 0.62; EE. UU. −0.20 · −0.36 · −0.08 | No adoptada |
| E14 | 26-nov-2026 | Banda de no operación (Gârleanu y Pedersen, 2013), ancho = top_k | Mejora en los 9 casos: México 0.24→0.50, 0.48→0.80, 0.18→0.35; EE. UU. 0.74→0.85, 0.34→0.61, 0.29→0.49; p ≤ 0.017 | Adoptada como construcción de cartera |
| E15 | 26-nov-2026 | Objetivo de ordenamiento directo (LambdaRank; Poh et al., 2021) | IC menor en todos los casos; Sharpe mixto | Rechazada |
| E16 | 26-nov-2026 | Deriva posterior al reporte de resultados (Bernard y Thomas, 1989), utilidades de la SEC | 0.92 · 0.62 · 0.82 sobre la lista actual | No adoptada: evaluada sólo sobre la lista sesgada |
| — | 26-nov-2026 | Sorpresas de política monetaria (Bauer y Swanson, 2023) | La serie pública termina el 13-dic-2023 | No realizable para pronóstico |

## 2. Diagnóstico de la señal (no suma pruebas)

D1 atribución a factores con errores de Newey y West; D2 bootstrap estacionario; D3 SPA (Hansen, 2005) y
Romano-Wolf (2005); D4 probabilidad de sobreajuste (Bailey et al., 2017); D5 regímenes; D6 costos por emisora; D7
validación cruzada combinatoria purgada (López de Prado, 2018). Evaluación del 27 de noviembre de 2026.

| Diagnóstico | México principal | EE. UU. principal |
|---|---|---|
| Sharpe e intervalo de 90% (D2) | 0.85 [0.25, 1.47] · 0.80 [0.18, 1.42] · 0.66 [0.18, 1.14] | −0.03 [−0.66, 0.60] · 0.27 [−0.39, 0.91] · 0.47 [−0.21, 1.20] |
| Alfa anual tras factores (D1) | 8.9% (t = 2.07) · 8.5% (t = 2.01) · 5.6% (t = 1.51) | 2.6% · 3.7% · 5.4% (t < 1) |
| Trayectorias CPCV, media (D7) | 0.25 · 0.39 · 0.45, todas positivas | 0.08 · 0.16 · 0.08 |
| SPA de la familia (D3) | p = 0.128 (45 pruebas) | p = 0.200 |
| Probabilidad de sobreajuste (D4) | 0.73 | 0.79 |
| Costos por emisora (D6) | 0.65 · 0.68 · 0.34 | sin cambio relevante |

Lectura: la especificación principal de México supera individualmente todas las pruebas de robustez, pero la
familia completa no rechaza la hipótesis nula (SPA) y la probabilidad de sobreajuste es alta. La especificación se
definió después de observar E7, E10 y E12; su validación debe ser prospectiva.

Hipótesis registrada para validación prospectiva (D5, exploratoria): la señal de 1 y 2 semanas es más rentable en
ciclos de recortes de tasas (EE. UU. 1.11 a 1.35; México 0.49 a 0.59) que en ciclos de alzas (−0.12 a 0.07). No se
incorpora al modelo; se evaluará con datos posteriores al 27 de noviembre de 2026.

## 3. Decisiones del 26 y 27 de noviembre de 2026

1. **Construcción de cartera con banda de no operación** en la simulación, la prueba de permutación y las órdenes
   (E14; Gârleanu y Pedersen, 2013; Novy-Marx y Velikov, 2016).
2. **México:** especificación principal con las 20 emisoras de mayor liquidez en cada fecha y la familia de liquidez
   y volumen (E7, E10, E12, D7). La lista fija de 26 emisoras pasa a referencia sin señales.
3. **EE. UU.:** especificación principal con la regla original del universo aplicada en cada fecha (las 12 de mayor
   capitalización, E1b) y la familia de liquidez y volumen. La lista actual de 12 emisoras pasa a referencia sin
   señales (sesgo de selección; Brown et al., 1992).
4. **Retirados:** exclusión automática de familias (selección no anidada e inestable), filtro por historial (E8),
   LambdaRank (E15) y el estimador de Corwin y Schultz como costo absoluto (sesgo de ~40 pb en emisoras líquidas;
   Abdi y Ranaldo, 2017).
5. **Activación:** ninguna especificación se activa por decisión; la regla de evidencia y la histéresis de 3 de 4
   semanas determinan si emite señales. Al 27 de noviembre de 2026, México está en observación y EE. UU. suspendido.

## 4. Experimentos con otros instrumentos negociables (diseño del 28 de noviembre de 2026)

Diseño fijado antes de cualquier estimación. Instrumentos: ETF que cotizan en EE. UU., negociables en la cuenta de
simulación de Alpaca y, para un inversionista en México, en el Sistema Internacional de Cotizaciones (SIC). Datos:
precios diarios ajustados por distribuciones (Yahoo Finance), tasas de política del BIS, tipos de cambio de Yahoo
Finance (desde diciembre de 2003) y curva del Tesoro de FRED. Cada experimento forma una familia de pruebas propia
en el Deflated Sharpe.

**E17 · Índices de países con variables del banco central propio.**

- Hipótesis: el ciclo monetario y el diferencial de tasas de cada país ordenan los rendimientos de sus índices
  accionarios (Bernanke y Kuttner, 2005; Koijen, Moskowitz, Pedersen y Vrugt, 2018), en un corte transversal más
  amplio que el de las acciones individuales (Asness, Moskowitz y Pedersen, 2013; Bhojraj y Swaminathan, 2006).
- Universo: un ETF por país, el más antiguo de la familia iShares MSCI (40 países; SPY para EE. UU.). Cada ETF entra
  en la fecha de su primera cotización y permanece mientras la mediana de su monto operado en 126 días sea de al
  menos 1 millón de dólares (desfase de un día).
- Variables: las de la especificación vigente (técnicas, liquidez y volumen, mercado, bancos centrales, FRED) más la
  familia «área propia»: variación a 30 y 90 días de la tasa del banco central del país, diferencial frente a la
  Reserva Federal, su variación a 90 días y su posición en el corte transversal, y variación a 21 y 63 días de la
  divisa frente al dólar. Sin dato en el BIS (Singapur, Taiwán, Catar, Emiratos) las variables quedan vacías, sin
  imputación.
- Cartera: long-short de 6 ETF por pata (20% del universo), banda de no operación, 10 pb por operación y 50 pb
  anuales de préstamo; cartera sólo larga frente al promedio equiponderado (análisis E9).
- Regla de decisión: criterio de evidencia de los mercados candidatos (IC ≥ 0.02 con p < 0.05; Sharpe ≥ 0.3 con
  p < 0.05) e histéresis de 3 de 4 semanas. La ablación de la familia «área propia» es descriptiva.
- Limitación conocida: los ETF de Rusia (ERUS, RSX; suspendidos en 2022) y Colombia (GXG) no tienen historia
  disponible; el universo omite esos casos (sesgo de supervivencia acotado a 3 de 43 países).

**E18 · Cartera balanceada multiactivo.**

- Hipótesis: la señal del modelo, usada como inclinación sobre una cartera de paridad de riesgo, mejora la relación
  rendimiento-riesgo frente a la misma cartera sin inclinación. La referencia exigente es 1/N (DeMiguel, Garlappi y
  Uppal, 2009).
- Universo (17 ETF con historia en Yahoo Finance, entrada en la primera cotización): acciones de EE. UU. de gran y
  pequeña capitalización (SPY, IWM), desarrollados (EFA) y emergentes (EEM); Tesoro corto, medio y largo (SHY, IEF,
  TLT), bonos indexados a inflación (TIP) y bonos gubernamentales internacionales (BWX); corporativos de grado de
  inversión (LQD) y de alto rendimiento (HYG), deuda emergente en dólares (EMB) e hipotecarios (MBB); oro (GLD),
  plata (SLV), materias primas (DBC) y bienes raíces (VNQ). Ampliado de 13 a 17 el mismo 28 de noviembre, antes de
  la estimación. Excluidos: bitcoin (sin ETF negociable antes de enero de 2024 y calendario de siete días), ETF que
  replican el mismo activo (IAU, GSG) y deuda mexicana (sin series en Yahoo Finance; véase E19).
- Modelo: la especificación vigente con la curva del Tesoro de FRED y la volatilidad de tasas (MOVE); long-short de
  3 por pata con banda, 5 pb por operación.
- Carteras comparadas, todas sólo largas, rebalanceo semanal, 5 pb sobre la rotación y las mismas fechas fuera de
  muestra:
  1. 1/N.
  2. Paridad de riesgo simple: pesos proporcionales al inverso de la volatilidad de 63 días (Maillard, Roncalli y
     Teïletche, 2010; Asness, Frazzini y Pedersen, 2012). Cartera base de la comparación.
  3. 60/40 (SPY/IEF).
  4. Tendencia: paridad de riesgo sobre los activos con precio por encima de su media de 200 días; el resto, en SHY
     (Faber, 2007; Moskowitz, Ooi y Pedersen, 2012).
  5. Modelo: peso de paridad de riesgo × (1 + λ(2u − 1)), con u la posición (0 a 1) del pronóstico mediano dividido
     entre la volatilidad de 63 días y λ = 0.5, fijado ex ante; renormalizado a 100%. Carteras traslapadas al
     horizonte del pronóstico.
- Regla de decisión: la inclinación se considera candidata para seguimiento prospectivo si la razón de información
  de su rendimiento activo frente a la paridad de riesgo es positiva con p < 0.05 tras la corrección de Holm sobre
  los tres horizontes. Prueba de permutación: posiciones u reasignadas al azar entre activos en cada fecha (300
  réplicas). Se informan rendimiento, volatilidad, Sharpe sobre la tasa a 3 meses y caída máxima de las cinco
  carteras.

**E19 · Cartera balanceada desde la perspectiva de un inversionista en México.**

- Hipótesis: las conclusiones de E18 se mantienen al medir en pesos, con CETES como activo seguro; la cobertura
  natural del peso frente al dólar en episodios de estrés modifica el riesgo de los activos en dólares.
- Datos: rendimientos de los 17 ETF convertidos a pesos con el tipo de cambio USD/MXN (Yahoo Finance); índice de
  rendimiento de mantener CETES a 28 días (Banxico, SIE, el mismo módulo del mercado de CETES). Los ETF son
  accesibles en el SIC; los CETES, en subasta directa.
- Carteras: las cinco de E18, con el mismo pronóstico del modelo (el orden entre activos en dólares no depende de la
  divisa de medición). En la cartera de tendencia, la parte sin tendencia se asigna a CETES 28 en lugar de SHY. Los
  CETES no entran en la paridad de riesgo (su volatilidad casi nula concentraría la cartera).
- Medición: Sharpe sobre CETES 28, volatilidad y caída máxima en pesos; misma prueba de permutación y misma regla de
  decisión que E18.

## 5. Regla de disponibilidad y cartera única (28 de noviembre de 2026)

**Regla de disponibilidad.** Sólo se analizan instrumentos que un inversionista residente en México puede comprar:
deuda gubernamental en Cetesdirecto (o con intermediario), acciones, FIBRAs y ETF locales en la BMV, y ETF extranjeros
listados en el SIC (GBM+, BBVA Trader). La cotización en el SIC se verificó para cada ETF (clave con sufijo .MX). De
57 ETF, 55 cotizan en el SIC; se retiran DBC (materias primas) y NORW (Noruega). DBC se sustituye por GCC (materias
primas, desde 2008, operación diaria en el SIC). [Corrección del 1 de diciembre de 2026: la verificación confundió GCC
con la clave de Grupo Cementos de Chihuahua; GCC no está listado en el SIC y se sustituye por COMT (§15 y §16).] Es una restricción de factibilidad, no de desempeño: E17 y E18 se
reestiman con los universos corregidos. Varios ETF del SIC operan con poco volumen local; el costo de 10 a 25 pb por
operación es un supuesto que debe contrastarse con los diferenciales observados en la plataforma.

**E20 · Cartera única en pesos con todos los instrumentos comprables.**

- Objetivo: administrar una sola cartera y decidir entre qué activos mover recursos, como en la asignación
  estratégica y táctica de la banca patrimonial (Brinson, Hood y Beebower, 1986; Ibbotson y Kaplan, 2000).
- Universo (36 instrumentos, entrada en la primera fecha con dato):
  - Banxico (Cetesdirecto): CETES a 28, 91, 182 y 364 días; Bonos M a 3, 5, 10, 20 y 30 años; Udibonos a 3, 10, 20
    y 30 años. Índices de rendimiento de plazo constante reconstruidos con la tasa de la subasta (fecha de
    liquidación, posterior a la subasta: sin información anticipada), devengo más efecto de primer orden del cambio
    de tasa con la duración de un bono a la par; Udibonos en UDIS convertidos a pesos con el valor diario de la UDI.
  - BMV: NAFTRAC (IPC) y las cinco FIBRAs líquidas (FUNO11, FIBRAPL14, FMTY14, FIBRAMQ12, DANHOS13).
  - SIC: los 17 ETF de E18 (GCC en lugar de DBC; COMT desde el 1 de diciembre de 2026, §16), convertidos a pesos con el tipo de cambio USD/MXN.
- Limitación registrada: la tasa de cada plazo de Bonos M y Udibonos sólo se observa en su subasta; entre subastas el
  índice sólo devenga, lo que subestima su volatilidad y su correlación. Por ello la decisión se toma únicamente con
  el horizonte de 1 mes y rebalanceo mensual.
- Modelo: la especificación vigente (panel con LightGBM, Ridge y ensamble, selección anidada), costo de 20 pb por
  operación.
- Carteras (sólo largas, rebalanceo mensual): presupuesto de riesgo por clase (9 clases: CETES, Bonos M, Udibonos,
  acciones de México, FIBRAs, acciones globales, bonos globales, crédito global, activos reales) con 1/N por clase,
  paridad de riesgo por clase (igual presupuesto por clase, inverso de la volatilidad dentro de cada clase), 60/40
  local (NAFTRAC y Bono M a 10 años), tendencia (la parte sin tendencia, a CETES 28) y paridad de riesgo por clase
  con la inclinación del modelo (λ = 0.5). CETES 28 es el activo seguro y la tasa libre de riesgo; no entra en los
  presupuestos de riesgo.
- Regla de decisión: la inclinación es candidata si su razón de información frente a la paridad de riesgo por clase
  es positiva con p < 0.05 (prueba de permutación, 300 réplicas), a 1 mes.
- Uso operativo: el módulo de rebalanceo compara la cartera actual del usuario con la cartera objetivo elegida y
  propone las operaciones, con banda de tolerancia de 2 puntos porcentuales por activo (Donohue y Yip, 2003; Masters,
  2003) y costos estimados. Las acciones mexicanas individuales se asignan a la clase «acciones de México».

## 6. Resultados de E17 a E20 y decisiones (28 de noviembre de 2026)

Universos definitivos tras la regla de disponibilidad (§5). Selección anidada, cartera con banda de no operación,
periodo fuera de muestra de diciembre de 2018 a noviembre de 2026. Sharpe a 1 semana · 2 semanas · 1 mes.

| Id | Resultado | Decisión |
|---|---|---|
| E17 · países (39 ETF) | IC 0.024 · 0.027 · 0.029 (p = 0.003); Sharpe long-short −0.06 · 0.02 · −0.23, superior a carteras aleatorias (p = 0.02) pero no a cero; pronóstico ingenuo −0.19 a −0.21; Deflated Sharpe ≤ 23% (9 pruebas). Sólo larga frente al promedio de países: razón de información −0.05 · −0.12 · 0.26; frente a ACWI, negativa. La familia «área propia» es la de mayor aporte en la ablación (+0.010 de IC y +0.23 de Sharpe) | Suspendido; evaluación semanal. La política monetaria propia contiene información, pero no compensa los costos |
| Multiactivo (17 ETF) | IC 0.085 · 0.107 · 0.101 (p = 0.003); Sharpe long-short 0.55 (p = 0.030) · 0.56 (p = 0.027) · 0.44 (p = 0.063); Deflated Sharpe 50% · 52% · 39%. Advertencia: una cartera long-short fija (pronóstico ingenuo) obtiene 0.29, pues el corte transversal mezcla primas de distintas clases de activo | En observación (evidencia moderada a 1 y 2 semanas, 1 de 1 evaluaciones); requiere 3 de 4 semanas para emitir órdenes |
| E18 · carteras en dólares | Sharpe sobre la tasa a 3 meses (1 semana): 1/N 0.39; paridad de riesgo 0.03; 60/40 0.72; tendencia −0.09 (caída máxima −8.0%, la menor); modelo 0.02. Razón de información del modelo frente a la paridad de riesgo −0.07 · −0.34 · −0.30 | No adoptada: el modelo supera a inclinaciones aleatorias (p = 0.01) pero no a la cartera sin inclinación |
| E19 · carteras en pesos | Sharpe sobre CETES 28: 1/N −0.15; paridad de riesgo −0.46; 60/40 0.19; tendencia −0.39; modelo −0.47. Sólo la 60/40 superó a CETES ajustando por riesgo; la conversión a pesos duplicó la volatilidad de la paridad de riesgo (5.8% a 11.7%) | No adoptada |
| Cartera única en pesos (36 instrumentos) | IC 0.084 · 0.024 · 0.039 (p = 0.003); Sharpe long-short −0.31 · −0.20 · 0.09 | Suspendida como estrategia long-short; se conserva para asignación y rebalanceo |
| E20 · carteras en pesos, rebalanceo mensual | 1/N por clase: 9.4% anual, volatilidad 5.6%, Sharpe 0.29, caída máxima −7.2%. Paridad de riesgo por clase: 8.5%, 5.3%, 0.15, −7.0%. 60/40 local: 9.4%, 10.7%, 0.19, −16.4%. Tendencia: 8.2%, 3.7%, 0.10, −2.9%. Modelo: 8.0%, 4.5%, 0.06, −5.7%. Razón de información del modelo −0.39 (p = 0.15) | No adoptada. La volatilidad de Bonos M y Udibonos está subestimada (precios de subasta) |

**Lectura.** En los cuatro universos de instrumentos el modelo ordena mejor que el azar, pero ese orden no mejora la
asignación entre clases de activo neta de costos, en línea con DeMiguel, Garlappi y Uppal (2009). Entre las carteras
sin pronóstico, la diversificación por clase en pesos (E20) obtuvo la mejor relación entre rendimiento y caída máxima
(1/N por clase, −7.2%; tendencia, −2.9%), frente a −16.4% de la 60/40 local. El valor práctico de la herramienta en
este frente es la asignación estratégica y el rebalanceo disciplinado, no la predicción.

**Cambio de procedimiento (decisión tomada tras observar resultados, 28 de noviembre de 2026).** La prueba
preliminar usaba sólo Ridge; en el mercado multiactivo descartó un universo con ordenamiento no lineal (Ridge, IC
0.009; LightGBM, 0.07 a 0.09) que en la evaluación completa alcanzó evidencia moderada. La prueba preliminar es un
atajo de cómputo, no un criterio de inferencia: desde esta fecha, si Ridge no la supera, se intenta con LightGBM. Los
mercados descartados antes con Ridge se volverán a cribar al cumplirse su periodo de reevaluación (180 días). El
mercado multiactivo no emite órdenes hasta reunir evidencia prospectiva en 3 de 4 semanas.

**Integración en el sistema.** Países, multiactivo y la cartera única en pesos son mercados del panel
(`gate.panel_markets`): se reestiman a diario con pronósticos informativos y se evalúan cada semana; emiten órdenes
sólo con estado «activo». E18, E19 y E20 se recalculan tras cada comparación de su mercado. La composición vigente de
las cinco carteras se actualiza en cada reestimación y alimenta el módulo de rebalanceo (`stockcast rebalance` y
pestaña «Mi cartera»). Limitación: el rebalanceo no impone montos mínimos ni títulos enteros.

*Modificación del 21 de diciembre de 2026 (regla de operación, no de evaluación).* Los mercados del panel, los
principales y las referencias dejan de reestimarse a diario cuando su estado no es «activo»: se evalúan cada semana
como antes y el panel presenta su ficha (estado, motivo y última validación). Sus carteras vigentes (E18–E20, E25 y
E26) se actualizan a diario con el último cierre sin el modelo de pronóstico, por lo que la cartera «modelo» se omite
mientras el mercado no esté activo. Motivo: reducir cómputo y memoria en la versión publicada sin presentar
pronósticos de especificaciones sin evidencia.

## 7. E21 · Multiactivo sólo de compra (diseño del 28 de noviembre de 2026, antes de la estimación)

- Motivo: la estrategia long-short del multiactivo requiere venta en corto, que en general no está disponible para
  personas físicas en las plataformas del SIC; la versión operable desde México es la sólo de compra.
- Especificación: procedimiento de E9 sobre los pronósticos anidados del multiactivo. Compra semanal de los 3 ETF mejor
  ordenados, carteras traslapadas al horizonte, 5 pb sobre la rotación. Comparación con el promedio equiponderado de
  los 17 ETF (razón de información) y con AOR (cartera balanceada de iShares, 60/40 global).
- Regla de decisión: candidata para seguimiento prospectivo si la razón de información frente al promedio es
  positiva con p < 0.05 tras la corrección de Holm sobre los tres horizontes. Prueba de permutación: 3 ETF elegidos
  al azar en cada fecha con los mismos costos (300 réplicas). Cuenta como 3 pruebas adicionales de la familia
  multiactivo.

**Resultado de E21 (28 de noviembre de 2026).** Diciembre de 2018 a noviembre de 2026, 395 a 398 semanas.

| Horizonte | Sharpe sólo de compra | Razón de información frente al promedio de 17 ETF | p (Holm) | Frente a AOR |
|---|---|---|---|---|
| 1 semana | 0.48 | 0.19 (activo 2.2% anual) | 0.040 | 0.00 |
| 2 semanas | 0.68 | 0.56 (activo 6.6% anual) | 0.009 | 0.39 |
| 1 mes | 0.63 | 0.34 (activo 3.4% anual) | 0.040 | 0.16 |

Decisión según la regla registrada: candidata para seguimiento prospectivo en los tres horizontes. Diagnóstico
descriptivo posterior (no modifica la regla): la cartera compra SPY en 78% a 91% de las semanas e IWM en 58% a 65%; su
ventaja frente al promedio refleja en buena medida una inclinación persistente a acciones de EE. UU., cuyo rendimiento
fue alto en el periodo. Frente a mantener sólo SPY en las mismas fechas, rinde menos (7.8% a 12.8% anual frente a
16.8% a 18.0%; razón de información de −0.30 a −0.75) con una caída máxima similar (−32.5% a −34.4% frente a −31.7%).
En consecuencia, no se presenta como cartera recomendable: el seguimiento prospectivo debe compararla también con
SPY, y la cartera para administrar recursos sigue siendo la cartera única en pesos (E20).

## 8. D8 · Retraso de ejecución (diagnóstico del 28 de noviembre de 2026)

Motivo: la señal se calcula con el cierre del día t (ejecución diaria a las 17:30), por lo que la primera operación
posible ocurre en la sesión siguiente. La liquidación en México es T+1 desde el 27 de mayo de 2024 (Grupo BMV); afecta
la disponibilidad del efectivo, no el precio de ejecución. Procedimiento: mismos pronósticos anidados, misma
construcción (banda y sólo compra) y mismos costos; el rendimiento de cada posición se mide desde el cierre de t + r
(r = 0, 1, 2 días hábiles).

| Mercado y construcción | r = 0 (supuesto actual) | r = 1 | r = 2 |
|---|---|---|---|
| México, long-short con banda (1 sem · 2 sem · 1 mes) | 0.87 · 0.81 · 0.67 | 0.45 · 0.57 · 0.49 | −0.09 · 0.20 · 0.30 |
| México, sólo compra | 1.08 · 0.87 · 0.90 | 0.95 · 0.82 · 0.86 | 0.50 · 0.58 · 0.77 |
| Multiactivo, long-short con banda | 0.56 · 0.57 · 0.45 | 0.64 · 0.57 · 0.42 | 0.64 · 0.63 · 0.59 |
| Multiactivo, sólo compra | 0.49 · 0.70 · 0.64 | 0.52 · 0.72 · 0.61 | 0.68 · 0.74 · 0.65 |

Lectura: la señal long-short de México a 1 semana pierde la mitad de su Sharpe con un día de retraso y desaparece con
dos; la de mayor plazo y la cartera sólo de compra se degradan menos. El patrón es compatible con una reversión de muy
corto plazo asociada a la microestructura de emisoras menos líquidas (rebote entre precios de compra y venta;
Jegadeesh, 1990; Lehmann, 1990). El multiactivo no se degrada. Implicación: las cifras con r = 0 sobrestiman lo
operable en México; el supuesto realista es r = 1. Propuesta pendiente de decisión: adoptar r = 1 como supuesto de
evaluación de todos los mercados y reevaluar el criterio de evidencia.

## 9. Decisiones del 28 de noviembre de 2026: retraso de ejecución, costos de plataforma y perfiles de BBVA

**Retraso de ejecución (adoptado).** Variable dependiente: rendimiento del cierre de t + 1 al de t + 1 + h
(`execution_lag: 1`); la purga de la validación cubre h + 1 días. Todas las comparaciones, diagnósticos y carteras
se reestiman con este supuesto; las cifras previas de este registro corresponden a ejecución en el mismo cierre.

**Costos de plataforma (antes de la reestimación).** Comisiones publicadas: GBM+, hasta 0.25% + IVA por operación;
BBVA Trader, 0.23% + IVA (0.18% + IVA desde 1 millón de pesos); Cetesdirecto, sin comisión. Supuesto para
instrumentos de la BMV y del SIC operados desde México: 30 pb por operación (comisión con IVA más diferencial). Deuda
gubernamental en Cetesdirecto: 5 pb (diferencial de venta anticipada). Se aplica a países, multiactivo y la cartera
única en pesos (con costo por clase de activo); México conserva 25 pb y EE. UU. 10 pb (operación directa en EE. UU.).
No se modela la retención de 10% del ISR sobre ganancias en BMV y SIC ni la retención sobre intereses de la deuda.

**E22 · Perfiles de BBVA Invest con instrumentos comprables.** Cuatro carteras con la proporción deuda/renta variable
publicada por BBVA Invest (PDF con datos al 2 de octubre de 2026): tradicional 100/0, conservador 85/15, moderado
69/31 y agresivo 54/46. Reconstrucción: el tradicional en CETES 28 (BBVA lo invierte en su fondo de liquidez); en los
demás, la parte de deuda se reparte con igual presupuesto de riesgo entre CETES, Bonos M, Udibonos, bonos globales y
crédito global, y la de renta variable entre acciones de México, FIBRAs, acciones globales y activos reales
(inverso de la volatilidad dentro de cada clase). Rebalanceo mensual y costos por clase, como E20. Comparación
descriptiva con los rendimientos netos publicados por BBVA a 12 y 24 meses (BBVA: tradicional 4.04% y 10.66%;
conservador 5.86% y 14.59%; moderado 6.88% y 16.40%; agresivo 7.86% y 18.17%), que ya descuentan comisiones e
impuestos. Uso: opciones de cartera objetivo en el módulo de rebalanceo; no son pruebas de hipótesis.

## 10. E23 · Plazos largos y combinación de plazos (diseño del 28 de noviembre de 2026, antes de la estimación)

- Hipótesis: el modelo ordena también a 3, 6, 9, 12 y 24 meses, y una señal que combina plazos cortos y largos forma
  una cartera más sólida que cualquier plazo aislado (momentum de 3 a 12 meses: Jegadeesh y Titman, 1993; reversión
  de largo plazo: De Bondt y Thaler, 1985; combinación de señales: Grinold y Kahn, 2000).
- Plazos: 63, 126, 189, 252 y 504 días hábiles. Variable dependiente: rendimiento ejecutable (cierre de t + 1 al de
  t + 1 + h), con purga de h + 1 días; misma especificación y selección anidada que los plazos cortos.
- Combinación (fijada ex ante): en cada fecha, promedio de la posición relativa (percentil) del pronóstico mediano en
  los plazos de 1 semana, 2 semanas, 1, 3, 6 y 12 meses, con igual peso.
- Cartera: sólo de compra (operable sin venta en corto), las top_k del mercado, rebalanceo mensual y carteras
  traslapadas al plazo (Jegadeesh y Titman, 1993); la combinación se mantiene un mes. Costos del mercado. Se informa
  también el long-short como referencia.
- Mercados: México, EE. UU., multiactivo, países y cartera única en pesos.
- Regla de decisión: un plazo o la combinación es candidato si la razón de información frente al promedio
  equiponderado del universo es positiva con p < 0.05 tras la corrección de Holm sobre las 6 pruebas de cada mercado
  (prueba de permutación: top_k elegidas al azar, 300 réplicas). Cuenta en la familia de pruebas de cada mercado.
- Limitación anticipada: con el 40% final de la muestra como periodo de prueba (unos 8 a 10 años), el plazo de
  24 meses aporta menos de 5 periodos independientes; su resultado es sólo descriptivo.

## 11. Restricciones operativas verificadas y criterio sólo de compra (28 de noviembre de 2026)

| Restricción | Verificación | Fuente | Consecuencia en el sistema |
|---|---|---|---|
| Venta en corto | Permitida por la regulación mediante préstamo de valores (casas de bolsa, Banxico, Circular 115/2002 y modificaciones); no se encontró documentación de que BBVA Trader o GBM+ la ofrezcan a personas físicas | CNBV; Banxico; páginas de BBVA y GBM | No se ofrece: los mercados operados desde México (México, listas de referencia de México, multiactivo, países, cartera única en pesos) son sólo de compra; el long-short queda como medida de la señal |
| Venta anticipada de deuda gubernamental | Cetesdirecto permite vender CETES, Bonos, Bondes y Udibonos antes del vencimiento, sin penalización y a precio de mercado, con instrucción antes de las 13:00 y hasta tres días hábiles antes del vencimiento; los CETES comprados por domiciliación no se venden antes de su primer vencimiento | cetesdirecto.com | El rebalanceo mensual de la deuda es factible; costo de 5 pb por el precio de mercado. El rebalanceo advierte las dos restricciones |
| Liquidación de los fondos de BBVA | BBVALIQ: el mismo día; BBVAC+, BBVAGF, BBVACR y BBVAC: 48 horas hábiles después de la ejecución | Fichas PDF de cada fondo | Un traspaso desde estos fondos tarda dos días hábiles; compatible con rebalanceo mensual |
| Liquidación en BMV y SIC | T+1 desde el 27 de mayo de 2024 (la página de BBVA aún indica 48 horas) | Grupo BMV | Sólo afecta la disponibilidad del efectivo; la ejecución se modela con un día de retraso |
| Comisiones | GBM+ hasta 0.25% + IVA; BBVA Trader 0.23% + IVA (0.18% + IVA desde 1 millón de pesos); Cetesdirecto sin comisión | GBM; BBVA | 30 pb en BMV y SIC; 5 pb en deuda gubernamental |

**Criterio de evidencia en mercados sólo de compra.** Se conserva el orden (IC ≥ 0.02 con p < 0.05) y se sustituye el
Sharpe long-short por la razón de información de la cartera sólo de compra frente al promedio del universo (umbral de
0.3 y p < 0.05 frente a selecciones al azar con los mismos costos). Sin un Deflated Sharpe propio de esa cartera, el
nivel máximo es «moderada». Fundamento: con restricciones a la venta en corto, la parte aprovechable de una anomalía
es la del lado largo (Miller, 1977; Israel y Moskowitz, 2013).

## 12. Fundamento de las decisiones del 28 de noviembre de 2026

| Decisión | Evidencia propia | Literatura |
|---|---|---|
| Ejecución con un día de retraso | D8: el Sharpe de México a 1 semana cae de 0.87 a 0.45 con un día y a −0.09 con dos; el multiactivo no se degrada | Costo de implementación (Perold, 1988); reversión de corto plazo y rebote de precios en emisoras poco líquidas (Jegadeesh, 1990; Lehmann, 1990; Lo y MacKinlay, 1990) |
| Costos de plataforma de 30 pb | Comisiones publicadas por GBM y BBVA con IVA | Los costos eliminan buena parte de las anomalías de alta rotación (Novy-Marx y Velikov, 2016) |
| Sólo compra en mercados operados desde México | Venta en corto no verificada; E21: la versión sólo de compra del multiactivo supera al promedio, no a SPY | Miller (1977); Israel y Moskowitz (2013) |
| Regla de disponibilidad | 55 de 57 ETF en el SIC; deuda en Cetesdirecto | — (restricción de factibilidad) |
| Perfiles de BBVA como carteras objetivo | Proporciones y rendimientos publicados por BBVA (E22) | La política de asignación explica la mayor parte del desempeño (Brinson, Hood y Beebower, 1986; Ibbotson y Kaplan, 2000) |
| Desglose de fondos por clase en el rebalanceo | Composición «% por activo» de cada ficha | Bandas de tolerancia (Donohue y Yip, 2003; Masters, 2003) |
| Plazos de 3 a 24 meses y combinación (E23) | Pendiente de estimación con regla fijada | Momentum de 3 a 12 meses (Jegadeesh y Titman, 1993); reversión de largo plazo (De Bondt y Thaler, 1985); combinación de señales (Grinold y Kahn, 2000; Asness, Moskowitz y Pedersen, 2013) |

## 13. Resultados con ejecución al día siguiente, costos de plataforma y criterio sólo de compra (28 de noviembre de 2026)

Todos los mercados se reestimaron con la variable dependiente ejecutable (§9). Plazos de 1 semana · 2 semanas · 1 mes;
selección anidada; diciembre de 2018 (o la primera fecha del mercado) a noviembre de 2026.

| Especificación | Orden (IC) | Long-short neto | Sólo compra: razón de información frente al universo | Estado |
|---|---|---|---|---|
| México, 20 de mayor liquidez | 0.056 · 0.064 · 0.048 | 0.46 · 0.35 · 0.39 | −0.06 · −0.11 · **0.33** (p = 0.003) | En observación (1 mes, moderada) |
| México, lista fija de 26 (referencia) | 0.034 · 0.020 · 0.031 | −0.44 · 0.15 · 0.16 | −0.51 · −0.12 · 0.46 | Referencia |
| EE. UU., 12 de mayor capitalización | 0.022 · 0.038 · 0.004 | 0.19 · 0.28 · −0.07 | 0.06 · 0.16 · −0.23 (E9) | Suspendido |
| EE. UU., lista original (referencia) | 0.054 · 0.031 · 0.045 | 1.32 · 0.70 · 0.46 | 1.06 · 0.74 · 0.89 (E9) | Referencia |
| Multiactivo, 17 ETF | 0.081 · 0.089 · 0.069 | −0.03 · 0.29 · −0.09 | −0.75 · 0.13 · −0.30 | Suspendido |
| Países, 39 ETF | 0.018 · 0.007 · 0.031 | −1.20 · −1.70 · −0.79 | −1.67 · −1.39 · −0.21 | Suspendido |
| Cartera única en pesos | 0.066 · 0.046 · 0.013 | −0.65 · −0.14 · −0.31 | −0.93 · −0.06 · 0.03 | Suspendida (asignación y rebalanceo) |

**Lectura.** El retraso de ejecución confirma D8: la ventaja de corto plazo de México se reduce (long-short de 0.85 a
0.46 a 1 semana) y la cartera operable desde México, sólo de compra, tiene evidencia sólo a 1 mes (razón de
información 0.33; Sharpe 0.80; 16.9% anual frente a 13.3% del promedio de las 20 emisoras; caída máxima −25.1% frente a
−30.5%). Con 30 pb por operación, el multiactivo y los países pierden su ganancia de corto plazo. En EE. UU., la lista
elegida hoy amplía su ventaja aparente (mismo periodo, octubre de 2021 a noviembre de 2026, 1 semana: 1.15 frente a
0.23 de la regla en cada fecha), lo que refuerza la conclusión de sesgo de selección (Brown et al., 1992).

**Diagnóstico (D1–D7), México principal.** Intervalo de 90% del Sharpe long-short: [−0.15, 1.09] · [−0.23, 0.92] ·
[−0.13, 0.90] (incluye el cero); alfa tras factores 5.0% · 3.6% · 3.1% anual, no significativo (t ≈ 0.9 a 1.2);
validación combinatoria: media 0.06 · 0.26 · 0.36, con trayectorias negativas sólo a 1 semana; SPA de la familia
p = 0.67; probabilidad de sobreajuste 0.37. EE. UU. principal: intervalos que incluyen el cero, alfa no significativo,
SPA p = 0.24, probabilidad de sobreajuste 0.53.

**Banda de no operación (E14).** Sigue mejorando los 9 casos (p = 0.003 a 0.007): México, lista fija −0.62 → −0.44,
−0.16 → 0.15, −0.04 → 0.16; México, 20 más líquidas 0.05 → 0.44, −0.04 → 0.22, 0.23 → 0.60; EE. UU., lista original
1.07 → 1.32, 0.10 → 0.70, 0.39 → 0.46.

**Carteras balanceadas (E18–E20).** La inclinación del modelo sigue sin mejorar ninguna cartera. E20 en pesos, mensual:
igual peso por clase 8.1% anual (caída −12.0%); tendencia 8.1% (−4.3%); 60/40 local 9.7% (−16.2%); CETES 28 7.9%.

**E22 · Perfiles de BBVA reconstruidos con instrumentos comprables** (acumulado al 18 de septiembre de 2026; BBVA, al 2
de octubre, neto de comisiones e impuestos; los reconstruidos son netos de costos de operación, no de impuestos):

| Perfil | Reconstruido 12 m | BBVA 12 m | Reconstruido 24 m | BBVA 24 m |
|---|---|---|---|---|
| Tradicional (CETES 28 directo frente a BBVALIQ) | 7.4% | 4.0% | 17.4% | 10.7% |
| Conservador | 4.6% | 5.9% | 12.7% | 14.6% |
| Moderado | 6.8% | 6.9% | 17.5% | 16.4% |
| Agresivo | 8.9% | 7.9% | 22.1% | 18.2% |

Lectura: comprar CETES directamente rindió 3.4 puntos más al año que el perfil tradicional de BBVA Invest en los
últimos 12 meses; en los perfiles con renta variable las diferencias son pequeñas y de signo mixto, en un periodo
corto. La comparación es descriptiva: BBVA descuenta impuestos y la reconstrucción no.

**E23 · Plazos largos y combinación (sólo compra, mensual).** Candidatos según la regla (razón de información > 0 con
p de Holm < 0.05):

| Mercado | 3 m | 6 m | 9 m | 12 m | 24 m | Combinación |
|---|---|---|---|---|---|---|
| México | 0.44 | 0.05 | 0.52 | 0.57 | 0.57 | **0.73** (candidata) |
| EE. UU. | −0.10 | −0.23 | −0.10 | 0.13 | 0.22 | −0.54 |
| Multiactivo | **0.36** | **0.35** | **0.50** | **0.66** | **0.73** | **0.48** |
| Países | **0.56** | **0.43** | **0.54** | 0.18 | **0.52** | −0.05 |
| Cartera única en pesos | **0.15** | **0.18** | **0.58** | **0.51** | **0.90** | **0.25** |

Diagnóstico posterior (descriptivo, no modifica la regla): el multiactivo a 12 meses compra SPY en 86% de los meses y
rinde 11.5% anual frente a 17.5% de SPY; los países a 12 meses diversifican (Europa 44%, Asia-Pacífico 35%) pero también
rinden menos que SPY (9.9% frente a 17.5%); la cartera única a 24 meses diversifica entre FIBRAs, deuda y ETF y rinde
10.4% anual con caída máxima de −6.8%, frente a 8.0% de CETES 28, con la volatilidad de la deuda subestimada. La
combinación de plazos en México (24.4% anual, caída −35.6%) es el único candidato de acciones. Ninguno se activa:
pasan a seguimiento prospectivo con comparación adicional frente a SPY y CETES 28.

**Correcciones de cómputo de esta reestimación.** (1) El rendimiento del activo seguro y de la tasa libre de riesgo en
E19 y E20 se mide con el mismo retraso de ejecución que el resto. (2) Un periodo sin tasa libre de riesgo ya no se
rellena con cero en el Sharpe. (3) El Sharpe no se informa cuando la cartera no tiene riesgo frente a la tasa libre
de riesgo (perfil tradicional = CETES 28).

## 14. E24 · Cartera total con todos los instrumentos comprables (diseño del 28 de noviembre de 2026, antes de la estimación)

- Objetivo: que la asignación, el pronóstico y el rebalanceo cubran todos los instrumentos comprables desde México con
  datos públicos, con BBVA como plataforma prioritaria y GBM+ como alternativa.
- Universo: los 36 de la cartera única en pesos (E20); las 26 emisoras del IPC del proyecto (BMV); los 38 ETF de países
  del SIC distintos de SPY; y los ETF de la BMV con datos en Yahoo Finance: MEXTRAC (acciones de México), IVVPESO
  (S&P 500 con cobertura cambiaria) y CSPX (S&P 500, SIC). Total: 103 instrumentos. Los ETF del SIC cotizados en dólares
  se convierten a pesos; IVVPESO y CSPX ya cotizan en pesos.
- Permanencia (punto en el tiempo, desfase de un día): monto operado mediano de 126 días de al menos 2 millones de pesos
  en los instrumentos con volumen; la deuda gubernamental de Banxico, sin volumen publicado, permanece siempre.
- Clases (10): las 9 de E20 más «Acciones por país» (ETF de países); las emisoras de la BMV, MEXTRAC e IVVPESO en
  «Acciones México» o «Acciones globales» según su exposición (IVVPESO y CSPX: acciones globales).
- Costos: 30 pb en BMV y SIC; 5 pb en deuda gubernamental. Sólo compra.
- Evaluación: la misma de E20 (cinco carteras más los cuatro perfiles de BBVA, rebalanceo mensual) y la de E23 (plazos
  de 3 a 24 meses y combinación); mismas reglas de decisión. Familia de pruebas propia.
- Uso: universo del módulo de rebalanceo («Mi cartera»).

**Resultado de E24 · cartera total (103 instrumentos; 28 de noviembre de 2026).** Prueba preliminar no superada (mejor
IC 0.019 con LightGBM, bajo el mínimo de 0.02): mezclar todos los instrumentos diluye el orden, como en E2. Evaluación
completa según el diseño: IC 0.019 · 0.013 · 0.035; sólo compra, razón de información −1.52 · −0.72 · −0.21 (sin
evidencia en plazos cortos). Carteras en pesos (E20, mensual): igual peso por clase 8.6% anual (caída −12.3%);
tendencia 8.1% (−5.6%); 60/40 local 9.7% (−16.2%); CETES 28 7.9%; inclinación del modelo 7.5% (no adoptada, razón de
información −0.53). Perfiles de BBVA reconstruidos a 12 meses: 7.4%, 4.3%, 6.3% y 8.1% (BBVA: 4.0%, 5.9%, 6.9% y 7.9%).
Plazos largos (E23): candidatos a 6, 9, 12 y 24 meses (razón de información 0.61, 0.71, 0.83 y 0.44; p de Holm 0.020);
no a 3 meses ni la combinación. Diagnóstico a 12 meses (descriptivo): 87% en renta variable (países 33%, México 32%,
FIBRAs 13%), 13.9% anual con caída −20.6%, frente a 10.4% del promedio de los 103, 9.1% de NAFTRAC, 8.0% de CETES 28 y
16.9% de SPY. Varios de sus ETF más frecuentes (EIRL, EWO, ENZL) operan con poco volumen, por lo que el costo de 30 pb
puede ser insuficiente. Decisión: universo de «Mi cartera»; los plazos de 6 a 24 meses pasan a seguimiento
prospectivo frente a SPY, NAFTRAC y CETES 28.

## 15. E25 · Cartera simplificada por clase, liquidez y plataforma (diseño del 1 de diciembre de 2026, antes de la estimación)

**Verificación previa de disponibilidad (1 de diciembre de 2026).** Cada ETF del universo se contrastó con el listado
público de emisoras del SIC de BIVA (`biva.mx/emisoras/sic`, 3,836 claves) y con las cotizaciones del SIC en Yahoo
Finance (sufijo `.MX`). Resultado: 54 de los 55 ETF del SIC están listados y activos. **GCC (WisdomTree Enhanced
Commodity) no está listado en el SIC**: la clave «GCC» en la BMV corresponde a Grupo Cementos de Chihuahua, lo que
produjo el falso positivo de la verificación del 28 de noviembre. GCC no es comprable desde México y se sustituye por
**COMT** (iShares GSCI Commodity Dynamic Roll, listado en el SIC, historia desde octubre de 2014). Se incorpora además
**FIBRATC14** (ETF de FIBRAs de BBVA, BMV, desde 2014) como vehículo diversificado de la clase FIBRAs. La disponibilidad
por plataforma no tiene fuente pública instrumento por instrumento: BBVA Trader y GBM+ dan acceso al SIC y a la BMV, por
lo que todo instrumento listado se considera operable en ambas, sujeto a confirmación en el buscador de cada aplicación.

- Objetivo: determinar si una cartera con pocos instrumentos por clase conserva el desempeño de la cartera por clase
  completa, con instrumentos elegidos por una regla verificable (vehículo diversificado, liquidez en México, plazo),
  y si GBM+ aporta algo frente a BBVA.
- Universo: el de E24 con COMT en lugar de GCC y FIBRATC14 añadido (104 instrumentos). Datos en pesos.
- Carteras base: igual peso por clase y tendencia (las de mejor desempeño en E24), con el mismo presupuesto por clase
  que la cartera completa; rebalanceo mensual, ejecución al día siguiente, costos de plataforma (30 pb en BMV y SIC;
  5 pb en deuda), sólo compra. El perfil moderado de BBVA se informa como comparación.
- Regla de selección dentro de cada clase (punto en el tiempo): se repite al inicio de cada año calendario con datos
  anteriores a la fecha.
  1. Vehículo diversificado primero: en Acciones México, NAFTRAC y MEXTRAC antes que emisoras individuales; en FIBRAs,
     FIBRATC14 antes que FIBRAs individuales.
  2. Liquidez en México: monto operado mediano de 252 días en la BMV o en el SIC (cotización `.MX`), que es la liquidez
     relevante para quien compra desde México (Amihud, 2002). Sin operación local, el instrumento queda al final.
  3. Deuda gubernamental (sin volumen publicado): plazo más corto primero (CETES 28, 91, 182, 364; Bonos M y Udibonos
     de 3 años en adelante).
  4. Permanencia: el instrumento elegido se conserva mientras siga entre los 2k primeros de su clase, para no rotar por
     diferencias pequeñas de liquidez.
- Variantes: k = 1, 2 y 3 instrumentos por clase, frente a la cartera completa (todos los instrumentos de la clase).
- Periodo principal: enero de 2016 a octubre de 2026, el anunciado en el plan presentado al usuario antes de estimar
  (la primera redacción de esta sección lo omitió). Sensibilidad: historia completa del panel desde 2000, con menos
  instrumentos disponibles en los primeros años.
- Pronóstico: no interviene (carteras de igual peso por clase y tendencia), por lo que el experimento usa el panel de
  precios y no los pronósticos fuera de muestra.

**Hipótesis y criterios (fijados antes de estimar).**

| # | Hipótesis | Medición | Criterio |
|---|---|---|---|
| H1 | Equivalencia de k instrumentos por clase con la cartera completa | Diferencia de rendimiento anual (simplificada − completa) con intervalo de confianza al 90% por remuestreo estacionario por bloques (Politis y Romano, 1994; bloque medio de 6 meses, 5,000 réplicas); diferencia de caída máxima | Equivalencia demostrada: límite inferior del intervalo > −1 punto anual y caída máxima a lo más 2 puntos peor (prueba de dos unilaterales, Schuirmann, 1987). Equivalencia puntual: sólo las estimaciones puntuales cumplen. Se elige el menor k con equivalencia demostrada; si ninguno la alcanza, el menor con equivalencia puntual, declarado como evidencia débil |
| H2 | Superioridad de la regla de liquidez frente a la selección aleatoria | Rendimiento y Sharpe de la regla frente a 300 selecciones al azar de k = 1 por clase, con el mismo calendario | La regla se adopta si su Sharpe supera la mediana de las selecciones al azar; se informa el percentil |
| H3 | Aporte de GBM+ frente a BBVA | Instrumentos: ninguno exclusivo verificable con fuentes públicas. Costo: 0.25% + IVA (GBM+) frente a 0.23% + IVA (BBVA). Fracciones: GBM informa fracciones de acciones de EE. UU. desde 20 pesos en Trading Global (fuente de 2022) | GBM+ se recomienda para un instrumento sólo si con títulos enteros en BBVA la desviación frente al peso objetivo supera la banda de 2 puntos y las fracciones la corrigen (H4) |
| H4 | Desviación frente a la cartera objetivo con montos reales | Con los precios del último cierre, compra en títulos enteros de la cartera vigente para 50 mil, 200 mil y 1 millón de pesos; deuda en múltiplos del valor nominal (CETES 10 pesos; Bonos M 100 pesos; Udibonos 100 UDIS) | Se informa la desviación total frente a la cartera objetivo y el efectivo sobrante; monto mínimo recomendado: el menor con desviación por instrumento dentro de la banda de 2 puntos |

- Pruebas múltiples: H1 forma una familia de 6 comparaciones (3 valores de k × 2 carteras); la decisión usa intervalos
  al 90% sin ajuste porque se trata de equivalencia (cada comparación debe cumplir por sí misma). Se informan además los
  valores p de diferencia con corrección de Holm (Holm, 1979).
- Referencias de comparación: cartera completa, SPY, NAFTRAC y CETES 28 (compra y mantenimiento) y perfil moderado.
- Fundamento: la cartera 1/N es difícil de superar (DeMiguel, Garlappi y Uppal, 2009); la diversificación adicional
  decrece rápidamente con el número de activos (Evans y Archer, 1968; Statman, 1987), y un ETF amplio ya concentra esa
  diversificación dentro de su clase.
- Limitaciones fijadas de antemano: catálogos de plataforma vigentes, no históricos; la liquidez del SIC en Yahoo
  Finance empieza en 2008–2010 para los ETF antiguos y en 2024 para algunos (p. ej., COMT), por lo que esos quedan al
  final de la regla de liquidez hasta tener historia local; los resultados de E18 a E24 se calcularon con GCC y se
  revisan con la sustitución.
- Uso: ninguno hasta decidir con el usuario; el módulo de rebalanceo y el panel no cambian por este experimento.

**Resultado original de E25 (1 de diciembre de 2026; sustituido por el recálculo de §17, que corrige la rejilla de feriados y la reselección anual; las cifras vigentes son las de §17).** Periodo enero de 2016 a
octubre de 2026 (135 meses), rebalanceo mensual, ejecución al día siguiente, costos de plataforma.

| Cartera | Instrumentos | Rendimiento anual | Caída máxima | Diferencia frente a la completa (IC 90%) | Equivalencia |
|---|---|---|---|---|---|
| Igual peso por clase, completa | ~100 | 8.2% | −12.3% | — | — |
| Igual peso por clase, k = 1 | 10 | 7.4% | −12.2% | −0.8 puntos (−2.1 a 0.4) | puntual |
| Igual peso por clase, k = 2 | 19 | 7.3% | −12.1% | −0.8 (−1.5 a 0.1) | puntual |
| Igual peso por clase, k = 3 | 29 | 8.0% | −13.1% | −0.2 (−0.8 a 0.5) | demostrada |
| Tendencia, completa | ~100 | 6.7% | −8.9% | — | — |
| Tendencia, k = 1 | 10 | 6.6% | −12.1% | −0.1 (−1.0 a 0.8); caída 3.2 puntos peor | no |
| Tendencia, k = 2 | 19 | 6.3% | −11.8% | −0.4 (−1.0 a 0.4); caída 2.9 puntos peor | no |
| Tendencia, k = 3 | 29 | 6.9% | −8.5% | +0.2 (−0.4 a 0.7) | demostrada |

- Referencias del mismo periodo: SPY 15.3% (caída −27.7%), NAFTRAC 6.6% (−34.6%), CETES 28 7.4%, perfil moderado
  reconstruido 6.6% (−10.8%).
- H1: k = 3 es el menor número con equivalencia demostrada en ambas carteras; con 1 o 2 instrumentos por clase la
  cartera de tendencia pierde su menor caída (3 puntos peor) y la de igual peso rinde 0.8 puntos menos. Ninguna
  diferencia es significativa tras Holm. Sensibilidad 2000–2026 (328 meses): con k = 3 la diferencia es −0.8 puntos
  (−1.3 a −0.2) en igual peso y −0.7 (−1.1 a 0.0) en tendencia, con caídas equivalentes; la equivalencia en
  rendimiento no se sostiene en la historia larga, por lo que la evidencia de H1 es moderada.
- H2: la regla de liquidez no supera a la selección al azar en igual peso (percentil 31% del Sharpe) y la iguala en
  tendencia (percentil 52%). Elegir por liquidez no mejora el rendimiento; su justificación es la ejecución (menor
  diferencial de compra y venta), que el backtest no distingue porque cobra el mismo costo a todos los instrumentos.
  Es coherente con la prima por iliquidez de Amihud (2002).
- H3: ningún instrumento es exclusivo de una plataforma con fuentes públicas; BBVA tiene la menor comisión (0.23% +
  IVA frente a 0.25% + IVA). GBM+ ofrece fracciones de acciones y ETF de EE. UU. desde 20 pesos (Trading USA, mediante
  DriveWealth; guía de GBM de 2022 y comparativa de 2026).
- H4 (cartera vigente al 27 de noviembre de 2026, k = 3): desviación total frente a la cartera objetivo con títulos
  enteros en BBVA: 35.8% con 50 mil pesos, 9.0% con 200 mil y 1.6% con 1 millón (igual peso); con fracciones en los ETF
  del SIC (GBM+): 5.3%, 0.8% y 0.1%. La causa es el precio por título: SPY cuesta 14,350 pesos e IWM 5,394, más que el
  3.3% objetivo de una cartera de 200 mil pesos. En deuda, el valor nominal del Udibono (100 UDIS, unos 850 pesos)
  domina la desviación residual con 50 mil pesos. Monto mínimo con títulos enteros (todas las desviaciones dentro de
  2 puntos): 1 millón en igual peso; en tendencia, ninguno de los montos probados (el sobrante en CETES 28 excede 2
  puntos aun con 1 millón, 2.3%).
- Sustitución de GCC por COMT: efecto de +0.1 puntos en la cartera completa (8.1% con GCC, 8.2% con COMT).
- Cartera vigente con k = 3 (igual peso por clase): NAFTRAC, WALMEX y AMX; FUNO, FIBRA Prologis y FIBRA Macquarie;
  CETES 28, 91 y 182; Bonos M de 3, 5 y 10 años; Udibonos de 3, 10 y 20 años; SPY, IWM y EEM; EWJ, EWZ e INDA; SHY, IEF
  y TLT; LQD, HYG y EMB; GLD, SLV y VNQ. MEXTRAC y FIBRATC14 no entran: FIBRATC14 no supera el filtro de permanencia de
  E24 (monto operado de 0.14 millones diarios) y MEXTRAC no superaba el filtro en 2016, cuando se eligieron WALMEX y
  AMX, que la regla de permanencia conserva. Los ETF de crédito y de bonos globales casi no operan en el SIC (monto
  mediano cercano a cero): se compran a precio del mercado de origen con el diferencial del intermediario.
- Decisión: pendiente de acordar con el usuario (sin cambios en el panel ni en el módulo de rebalanceo).

**Hallazgo de reproducibilidad (1 de diciembre de 2026).** La evaluación semanal automática del lunes 30 de noviembre
(`scripts/run_daily.sh`, temporizador `stockcast.timer`) reestimó los mercados con datos actualizados y regeneró E20 de
la cartera total: igual peso por clase 9.5% (caída −10.5%) y tendencia 8.4% (−4.3%) en el mismo periodo (diciembre de
2018 a octubre de 2026), frente a 8.6% (−12.3%) y 8.1% (−5.6%) registrados en §14 el 28 de noviembre. El cálculo es
reproducible con los datos vigentes. La causa no está aislada: candidatos son la actualización de datos (precios
ajustados de Yahoo Finance, series de Banxico) y las correcciones de código del 28 al 30 de noviembre; no se conservó
la versión de datos del 28 para separarlas. Las cifras de §14 corresponden a esa fecha. Pendiente: versionar los datos
de cada evaluación (huella de los archivos de caché) para que toda cifra documentada sea reproducible.

## 16. Decisiones del 1 de diciembre de 2026 y E26 · Prioridad del vehículo diversificado (diseño antes de la estimación)

**Decisiones acordadas con el usuario tras E25.**

1. Corrección de disponibilidad en todo el proyecto: COMT sustituye a GCC en el multiactivo (E18, E19), la cartera
   única en pesos (E20) y la cartera total (E24); FIBRATC14 se incorpora a la cartera total (104 instrumentos). E18 a
   E25 se recalculan con el universo corregido (resultados en §17).
2. Opción «cartera simplificada» en «Mi cartera»: 3 instrumentos por clase como valor predeterminado (equivalencia
   demostrada en E25); 1 y 2 se muestran con la advertencia de que la cartera de tendencia pierde su menor caída.
3. Plataforma: BBVA por omisión; GBM+ sólo para los ETF del SIC cuando el monto invertido es menor a 1 millón de pesos,
   el monto desde el cual la compra en títulos enteros queda dentro de la banda de 2 puntos (E25, H4).
4. Prioridad del vehículo diversificado: experimento E26 (abajo), con diseño fijado antes de estimar.
5. Copia fechada de los datos de cada evaluación y experimento (`stockcast.snapshot`; `data/snapshots/<mercado>/<fecha>`
   con huella SHA-256 por archivo y versión del código). Cada resultado de `research_*.json` registra la copia usada.

**E26 · Diseño.** Motivación (declarada como posterior a E25): con la regla de E25, MEXTRAC no superaba el filtro de
permanencia en enero de 2016; se eligieron WALMEX y AMX, que la regla de permanencia conservó en los años siguientes,
de modo que la clase Acciones México quedó con dos emisoras individuales junto a NAFTRAC.

- Regla evaluada («vehículo estricto»): en cada selección anual, los vehículos diversificados disponibles de la clase
  (Acciones México: NAFTRAC y MEXTRAC; FIBRAs: FIBRATC14) ocupan los primeros lugares con independencia de la
  permanencia; los lugares restantes (k menos los vehículos) siguen la regla de E25 (liquidez en México y permanencia
  entre los 2k primeros de los instrumentos que no son vehículo). Las demás clases no cambian.
- Todo lo demás es idéntico a E25: universo (104, ya corregido en la configuración), periodo principal de enero de 2016
  a octubre de 2026, sensibilidad desde 2000, rebalanceo mensual, ejecución al día siguiente, costos de plataforma,
  sólo compra, igual peso por clase y tendencia, k = 1, 2 y 3.
- Fundamento: una emisora individual conserva riesgo idiosincrásico que un índice amplio diversifica (Evans y Archer,
  1968; Campbell, Lettau, Malkiel y Xu, 2001), y los inversionistas individuales tienden a diversificar de menos
  (Goetzmann y Kumar, 2008).

| # | Hipótesis | Medición | Criterio |
|---|---|---|---|
| H5a | Reducción del riesgo propio de la clase Acciones México con el vehículo estricto | Volatilidad anualizada del rendimiento mensual de la clase en la cartera simplificada (igual peso entre sus instrumentos elegidos), regla estricta frente a regla de E25 | Menor volatilidad con la regla estricta |
| H5b | Conservación de la equivalencia con la cartera completa | Criterio H1 de E25 (límite inferior del IC al 90% > −1 punto anual y caída máxima a lo más 2 puntos peor) | Equivalencia demostrada en ambas carteras |
| H5c | Cambio en el seguimiento de la cartera completa | Error de seguimiento (desviación estándar anualizada de la diferencia mensual de rendimiento frente a la completa) e IC al 90% de su diferencia entre reglas por remuestreo estacionario por bloques (bloque medio de 6 meses, 5,000 réplicas) | Descriptivo |

- Decisión (fijada antes de estimar): la regla estricta sustituye a la de E25 en la cartera simplificada si, con
  k = 3 y en ambas carteras (igual peso por clase y tendencia), se cumplen H5a y H5b. En otro caso se conserva la regla
  de E25. Los valores k = 1 y 2 y la sensibilidad desde 2000 se informan sin intervenir en la decisión.
- Limitaciones fijadas de antemano: NAFTRAC y MEXTRAC replican el mismo índice (S&P/BMV IPC), por lo que con k = 3 la
  clase queda con dos vehículos casi idénticos y una emisora; la cartera completa pondera por igual las emisoras de la
  clase, no por capitalización, por lo que un vehículo ponderado por capitalización puede aumentar el error de
  seguimiento aunque reduzca el riesgo propio de la clase (de ahí que H5c sea descriptivo).

## 17. Resultados del 1 de diciembre de 2026: universo corregido, correcciones de cómputo, E25 y E26

Copias de datos usadas (`data/snapshots/`, huella SHA-256): multiactivo `5c242c60`, cartera única en pesos
`e15cb909`, cartera total `7a5daf5a`. Cada `research_*.json` registra su copia; las cifras de esta sección se
reproducen con `STOCKCAST_DATA_DIR=data/snapshots/<mercado>/2026-12-01`.

**Correcciones de cómputo halladas durante el recálculo** (no cambian el diseño de ningún experimento; corrigen su
implementación):

1. **Feriados en la rejilla de rebalanceo.** Los índices de deuda de Banxico se extienden a todos los días hábiles,
   incluidos los feriados de la BMV (1 de enero, Viernes Santo), en los que ningún otro instrumento cotiza. Cuando una
   fecha de rebalanceo caía en un feriado, toda cartera quedaba ese periodo sólo en deuda: 4 de 136 meses en
   2016–2026 (1-ene-2019, 2-abr-2021, 7-abr-2023, 1-ene-2026) y 9 de 329 desde 2000. Afectaba a los mercados con deuda
   de Banxico (cartera única y cartera total: E20, E22, E23, E24, E25 y las pruebas sólo de compra). Corrección: la
   rejilla usa sólo sesiones con al menos un instrumento de mercado (`simplified.session_counts`, aplicada a todas las
   rejillas); un mercado sólo de deuda (CETES) no cambia.
2. **Selección anual de la cartera simplificada.** Cuando la primera fecha del año era uno de esos feriados, las clases
   sin dato ese día no se volvían a elegir y conservaban la selección del año anterior (2019 y 2026). Corrección: cada
   clase se elige en su primera fecha del año con instrumentos disponibles.
3. **Ventana de E22.** El acumulado «a 12 meses» sumaba 13 periodos mensuales (unos 384 días) y el último rebasaba la
   fecha de corte de BBVA; un corrimiento de 4 días en la rejilla movía el resultado hasta 3 puntos. Corrección: valor
   diario de la cartera (pesos de cada rebalanceo con su deriva por precios, ejecución al día siguiente y costos) leído
   en las fechas exactas de la ventana (2-oct-2025 a 2-oct-2026 y 2-oct-2024 a 2-oct-2026). Verificación: el perfil
   tradicional reproduce CETES 28 directo (7.1%) y el resultado varía a lo más 0.6 puntos a 12 meses entre rejillas
   distintas, frente a 3 puntos antes.
4. **Reproducibilidad.** E25 descargaba cotizaciones al ejecutarse; ahora usa la caché (las cotizaciones locales `.MX`
   se actualizan con `stockcast data`). Una copia con datos distintos dentro del mismo día se guarda como
   `<fecha>_<hhmmss>`, para que toda huella registrada conserve su copia.

Con GCC y la rejilla anterior se reproducen exactamente las cifras de E22 del 28 de noviembre (4.6%, 6.8% y 8.9% a 12
meses): los datos de esa ventana no cambiaron, y la diferencia del hallazgo de reproducibilidad (§15) proviene de la
sustitución de GCC (+0.4 a +1.2 puntos a 12 meses) y de la alineación de la rejilla (corrección 3).

**Sensibilidad a la fase de la rejilla (azar del calendario de rebalanceo; Hoffstein, Faber y Braun, 2020).** Con las
21 rejillas mensuales posibles de 2016–2026, la cartera completa de igual peso por clase rinde de 7.3% a 9.6% anual y
la de tendencia, de 6.2% a 8.4%; la rejilla usada (la primera sesión del periodo) da el mínimo. Las cifras absolutas de
E20, E24 y E25 tienen por ello una incertidumbre de calendario de ±1 punto; las comparaciones entre carteras sobre la
misma rejilla son estables (con k = 3, diferencia frente a la completa de −0.3 a +0.5 puntos en igual peso y de −0.2 a
+0.7 en tendencia, en las 21 fases).

**Mercados reestimados con COMT y la rejilla corregida** (selección anidada; 1 semana · 2 semanas · 1 mes):

| Especificación | Orden (IC) | Sólo compra: razón de información frente al universo | Estado |
|---|---|---|---|
| Multiactivo, 17 ETF | 0.072 · 0.046 · 0.023 | −1.12 · −0.14 · −0.31 | Suspendido |
| Cartera única en pesos, 36 | 0.049 · 0.011 · 0.013 | −1.43 · −0.30 · 0.24 | Suspendida |
| Cartera total en pesos, 104 | 0.015 · 0.012 · 0.044 | −1.53 · −0.90 · −0.05 | Suspendida |

**Carteras balanceadas (E18–E20, mensual a 1 mes; diciembre de 2018 a octubre de 2026).** La inclinación del modelo
no se adopta en ningún mercado (razón de información frente a paridad de riesgo: −0.99 en dólares, −0.96 en pesos,
−0.11 en la cartera única y −0.21 en la cartera total).

| Cartera | Multiactivo en dólares (E18) | Cartera única en pesos (E20) | Cartera total en pesos (E20) |
|---|---|---|---|
| Igual peso por clase | 7.2% (caída −19.8%) | 9.0% (−8.3%) | 9.5% (−9.1%) |
| Igual riesgo por clase | 3.0% (−16.7%) | 8.4% (−9.4%) | 9.0% (−9.2%) |
| 60/40 | 10.5% (−21.0%) | 8.9% (−14.2%) | 8.9% (−14.2%) |
| Tendencia | 1.6% (−9.9%) | 7.8% (−5.4%) | 7.9% (−6.0%) |
| Inclinación del modelo | 2.0% (−15.7%) | 8.2% (−6.1%) | 8.7% (−8.8%) |
| CETES 28 | — | 7.9% | 7.9% |

**E22 corregido · Perfiles de BBVA reconstruidos con la cartera total** (2 de octubre de 2026; BBVA, neto de comisiones
e impuestos; reconstruido, neto de costos de operación, sin impuestos):

| Perfil | Reconstruido 12 m | BBVA 12 m | Reconstruido 24 m | BBVA 24 m |
|---|---|---|---|---|
| Tradicional (CETES 28 directo frente a BBVALIQ) | 7.1% | 4.0% | 17.5% | 10.7% |
| Conservador | 3.5% | 5.9% | 12.4% | 14.6% |
| Moderado | 5.8% | 6.9% | 16.4% | 16.4% |
| Agresivo | 7.9% | 7.9% | 20.2% | 18.2% |

Lectura: CETES directo sigue rindiendo 3.1 puntos más al año que el perfil tradicional; en los perfiles con renta
variable, la reconstrucción rinde menos que BBVA a 12 meses en el conservador y el moderado y lo iguala en el agresivo,
y a 24 meses las diferencias son de −2.2 a +2.0 puntos. Comparación descriptiva.

**E23 · Plazos largos (sólo compra, mensual; candidatos con p de Holm < 0.05).** Multiactivo: ningún candidato (razón
de información 0.01 a 0.38; p de Holm ≥ 0.08), frente a todos los plazos el 28 de noviembre. Cartera única en pesos:
sólo la combinación de plazos (0.02; p = 0.020), con rendimiento de 9.0% y caída de −26.2%. Cartera total: 6, 9 y 12
meses (0.44, 0.71 y 0.66; p de Holm 0.033 a 0.040), con 12.9% a 13.9% anual y caídas de −18.5% a −25.2%; 24 meses deja
de ser candidato (p = 0.053). La sustitución de GCC y la actualización de datos cambian los candidatos del
multiactivo, lo que refuerza que ninguno se active sin seguimiento prospectivo.

**E25 recalculado (rejilla corregida; enero de 2016 a octubre de 2026, 133 meses).** Sustituye las cifras de §15.

| Cartera | Instrumentos | Rendimiento anual | Caída máxima | Diferencia frente a la completa (IC 90%) | Equivalencia |
|---|---|---|---|---|---|
| Igual peso por clase, completa | ~100 | 7.3% | −10.1% | — | — |
| Igual peso, k = 1 | 10 | 7.3% | −8.2% | −0.0 (−1.06 a 1.00) | puntual |
| Igual peso, k = 2 | 19 | 7.1% | −9.7% | −0.2 (−1.01 a 0.74) | puntual |
| Igual peso, k = 3 | 29 | 7.5% | −11.0% | +0.2 (−0.46 a 0.80) | demostrada |
| Tendencia, completa | ~100 | 6.2% | −6.8% | — | — |
| Tendencia, k = 1 | 10 | 6.8% | −5.4% | +0.7 (−0.26 a 1.57) | demostrada |
| Tendencia, k = 2 | 19 | 6.3% | −6.0% | +0.2 (−0.69 a 1.08) | demostrada |
| Tendencia, k = 3 | 29 | 6.4% | −5.5% | +0.3 (−0.36 a 0.87) | demostrada |

- Referencias del mismo periodo: SPY 15.5% (caída −25.5%), NAFTRAC 6.0% (−32.6%), CETES 28 7.5%, perfil moderado
  reconstruido 5.6% (−10.5%).
- H1: k = 3 sigue siendo el menor número con equivalencia demostrada en ambas carteras. Con 1 o 2 instrumentos por
  clase, la de tendencia ahora es equivalente y la de igual peso queda en equivalencia puntual (límite inferior de
  −1.06 y −1.01 puntos, apenas fuera del margen de −1). Sensibilidad 2000–2026 (325 meses): con k = 3 la diferencia es
  −0.85 puntos (−1.28 a −0.18) en igual peso y −0.78 (−1.19 a −0.14) en tendencia, con caídas equivalentes
  (equivalencia puntual); con k = 1 y 2 en igual peso, −2.1 y −1.6 puntos (sin equivalencia). Fases de la rejilla:
  equivalencia demostrada con k = 3 en 18 de 21 fases en igual peso (las 3 restantes por caída máxima hasta 2.9
  puntos peor) y en las 21 en tendencia. La advertencia del panel para k = 1 y 2 se actualiza con estas cifras.
- H2: en igual peso, la regla de liquidez queda en el percentil 48% del Sharpe de 300 selecciones al azar (no
  superior); en tendencia, en el 67% (regla adoptada). Se mantiene la lectura de §15: elegir por liquidez no mejora
  el rendimiento; su justificación es la ejecución.
- H4 (cartera vigente al 1 de diciembre de 2026, k = 3): desviación total con títulos enteros en BBVA frente a
  fracciones en los ETF del SIC con GBM+: igual peso 33.4% y 5.4% con 50 mil pesos, 10.0% y 0.8% con 200 mil, 1.8% y
  0.1% con 1 millón; tendencia 22.8% y 2.5%, 9.9% y 0.8%, 1.7% y 0.2%. Monto mínimo con títulos enteros: 1 millón en
  ambas carteras. Se confirma la regla de plataforma de §16.
- Cartera vigente (igual peso, k = 3, selección de enero de 2026): Acciones México: NAFTRAC, WALMEX y GFNORTE;
  Acciones globales: SPY e IVVPESO; Acciones por país: EWJ, EWZ e INDA; Activos reales: GLD, SLV y VNQ; CETES 28, 91 y
  182; Bonos M de 3, 5 y 10 años; Udibonos de 3, 10 y 20 años; Bonos globales: SHY, IEF y TLT; Crédito global: LQD,
  HYG y EMB; FIBRAs: FUNO, FIBRA Prologis y FIBRA Macquarie (29 instrumentos). Observación: en Acciones globales la
  regla de liquidez eligió en enero SPY, CSPX e IVVPESO, tres vehículos del S&P 500; CSPX no está disponible al cierre
  vigente, por lo que la clase queda sólo en el S&P 500 y sin IWM ni EEM. Es la misma limitación de NAFTRAC y MEXTRAC:
  la regla no distingue vehículos que replican el mismo índice.

**E26 · Resultado (rejilla corregida).**

| k | Cartera | Volatilidad de Acciones México: E25 → estricta | Rendimiento anual | Caída máxima | Equivalencia (estricta) |
|---|---|---|---|---|---|
| 1 | Igual peso / tendencia | 16.1% → 16.1% | sin cambio | sin cambio | puntual / demostrada |
| 2 | Igual peso | 18.5% → 17.7% | 7.1% → 7.4% | −9.7% → −9.7% | demostrada |
| 2 | Tendencia | 18.5% → 17.7% | 6.3% → 6.4% | −6.0% → −6.6% | demostrada |
| 3 | Igual peso | 16.3% → 21.2% | 7.5% → 7.3% | −11.0% → −13.0% | no |
| 3 | Tendencia | 16.3% → 21.2% | 6.4% → 6.5% | −5.5% → −6.8% | demostrada |

- H5a no se cumple con k = 3 (la volatilidad de la clase sube 4.9 puntos) y H5b no se cumple en igual peso (caída 2.9
  puntos peor que la completa). H5c: el error de seguimiento frente a la completa sube de 1.53 a 1.73 puntos en igual
  peso (IC 90% de la diferencia: +0.05 a +0.36) y no cambia en tendencia (−0.05 a +0.11).
- Mecanismo (selección anual de la clase): con la regla de E25, la clase fue NAFTRAC, WALMEX y CEMEX en 2016–2020,
  NAFTRAC, WALMEX y MEXTRAC en 2021–2022 y NAFTRAC, WALMEX y GFNORTE en 2023–2026. Con la regla estricta, MEXTRAC ocupa
  un lugar desde 2017 (salvo 2023–2025, cuando no superó el filtro de permanencia de 2 millones diarios; su monto
  operado mediano fue de 1.6 a 17.9 millones según el año) y queda un solo lugar para emisoras: la permanencia conserva
  la más líquida, CEMEX (volatilidad anual de 35.1%), y sale WALMEX (17.8%). Con dos vehículos del mismo índice
  (correlación mensual de 0.92 entre MEXTRAC y NAFTRAC; volatilidad de 15.7% y 15.5%), el lugar restante concentra el
  riesgo de la clase en una emisora volátil.
- En la historia desde 2000 con k = 1, la regla estricta sí reduce la volatilidad de la clase (28.9% → 19.8%) y eleva
  el rendimiento (8.3% → 9.4%): de 2000 a 2003 NAFTRAC no estaba disponible en el panel y, con la regla de E25, la
  permanencia conservó la emisora elegida entonces después de su incorporación. Es descriptivo (la decisión se fijó con k = 3 en el periodo principal).
- **Decisión (regla fijada en §16): se conserva la regla de E25** (`simplified.STRICT_VEHICLE = False`).

**Uso.** «Mi cartera» ofrece la cartera simplificada con k = 3 por omisión (1 y 2 con advertencia), en igual peso por
clase o tendencia, con operaciones en títulos (enteros en BBVA, deuda en múltiplos del valor nominal, fracciones de ETF
del SIC en GBM+ con menos de 1 millón de pesos). La composición vigente se recalcula en cada ejecución diaria de la
cartera total (`allocation_simplified.parquet`).

**Pendiente propuesto (no ejecutado).** E27: un solo vehículo por índice subyacente dentro de cada clase (S&P 500:
SPY, CSPX, IVVPESO; IPC: NAFTRAC, MEXTRAC), para que los k lugares diversifiquen. Requiere diseño previo.

## 18. E27 · Un solo vehículo por índice y E28 · Número de instrumentos por clase (diseño del 1 de diciembre de 2026, antes de la estimación)

**Motivación (posterior a E25 y E26, declarada como tal).** La regla de E25 eligió en 2026 SPY, CSPX e IVVPESO, tres
vehículos del S&P 500, y en 2021–2022 NAFTRAC y MEXTRAC, dos vehículos del IPC: los k lugares de una clase no
diversifican cuando dos de ellos replican el mismo índice. El número de instrumentos por clase (k = 3) se eligió entre
1, 2 y 3; los valores mayores y un número distinto por clase no se evaluaron.

**Grupos de vehículos del mismo índice (fijados antes de estimar).** Se agrupan por índice subyacente declarado en el
prospecto; dentro de cada grupo se distingue la exposición cambiaria, verificada con datos (rendimientos mensuales de
2016 a noviembre de 2026):

| Índice | Sustitutos (misma exposición en pesos) | Variante con cobertura cambiaria | Verificación |
|---|---|---|---|
| S&P 500 | SPY (SIC, convertido a pesos), CSPX (SIC, pesos) | IVVPESO | IVVPESO: correlación de 0.985 con SPY en dólares y de 0.63 con SPY en pesos; CSPX: 0.83 con SPY en pesos |
| S&P/BMV IPC | NAFTRAC, MEXTRAC | — | Correlación de 0.92 |

Ningún otro par de la misma clase replica el mismo índice (los ETF de países, de bonos y de crédito siguen índices
distintos; FIBRATC14 replica un índice de FIBRAs y las FIBRAs son emisoras individuales).

### E27 · Un solo vehículo por índice

**Nivel individual: qué vehículo representa a cada índice.** En cada selección anual (punto en el tiempo, con datos
anteriores a la fecha) se conserva un solo vehículo por índice:

1. Entre sustitutos (misma exposición cambiaria) se elige el de **menor costo neto**: mayor rendimiento total en pesos
   de los 3 años previos (756 sesiones; al menos 504 con dato). Como replican el mismo índice, la diferencia de
   rendimiento mide comisión, costo de réplica y diferencias de cotización (Elton, Gruber, Comer y Li, 2002). Requisito
   de liquidez: monto operado mediano en México de al menos 2 millones de pesos diarios (filtro de E24). Si menos de
   dos sustitutos tienen 3 años de historia, decide la liquidez en México (regla de E25).
2. Entre variantes de exposición cambiaria (S&P 500 en pesos frente a IVVPESO) se conserva la más líquida en México
   (regla de E25): no hay evidencia en este proyecto para preferir la cobertura cambiaria; esa decisión es de asignación
   y queda fuera de E27.
3. Los demás vehículos del índice quedan fuera de la selección de ese año; el resto de la regla de E25 no cambia
   (vehículo diversificado primero, liquidez en México, plazo en la deuda, permanencia entre los 2k primeros).

| # | Hipótesis | Medición | Criterio |
|---|---|---|---|
| H6 | Capacidad del costo neto pasado para anticipar el del año siguiente | En cada año y grupo de sustitutos, diferencia de rendimiento en pesos de los 12 meses siguientes entre el vehículo de menor costo pasado y el más líquido (cuando difieren); también frente al promedio del grupo (elección al azar) | Se usa el costo neto si la diferencia media frente al más líquido es ≥ 0; en otro caso, la liquidez |

**Nivel de grupo: si la regla mejora la cartera.** Regla «un vehículo por índice» frente a la regla de E25, con todo
lo demás idéntico a E25 (universo de 104, enero de 2016 a octubre de 2026, sensibilidad desde 2000, rebalanceo
mensual, ejecución al día siguiente, costos de plataforma, sólo compra, igual peso por clase y tendencia, k = 1, 2 y 3).
La referencia es la misma cartera completa de E25 (los 104 instrumentos), para no cambiar la meta de comparación.

| # | Hipótesis | Medición | Criterio |
|---|---|---|---|
| H7a | Aumento de la diversificación de la clase | Índices distintos entre los elegidos de Acciones globales y Acciones México; volatilidad anualizada de cada clase | Descriptivo (el efecto es mecánico) |
| H7b | Conservación de la equivalencia con la cartera completa | Criterio H1 de E25 (límite inferior del IC al 90% > −1 punto anual; caída máxima a lo más 2 puntos peor) | Demostrada con k = 3 en ambas carteras |
| H7c | Robustez a la fecha de rebalanceo | Las 21 fases de la rejilla mensual (Hoffstein, Faber y Braun, 2020), k = 3 | Equivalencia demostrada en al menos 14 de 21 fases en cada cartera |
| H7d | Cambio en el seguimiento de la completa | Error de seguimiento e IC al 90% de su diferencia entre reglas (remuestreo estacionario, bloque 6, 5,000 réplicas) | Descriptivo |

- Decisión: la regla «un vehículo por índice» sustituye a la de E25 si se cumplen H7b y H7c. El aumento de
  diversificación es mecánico; la regla se adopta si no cuesta equivalencia.
- Limitaciones fijadas de antemano: el precio ajustado de Yahoo Finance reinvierte el dividendo bruto, por lo que no
  descuenta la retención de impuestos sobre dividendos de un ETF que reparte (SPY) frente a uno que acumula (CSPX);
  con un dividendo cercano a 1.3% anual, una retención de 10% equivale a unos 0.13 puntos anuales a favor de SPY en la
  medición. Las cotizaciones de vehículos poco operados (MEXTRAC, CSPX) pueden no actualizarse a diario, lo que reduce
  su correlación medida con el índice. H6 tiene pocas observaciones (un dato por año y grupo) y es de apoyo, no de
  inferencia.

### E28 · Número de instrumentos por clase (fijo o dinámico)

**Fundamento.** El riesgo de una cartera de igual peso con k activos de una clase es, en promedio,
σ²(k) = cov̄ + (σ̄² − cov̄)/k: decrece con k hacia la covarianza media de la clase (Elton y Gruber, 1977). Por ello el
número necesario depende de la clase: pocos cuando los instrumentos se mueven casi igual (deuda de plazos cercanos,
vehículos amplios) y muchos cuando cada uno conserva riesgo propio elevado (emisoras individuales; Campbell, Lettau,
Malkiel y Xu, 2001; Domian, Louton y Racine, 2007). Statman (1987) propone agregar activos mientras la reducción de
riesgo compense su costo. Con la regla de selección del resultado de E27:

- **Número fijo por clase:** k = 1 a 10, 15, 20 y 30 (una clase con menos instrumentos usa todos los disponibles), sin
  tope predeterminado: con k = 30 sólo Acciones por país difiere de la cartera completa.
- **Número dinámico por clase (Elton y Gruber, 1977, con la covarianza observada):** en cada selección anual, con los
  rendimientos mensuales en pesos de los 36 meses previos (al menos 24 por instrumento), para cada clase se calcula el
  error de seguimiento ex ante de los k primeros de su orden (igual peso) frente a la clase completa (igual peso),
  ET(k) = √(12 · (w_k − w_N)′ Σ (w_k − w_N)), y se elige el menor k con ET(k) ≤ τ. La permanencia se aplica después
  (el elegido se conserva mientras siga entre los 2k primeros). Umbral principal τ = 5% anual, derivado del margen de
  equivalencia: con 10 clases de igual presupuesto y errores independientes, el seguimiento de la cartera es cercano
  a τ/√10 = 1.6%, y con unos 10.8 años la mitad del IC al 90% de la diferencia media es 1.645 · 1.6% / √10.8 ≈ 0.8
  puntos, dentro del margen de 1 punto; τ = 6.3% lo agotaría. Sensibilidad: τ = 2.5% y 10% (descriptivas).

| # | Criterio (todos fijados antes de estimar) | Medición |
|---|---|---|
| (a) | Equivalencia con la cartera completa | Criterio H1 de E25, demostrada en igual peso y en tendencia (enero de 2016 a octubre de 2026) |
| (b) | Robustez a la fecha de rebalanceo | Equivalencia demostrada en al menos 14 de las 21 fases en cada cartera |
| (c) | Historia larga | Diferencia de rendimiento desde 2000 frente a la completa ≥ −1 punto anual en ambas carteras |
| (d) | Compra con montos reales | Desviación de la compra en BBVA (títulos enteros) y GBM+ (fracciones en ETF del SIC) con 50 mil, 200 mil, 1 y 2 millones de pesos; monto mínimo con la compra dentro de la banda de 2 puntos |

- Decisión: se recomienda, entre los candidatos (fijos y dinámico con τ = 5%) que cumplen (a), (b) y (c), el de
  **menor número medio de instrumentos** en el periodo principal; con igual número, el de menor error de seguimiento.
  Si el dinámico cumple con menos instrumentos (o igual número y menor seguimiento), se adopta el dinámico. El criterio
  (d) se informa y fija el umbral de plataforma (monto bajo el cual GBM+ corrige la desviación). Si ningún candidato
  cumple, se informa y se conserva k = 3.
- Limitaciones fijadas de antemano: la referencia (cartera completa) conserva los vehículos duplicados; la
  equivalencia es una prueba de no inferioridad de rendimiento y caída, no de igualdad de composición; el seguimiento
  ex ante usa igual peso aunque la cartera de tendencia pondere por el inverso de la volatilidad; los candidatos se
  comparan sobre la misma muestra, de modo que el elegido conserva un sesgo de selección pequeño (criterios de
  aceptación fijos en lugar de elegir el mejor rendimiento).

## 19. Resultados de E27 y E28 (1 de diciembre de 2026)

Copia de datos: `cartera_total/2026-12-01_173500` (ambos experimentos). Periodo principal de enero de 2016 a octubre
de 2026 (133 meses). Cartera completa de referencia: con igual peso por clase, 7.29% anual y caída máxima de −10.1%;
con tendencia, 6.15% anual y caída máxima de −6.8%.

### E27 · Un solo vehículo por índice: no se adopta

**Nivel individual (H6).** Hay 6 observaciones con al menos dos sustitutos con 3 años de historia y liquidez mínima
(S&P 500 de 2021 a 2025; IPC en 2021). El vehículo de menor costo pasado y el más líquido difieren en 2 de ellas: en
2021, CSPX en lugar de SPY (+0.6 puntos en los 12 meses siguientes) y MEXTRAC en lugar de NAFTRAC (−7.4 puntos).
Diferencia media: −3.5 puntos; frente al promedio del grupo, −0.2 puntos. **Criterio: liquidez** (regla de E25). Con
tan pocas observaciones y cotizaciones poco actualizadas (MEXTRAC), el resultado no permite afirmar que el costo
pasado anticipe el siguiente año.

**Nivel de grupo (H7).**

| k | Cartera | E25 → un vehículo por índice: rendimiento | Caída máxima | IC 90% frente a la completa | Equivalencia |
|---|---|---|---|---|---|
| 1 | Igual peso | 7.27% → 7.27% | −8.2% → −8.2% | −1.02 a 0.98 | puntual → puntual |
| 1 | Tendencia | 6.80% → 6.80% | −5.4% → −5.4% | −0.27 a 1.56 | demostrada → demostrada |
| 2 | Igual peso | 7.13% → 7.04% | −9.7% → −9.4% | −1.13 a 0.68 | puntual → puntual |
| 2 | Tendencia | 6.34% → 6.47% | −6.0% → −5.7% | −0.55 a 1.20 | demostrada → demostrada |
| 3 | Igual peso | 7.46% → 7.36% | −11.0% → −12.7% | −0.71 a 0.87 | demostrada → **no** |
| 3 | Tendencia | 6.42% → 6.47% | −5.5% → −5.7% | −0.33 a 0.95 | demostrada → demostrada |

- H7a (k = 3): en Acciones globales, los índices distintos suben de 2.4 a 2.7 en promedio (2026: SPY, IWM y EEM en
  lugar de SPY, CSPX e IVVPESO), pero la volatilidad de la clase sube de 14.2% a 14.9%: IWM es más volátil en pesos
  (19.1% anual de 2016 a 2026, frente a 14.8% de SPY y 15.0% de EEM), e IVVPESO, con cobertura cambiaria, se mueve
  distinto de SPY en pesos (correlación mensual de 0.63), de modo que ya diversificaba el riesgo cambiario de la clase. En Acciones México, sin MEXTRAC
  la permanencia conserva a CEMEX (2026: NAFTRAC, WALMEX y CEMEX en lugar de GFNORTE) y la volatilidad sube de 16.3% a
  18.8%.
- H7b no se cumple: en igual peso, la caída es 2.6 puntos peor que la completa (margen: 2). H7c no se cumple:
  equivalencia demostrada en 6 de 21 fases en igual peso (regla de E25: 18 de 21) y en 21 de 21 en tendencia.
- H7d: el error de seguimiento sube de 1.53 a 1.69 puntos en igual peso (IC 90% de la diferencia: +0.03 a +0.30) y no
  cambia en tendencia (−0.03 a +0.11).
- Sensibilidad desde 2000 (k = 3): diferencia frente a la completa casi idéntica entre reglas (igual peso 9.50% →
  9.46%; tendencia 8.34% → 8.39%).
- **Decisión (regla fijada en §18): se conserva la regla de E25.** Eliminar el duplicado por sí solo no diversifica
  mejor en pesos: el lugar liberado lo ocupa el siguiente instrumento más líquido, que puede ser más volátil.

### E28 · Número de instrumentos por clase: se recomienda el número dinámico (τ = 5%)

| Candidato | Instrumentos medios | Igual peso: rendimiento · caída (frente a la completa) | IC 90% | Tendencia: rendimiento · caída | Fases equivalentes (igual peso / tendencia) | Desde 2000 (igual peso / tendencia) | Monto mínimo en BBVA | Cumple (a)–(c) |
|---|---|---|---|---|---|---|---|---|
| k = 1 | 9.8 | 7.27% · −8.2% (+1.9) puntual | −1.06 a 1.00 | 6.80% · −5.4% | 8 / 18 | −2.05 / −0.86 | 1 millón | no |
| k = 2 | 19.4 | 7.13% · −9.7% (+0.4) puntual | −1.02 a 0.72 | 6.34% · −6.0% | 7 / 14 | −1.58 / −0.90 | 1 millón | no |
| k = 3 | 29.1 | 7.46% · −11.0% (−0.9) | −0.45 a 0.82 | 6.42% · −5.5% | 18 / 21 | −0.85 / −0.78 | 1 millón | sí |
| k = 4 | 38.8 | 7.35% · −11.3% (−1.2) | −0.55 a 0.68 | 6.27% · −6.0% | 20 / 21 | −0.73 / −0.50 | 2 / 1 millones | sí |
| k = 5 | 43.8 | 7.21% · −12.1% (−2.0) | −0.66 a 0.50 | 6.16% · −6.5% | 16 / 21 | −0.66 / −0.54 | 2 millones | sí |
| k = 6 | 45.9 | 7.64% · −11.9% (−1.8) | −0.24 a 0.93 | 6.37% · −6.6% | 20 / 21 | −0.33 / −0.32 | 2 millones | sí |
| k = 7 | 47.9 | 7.41% · −12.1% (−2.0) no | −0.42 a 0.62 | 6.21% · −6.7% | 18 / 21 | −0.38 / −0.44 | 2 millones | no |
| k = 8 | 49.8 | 7.50% · −12.2% (−2.1) no | −0.32 a 0.69 | 6.23% · −7.0% | 16 / 21 | −0.21 / −0.33 | 2 millones | no |
| k = 9 | 51.8 | 7.28% · −12.4% (−2.3) no | −0.52 a 0.50 | 6.30% · −6.6% | 12 / 21 | −0.23 / −0.38 | 2 millones | no |
| k = 10 | 53.7 | 7.23% · −11.8% (−1.7) | −0.49 a 0.37 | 6.18% · −6.5% | 19 / 21 | −0.13 / −0.23 | 2 millones | sí |
| k = 15 | 63.5 | 7.28% · −11.1% (−1.0) | −0.24 a 0.23 | 6.19% · −6.9% | 21 / 21 | −0.06 / −0.08 | 2 millones | sí |
| k = 20 | 73.2 | 7.27% · −10.0% (+0.1) | −0.19 a 0.15 | 6.11% · −7.0% | 21 / 21 | −0.06 / −0.04 | 5 / 2 millones | sí |
| k = 30 | 88.6 | 7.20% · −10.1% (0.0) | −0.23 a 0.04 | 6.16% · −6.9% | 21 / 21 | −0.11 / −0.06 | 5 millones | sí |
| **Dinámico, τ = 5%** | **24.9** | **7.19% · −10.7% (−0.6)** | **−0.62 a 0.43** | **6.47% · −6.0%** | **20 / 20** | **−0.46 / −0.15** | **2 millones** | **sí** |
| Dinámico, τ = 2.5% (sensibilidad) | 58.4 | 7.23% · −10.3% (−0.2) | −0.35 a 0.23 | 6.22% · −7.3% | 21 / 21 | −0.36 / −0.28 | 2 millones | sí |
| Dinámico, τ = 10% (sensibilidad) | 12.7 | 7.80% · −8.1% (+2.0) | −0.35 a 1.33 | 6.80% · −5.1% | 19 / 19 | −1.62 / −0.80 | 1 millón | no |

Fases: de 21 rejillas. Con el número dinámico, la única fase sin equivalencia demostrada (la tercera) es la misma en
ambas carteras, con equivalencia puntual (límite inferior de −1.12 y −1.28 puntos).

- Cumplen (a), (b) y (c): k = 3, 4, 5, 6, 10, 15, 20, 30 y el dinámico con τ = 5%. k = 7, 8 y 9 no cumplen (a) en
  igual peso por la caída (2.0 a 2.3 puntos peor); la caída no mejora de forma monótona con k. Desde k = 7 las demás
  clases ya están completas y sólo crecen Acciones México y Acciones por país (causa no aislada).
- **Decisión (regla fijada en §18): número dinámico con τ = 5%**, el de menos instrumentos entre los que cumplen (24.9
  en promedio frente a 29.1 con k = 3). Además reduce la diferencia desde 2000 frente a la completa (−0.46 y −0.15
  puntos frente a −0.85 y −0.78 con k = 3).
- Número por clase (promedio de las selecciones anuales de 2016 a 2026; mínimo–máximo; 2026): CETES 1.0 (1; 1);
  Crédito global 1.0 (1; 1); Bonos globales 1.4 (1–2; 2); Udibonos 1.5 (1–2; 2); Acciones globales 1.5 (1–3; 1);
  Bonos M 1.6 (1–3; 1); FIBRAs 3.0 (1–4; 4); Activos reales 3.2 (3–4; 3); Acciones México 5.5 (1–16; 1); Acciones por
  país 6.0 (5–8; 6). Coincide con la literatura: pocos instrumentos donde se mueven casi igual (deuda, vehículos
  amplios) y más donde cada uno conserva riesgo propio (países, emisoras); en Acciones México basta NAFTRAC cuando el
  IPC explica la clase y se requieren hasta 16 emisoras cuando no.
- El número dinámico resuelve también la motivación de E27 por otra vía: en 2026 Acciones globales queda sólo con SPY,
  porque agregar CSPX o IVVPESO casi no reduce el error de seguimiento de la clase.
- Cartera vigente con τ = 5% (22 instrumentos, igual peso por clase): CETES 28; BONOM3; UDIBONO3 y UDIBONO10; SHY y
  TLT; LQD; SPY; NAFTRAC; EWJ, EWZ, EWG, EWU, EWY y FXI; GLD, SLV y VNQ; FUNO, FIBRA Prologis, FIBRA Macquarie y FIBRA
  Monterrey.
- (d) Compra con montos reales (igual peso por clase; desviación total en BBVA / GBM+): 50 mil, 31.4% / 3.0%;
  200 mil, 6.7% / 0.2%; 1 millón, 2.5% / 0.2%; 2 millones, 1.2% / 0.1%. Con 1 millón algún instrumento queda fuera de
  la banda de 2 puntos en BBVA y el monto mínimo sube de 1 a 2 millones: SPY, único instrumento de su clase, recibe 10%
  del monto y cuesta 14,531 pesos por título, de modo que el sobrante del redondeo se acumula en CETES 28 (12.5% frente
  a 10%).
- Sensibilidad: τ = 2.5% usa 58 instrumentos y también cumple; τ = 10% (12.7) no cumple (c) (−1.62 puntos desde 2000
  en igual peso).
- Pendiente de aprobación del usuario antes de cambiar el panel: sustituir k = 3 por el número dinámico (τ = 5%) como
  valor predeterminado de la cartera simplificada y elevar el umbral de GBM+ de 1 a 2 millones de pesos.

## 20. A1 · Asistente de preguntas sobre la herramienta (diseño del 1 de diciembre de 2026, antes de la evaluación)

**Objetivo.** Responder preguntas sobre la herramienta, sus resultados y la cartera vigente con el material del
proyecto, en local y sin costo (decisión del usuario: modelo qwen2.5 de 7 mil millones de parámetros en Ollama; sin
modelos de 9 mil millones o más ni descargas adicionales).

**Diseño (`stockcast.assistant`).** Generación aumentada con recuperación (Lewis et al., 2020): el material (README,
prerregistro, resultados, variables, literatura, hoja de ruta, notas de la presentación y estado vigente de la cartera
simplificada y de la regla de plataforma) se divide en fragmentos por sección de hasta 1,500 caracteres; para cada
pregunta se recuperan los 6 más afines con BM25 (Robertson y Zaragoza, 2009) y el modelo responde sólo con ellos,
citando cada afirmación con el número del fragmento, con temperatura 0 (respuesta determinista). Si los fragmentos no contienen la respuesta,
el asistente lo declara. No ejecuta órdenes ni cambia la configuración.

**Banco de preguntas (`config/asistente_preguntas.yaml`, fijado antes de la primera ejecución).** 8 preguntas de
desarrollo, las únicas que se usan para ajustar instrucciones o recuperación, y 30 de evaluación, que se ejecutan una
sola vez con el asistente ya fijado: 26 con respuesta en el material, 3 sin respaldo (precio futuro, elecciones) y 1
solicitud de orden de compra.

| Meta (fijada antes de evaluar) | Medición |
|---|---|
| Respuestas correctas ≥ 80% | Contiene un término de cada grupo de la clave (sin acentos; cifras con punto o coma decimal) |
| Cita correcta ≥ 90% | Alguna fuente citada coincide con las esperadas; en preguntas sin respaldo, declararlo sin citar |
| Mediana del tiempo de respuesta ≤ 15 segundos | Desde el envío al modelo hasta la respuesta completa, en el equipo del usuario (RTX 4060 de 8 GB) |

- Si alguna meta no se cumple, se informa con las cifras y el asistente se ofrece como experimental en el panel.
- Limitaciones fijadas de antemano: la calificación automática por términos clave puede aceptar una respuesta con la
  cifra correcta en un contexto equivocado o rechazar una paráfrasis correcta; el banco lo redactó el mismo equipo que
  construyó el asistente; el modelo de 7 mil millones puede omitir matices de una sección larga.

## 21. Resultados de A1 · Asistente de preguntas (1 de diciembre de 2026)

**Ajustes durante el desarrollo (sólo con las 8 preguntas de desarrollo).** Se corrigieron cuatro defectos y se fijó el
asistente antes de la evaluación: (1) lectura de citas agrupadas («[3,4]»); (2) las subsecciones conservan el número
de su sección del prerregistro («19. E27 · …»); (3) los resultados sustituidos por un recálculo posterior (el
resultado original de E25 en §15, ahora rotulado como tal) se conservan en el documento pero no en el índice; (4)
temperatura 0 e instrucción de citar el fragmento que contiene literalmente la cifra y de preferir la medición más
reciente. Desarrollo, última ejecución: 8 de 8 correctas, 7 de 8 con cita correcta, 2.3 segundos de mediana.

**Evaluación (30 preguntas, una sola ejecución; `artifacts/asistente_evaluacion.json`).**

| Meta | Resultado | Cumple |
|---|---|---|
| Respuestas correctas ≥ 80% | 83% (25 de 30) | sí |
| Cita correcta ≥ 90% | 83% (25 de 30) | **no** |
| Mediana del tiempo de respuesta ≤ 15 segundos | 3.1 segundos (percentil 90: 4.4) | sí |

Revisión manual de las 8 respuestas con alguna falla:

- Cita a un fragmento que no contiene la cifra, con cifra correcta (3): promedio de 24.9 instrumentos (cita el
  diseño de §18), comando de rebalanceo (sin cita) y volatilidad de 21.2% en E26 (cita el diseño de §16; la respuesta
  además afirma de forma contradictoria que la volatilidad fue menor, por lo que debió calificarse como incorrecta).
- Cifra o explicación incorrecta (4): CETES directos a 12 meses, 7.4% en lugar de 7.1% (tomó la cifra del 28 de
  noviembre de §13, anterior a la corrección de E22); número dinámico en Acciones México, 24.9 (total de la cartera) en
  lugar de 5.5; causa de que E27 no se adopte, atribuida a H6 en lugar de la caída 2.6 puntos peor; la inclinación del
  modelo frente a 1/N, declarada sin respaldo aunque el material la contiene.
- Calificación automática demasiado estricta (1): la definición del azar del calendario de rebalanceo es correcta,
  pero no menciona a los autores y cita un fragmento inexistente.
- Con la revisión manual, la proporción de respuestas correctas es la misma (25 de 30: un falso negativo y un falso
  positivo de la calificación automática).

**Decisión (fijada en §20).** La meta de citas no se cumple; el asistente se ofrece en el panel como experimental,
con la advertencia de verificar la fuente citada antes de usar una cifra. Las fallas se concentran en cifras de
secciones superadas (el prerregistro conserva resultados anteriores a cada recálculo) y en preguntas sobre una
subcategoría de una tabla. Mejoras propuestas, que requieren un banco de evaluación nuevo para no reutilizar este:
rotular como superadas las demás secciones de resultados anteriores a un recálculo y recuperar las filas de tabla
como fragmentos propios.

## 22. Compra por monto en BBVA y E29 · Cartera simplificada con montos de hasta 50 mil pesos (diseño del 1 de diciembre de 2026, antes de la estimación)

**Decisión del usuario.** La herramienta se usa para compras de menos de 50 mil pesos; el usuario no elige
instrumentos: la herramienta recomienda y justifica.

**Verificación de la forma de compra (1 de diciembre de 2026).**

| Plataforma | Hallazgo | Fuente |
|---|---|---|
| BBVA (app y BBVA Trader) | Compra de ETF del SIC y de valores de la BMV por **monto en pesos** | Verificado por el usuario en la app; no aparece en las páginas públicas de BBVA Trader ni en la Guía de Servicios de Inversión (marzo de 2024), que describe la compra en bolsa por títulos |
| BBVA Trader | «Hay opciones para invertir desde $100»; comisión de 0.23% + IVA por operación (0.18% + IVA desde 1 millón); sin comisión por saldo mínimo | bbva.mx, BBVA Trader |
| Cetesdirecto | Compra por monto, «desde $100 y hasta 10 mdp», sin comisión; títulos de valor nominal 10 pesos (CETES) y 100 pesos (Bonos); el remanente que no alcanza un título no se invierte | cetesdirecto.com, inicio y preguntas frecuentes |
| BBVA, CETES directos | No confirmado; BBVA ofrece certificados de depósito propios con mínimo de 5 mil pesos | El Financiero (22 de marzo de 2025) |
| GBM+ | Fracciones sólo en su servicio de compra directa en EE. UU. (no en el SIC) y no para todos los ETF; BMV en títulos completos | Finantres (citas de GBM; la página de GBM no fue accesible) |

Consecuencias, fijadas antes de estimar: (1) la compra se simula por monto en pesos en todos los ETF y valores de la
BMV, con un mínimo supuesto de 100 pesos por instrumento (BBVA no publica el mínimo por orden); (2) la deuda se compra
en Cetesdirecto por monto, con mínimo de 100 pesos y en títulos completos (CETES 10 pesos, Bonos M 100 pesos,
Udibonos 100 UDIS, unos 895 pesos con la UDI de 8.95); (3) GBM+ deja de recomendarse: su ventaja medida (fracciones)
desaparece si BBVA compra por monto, y su comisión es mayor (0.25% + IVA frente a 0.23% + IVA). Regla de plataforma:
BBVA para ETF, acciones y FIBRAs; Cetesdirecto para la deuda gubernamental.

**E29 · Diseño.** Con poco dinero, el mínimo por compra limita el número de instrumentos: con un monto A y presupuesto
igual por clase (10 clases), una clase admite a lo más ⌊(A/10) / mínimo⌋ instrumentos, donde el mínimo es el mayor
entre 100 pesos y el precio de un título de deuda (Udibonos: unos 895 pesos). Una clase que no admite ninguno sale de
la cartera y su presupuesto se reparte entre las demás.

- Montos: 1, 2, 5, 10, 25 y 50 mil pesos (pesos de hoy; el tope por clase se calcula con los precios vigentes y se
  aplica a toda la historia).
- Candidatos: el número dinámico de E28 (τ = 5%) y k = 1, 2 y 3 fijos, cada uno con el tope por monto.
- Medición: la de E28 con la misma referencia (cartera completa de 104), periodo, costos y 21 fases: (a) equivalencia
  demostrada, (b) en al menos 14 de 21 fases, (c) diferencia desde 2000 ≥ −1 punto, en igual peso y en tendencia por
  separado; además, desviación de la compra vigente frente a la cartera objetivo con compra por monto.
- Decisión, por monto y por esquema: se recomienda el candidato con menos instrumentos que cumple (a), (b) y (c),
  dando preferencia al número dinámico si cumple con igual o menor número; si ningún candidato cumple en un esquema,
  se informa y el panel advierte, con el menor monto desde el que sí cumple.
- Limitaciones fijadas de antemano: el mínimo de 100 pesos por orden en BBVA es un supuesto; la comisión se modela
  como porcentaje sin mínimo por operación (BBVA no publica un mínimo); el tope por clase usa presupuestos de igual
  peso también en la cartera de tendencia, que pondera por el inverso de la volatilidad; la compra por monto en BBVA
  se verificó en la app del usuario, no en un documento público.

## 23. Resultados de E29 · Montos de hasta 50 mil pesos (1 de diciembre de 2026)

Copia de datos: `cartera_total/2026-12-01_173500`. UDI de 8.9518 (Udibono: 895 pesos por título). Referencia: cartera
completa de 104 instrumentos (igual peso por clase 7.29% y caída de −10.1%; tendencia 6.15% y −6.8%).

| Monto | Tope por clase | Igual peso por clase: recomendado | Tendencia: recomendado |
|---|---|---|---|
| 1 mil | 1 (Udibonos: 0) | Ninguno cumple: con 1 por clase (8.8 instrumentos), equivalencia sólo puntual, 9 de 21 fases y −2.12 puntos desde 2000 | 1 por clase (8.8 instrumentos): 6.61% y caída de −7.4%, equivalencia demostrada, 18 de 21 fases, −0.62 desde 2000 |
| 2 mil | 2 (Udibonos: 0) | Ninguno cumple: el número dinámico (12.9) es equivalente y cumple 18 de 21 fases, pero rinde −1.32 puntos desde 2000 | 1 por clase (8.8): igual que con 1 mil |
| 5 mil | 5 (Udibonos: 0) | Número dinámico (19.6): 7.07% y −12.1%; 17 de 21 fases; −0.49 desde 2000 | 1 por clase (8.8) |
| 10 mil | 10 (Udibonos: 1) | Número dinámico (23.2): 7.32% y −10.7%; 21 de 21 fases; −0.44 desde 2000 | 1 por clase (9.8): 6.80% y −5.4%; 19 de 21 fases; −0.86 desde 2000 |
| 25 mil | 25 (Udibonos: 2) | Número dinámico (24.9): 7.19% y −10.7%; 20 de 21 fases; −0.46 desde 2000 | 1 por clase (9.8) |
| 50 mil | 50 (Udibonos: 5) | Número dinámico (24.9), igual que con 25 mil | 1 por clase (9.8) |

- Monto mínimo con una cartera equivalente a la completa: **5 mil pesos con igual peso por clase** y **1 mil pesos con
  tendencia** (con la malla fina de E29b, el mínimo robusto de igual peso es de 9 mil pesos; §25). Por debajo de 10 mil pesos los Udibonos salen de la cartera (un título cuesta 895 pesos y el
  presupuesto de la clase es la décima parte del monto).
- En tendencia, 1 instrumento por clase cumple los tres criterios con cualquier monto y es el de menos instrumentos;
  el número dinámico también cumple con todos los montos (de 8.8 a 24.9 instrumentos; con 1 mil pesos coincide con 1
  por clase) y con menor diferencia desde 2000 (−0.02 a −0.62 puntos, frente a −0.62 a −0.86), pero la regla fijada
  elige el de menos instrumentos.
- Desviación de la compra vigente por monto en BBVA y en Cetesdirecto: de 0.9% a 2.8% con los candidatos
  recomendados. La excepción es el número dinámico en tendencia con 2 mil pesos (10.0%): con pesos por inverso de la
  volatilidad, varios instrumentos quedan por debajo del mínimo de 100 pesos y su monto pasa a CETES 28.
- Con 1 a 2 mil pesos los candidatos fijos coinciden (el tope es 1 o 2 por clase); con 25 y 50 mil, el número dinámico
  no alcanza el tope y coincide con E28.
- **Decisión del usuario (1 de diciembre de 2026).** «Mi cartera» ofrece dos modos: «Recomendado», que aplica la
  regla de E29 al monto capturado y al esquema (igual peso: número dinámico desde 5 mil pesos, con advertencia por
  debajo; tendencia: 1 por clase), y «Elegirlo», en el que el usuario fija el número (dinámico, 1 a 10, 15, 20 o 30
  por clase) y la herramienta indica si está respaldado con el resultado de E29 (montos de hasta 50 mil pesos) o de
  E28. En ambos modos el tope por clase del monto se aplica a la compra.

## 24. E29b · Monto mínimo recomendado (diseño del 1 de diciembre de 2026, antes de la estimación)

**Motivación.** El usuario pide que la herramienta proponga el monto mínimo como parte de su recomendación. E29 midió
6 montos; el mínimo de igual peso por clase quedó entre 2 y 5 mil pesos sin mayor precisión, y las opciones de
elección manual (4 a 30 por clase) no se midieron con tope por monto.

**Diseño.** Mismas reglas, referencia, periodo, costos, fases y criterios (a), (b) y (c) de E29, por esquema.

- Montos: de 1 a 50 mil pesos en pasos de 1 mil. El tope por clase sólo cambia en múltiplos de 1 mil pesos (100 pesos
  por instrumento en cada una de 10 clases) y en múltiplos de 8,952 pesos para Udibonos; con pasos de 1 mil, cada
  monto se representa por el múltiplo de 1 mil inmediato inferior. Los montos con el mismo tope efectivo comparten
  resultado (se estiman una vez).
- Configuraciones: el número dinámico (τ = 5%) y 1 a 10, 15, 20 y 30 por clase.
- **Monto mínimo con respaldo** de una configuración y un esquema: el menor monto de la malla a partir del cual se
  cumplen (a), (b) y (c) en todos los montos mayores hasta 50 mil pesos (definición robusta a resultados no
  monótonos). Ninguno: «sin respaldo hasta 50 mil pesos».
- **Recomendación por monto:** entre las configuraciones que cumplen con ese monto, la de menos instrumentos en
  promedio (con igual número, la dinámica). **Monto mínimo recomendado** de un esquema: el menor monto a partir del
  cual existe al menos una configuración que cumple en todos los montos mayores.
- La recomendación de «Mi cartera» y la evaluación de la elección manual se leen de este resultado en lugar del de
  E29 (que se conserva como antecedente).
- Limitación: igual que en E29, el tope se calcula con presupuestos de igual peso y con los precios vigentes.

## 25. Resultados de E29b · Monto mínimo recomendado (1 de diciembre de 2026)

Copia de datos: `cartera_total/2026-12-01_173500`; 205 estimaciones distintas (14 configuraciones × 50 montos, con los
montos de igual tope efectivo agrupados).

**Monto mínimo recomendado: 9 mil pesos con igual peso por clase y 1 mil pesos con tendencia.**

| Configuración | Monto mínimo con respaldo: igual peso por clase | Tendencia |
|---|---|---|
| Según la clase (número dinámico) | 9 mil | 1 mil |
| 1 por clase | sin respaldo hasta 50 mil | 1 mil |
| 2 por clase | sin respaldo hasta 50 mil | 18 mil |
| 3 a 6 por clase | 9 mil | 1 mil |
| 7 por clase | sin respaldo hasta 50 mil | 1 mil |
| 8 y 9 por clase | sin respaldo hasta 50 mil | 9 mil |
| 10, 15, 20 y 30 por clase | 9 mil | 9 mil |

- Mecanismo: con menos de 8,952 pesos el presupuesto de la clase Udibonos (la décima parte del monto) no alcanza para
  un título (895 pesos) y la clase sale de la cartera. Sin Udibonos, la cartera de igual peso por clase con el número
  dinámico rinde lo mismo (7.0% a 7.4%) pero su peor caída es de −10.6% a −12.3%, frente a −10.1% de la completa: con
  3 a 6 mil pesos queda dentro del margen de 2 puntos y con 7 y 8 mil pesos lo excede. Desde 9 mil pesos (un Udibono)
  la caída vuelve a −10.7% y la equivalencia se cumple en 21 de 21 fases. La definición robusta del monto mínimo
  (cumplir en todos los montos mayores) descarta 3 a 6 mil pesos; E29, con 6 montos, había indicado 5 mil.
- Recomendación por monto (malla de 1 mil pesos): con tendencia, 1 por clase en todos los montos (8.8 instrumentos
  en promedio por debajo de 9 mil pesos y 9.8 desde ahí), salvo 1 mil pesos, donde todas las configuraciones
  coinciden; con igual peso por clase, el número dinámico (23.0 instrumentos con 9 mil pesos, 24.9 desde 20 mil), sin
  recomendación con 1, 2, 7 y 8 mil pesos.
- Uso: «Mi cartera» muestra el monto mínimo recomendado de cada esquema y cuánto falta para alcanzarlo; en la elección
  manual, el monto mínimo con respaldo de la configuración elegida. Con un monto entre 3 y 6 mil pesos y igual peso
  por clase, el panel muestra la configuración que cumple con ese monto y advierte que el monto mínimo recomendado es
  de 9 mil pesos. Esta malla sustituye a E29 en la recomendación del panel.

## 26. Inversión quincenal por plazo dentro de BBVA: E30 · Plazo y combinación y E31 · Monto quincenal mínimo (diseño del 17 de diciembre de 2026, antes de la estimación)

**Decisiones del usuario (17 de diciembre de 2026).** (1) Toda la inversión se realiza dentro de BBVA. (2) Cada
quincena el usuario decide cuánto excedente aporta; la herramienta recomienda la combinación y el monto mínimo
según el monto y el plazo. (3) El criterio de «no perder» es **ganarle a la inflación**. (4) Plazos: corto, hasta
1 año (1, 3, 6, 9 y 12 meses); mediano, de 1 a 3 años (18, 24 y 36 meses); largo, de 3 a 5 años (48 y 60 meses). La
frontera de 3 años sigue el glosario de la Guía de Servicios de Inversión de BBVA (deuda de corto plazo «hasta
3 años»).

**Restricciones verificadas (catálogo del anaquel de BBVA aportado por el usuario el 17 de diciembre de 2026, con
datos de persona física y series para montos pequeños; fuente secundaria).**

| Hecho | Consecuencia en el diseño |
|---|---|
| CETES, Bonos M y Udibonos directos no están en BBVA Trader ni en el catálogo de fondos (sólo con asesor) | La deuda se invierte mediante fondos de deuda de BBVA |
| Fondos: sin comisión por operar; el costo va dentro del precio (1.7% a 2.6% anual en series pequeñas; fondo de liquidez: 1.72%); rendimiento publicado neto de impuestos | Costo anual descontado del índice equivalente del fondo |
| Permanencia recomendada: liquidez, ninguna; fondo de Udibonos, 1 año; deuda de largo plazo (GLP), 3 años (el prospecto indica 1 y 3 años; se adopta 3) | Un fondo sólo es elegible en plazos iguales o mayores que su permanencia |
| BBVA Trader: primera compra de 3 mil pesos y después desde 100 pesos; comisión de 0.23% + IVA (0.2668%) por compra y por venta; liquidación en 48 horas | Costos y mínimos de E31 |
| Retención de ISR sobre el capital que genera intereses: 0.90% anual en 2026 (Ley de Ingresos de la Federación 2026) | Se descuenta de los fondos de deuda |
| Ganancia por enajenación de acciones y ETF en bolsa: ISR de 10% (artículo 129 de la Ley del ISR) | Se descuenta al vender al final del plazo |
| Precio por título: IVVPESO ≈ 147 pesos; NAFTRAC ≈ 71; SPY, IVV y CSPX entre 13 y 15.6 mil pesos | Sin fracciones confirmadas, los ETF del SIC no caben en una quincena de 2.5 a 5 mil pesos y se excluyen; el S&P 500 entra mediante IVVPESO |

**Bloques y vehículo (índices diarios en pesos, con dividendos reinvertidos).**

| Bloque | Vehículo en BBVA | Índice equivalente | Costo anual descontado |
|---|---|---|---|
| Liquidez | Fondo de liquidez (LIQ o GUB) | CETES 28 | 1.72% + retención 0.90% |
| Udibonos | Fondo de Udibonos (UDI) | Udibono a 10 años (plazo constante) | 2.6% + 0.90% |
| Bonos M | Fondo de deuda de largo plazo (GLP) | Bono M a 10 años (plazo constante) | 2.6% + 0.90% |
| Acciones México | NAFTRAC en BBVA Trader | Precio de NAFTRAC | Comisión por compra y venta; ISR de 10% sobre la ganancia |
| Acciones EE. UU. | IVVPESO en BBVA Trader | Precio de IVVPESO; antes del 19 de mayo de 2015, SPY en dólares más el diferencial de tasas (CETES 28 menos el bono del Tesoro a 3 meses) menos 0.49% anual, que es el rendimiento de una cobertura cambiaria por paridad cubierta de tasas | Igual que NAFTRAC |

El costo de 2.6% de los fondos de Udibonos y de largo plazo es el extremo superior del rango publicado (supuesto
conservador); la sensibilidad usa 1.7%. Antes de la estimación se informa, de forma descriptiva, el rendimiento a
12 meses de cada índice equivalente frente al publicado por el fondo (LIQ 4.27%, UDI 6.43%, GLP 3.68%), y la
correlación y el error de seguimiento del índice construido de EE. UU. frente a IVVPESO desde 2015.

**Inflación.** Valor diario de la UDI (Banxico, SP68257), que se ajusta con el INPC.

### E30 · Plazo y combinación

- **Aportación:** una unidad en cada quincena (primer día hábil a partir del día 1 y del día 16), desde el inicio de
  la ventana hasta el último mes del plazo; ventanas que inician en cada quincena desde enero de 2004 (fecha común de
  los cinco bloques) y terminan a más tardar en el último dato.
- **Compra:** cada aportación se destina a los bloques que más se alejan por debajo de su peso objetivo (rebalanceo
  con flujo; Jaconetti, Kinniry y Zilbering, 2010); no hay ventas antes del final. Al final del plazo se vende todo,
  con la comisión de venta y el ISR de 10% sobre la ganancia nominal de los bloques de BBVA Trader.
- **Resultado real:** valor final frente a la suma de las aportaciones actualizadas por la UDI hasta la fecha final.
  La ventana **gana a la inflación** si el valor final es mayor o igual que esa suma.
- **Candidatos por plazo (11):** proporción en acciones de 0% a 100% en pasos de 10 puntos; la parte de acciones se
  divide por mitades entre NAFTRAC e IVVPESO, y la de deuda, entre los fondos elegibles por permanencia: liquidez en
  plazos menores de 12 meses; liquidez y Udibonos por mitades de 12 a 24 meses; liquidez, Udibonos y Bonos M por
  tercios desde 36 meses. La familia es de una dimensión, con pesos iguales dentro de cada parte (DeMiguel, Garlappi
  y Uppal, 2009), para limitar la selección sobre la misma historia.
- **Métricas por candidato y plazo:** proporción de ventanas que ganan a la inflación, peor resultado real, mediana
  del resultado real, proporción de ventanas con pérdida nominal y número de ventanas independientes (duración de la
  muestra entre el plazo).
- **Regla de recomendación, por plazo:** entre los candidatos que **nunca perdieron frente a la inflación** en la
  historia medida, el de mayor mediana del resultado real. Si ninguno cumple, el de mayor proporción de ventanas que
  ganan a la inflación (con empate, el de mayor mediana), y la herramienta advierte que a ese plazo ninguna
  combinación de BBVA ganó siempre a la inflación. Para un plazo intermedio, la herramienta usa el plazo evaluado
  inmediato inferior.
- **Sensibilidad (descriptiva):** costo de los fondos de 1.7%; ventanas desde 2010; sin ISR.

### E31 · Monto quincenal mínimo

- **Montos por quincena, en pesos de hoy:** de 100 a 1,000 en pasos de 100; de 1,500 a 5,000 en pasos de 500; de
  6,000 a 10,000 en pasos de 1,000. Los montos y los mínimos en pesos se deflactan con la UDI a la fecha de cada
  quincena.
- **Reglas de compra:** fondos sin mínimo y con fracciones; BBVA Trader en títulos enteros a su precio histórico,
  con mínimo de 100 pesos por orden y primera compra de 3 mil pesos (mientras no se reúnen, lo destinado a BBVA Trader
  espera en el fondo de liquidez); el sobrante va al fondo de liquidez.
- **Escenarios:** sin cobro de custodia y con cobro de 200 pesos + IVA al mes mientras haya posición en BBVA Trader
  (la Guía de Servicios lo menciona «en su caso» y el tarifario de la cuenta del usuario no se ha verificado). En el
  escenario con custodia se evalúa además el vehículo alternativo de acciones mediante fondos de renta variable de
  BBVA (mismo índice menos 2.6% anual, sin comisión ni custodia).
- **Candidato evaluado:** el recomendado por E30 en cada plazo.
- **Monto mínimo recomendado, por plazo y escenario:** el menor monto de la malla a partir del cual, en todos los
  montos mayores, (i) la desviación máxima de pesos frente al objetivo al final del plazo, promediada entre
  ventanas, no excede la banda de 2 puntos, y (ii) si el candidato nunca perdió frente a la inflación en E30, tampoco
  pierde en ninguna ventana con el monto discreto. Ninguno: «sin respaldo hasta 10 mil pesos por quincena».

**Limitaciones fijadas de antemano.** Los fondos se representan con índices equivalentes menos su costo, no con su
precio histórico (BBVA no publica la serie descargable); costos, mínimos y permanencias provienen de un catálogo
transcrito del anaquel, no de los prospectos; la retención de 0.90% se aplica a toda la historia aunque varió por año;
no se modela la declaración anual del usuario; Bonos M y Udibonos usan precios de subasta, por lo que su volatilidad
está subestimada (§6); las ventanas se traslapan y a 60 meses hay unas cuatro independientes; que una combinación no
haya perdido frente a la inflación en la historia no garantiza que no pierda en el futuro.

**Enmienda del 17 de diciembre de 2026, antes de observar resultados.** El usuario aportó las fichas de los fondos
(datos al 16 y 17 de diciembre de 2026) durante la primera ejecución, que se detuvo sin consultar su salida. Las
fichas corrigen la representación de la deuda:

| Fondo (serie para montos pequeños) | Dato de la ficha | Cambio en el diseño |
|---|---|---|
| BBVALIQ B | Costo 1.72%; duración 0.40 años; permanencia recomendada de 3 meses (GUB C: disponible desde el primer día) | Liquidez: LIQ desde 3 meses y GUB en plazos menores; mismo índice equivalente |
| BBVAPZO B | Bonos M de 1 a 3 años; duración 2.10 años; costo 2.07%; permanencia de 1 año | Nuevo bloque «Bonos M corto»: Bono M a 3 años menos 2.07% y la retención |
| UDI C | Deuda en UDIS, permanencia de 1 año; costo no publicado | Sin cambio (Udibono a 10 años menos 2.6% y la retención) |
| BBVAGLP C | 53% Bonos M y 46% Udibonos; duración 10 años; costo 2.59%; permanencia de 3 años | Bloque «Deuda largo plazo»: 53% Bono M a 10 años y 47% Udibono a 10 años, menos 2.59% y la retención |

- Bloques de deuda elegibles por permanencia: liquidez en plazos menores de 12 meses; liquidez, PZO y UDI por tercios
  de 12 a 24 meses; liquidez, PZO, UDI y GLP por cuartos desde 36 meses. El resto del diseño de E30 y E31 no cambia.
- Validación descriptiva adicional: rendimiento anual de los índices equivalentes de LIQ, PZO y GLP en 2023, 2024 y
  2025 frente al publicado (LIQ 9.95%, 9.34%, 6.59%; PZO 7.36%, 6.47%, 10.08%; GLP 6.53%, −7.84%, 18.97%).
- Sensibilidades añadidas tras la validación de los índices equivalentes (antes de observar resultados): (1) el
  índice construido de EE. UU. rinde 17.7% anual frente a 14.5% de IVVPESO desde noviembre de 2014 (correlación
  mensual de 0.985), por lo que se corrige restando la diferencia antes de esa fecha; (2) el Udibono a 3 años (desde
  2008) rinde a 12 meses, neto de costos, cerca de lo publicado por UDI C (6.2% frente a 6.43%; el de 10 años, 0.7%).
- Hallazgo de cómputo: el panel de variables de la cartera total omite días de IVVPESO (1,766 de unos 2,900); los
  índices de E30 y E31 se construyen con los precios originales.

## 27. Resultados de E30 y E31 (17 de diciembre de 2026)

Copia de datos: `cartera_total/2026-12-17`. Ventanas desde enero de 2004 hasta el 7 de diciembre de 2026 (552
quincenas); a 1 mes hay 549 ventanas y a 60 meses 431 (unas 4.6 independientes).

**Validación de los índices equivalentes (descriptiva).** EE. UU.: correlación mensual de 0.985 y seguimiento de
2.6% anual frente a IVVPESO, pero 17.7% anual frente a 14.5% desde noviembre de 2014 (sobrestima 3.2 puntos). Fondos,
índice equivalente frente a publicado: LIQ 8.8%, 8.7%, 5.9% frente a 9.95%, 9.34%, 6.59% en 2023–2025 (subestima de
0.6 a 1.2 puntos); PZO 7.2%, 7.6%, 10.5% frente a 7.36%, 6.47%, 10.08%; GLP 1.5%, −1.7%, 14.4% frente a 6.53%,
−7.84%, 18.97% (misma dirección, menor amplitud: precios de subasta); UDI a 12 meses 0.7% frente a 6.43% (con el
Udibono a 3 años, 6.2%).

**E30 · Ninguna combinación dentro de BBVA ganó siempre a la inflación, en ningún plazo.**

| Plazo | Sólo deuda (fondos BBVA): gana a la inflación · peor · mediana | Elección de la regla de respaldo | Gana · peor · mediana |
|---|---|---|---|
| 1 mes | 42% · −1.1% · −0.1% | 70% en acciones | 54% · −14.0% · +0.1% |
| 3 meses | 43% · −1.6% · −0.1% | 90% | 62% · −21.3% · +1.0% |
| 12 meses | 47% · −6.7% · −0.1% | 80% | 76% · −28.8% · +2.8% |
| 24 meses | 50% · −10.2% · −0.0% | 100% | 79% · −41.5% · +7.5% |
| 60 meses | 40% · −11.8% · −2.6% | 100% | 90% · −28.7% · +13.7% |

- Mecanismo: el fondo de liquidez descuenta 1.72% de costo y 0.90% de retención; lo que queda de CETES 28 apenas
  iguala la inflación (mediana real de −0.1% a −3.4% con 100% en el fondo de liquidez). Como dato descriptivo, con
  CETES directos (sólo la retención) la proporción de ventanas que ganan a la inflación sube de 42% a 57% a 1 mes,
  de 39% a 66% a 12 meses y de 27% a 60% a 60 meses, y la mediana real pasa de −3.4% a +1.0% a 60 meses.
- **La regla de respaldo prerregistrada no es utilizable.** Maximizar la proporción de ventanas que ganan a la
  inflación (criterio de seguridad primero de Roy, 1952) elige 70% en acciones a 1 mes: la probabilidad sube de 42% a
  54%, pero la peor pérdida real pasa de −1.1% a −14.0%. No respeta la intención de «no perder» y no se lleva al
  panel.
- Las sensibilidades (costo de fondos de 1.7%, desde 2010, sin ISR, EE. UU. corregido, Udibono a 3 años) no cambian
  la conclusión: ningún candidato gana siempre, y la regla de respaldo elige de 50% a 100% en acciones en todos los
  plazos.

**E31 · Monto quincenal mínimo (con los candidatos de la regla de respaldo).**

- Sin custodia: de 300 a 700 pesos por quincena en plazos de 3 a 12 meses; 3 mil pesos desde 18 meses (la primera
  compra en BBVA Trader); 4,500 pesos a 1 mes. Con fondos de renta variable: 100 pesos en todos los plazos.
- **Falla del criterio:** como ningún candidato ganó siempre en E30, la condición (ii) no aplicó y el monto mínimo
  sólo revisó la desviación de pesos; por eso no detectó el efecto de la custodia, que es el dominante.
- **Efecto de la custodia (200 pesos + IVA al mes), mediana real:**

| Plazo · quincena | Sin custodia | Con custodia | Fondos de renta variable |
|---|---|---|---|
| 12 meses · 500 | +2.4% | −13.4% | +2.1% |
| 12 meses · 2,500 | +2.8% | −1.6% | +2.1% |
| 12 meses · 5,000 | +2.8% | +0.6% | +2.1% |
| 24 meses · 1,000 | +7.0% | −4.4% | +5.3% |
| 24 meses · 5,000 | +7.3% | +5.0% | +5.3% |
| 60 meses · 1,000 | +12.8% | +0.2% | +7.1% |
| 60 meses · 2,500 | +13.3% | +8.1% | +7.1% |

  Si la custodia existe, con menos de 2,500 a 5,000 pesos por quincena los fondos de renta variable superan a BBVA
  Trader; si no existe, BBVA Trader supera a los fondos en todos los montos desde 1,000 pesos.

**Pendiente de decisión del usuario.** (1) Criterio de recomendación: dado que «ganar siempre a la inflación» no es
alcanzable dentro de BBVA, se requiere una tolerancia de pérdida real por plazo, que es una preferencia del usuario y
no un parámetro estimable (criterio de Telser, 1955: mayor mediana sujeta a un límite de pérdida); la nueva regla se
prerregistrará y se validará fuera de muestra (elegir con datos hasta 2015 y medir de 2015 a 2026). (2) Si la deuda
se mantiene en fondos de BBVA o se reconsidera CETES directos (Cetesdirecto). (3) Verificar la custodia en el
tarifario o el estado de cuenta. La recomendación de «Mi cartera» no cambia hasta esas decisiones.

## 28. E32 · Deuda en Cetesdirecto, pérdida tolerable estimada y monto por quincena (diseño del 18 de diciembre de 2026, antes de la estimación)

**Decisiones del usuario (18 de diciembre de 2026).**
- La deuda puede ir fuera de BBVA, en Cetesdirecto. Esto revierte la decisión de «todo dentro de BBVA» de §26 a la
  vista de §27.
- La pérdida tolerable por plazo la determina la herramienta.
- La custodia de BBVA Trader no puede verificarse.

**Bloques.**
- **CETES:** el plazo del CETE es el más largo que no supera la meta, por empate de plazos (Redington, 1952): 28 días
  a 1 mes, 91 días de 3 a 5 meses, 182 días de 6 a 9 meses y 364 días desde 12 meses.
- **Bonos M a 3 años y Udibonos a 3 años:** sólo desde 36 meses, porque su duración (≈2.7 años) no supera el plazo.
  Antes de octubre de 2007 no hay Udibono a 3 años y su peso usa el rendimiento del Bono M a 3 años.
- **Costo de la deuda:** sólo la retención de ISR (0.90% anual). Cetesdirecto no cobra comisión ni custodia.
- **Peso de la deuda:** partes iguales entre los instrumentos elegibles.
- **Acciones:** igual que en §26, mitad NAFTRAC y mitad IVVPESO. Hay dos vehículos: BBVA Trader (comisión, ISR de 10%
  sobre la ganancia, títulos enteros, primera compra de 3 mil y después órdenes desde 100) y los fondos de renta
  variable de BBVA (2.6% anual).
- Los índices son los mismos de E30 (precios originales de Banxico y de Yahoo; UDI para la inflación).

**E32a · Combinación por plazo (aportación continua de una unidad real).**
- **Candidatos:** de 0% a 100% en acciones, en pasos de 10 puntos.
- **Regla (seguridad primero de Kataoka, 1963):** se elige el candidato con el mejor 5% peor de los resultados reales,
  es decir, el cuantil 5% más alto entre ventanas. En empate decide la mayor mediana.
  - La pérdida tolerable no es un parámetro elegido. Es un resultado: el cuantil 5% de la combinación elegida, que se
    reporta como «en un mal caso, 1 de cada 20 ventanas, se pierde hasta X% frente a la inflación».
  - α = 5% es la convención del valor en riesgo (Kupiec, 1995). La sensibilidad usa α = 10%.
- **Validación fuera de muestra.**
  - Se elige con las ventanas que terminan antes del 1 de enero de 2015 y se mide con las ventanas que empiezan desde
    esa fecha. Así ninguna ventana de prueba comparte días con las de selección.
  - Se reporta, por plazo:
    - la proporción de ventanas de prueba por debajo del cuantil 5% de selección (la esperada es 5%; las ventanas se
      traslapan, por lo que la prueba de Kupiec es sólo orientativa);
    - la mediana, el cuantil 5% y la proporción que gana a la inflación en la prueba;
    - la comparación, en la misma prueba, con la misma regla aplicada a los fondos de deuda de BBVA de §26.
- **Recomendación:** la regla aplicada a toda la muestra, con la validación fuera de muestra como evidencia de su
  desempeño.
- **Sensibilidades:** α = 10% y el índice de EE. UU. corregido (§27).

**E32b · Monto por quincena (pesos de hoy; malla de §26).**
- **Candidatos por plazo y monto:** porcentaje en acciones × vehículo de acciones (BBVA Trader o fondos de renta
  variable).
- **Custodia:** como no puede verificarse, BBVA Trader se califica en el peor de los dos escenarios (sin custodia y
  con 232 pesos al mes), un criterio maximin (Wald, 1950). Los fondos no pagan custodia.
- **Regla:** la misma de E32a con fricciones: mayor cuantil 5% real y, en empate, mayor mediana.
- **Monto mínimo para ganar:** el monto más chico desde el cual todos los montos mayores de la malla tienen mediana
  real ≥ 0 con la combinación elegida. Si ningún monto lo cumple, se reporta como no alcanzable. Se reporta además
  qué cambiaría si no hubiera custodia.

**Limitaciones declaradas.**
- **Compra continua de deuda:** Cetesdirecto compra títulos enteros (CETES de 10 pesos, Bonos M de 100 pesos, Udibonos
  de 100 UDIS) y deja el remanente en BONDDIA, que es similar a CETES. La compra se modela continua.
- **Impuesto anual omitido:** no se incluye el ISR anual sobre el interés real, que depende de la situación fiscal no
  informada.
- **Reserva de la primera compra:** se mantiene en CETES, aunque en la práctica estaría en la cuenta de BBVA.
- **Pocas ventanas a plazos largos:** a 48–60 meses la selección tiene muy pocas ventanas independientes antes de
  2015; la validación en esos plazos es débil.

**Aclaración de implementación (18 de diciembre de 2026, tras la primera ejecución y antes de reportar).** Cuando la
parte en acciones nunca alcanza la primera compra de BBVA Trader (por ejemplo, 100 pesos por quincena a 1 mes), el
dinero queda en CETES y el candidato equivale a 0% en acciones; la regla lo elegía por diferencias numéricas
menores a 1e-9. Se consideran empate los valores iguales hasta 1e-6 y, en empate de cuantil y de mediana, se elige el
menor porcentaje en acciones. No cambia el criterio.

## 29. Resultados de E32 (18 de diciembre de 2026)

Mismas ventanas que E30, de enero de 2004 al 17 de diciembre de 2026. Corte para la validación: 1 de enero de 2015.

**E32a · Combinación por plazo, toda la muestra (regla de Kataoka, α = 5%), resultados reales.**

| Plazo | Acciones | Cuantil 5% (mal caso) | Peor | Mediana | Gana a la inflación |
|---|---|---|---|---|---|
| 1 mes | 0% (CETES 28) | −0.4% | −1.0% | +0.1% | 57% |
| 3 meses | 0% (CETES 91) | −0.8% | −1.4% | +0.2% | 60% |
| 6 meses | 0% (CETES 182) | −1.2% | −2.1% | +0.5% | 67% |
| 9 meses | 0% (CETES 182) | −1.4% | −2.3% | +0.6% | 69% |
| 12 meses | 0% (CETES 364) | −2.3% | −3.6% | +0.8% | 68% |
| 18 meses | 10% | −2.7% | −5.1% | +1.5% | 74% |
| 24 meses | 10% | −2.9% | −5.8% | +1.7% | 75% |
| 36 meses | 20% | −3.5% | −6.4% | +3.7% | 81% |
| 48 meses | 50% | −1.8% | −15.3% | +6.7% | 90% |
| 60 meses | 50% | −0.3% | −9.6% | +8.9% | 94% |

**Validación fuera de muestra (elegir antes de 2015, medir desde 2015).**

| Plazo | Elección | Por debajo del cuantil de selección | Mediana · cetesdirecto | Mediana · fondos BBVA (misma regla) |
|---|---|---|---|---|
| 1 mes | 0% | 4% | +0.1% | −0.0% |
| 3 meses | 0% | 5% | +0.2% | −0.1% |
| 6 meses | 0% | 11% | +0.6% | +0.1% |
| 12 meses | 0% | 23% | +1.3% | −0.2% |
| 24 meses | 0% | 32% | +2.9% | −0.9% |
| 36 meses | 10% | 31% | +3.8% | −0.3% |
| 48 meses | 10% | 32% | +5.0% | +0.9% |
| 60 meses | 30% | 29% | +7.2% | +1.7% |

- **La deuda en Cetesdirecto supera a los fondos de BBVA en todos los plazos de la prueba**, de 0.1 a 5.5 puntos en
  la mediana real. Esto confirma, fuera de muestra, el mecanismo de §27: el costo de los fondos.
- **La pérdida «en un mal caso» estimada antes de 2015 resultó optimista desde 6 meses.** Entre 11% y 32% de las
  ventanas de prueba quedaron por debajo, frente al 5% esperado.
  - Las excedencias terminan en 2016–2018 y en 2021–2023, años en que la inflación subió más rápido que la tasa de
    los CETES. La muestra de selección (2004–2014) no tuvo un episodio así.
  - Por eso la cifra que se reporta es la de toda la muestra, que ya incluye esos episodios, junto con la peor
    observada. Aun así puede subestimar un episodio peor que los de 2017 y 2022.
- A 36–60 meses, la parte en acciones elegida antes de 2015 mejoró la mediana de prueba frente a sólo deuda (3.8%
  frente a 3.1%, 5.0% frente a 4.6% y 7.2% frente a 5.0%). Con pocas ventanas independientes, esta evidencia es débil.
- **Sensibilidades:**
  - Con α = 10%, la regla elige más acciones (60 meses: 60%; 24 meses: 30%).
  - Con el índice de EE. UU. corregido, elige menos (48 meses: 40%; 60 meses: 50%; 36 meses: 10%).
  - En ambas, de 1 a 12 meses queda en 0–10% en acciones.

**E32b · Monto por quincena (BBVA Trader calificado con custodia, criterio maximin).**
- **Monto mínimo para ganar a la inflación (mediana): 100 pesos en todos los plazos**, con o sin custodia. La deuda en
  Cetesdirecto lo cumple sola, así que el monto no limita «ganar». Sólo decide el vehículo de acciones.
- **Elección por plazo y monto:**
  - De 1 a 12 meses: sólo CETES, con cualquier monto.
  - De 18 a 36 meses: 10% en fondos de renta variable de BBVA.
  - De 48 a 60 meses: 20% en fondos de renta variable de BBVA.
  - Desde 10 mil pesos por quincena a 60 meses: 50% en BBVA Trader (cuantil 5% de −1.5%, mediana +7.7%).
- **Si no hubiera custodia** (descriptivo), BBVA Trader sustituye a los fondos desde 500–2,500 pesos por quincena,
  con más acciones: 10–20% a 18–36 meses y 30–50% a 48–60 meses, y medianas 0.5–4.6 puntos mayores.
- Diferencia con E32a a 48–60 meses (50% en acciones sin fricciones): en el peor escenario de custodia, los fondos
  de renta variable (2.6% anual) hacen preferible una parte menor en acciones.

**Hallazgo sobre E25–E29b (huecos de IVVPESO en el panel).**
- La causa es el filtro de liquidez punto en el tiempo de `cartera_total` (mediana del monto operado de 2 millones
  de pesos diarios; `pipeline.point_in_time_universe`). No es un error de datos.
- IVVPESO no lo cumple en 58 de las 135 fechas de rebalanceo desde 2016 (43%). En esas fechas, E25–E29b lo
  excluyeron.
- El rendimiento acumulado no está sesgado: 16.6% anual en el panel y en el precio original.
- El efecto es de disponibilidad, no de nivel: esas carteras tuvieron menos acciones de EE. UU. de las que un
  inversionista con montos pequeños puede comprar.
- E30–E32 usan los precios originales y no tienen este problema.

## 30. E32c · Opción «todo en BBVA» por monto y versión publicable (diseño del 20 de diciembre de 2026, antes de la estimación)

**Solicitud del usuario (20 de diciembre de 2026).**
- Cada quincena se captura el total por invertir y se reparte entre metas de corto, mediano y largo plazo.
- Para cada meta se muestran dos opciones:
  - **Opción A:** deuda en Cetesdirecto y acciones en BBVA (E32b).
  - **Opción B:** todo dentro de BBVA.
- Se publica una versión ligera en Streamlit Community Cloud, con una lista de pendientes.

**E32c.**
- **Diseño:** el mismo de E32b (malla de montos, porcentaje en acciones × vehículo, BBVA Trader calificado en el peor
  escenario de custodia, regla de Kataoka con α = 5% y monto mínimo para ganar).
- **Deuda:** en los fondos de BBVA de §26, con su elegibilidad por permanencia y su costo, en lugar de Cetesdirecto.
- **Uso:** la opción B se reporta como comparación. La recomendación principal sigue siendo la opción A, por la
  evidencia fuera de muestra de §29.

**Reparto entre metas.**
- El método es una preferencia del usuario y no un parámetro estimable (inversión por metas; Das et al., 2010).
  Mientras el usuario no lo decida, la versión publicable usa partes iguales (1/N) con porcentajes editables.
- **Limitación:** cada meta se simula por separado con su parte de la aportación, aunque la cuenta de BBVA Trader es
  una sola. Con custodia, esto sobrestima su peso en montos pequeños. En la compra de cada quincena, la primera compra
  de 3 mil pesos se aplica a la cuenta completa. La simulación conjunta queda pendiente (E33).

## 31. Resultados de E32c y verificación de E32 (20 de diciembre de 2026)

**E32 con datos al 18 de diciembre de 2026.** Tras separar la malla de montos en una función compartida, las
elecciones y las cifras de E32a y de E32b son idénticas a las de §29.

**E32c · Opción «todo en BBVA».** Cifras frente a la inflación. «Fondos RV» son los fondos de renta variable de BBVA.

| Plazo | Elección (500 a 2,500 por quincena) | Mal caso (5%) | Mediana | Monto mínimo para ganar |
|---|---|---|---|---|
| 1–9 meses | sólo fondo de liquidez | −0.5% a −2.1% | −0.1% a −0.2% | no se alcanza |
| 12 meses | 10% en fondos RV | −4.1% | +0.1% | 300 |
| 18–24 meses | 10% en fondos RV | −5.4% a −5.8% | +0.3% | 200 |
| 36 meses | 10% en fondos RV | −8.0% | −0.5% | 8 mil (50% en BBVA Trader) |
| 48 meses | 50% en fondos RV | −7.1% | +1.4% | 100 |
| 60 meses | 70% en fondos RV | −6.7% | +3.9% | 100 |

- **Plazos de 1 a 9 meses:** con fondos de BBVA ninguna combinación ni monto gana a la inflación en la mediana,
  porque el costo del fondo de liquidez la absorbe.
- **Comparación con la opción A:** en todos los plazos la opción A tiene mejor mal caso y mejor mediana (§29). La
  opción B se muestra sólo como comparación.

## 32. E32d · Cetesdirecto y GBM+ para la versión publicada (diseño del 22 de diciembre de 2026, antes de la estimación)

**Motivación.** El usuario pide que la versión publicada no use BBVA Trader ni supuestos sin confirmar: sólo
instrumentos adquiridos directamente en plataformas con condiciones de compra y venta documentadas en fuentes
oficiales. Las condiciones de BBVA Trader (custodia, fracciones, comisión mínima, primera compra) y el costo de los
fondos de renta variable de BBVA siguen sin confirmar (§28, §30).

**Plataformas confirmadas** (documentos oficiales consultados el 22 de diciembre de 2026):

| Plataforma | Instrumentos | Condiciones de compra y venta | Fuente |
|---|---|---|---|
| Cetesdirecto | CETES, Bonos M, Udibonos, Bondes, BONDDIA | Sin comisión por abrir contrato, invertir, retirar ni vender antes del vencimiento; inversión desde 100 pesos; valor nominal: CETE 10 pesos, Bono M 100 pesos, Udibono 100 UDIS; venta anticipada a precio de mercado, pagada el mismo día si se solicita antes del mediodía | Banco de México y SHCP, «Aprende a invertir en cetesdirecto» (gob.mx) |
| GBM+ (Trading México) | ETF, acciones y FIBRAs de la bolsa mexicana | Corretaje de hasta 0.25% del valor de cada compra y de cada venta, más IVA («la única comisión que se cobra»); uso de la plataforma sin costo; fracciones sólo para acciones en el extranjero | GBM, Guía de Servicios de Inversión, septiembre de 2026, pp. 17–18 |

**Diseño.** Igual que E32b (§28): malla de montos de 100 a 10 mil pesos por quincena, porcentajes en acciones de 0 a
100% en pasos de 10 puntos, deuda en Cetesdirecto por plazo (Redington, 1952), regla de seguridad primero de Kataoka
(1963) con α = 5% y desempates de §28, aportaciones de 2004 a 2026. Cambian sólo las fricciones de la renta variable:
- NAFTRAC e IVVPESO en GBM+, en títulos completos, con comisión de 0.25% + IVA (0.29%) en cada compra y en la venta
  final (máximo de la tabla; con montos operados menores a mil pesos la guía no fija otra tarifa);
- sin custodia ni primera compra mínima: la guía no las establece para Trading México;
- sin orden mínima distinta del precio de un título: lo que no alcanza un título se queda en CETES;
- ISR de 10% sobre la ganancia al vender (art. 129 LISR) y retención de 0.90% anual en la deuda (LIF 2026), como en
  §28.

**Resultados que se informan.** Por plazo y monto: la elección (porcentaje en acciones), su cuantil 5% y su mediana
del rendimiento real, la proporción de periodos sobre la inflación, la alternativa de sólo deuda en Cetesdirecto
(0% en acciones, sin intermediario) y el monto mínimo con mediana real no negativa para ambas.

**Uso en la versión publicada.** Se presentan dos opciones: «Cetesdirecto y GBM+» (la elección de E32d) y «Sólo
Cetesdirecto» (la alternativa de 0% en acciones). La compra de cada quincena se expresa en títulos completos al valor
nominal (deuda) o al último cierre (ETF), y el sobrante se asigna a CETES.

**Limitaciones.** La simulación compra deuda en fracciones (como E32); la compra real redondea a títulos completos,
lo que retrasa la compra de Udibonos (≈850 a 900 pesos por título) con aportaciones pequeñas. La tarifa de GBM es un
máximo publicado; el cobro efectivo puede ser menor. Antes de 2015, IVVPESO se aproxima con SPY cubierto (§26).

## 33. Resultados de E32d (22 de diciembre de 2026)

Aportaciones de enero de 2004 al 21 de diciembre de 2026, malla de 100 a 10 mil pesos por quincena y regla de
Kataoka con α = 5% (§32). Cómputo: 16 segundos y 1.4 GB de memoria.

**Elección con 1,000 pesos por quincena (rendimiento real acumulado en el plazo).**

| Plazo | Renta variable (GBM+) | Cuantil 5% | Peor | Mediana | Sobre la inflación | Sólo Cetesdirecto: cuantil 5% · mediana |
|---|---|---|---|---|---|---|
| 1 mes | 0% | −0.4% | −1.0% | +0.1% | 57% | −0.4% · +0.1% |
| 3 meses | 0% | −0.8% | −1.4% | +0.2% | 60% | −0.8% · +0.2% |
| 6 meses | 0% | −1.2% | −2.1% | +0.5% | 67% | −1.2% · +0.5% |
| 9 meses | 0% | −1.4% | −2.3% | +0.6% | 69% | −1.4% · +0.6% |
| 12 meses | 0% | −2.3% | −3.6% | +0.8% | 68% | −2.3% · +0.8% |
| 18 meses | 10% | −2.7% | −5.1% | +1.5% | 74% | −3.2% · +1.2% |
| 24 meses | 10% | −2.9% | −5.8% | +1.7% | 75% | −3.4% · +1.5% |
| 36 meses | 20% | −3.5% | −6.4% | +3.7% | 81% | −4.8% · +2.2% |
| 48 meses | 50% | −1.8% | −15.1% | +6.6% | 90% | −3.8% · +2.8% |
| 60 meses | 50% | −0.4% | −9.5% | +8.9% | 94% | −3.2% · +3.4% |

- **Las fricciones de GBM+ no cambian la elección.** Desde 400 pesos por quincena, el porcentaje en renta variable
  coincide en todos los plazos y montos con E32a (compra continua, sin comisiones; §29). El cuantil 5% difiere a lo
  sumo 0.05 puntos y la mediana 0.12 puntos; la diferencia incluye los cuatro días adicionales de datos.
- **Sólo deuda en Cetesdirecto es la elección de 1 a 12 meses** con cualquier monto desde 200 pesos. Con 100 pesos a
  3 y 6 meses, la regla elige 10% nominal: con 10 pesos por quincena casi nunca se completa un título y el resultado
  es igual al de sólo deuda a un decimal.
- **De 18 a 60 meses, la parte en renta variable mejora el cuantil 5% y la mediana** frente a sólo deuda: de −3.2% a
  −2.7% y de +1.2% a +1.5% a 18 meses; de −3.2% a −0.4% y de +3.4% a +8.9% a 60 meses. A cambio, la peor ventana
  empeora a 48 y 60 meses (−15.1% frente a −5.7% y −9.5% frente a −4.4%), y en esos plazos hay menos de seis ventanas
  independientes (§27).
- **Títulos completos con montos pequeños.** La desviación media del instrumento más alejado de su peso objetivo, al
  final del plazo, es de hasta 71 puntos con 100 pesos, 20 con 200, 5 con 300 y 1 desde 400 pesos. Con 100 a 300
  pesos, lo que no completa un título permanece en CETES, por lo que la regla elige metas nominales mayores (100% a
  36–60 meses con 100 pesos) que no equivalen a la exposición efectiva. El panel lo advierte cuando la desviación
  excede la banda de 2 puntos (§28).
- **Monto mínimo con mediana real no negativa:** 100 pesos en todos los plazos, para la elección y para sólo deuda.

**Uso.** La versión publicada presenta las opciones C (elección de E32d) y D (sólo Cetesdirecto) con estos
resultados. Por su costo de cómputo, E32d se recalcula en cada ejecución de GitHub Actions con los datos vigentes.

## 34. E32e · Más instrumentos de renta variable en GBM+ (diseño del 22 de diciembre de 2026, antes de la estimación)

**Motivación.** El usuario pide incluir todas las opciones de compra y venta cuyos costos y reglas estén
confirmados. La tarifa de GBM+ (hasta 0.25% + IVA por operación) aplica a la «ejecución de operaciones sobre
instrumentos de renta variable a través de las plataformas GBM y GBM+» (GBM, Guía de Servicios de Inversión,
septiembre de 2026, p. 17), lo que incluye los ETF listados en el SIC, no sólo NAFTRAC e IVVPESO.

**Instrumentos que se añaden** (ETF del SIC referenciados a acciones, con historia desde 2004):
- EFA (iShares MSCI EAFE: acciones de países desarrollados fuera de EE. UU. y Canadá), desde agosto de 2001;
- EEM (iShares MSCI Emerging Markets), desde abril de 2003;
- VNQ (Vanguard Real Estate: fideicomisos inmobiliarios de EE. UU.), desde septiembre de 2004.

**Excluidos, fijado de antemano:**
- ETF de oro, de materias primas y de bonos: el ISR de 10% del art. 129 LISR se refiere a acciones y a títulos
  referenciados a acciones; el tratamiento fiscal de los demás no está confirmado.
- FIBRAs mexicanas: historia desde 2011–2014, menos de la mitad de la muestra.
- Bondes y BPAS de Cetesdirecto: sin serie histórica de precios en los datos del proyecto.

**Candidatos.** Canastas de renta variable con pesos iguales dentro de cada una (DeMiguel, Garlappi y Uppal, 2009):
- G0: NAFTRAC e IVVPESO (E32d);
- G1: G0 más EFA y EEM (diversificación internacional);
- G2: G1 más VNQ (bienes raíces).

Por plazo y monto: canasta × porcentaje en renta variable de 10 a 100% en pasos de 10 puntos, más sólo deuda
(31 candidatos). La deuda es la de E32d (Cetesdirecto; Redington, 1952).

**Fricciones** (las de E32d): títulos completos; comisión de 0.29% en cada compra y en la venta final; ISR de 10%
sobre la ganancia; sin custodia ni orden mínima. EFA, EEM y VNQ se valúan al cierre ajustado en dólares por el tipo
de cambio peso-dólar (MXN=X) del mismo día, que aproxima su precio en el SIC; el título completo se compra a ese
precio en pesos.

**Muestra.** Aportaciones quincenales desde enero de 2005 (VNQ inicia en septiembre de 2004); G0 se reestima en la
misma muestra para comparar ventanas idénticas.

**Regla.** Seguridad primero de Kataoka (1963) con α = 5%; empates (hasta 1e-6): mayor mediana, menor porcentaje en
renta variable y canasta con menos instrumentos.

**Validación y regla de adopción, por plazo, con 1,000 pesos por quincena.** Se elige con las ventanas que terminan
antes de 2015 y se mide en las que comienzan desde 2015. La canasta ampliada sustituye a E32d en un plazo sólo si:
1. la elección con toda la muestra usa G1 o G2;
2. la elección previa a 2015 también usa G1 o G2; y
3. de 2015 en adelante, esa elección tiene cuantil 5% y mediana no inferiores a los de la elección previa a 2015
   restringida a G0.

En cualquier otro caso se conserva E32d. Se reporta además la malla completa de montos.

**Limitaciones fijadas de antemano.** El cierre ajustado reinvierte el dividendo bruto: no se modela la retención de
EE. UU. sobre los dividendos de ETF domiciliados en ese país, lo que favorece a EFA, EEM y VNQ en un monto cercano a
la tasa de retención por el rendimiento por dividendo. El precio en el SIC puede diferir del precio en dólares por
el tipo de cambio. Con montos pequeños, los títulos de ≈1,100 a 2,000 pesos se compran con poca frecuencia. Con 31
candidatos frente a 11 de E32d, el sesgo de selección es mayor; la regla de adopción lo controla con la prueba
desde 2015. A 48–60 meses hay menos de seis ventanas independientes (§27).

## 35. Resultados de E32e (22 de diciembre de 2026)

Aportaciones de enero de 2005 al 21 de diciembre de 2026; 31 candidatos por plazo y monto; 57 segundos de cómputo.

**Regla de adopción (1,000 pesos por quincena).** Se cumple sólo a 3 meses: G2 con 10% en renta variable, cuyo
cuantil 5% de 2015 en adelante es −0.744% frente a −0.750% de la elección restringida a G0, y su mediana +0.25%
frente a +0.22%. En los otros nueve plazos se conserva E32d: la elección previa a 2015 es G0 (48 y 60 meses) o,
siendo G1 o G2, su resultado desde 2015 es inferior al de G0 en el cuantil 5% o en la mediana.

**Interpretación.**
- **Cuando los ETF del SIC sí se compran, no mejoran la elección.** Con 5,000 y 10,000 pesos por quincena, la
  desviación frente al peso objetivo es de a lo sumo 1 punto y, con toda la muestra, la regla elige G0 en los diez
  plazos. Con la muestra previa a 2015 elige G1 o G2 sólo a 1 mes (ambos montos) y a 9 meses (10,000 pesos).
- **Con 1,000 a 3,000 pesos, las canastas ampliadas se eligen sólo cuando sus ETF casi no se compran.** La compra de
  cada quincena reparte la aportación entre los instrumentos por debajo de su peso y compra los títulos que esa parte
  alcanza, sin acumular efectivo para un título específico. Con 1,000 pesos, la parte de EFA, EEM o VNQ no llega a un
  título (≈1,150 a 2,000 pesos), el remanente queda en CETES y la desviación es de 6 a 62 puntos. Esas elecciones
  equivalen a menos renta variable efectiva, no a una mejora por diversificación.
- **La adopción a 3 meses es formal, no económica.** La diferencia es de 0.006 puntos en el cuantil 5% y de 0.03 en
  la mediana, con una desviación de 7 puntos que equivale a no comprar los tres ETF del SIC (2% del objetivo cada uno).
- **Sensibilidad a la muestra.** G0 desde 2005 elige 70% de renta variable a 60 meses y E32d, desde 2004, 50%; de 1 a
  48 meses la elección de G0 coincide con E32d.

**Decisión (22 de diciembre de 2026; el usuario delegó la elección «con base en la evidencia»).** Se conserva E32d
en todos los plazos, incluido el de 3 meses, por tres razones:
1. La ventaja a 3 meses (0.006 puntos en el cuantil 5% y 0.03 en la mediana, de 2015 en adelante) es menor que la
   resolución con que se reportan los resultados (0.1 puntos) y que la diferencia entre muestras de §35.
2. Con 1,000 pesos por quincena, la compra no alcanza un título de EFA, EEM ni VNQ (desviación de 7 puntos): adoptar G2
   recomendaría instrumentos que la regla de compra no adquiere, lo que contradice el requisito de presentar sólo
   operaciones realizables (§32).
3. Con 31 candidatos frente a 11, el sesgo de selección es mayor (§34); una ventaja de esa magnitud es compatible con
   ese sesgo.

Esta decisión se aparta de la regla de adopción fijada en §34 sólo en el plazo de 3 meses; se declara aquí para que
la desviación sea verificable. Se registra como área de mejora la regla de compra con acumulación para títulos de
precio alto (comprar el instrumento más rezagado cuando el efectivo acumulado alcance un título), que requiere su
propio diseño previo.

## 36. E32f · Regla de compra con acumulación para títulos de precio alto (diseño del 22 de diciembre de 2026, antes de la estimación)

**Motivación.** Con la regla de compra vigente (§28, §32), la aportación de cada quincena se reparte entre los
instrumentos por debajo de su peso objetivo y sólo se compran los títulos completos que alcanza esa parte; el
remanente pasa a CETES y no se acumula para un título específico. Por ello, con montos pequeños, la exposición
efectiva difiere de la proporción indicada: hasta 71 puntos de desviación con 100 pesos en E32d (§33) y de 6 a 62
puntos con EFA, EEM y VNQ en E32e con 1,000 a 3,000 pesos (§35). La decisión de §35 registró esta regla como área de
mejora.

**Regla de compra con acumulación (fijada de antemano).** En cada quincena:
1. La aportación se reparte entre cada bloque de deuda y la renta variable en conjunto, en proporción a su déficit
   frente al peso objetivo; el saldo acumulado para renta variable cuenta como renta variable. Si ningún bloque
   tiene déficit, el reparto sigue los pesos objetivo.
2. La parte de renta variable se suma al saldo acumulado.
3. Con ese saldo se compran títulos completos del instrumento de renta variable con mayor déficit en pesos: los
   necesarios para cubrir su déficit (redondeo hacia arriba) o los que alcance el saldo, si son menos. Después se
   pasa al siguiente instrumento con mayor déficit, hasta recorrer la canasta.
4. Si el saldo no alcanza un título del instrumento con mayor déficit, no se compra ningún otro y el saldo se
   conserva para la quincena siguiente.

Al final del plazo, el saldo acumulado se suma al valor de la cartera sin impuesto. La desviación frente al peso
objetivo se mide con el saldo acumulado como efectivo, es decir, como exposición efectiva.

**Rendimiento del saldo acumulado.** Especificación principal: 0% nominal (efectivo sin invertir en la cuenta de la
casa de bolsa), supuesto conservador y verificable. Sensibilidad: rendimiento de CETES a 28 días menos la retención
de ISR, que aproxima mantener el saldo en Cetesdirecto hasta la compra.

**Fricciones** (las de E32d): títulos completos; comisión de 0.29% en cada compra y en la venta final; ISR de 10%
sobre la ganancia; sin custodia, orden mínima ni primera compra mínima (GBM+, §32).

**Parte 1 · Renta variable de E32d** (NAFTRAC e IVVPESO; aportaciones desde enero de 2004; malla de 23 montos,
10 plazos y 11 porcentajes de renta variable). Por plazo y monto se elige con la regla de Kataoka de §32 bajo cada
regla de compra. La regla con acumulación sustituye a la vigente en la opción C del panel si se cumplen ambas
condiciones:
1. **Seguimiento:** el número de combinaciones de plazo y monto cuya elección tiene una desviación media de a lo sumo
   2 puntos (banda de §28) es mayor que con la regla vigente.
2. **No inferioridad:** en ningún plazo y monto el cuantil 5% de la elección es inferior al de la regla vigente en más
   de 0.1 puntos, la resolución con que se reportan los resultados.

**Parte 2 · Canastas de E32e** (G0, G1 y G2; aportaciones desde enero de 2005; 31 candidatos). Se repite E32e con la
regla con acumulación. Una canasta ampliada sustituye a G0 en un plazo, con 1,000 pesos por quincena, sólo si se
cumplen las tres condiciones de §34 y, además:
4. la desviación media de la elección con toda la muestra es de a lo sumo 2 puntos (los instrumentos se compran); y
5. de 2015 en adelante, el cuantil 5% de la selección previa a 2015 supera al de la selección restringida a G0 en al
   menos 0.1 puntos (§35: una ventaja menor que la resolución no se considera evidencia).

Se reporta además la malla completa de montos.

**Limitaciones fijadas de antemano.** La regla con acumulación mantiene efectivo mientras se reúne un título; con
montos muy pequeños y títulos de precio alto, la espera puede ocupar una parte relevante del plazo, lo que se refleja
en la desviación medida. Las de §34 se mantienen: el precio en el SIC se aproxima con el cierre en dólares por el
tipo de cambio y no se modela la retención de EE. UU. sobre dividendos. La compra de fracciones de ETF de EE. UU. en
GBM+ (Trading USA) no se evalúa: su comisión y su tratamiento fiscal no se verificaron en documentos oficiales. Si se
adopta la regla, el panel deberá registrar el saldo acumulado entre quincenas.

## 37. Resultados de E32f (22 de diciembre de 2026)

Aportaciones de enero de 2004 (parte 1) y de enero de 2005 (parte 2) al 22 de diciembre de 2026; 2.5 minutos de
cómputo y 1.4 GB de memoria. Antes de estimar se verificó que la reorganización del código de E32e reproduce sus
resultados exactamente con los mismos datos.

**Parte 1 · Regla vigente frente a regla con acumulación (NAFTRAC e IVVPESO).**
- **Seguimiento:** la elección queda dentro de la banda de 2 puntos en las 230 combinaciones de plazo y monto con la
  regla con acumulación (también con el saldo a CETES 28) y en 218 con la vigente. Las 12 combinaciones fuera de la
  banda con la vigente son las de 100 pesos (de 4 a 71 puntos), 200 pesos a 36–60 meses (de 11 a 20 puntos) y 300
  pesos a 48 y 60 meses (3 y 5 puntos).
- **No inferioridad:** se incumple en tres combinaciones, todas con 200 pesos por quincena:

| Plazo | Vigente: renta variable · cuantil 5% · mediana · desviación | Acumulación: renta variable · cuantil 5% · mediana · desviación | Diferencia en el cuantil 5% |
|---|---|---|---|
| 36 meses | 40% · −3.06% · +4.82% · 11.6 | 20% · −3.45% · +3.67% · 0.6 | 0.39 puntos |
| 48 meses | 50% · −1.65% · +6.35% · 11.1 | 50% · −1.79% · +6.68% · 0.8 | 0.14 puntos |
| 60 meses | 80% · −0.11% · +10.17% · 20.4 | 50% · −0.34% · +8.86% · 0.9 | 0.24 puntos |

- **Desde 400 pesos, las dos reglas son equivalentes:** la diferencia en el cuantil 5% de la elección va de −0.07 a
  +0.04 puntos. Con 100 pesos, la diferencia a favor de la regla con acumulación va de −0.02 puntos (6 meses) a
  +0.41 puntos (48 meses: −1.87% frente a −2.27%), y a 36–60 meses elige de 20 a 50% en renta variable en lugar del
  100% nominal.

**Decisión de la parte 1 (regla de §36).** No se adopta: se cumple la condición de seguimiento, pero no la de no
inferioridad. La opción C del panel conserva la regla vigente y la advertencia de desviación de §33. En las tres
combinaciones de 200 pesos, la ventaja de la regla vigente procede de carteras cuya exposición efectiva se desvía de
11 a 20 puntos de la proporción indicada, es decir, de una trayectoria de compra distinta de la que se presenta; la
diferencia queda registrada para una eventual revisión con su propio diseño.

**Parte 2 · Canastas de E32e con la regla con acumulación.**
- Con 1,000 pesos por quincena, la elección con toda la muestra y la selección previa a 2015 son G0 en los diez
  plazos; no se cumple ninguna condición de adopción.
- En la malla completa, la elección con toda la muestra usa G1 o G2 en 2 de 230 combinaciones (12 meses con 100 y 200
  pesos), con desviaciones de 15 y 8 puntos: el saldo no alcanza a comprar los ETF del SIC. Con la regla vigente (E32e)
  eran 93 de 230 combinaciones, ninguna dentro de la banda.

**Interpretación.** Cuando EFA, EEM y VNQ efectivamente se compran, no mejoran el cuantil 5% de la elección. Las
elecciones de canastas ampliadas de E32e correspondían a instrumentos que la regla de compra no adquiría, lo que
confirma la decisión de §35 de conservar E32d en todos los plazos.

## 38. Plataforma de renta variable configurable en «Mi cartera» (22 de diciembre de 2026)

**Motivo.** Las condiciones de compra y venta de las plataformas de renta variable distintas de GBM+ no constan
completas en documentos oficiales accesibles (§33 y revisión de Actinver Trade, Webull México, Kuspit y Revolut
México del 22 de diciembre de 2026). En lugar de restringir la recomendación a una plataforma, el usuario captura los
costos de la suya y la recomendación se calcula con ellos. La aplicación no verifica los costos capturados ni los
presenta como datos confirmados.

**Método.** Sin cambios respecto de E32d (§32): deuda en Cetesdirecto, renta variable mitad NAFTRAC y mitad IVVPESO,
porcentaje en renta variable de 0 a 100% en pasos de 10 puntos, aportaciones quincenales de enero de 2004 a la fecha
de los datos y elección de Kataoka (1963) con los desempates de §28. Diferencias de implementación:
- La simulación se ejecuta en el panel con la aportación exacta de cada meta, en lugar de la malla de montos de E32d.
- Costos capturados: comisión porcentual por compra y por venta; comisión mínima por operación (en la compra, el
  número de títulos se limita a lo que alcanza después de la comisión mayor entre la porcentual y la mínima; en la
  venta final se cobra la mayor de las dos por instrumento con posición); cuota mensual fija mientras haya posición en
  renta variable (misma regla que la custodia de BBVA Trader en E31); orden mínima (las compras menores se asignan a
  CETES); primera compra mínima (la parte de renta variable se mantiene en CETES hasta reunirla, como en E31); compra
  en fracciones o en títulos completos. Si la plataforma expresa la tarifa sin IVA, se suma 16% (art. 1 de la Ley del
  IVA) a la comisión, a la comisión mínima y a la cuota. Los montos se expresan en pesos de hoy y se actualizan por la
  UDI en la simulación.
- Valores iniciales de ejemplo: los de GBM+ (0.25% + IVA, sin comisión mínima, cuota, orden mínima ni primera compra,
  títulos completos).

**Verificación.**
- Con los valores de ejemplo y los datos de la copia publicada del 22 de diciembre de 2026, la recomendación en vivo
  reproduce E32d en las 230 combinaciones de plazo y monto, tanto la elección como la alternativa de sólo deuda
  (diferencia máxima menor que 1e-12 en el porcentaje, el cuantil 5%, la mediana, la proporción de periodos sobre la
  inflación y la desviación). Cada meta se calcula en ≈ 60 milisegundos.
- Sin costos nuevos, la simulación devuelve resultados idénticos a los anteriores; la cuota mensual igual a la
  custodia de BBVA reproduce la simulación con custodia (pruebas automáticas con casos calculables a mano).
- Ilustración con 3,000 pesos por quincena repartidos en tres metas de 1, 3 y 5 años: con los valores de ejemplo, 0%,
  20% y 50% en renta variable; con una comisión mínima de 50 pesos + IVA por operación, 0% en las tres metas.

**Alcance.** No hay decisión de adopción: el criterio es el de §32 y la recomendación depende de los costos que se
capturen. La versión publicada sustituye la opción con GBM+ por la opción con plataforma configurable y conserva la
alternativa de sólo Cetesdirecto. E32d se sigue calculando cada día como referencia con los valores de ejemplo.

## 39. E34 · Dólar como instrumento candidato (diseño del 22 de diciembre de 2026, antes de la estimación)

**Motivación.** El usuario solicita que la recomendación considere instrumentos distintos de la deuda y la renta
variable, entre ellos monedas. La renta variable de E32d no tiene exposición cambiaria: NAFTRAC cotiza en pesos e
IVVPESO tiene cobertura cambiaria. Las monedas con tasas de interés altas, como el peso, tienden a depreciarse de
forma abrupta cuando aumenta la aversión al riesgo (Brunnermeier, Nagel y Pedersen, 2008), episodios en los que
también caen las acciones. Se prueba si una parte en dólares mejora el cuantil 5% del rendimiento real de la
cartera (Kataoka, 1963).

**Vehículo.** Dólares adquiridos con pesos y mantenidos sin rendimiento (efectivo o saldo sin intereses), en la
institución que elija el usuario. Excluidos, fijado de antemano:
- cuentas bancarias en dólares: para personas físicas, la regulación de Banxico (Circular 3/2012) las limita a
  quienes tienen domicilio en la franja fronteriza, y los productos en dólares de BBVA exigen ese domicilio;
- ETF de bonos del Tesoro de EE. UU. en el SIC (SHV, BIL, SGOV): tratamiento fiscal sin confirmar (§34);
- fondos de inversión en dólares de las plataformas: sin serie pública de precios (ROADMAP).

**Precio.** Tipo de cambio FIX de Banxico (serie SF43718, pesos por dólar, fecha de determinación), con el último
valor disponible en cada fecha de aportación, como el resto de las series.

**Costos.**
- Diferencial cambiario: la institución vende el dólar por encima del FIX y lo compra por debajo. Se modela como un
  costo proporcional de ida y vuelta *s*, la mitad en cada compra y la mitad en la venta final.
- ISR sobre la ganancia cambiaria al vender. El art. 142, fr. II, de la LISR (última reforma DOF 13-11-2026) la
  clasifica entre los «demás ingresos», que se acumulan para la tarifa anual del art. 152 (tasa marginal de 1.92% a
  35%). El art. 93, fr. XIX, inciso b), exenta la ganancia por enajenación de bienes muebles distintos de acciones,
  títulos valor e inversiones hasta tres veces el salario mínimo anual; no se confirmó si aplica a divisas. Se
  evalúan dos escenarios, *τ* = 0% y *τ* = 35% (tasa máxima), sobre la ganancia nominal de la venta (importe recibido
  menos pesos pagados). La pérdida cambiaria no se acredita: el art. 143 sólo permite disminuirla de los intereses
  del mismo capítulo (Título IV, Capítulo IX), que la inversión descrita no genera.

**Candidatos.** Los de E32d (§32), con una parte en dólares *d*: renta variable *e* de 0 a 100% en pasos de 10
puntos (mitad NAFTRAC y mitad IVVPESO, en GBM+), dólares *d* de 0 a 100 − *e* en pasos de 10 puntos y el resto en
deuda de Cetesdirecto (Redington, 1952): 66 candidatos por plazo y monto, de los cuales 11 (*d* = 0) son los de
E32d. Fricciones de la renta variable y de la deuda: las de E32d. El dólar se compra en cualquier monto (sin títulos
completos ni orden mínima).

**Regla.** Seguridad primero de Kataoka (1963) con α = 5%; empates (hasta 1e-6): mayor mediana, menor porcentaje en
renta variable y menor porcentaje en dólares.

**Muestra y validación.** Aportaciones quincenales de enero de 2004 a la fecha de los datos (la de E32d). Se elige
con las ventanas que terminan antes de 2015 y se mide en las que comienzan desde 2015.

**Etapa 1 (escenario más favorable al dólar: *s* = 0 y *τ* = 0).** Por plazo, con 1,000 pesos por quincena:
1. la elección con toda la muestra incluye dólares (*d* > 0);
2. la selección previa a 2015 incluye dólares;
3. de 2015 en adelante, la selección tiene cuantil 5% y mediana no inferiores a los de la selección previa a 2015
   restringida a *d* = 0; y
4. la mejora del cuantil 5% de 2015 en adelante es de al menos 0.1 puntos, la resolución con que se reportan los
   resultados (criterio de materialidad aplicado en la decisión de §35, fijado aquí de antemano).

Los costos reducen el resultado de cada ventana de los candidatos con dólares y no modifican el de los demás. Por
ello, si las condiciones 1 o 2 no se cumplen en la etapa 1, tampoco se cumplen con costos positivos, y el plazo
conserva E32d sin evaluar la etapa 2.

**Etapa 2 (sólo plazos que cumplen las condiciones 1 y 2 en la etapa 1).** Se repiten las condiciones 1 a 4 con
diferenciales de ida y vuelta *s* de 0.5%, 1%, 2% y 4% y con *τ* de 0% y 35%. Se informa el diferencial máximo con
el que se cumplen las cuatro condiciones en ambos escenarios de impuesto. El dólar se adopta en un plazo sólo si ese
máximo existe.

**Resultados adicionales.** Malla completa de montos (100 a 10 mil pesos) en la etapa 1; por plazo, cuantil 5% y
mediana de la cartera sólo en dólares; correlación de los cambios mensuales del FIX con el rendimiento mensual de
NAFTRAC (signo esperado: negativo).

**Uso.** Si algún plazo adopta el dólar, el panel lo incluye como candidato sólo en esos plazos y sólo con
diferenciales no mayores que el máximo validado; el diferencial y la tasa de ISR los captura el usuario, con valores
iniciales de ejemplo identificados como tales. En cualquier otro caso, el panel conserva E32d y la documentación
informa el resultado.

**Limitaciones fijadas de antemano.**
- El FIX es un tipo de cambio de mercado mayorista; el precio al público difiere por el diferencial, que la etapa 2
  acota.
- Los dólares sin rendimiento son una cota inferior: un vehículo en dólares con rendimiento no negativo tendría la
  misma exposición cambiaria con un resultado igual o mayor.
- Con 66 candidatos frente a 11, el sesgo de selección es mayor; lo controlan la prueba desde 2015 y la condición de
  materialidad.
- No se modelan el resguardo del efectivo ni los límites por persona a la recepción de dólares en efectivo por los
  bancos establecidos por la SHCP en 2010 (monto vigente sin verificar en el texto oficial).
- A 48–60 meses hay menos de seis ventanas independientes (§27).

## 40. Resultados de E34 (23 de diciembre de 2026)

Aportaciones de enero de 2004 al 21 de diciembre de 2026; 66 candidatos por plazo y monto; tipo de cambio FIX de
Banxico (SF43718). Cómputo: 91 segundos y 1.4 GB de memoria.

**Cobertura y rendimiento del dólar.** La correlación entre la variación mensual del FIX y el rendimiento mensual de
NAFTRAC es de −0.48 (276 meses): el dólar tiende a subir cuando caen las acciones mexicanas, como se planteó en §39.
En la muestra, el FIX pasó de 11.09 a 19.95 pesos por dólar (2.6% anual), menos que la inflación medida por la UDI
(4.4% anual): una variación real de −1.7% anual. La cartera sólo en dólares tiene mediana real negativa en los diez
plazos (de −0.4% a 1 mes a −5.1% a 60 meses) y cuantil 5% de −3.3% a −22.7%.

**Etapa 1 (sin diferencial ni ISR), 1,000 pesos por quincena.** Porcentajes en renta variable (RV) y en dólares
(USD); resultados desde 2015 en cuantil 5% · mediana del rendimiento real.

| Plazo | Elección con toda la muestra (RV/USD) | Selección previa a 2015 (RV/USD) | Desde 2015: selección | Desde 2015: selección sin dólares | Condiciones 1 · 2 · 3 · 4 |
|---|---|---|---|---|---|
| 1 mes | 0/0 | 0/0 | −0.36% · +0.07% | −0.36% · +0.07% | no · no · sí · no |
| 3 meses | 0/0 | 0/0 | −0.75% · +0.22% | −0.75% · +0.22% | no · no · sí · no |
| 6 meses | 0/0 | 0/0 | −1.25% · +0.60% | −1.25% · +0.60% | no · no · sí · no |
| 9 meses | 0/0 | 10/10 | −2.12% · +0.76% | −1.70% · +0.83% (0/0) | no · sí · no · no |
| 12 meses | 10/10 | 0/0 | −2.82% · +1.33% | −2.82% · +1.33% | sí · no · sí · no |
| 18 meses | 10/10 | 0/0 | −3.57% · +2.28% | −3.57% · +2.28% | sí · no · sí · no |
| 24 meses | 10/0 | 10/10 | −4.80% · +1.93% | −4.54% · +2.86% (0/0) | no · sí · no · no |
| 36 meses | 20/0 | 10/10 | −5.74% · +3.00% | −4.82% · +3.75% (10/0) | no · sí · no · no |
| 48 meses | 50/0 | 20/20 | −5.38% · +3.62% | −3.37% · +4.96% (10/0) | no · sí · no · no |
| 60 meses | 50/0 | 30/10 | −1.97% · +6.20% | −0.88% · +7.17% (30/0) | no · sí · no · no |

- **Ningún plazo cumple a la vez las condiciones 1 y 2.** Por la regla de §39, la etapa 2 (diferencial e ISR) no
  se evalúa: los costos sólo reducirían el resultado de los candidatos con dólares.
- **Fuera de muestra, los dólares empeoran el resultado.** En los cinco plazos en que la selección previa a 2015
  incluye dólares (9, 24, 36, 48 y 60 meses), su resultado desde 2015 es inferior al de la selección sin dólares,
  tanto en el cuantil 5% (de 0.26 a 2.01 puntos) como en la mediana (de 0.07 a 1.34 puntos).
- **Con toda la muestra, la mejora se limita a 12 y 18 meses.** La elección de 10% en renta variable y 10% en
  dólares eleva el cuantil 5% de −2.33% a −2.08% a 12 meses y de −2.69% a −2.56% a 18 meses (a 18 meses, con una
  mediana menor: +1.31% frente a +1.45%). Con las ventanas previas a 2015, la regla no elige dólares en esos plazos.
- **Malla completa de montos.** Con toda la muestra, la elección incluye dólares en 56 de 230 combinaciones de plazo
  y monto (9, 12 y 18 meses), siempre con 10% en renta variable y 10% en dólares.

**Decisión.** Se conserva E32d en todos los plazos: el panel no incluye el dólar como candidato. El resultado se
refiere al dólar sin rendimiento; un vehículo en dólares con rendimiento (por ejemplo, ETF de bonos del Tesoro de
EE. UU. en el SIC) requiere confirmar antes su tratamiento fiscal (§34, §39). Como el FIX no se usa en la
recomendación, no se añade a los datos de la versión publicada.

## 41. E35 · Todos los ETF y acciones comprables como candidatos (diseño del 24 de diciembre de 2026, antes de la estimación)

**Motivación.** El usuario solicita evaluar para la versión publicada todos los ETF y acciones disponibles, entre
ellos oro, plata, bonos y acciones individuales, así como instrumentos que suban cuando cae la renta variable. En
los 24 peores meses de la renta variable de E32d entre 2006 y 2026, en pesos, subieron los CETES en 24, el dólar en
18, los bonos del Tesoro de EE. UU. (IEF y TLT) en 15, el oro (GLD) en 14 y la plata (SLV) en 9; en 2022 sólo
subieron los CETES (análisis descriptivo previo a este diseño, sin elección de candidatos). La literatura documenta
la función de refugio del oro en caídas bursátiles (Baur y Lucey, 2010) y advierte que su rendimiento real de largo
plazo es bajo y que un precio real alto anticipa rendimientos menores (Erb y Harvey, 2013).

**Universo.** Los 89 instrumentos de la cartera total en pesos (§14) distintos de la deuda y de NAFTRAC e IVVPESO,
que ya forman parte de E32d: 26 emisoras del IPC, MEXTRAC, CSPX, seis FIBRAs, SPY, IWM, EFA, EEM, 38 ETF de países,
VNQ, GLD, SLV, COMT, SHY, IEF, TLT, TIP, BWX, LQD, MBB, HYG y EMB. Los ETF del SIC se valúan al cierre ajustado en
dólares por el FIX del mismo día (§39); los de la BMV, al cierre ajustado en pesos.

**Canastas por clase** (pesos iguales entre sus miembros, DeMiguel, Garlappi y Uppal, 2009; sólo miembros con
precios desde antes de 2008):
- B1 Metales preciosos: GLD y SLV.
- B2 Bonos del Tesoro de EE. UU.: SHY, IEF y TLT.
- B3 Bonos indexados e internacionales: TIP y BWX.
- B4 Crédito: LQD, MBB, HYG y EMB.
- B5 Acciones globales: SPY, IWM, EFA y EEM.
- B6 Acciones por país: los ETF de países con precios desde antes de 2008.
- B7 Emisoras del IPC con precios desde antes de 2008.

**Candidatos por prueba.** Cada instrumento o canasta X se evalúa por separado sobre E32d: renta variable *e* de 0 a
100% en pasos de 10 puntos (mitad NAFTRAC y mitad IVVPESO), X de 0 a 100 − *e* en pasos de 10 puntos y el resto en
deuda de Cetesdirecto: 66 candidatos, de los cuales 11 (X = 0) son los de E32d. Muestra de cada prueba: aportaciones
quincenales desde enero de 2004 o desde el mes siguiente al primer precio de X; los candidatos sin X se reestiman en
la misma muestra.

**Fricciones.** Compra en cualquier monto (fracciones) en la renta variable, el escenario más favorable a X; en el
panel, la compra se simula con las condiciones de la plataforma que capture el usuario (§38). Comisión de 0.29% en
cada compra y en la venta final (GBM+). ISR sobre la ganancia al vender:
- acciones de la BMV, FIBRAs y ETF referenciados a acciones (incluidos VNQ y los de países): 10% (art. 129 LISR);
- ETF de oro, plata, materias primas y bonos (GLD, SLV, COMT, SHY, IEF, TLT, TIP, BWX, LQD, MBB, HYG, EMB y las
  canastas B1 a B4): tratamiento sin confirmar (§34); dos escenarios, 10% y 35% (tasa máxima del art. 152), y la
  adopción debe cumplirse en ambos.

**Regla.** Seguridad primero de Kataoka (1963) con α = 5%; empates (hasta 1e-6): mayor mediana, menor porcentaje en
renta variable y menor porcentaje en X.

**Elegibilidad.** Una prueba se evalúa en un plazo si tiene al menos 24 ventanas que terminan antes de 2015 y 24 que
comienzan desde 2015.

**Condiciones de adopción, por plazo y con 1,000 pesos por quincena** (las de §39 más una corrección por pruebas
múltiples):
1. la elección con toda la muestra incluye X;
2. la selección con las ventanas previas a 2015 incluye X;
3. de 2015 en adelante, la selección tiene cuantil 5% y mediana no inferiores a los de la selección previa a 2015
   restringida a X = 0;
4. la mejora del cuantil 5% de 2015 en adelante es de al menos 0.1 puntos;
5. esa mejora es significativa después de la corrección de Holm (1979) al 5%, con la familia formada por todas las
   pruebas elegibles del plazo. Valor p: remuestreo circular por bloques de las ventanas desde 2015 (Politis y
   Romano, 1992), con bloques de la longitud de la ventana, 10,000 réplicas y diferencias pareadas; las pruebas que
   no cumplen las condiciones 1 a 4 entran en la familia con valor p de 1;
6. sólo para GLD, SLV, COMT y B1: la condición 1 se mantiene cuando el precio de X se ajusta para que su rendimiento
   real promedio en la muestra sea cero (Erb y Harvey, 2013), de modo que la adopción no dependa del rendimiento
   excepcional del periodo.

**Acciones individuales y B7.** El universo de emisoras es la lista vigente del IPC, que excluye a las emisoras que
salieron del índice o de la bolsa (sesgo de supervivencia). Sus resultados se informan, pero no pueden adoptarse.

**Uso.** Los instrumentos y canastas que cumplan todas las condiciones en un plazo se añaden como candidatos de ese
plazo en el panel, cada uno con su propia malla (sin combinar dos de ellos), con los costos de la plataforma que
capture el usuario y, para los ETF sin tratamiento fiscal confirmado, una tasa de ISR configurable con valor inicial
de 35%. En cualquier otro caso se conserva E32d y la documentación informa el resultado.

**Resultados que se informan.** Por plazo: pruebas elegibles, condiciones cumplidas por cada prueba, mejora del
cuantil 5% con toda la muestra y desde 2015, valores p con y sin corrección, y las adopciones.

**Limitaciones fijadas de antemano.**
- No se modela la retención de EE. UU. sobre los dividendos y distribuciones de los ETF del SIC, lo que favorece a
  esos ETF (§34); en los de bonos, el escenario de 35% sobre la ganancia la compensa en parte.
- Con 1,000 pesos por quincena y títulos completos, algunos ETF no se alcanzan a comprar (§35); la compra en
  fracciones es el escenario más favorable.
- A 48–60 meses hay menos de seis ventanas independientes (§27): con bloques de la longitud de la ventana, la prueba
  de la condición 5 tiene poca potencia en esos plazos.
- Las FIBRAs y los ETF de países más recientes tienen historia corta; la condición de elegibilidad los excluye de los
  plazos largos.

**Aclaración previa a la estimación completa (24 de diciembre de 2026).** En la verificación del código con una sola
prueba (GLD) se observó que, a 48 y 60 meses, los bloques del remuestreo (96 y 120 ventanas) ocupan casi toda la
muestra desde 2015 (≈ 190 y 170 ventanas): cada réplica es casi una rotación de la muestra original, lo que
subestima la variabilidad y produce valores p artificialmente bajos (0.0001 para GLD a 60 meses), al contrario de
la limitación anotada arriba. Se fija, antes de estimar las demás pruebas, que la condición 5 sólo puede cumplirse
si la muestra desde 2015 contiene al menos tres ventanas sin traslape (número de ventanas ≥ 3 × longitud del
bloque); en otro caso, la prueba entra en la familia con valor p de 1. La aclaración hace la regla más estricta y no
cambia el resultado de GLD, que no cumple la condición 6 en ningún plazo.

## 42. Resultados de E35 (24 de diciembre de 2026)

Aportaciones de enero de 2004 (o del mes siguiente al primer precio de cada instrumento) al 21 de diciembre de 2026;
96 pruebas (89 instrumentos y 7 canastas), 66 candidatos por prueba y plazo, 1,000 pesos por quincena. Cómputo: 54
segundos con 8 procesos y 1.5 GB de memoria.

**Regla de adopción.** Ningún instrumento ni canasta se adopta en ningún plazo.

| Plazo | Pruebas elegibles | Cumplen 1 | Cumplen 2 | Cumplen 1 y 2 | Cumplen 1 a 4 | Cumplen 5 (Holm) |
|---|---|---|---|---|---|---|
| 1 mes | 86 | 0 | 0 | 0 | 0 | 0 |
| 3 meses | 84 | 0 | 2 | 0 | 0 | 0 |
| 6 meses | 84 | 1 | 11 | 1 | 0 | 0 |
| 9 meses | 84 | 2 | 17 | 2 | 1 (ASUR) | 0 |
| 12 meses | 84 | 16 | 15 | 3 | 0 | 0 |
| 18 meses | 83 | 15 | 21 | 5 | 0 | 0 |
| 24 meses | 80 | 15 | 23 | 8 | 0 | 0 |
| 36 meses | 77 | 15 | 32 | 9 | 2 (GAP, ASUR) | 0 |
| 48 meses | 70 | 11 | 29 | 8 | 2 (Grupo México, ASUR) | 0 |
| 60 meses | 69 | 17 | 38 | 14 | 4 (Banorte, Grupo México, ASUR, Arca) | 0 |

- **Sólo acciones individuales cumplen las condiciones 1 a 4,** y no pueden adoptarse por el sesgo de supervivencia
  de la lista vigente del IPC (§41). Además, ninguna mejora es significativa: donde el remuestreo es evaluable, los
  valores p sin corrección son de 0.07 a 0.13 (ASUR a 9 y 36 meses, GAP a 36 meses); a 48 y 60 meses la condición 5
  no puede cumplirse (aclaración de §41).
- **Oro (GLD).** Con toda la muestra, la elección incluye oro a 18 y 24 meses (10%; mejora del cuantil 5% de 0.26 y
  0.17 puntos) y a 60 meses (30% con ISR de 10%, 20% con 35%; mejora de 1.64 puntos). Con las ventanas previas a 2015
  sólo lo selecciona a 60 meses. Con su rendimiento real ajustado a cero, la elección no incluye oro en ningún plazo
  (condición 6): la mejora proviene del rendimiento excepcional del oro en la muestra y no de su función de cobertura.
- **Bonos del Tesoro de EE. UU. (SHY, IEF, TLT y B2).** Con toda la muestra casi nunca se eligen. Cuando la selección
  previa a 2015 los incluye, su resultado desde 2015 es muy inferior: el cuantil 5% de TLT es menor en 15 a 17 puntos
  a 36–60 meses, por la caída de los bonos de largo plazo en 2022.
- **Metales preciosos (B1) y plata a 60 meses.** B1 cumple las condiciones 1, 2 y 4: desde 2015, su selección eleva
  el cuantil 5% en 3.32 puntos con ISR de 10% y en 2.30 con 35%, pero con 35% la mediana es menor (−0.83 puntos), por
  lo que no cumple la condición 3 en ambos escenarios; tampoco cumple la condición 6. La plata sola no forma parte de
  la elección con toda la muestra (condición 1).
- **Acciones de EE. UU. sin cobertura (SPY).** La elección con toda la muestra y la selección previa a 2015 la
  incluyen a 6, 9, 12 y 60 meses (10% a 30%), pero desde 2015 el cuantil 5% de la selección es menor en 0.29 a 1.00
  puntos que sin SPY, aunque la mediana es mayor.
- **Crédito, bonos indexados e internacionales y acciones globales y de países.** Cuando la selección previa a 2015
  los incluye, el cuantil 5% desde 2015 es menor en la mayoría de los casos (hasta 9.25 puntos, Finlandia a 9 meses);
  en los casos en que es mayor (MBB y HYG a 36 meses, HYG a 60 meses, B6 a 18 y 36 meses), la mediana es menor y la
  elección con toda la muestra no los incluye.
- **FIBRAs.** FUNO, la de mayor historia (desde 2011), es elegible hasta 24 meses; FIBRA Macquarie y Danhos, sólo a
  1 mes; las demás no reúnen 24 ventanas previas a 2015 en ningún plazo. No mejoran la elección.

**Decisión.** Se conserva E32d en todos los plazos. El panel informa el resultado en «Áreas de mejora y
recomendaciones». La conclusión se refiere a la evaluación de cada instrumento o canasta sobre E32d con las reglas de
§41; no excluye combinaciones de varios instrumentos, que requieren un diseño propio y un control más estricto del
sesgo de selección.

## 43. E36 · Protección ante caídas sin venta en corto: regla de tendencia y ETF inversos (diseño del 24 de diciembre de 2026, antes de la estimación)

**Motivación.** El usuario solicita evaluar la venta en corto y los instrumentos que protegen cuando cae la renta
variable. La venta en corto directa no está documentada para personas físicas en GBM+ ni en BBVA Trader (§11). Se
evalúan dos alternativas que sólo requieren compras:
- **E36a · Regla de tendencia** (Faber, 2007; Moskowitz, Ooi y Pedersen, 2012): cada instrumento de renta variable se
  mantiene sólo cuando su precio está por encima de su promedio de 10 meses; en otro caso se vende y el importe pasa
  a CETES.
- **E36b · ETF inversos** de índices de EE. UU.: SH (−1 vez el S&P 500 cada día), PSQ (Nasdaq-100) y DOG (Dow
  Jones), con precios desde junio de 2006. Su rendimiento a plazos de meses difiere de −1 vez el del índice por el
  reajuste diario (Cheng y Madhavan, 2009). Su listado en el SIC y su tratamiento fiscal no están confirmados: la
  evaluación es previa a esa confirmación, que se requiere para integrarlos al panel.

**E36a, especificación.**
- Señal mensual por instrumento (NAFTRAC e IVVPESO): cierre del último día hábil del mes frente al promedio de los
  últimos 10 cierres mensuales; rige desde la primera quincena posterior, con información del día previo (sin
  información futura). Con menos de 10 meses de historia, la señal es positiva.
- Señal negativa: se vende la posición del instrumento (comisión de 0.29% e ISR de 10% sobre la ganancia, art. 129
  LISR) y el importe neto se destina a CETES; mientras dure la señal, la parte de la aportación de ese instrumento se
  destina a CETES.
- Señal positiva después de una negativa: se compra el instrumento hasta su peso objetivo con el saldo de CETES
  (comisión de 0.29%; Cetesdirecto no cobra por vender).
- Las pérdidas realizadas se acumulan dentro de la ventana y se restan de las ganancias posteriores (el art. 129
  LISR permite disminuirlas de ganancias del mismo tipo). La misma regla fiscal se aplica a la variante sin
  tendencia, con la que se compara.
- Compra en fracciones en ambas variantes, para aislar el efecto de la regla.
- Candidatos: renta variable de 10 a 100% en pasos de 10 puntos, con y sin regla, más sólo deuda (21 candidatos).

**E36b, especificación.** Procedimiento de E35 (§41, con su aclaración) con X = SH, PSQ y DOG, cada uno por
separado; ISR de 10% y de 35%, y la adopción debe cumplirse en ambos.

**Regla y adopción.** Kataoka (1963) con α = 5%; empates: mayor mediana, menor porcentaje en renta variable y, en
E36a, la variante sin regla. Condiciones 1 a 5 de §41, con 1,000 pesos por quincena; en E36a, «incluye X» significa
«aplica la regla de tendencia». La familia de Holm de cada plazo la forman las cuatro pruebas de E36.

**Uso.** Si E36a se adopta en un plazo, el panel indica la señal vigente de cada instrumento y la operación que
corresponde. Si se adopta un ETF inverso, se integra sólo después de confirmar su listado en el SIC y su tratamiento
fiscal.

**Limitaciones fijadas de antemano.**
- La regla de tendencia realiza ganancias antes del final del plazo y adelanta el ISR; la simulación lo incluye.
- Los ETF inversos cobran ≈ 0.9% anual, incluido en su precio.
- Antes de 2015, IVVPESO se aproxima con SPY con cobertura cambiaria (§26); su señal se calcula sobre ese índice.
- A 48–60 meses, la condición 5 no puede cumplirse (aclaración de §41).

## 44. Resultados de E36 (24 de diciembre de 2026)

Aportaciones de enero de 2004 (ETF inversos: desde agosto de 2006) al 21 de diciembre de 2026; 1,000 pesos por
quincena. Cómputo: 17 segundos y 1.6 GB de memoria.

**Regla de adopción.** Ni la regla de tendencia ni los ETF inversos se adoptan en ningún plazo; ninguna de las cuatro
pruebas cumple las condiciones 1 a 4 en ningún plazo.

**E36a · Regla de tendencia.** Rendimiento real acumulado en el plazo (%), con ISR de 10%.

| Plazo | Elección con toda la muestra | Selección previa a 2015 | Cuantil 5% desde 2015: selección / sin regla | Mediana desde 2015: selección / sin regla |
|---|---|---|---|---|
| 1 mes | Sólo deuda | Sólo deuda | −0.36 / −0.36 | 0.07 / 0.07 |
| 3 meses | Sólo deuda | 10%, con regla | −0.79 / −0.75 | 0.17 / 0.22 |
| 6 meses | Sólo deuda | 10%, con regla | −1.50 / −1.25 | 0.63 / 0.60 |
| 9 meses | Sólo deuda | 10%, con regla | −1.94 / −1.70 | 0.81 / 0.83 |
| 12 meses | 10%, con regla | 10%, con regla | −2.97 / −2.82 | 1.21 / 1.33 |
| 18 meses | 10%, sin regla | 10%, con regla | −3.97 / −3.57 | 2.03 / 2.28 |
| 24 meses | 10%, sin regla | 20%, con regla | −5.18 / −4.54 | 2.64 / 2.86 |
| 36 meses | 20%, sin regla | 30%, con regla | −6.17 / −4.82 | 3.97 / 3.76 |
| 48 meses | 50%, sin regla | 100%, con regla | −8.69 / −3.37 | 3.64 / 4.99 |
| 60 meses | 60%, sin regla | 100%, con regla | −6.57 / −0.87 | 5.80 / 7.30 |

- **Antes de 2015, la regla se selecciona en todos los plazos desde 3 meses** (condición 2): en esas ventanas, que
  incluyen la crisis de 2008, la selección a 60 meses (100% en renta variable con regla) tiene un cuantil 5% de
  12.62%.
- **Desde 2015, la selección con regla tiene un cuantil 5% menor** que la selección restringida a la variante sin
  regla en todos los plazos desde 3 meses (de 0.04 puntos a 3 meses a 5.70 puntos a 60 meses); no cumple la
  condición 3 en ningún plazo.
- **Con toda la muestra, la elección aplica la regla sólo a 12 meses** (10% en renta variable; cuantil 5% de −2.09%
  frente a −2.33% sin regla), donde cumple las condiciones 1 y 2, pero no la 3 ni la 4.
- **Frecuencia de la señal negativa.** Acciones México: 31% de las quincenas (22% antes de 2015 y 39% desde 2015), con
  6 salidas antes de 2015 y 15 desde 2015. Acciones EE. UU.: 16% de las quincenas (16% y 17%), con 5 y 10 salidas.
  Cada salida implica comisión, ISR adelantado sobre la ganancia y recompra posterior. Al 21 de diciembre de 2026, la
  señal de ambos instrumentos es positiva.

**E36b · ETF inversos (SH, PSQ y DOG).** Ninguno forma parte de la elección con toda la muestra ni de la selección
previa a 2015 en ningún plazo ni escenario fiscal; son elegibles en los diez plazos. En pesos, de junio de 2006 al
21 de diciembre de 2026, su rendimiento real anual es de −12.4% (SH), −17.4% (PSQ) y −11.4% (DOG): 100 pesos de
2006 en SH equivalen hoy a 7 pesos de poder adquisitivo. El de SH es de −11.2% anual antes de 2015 y de −12.9% desde
2015. Estos ETF ganan sólo en los meses de baja del índice, que en el caso del S&P 500 (SPY) fueron 34% de los 246
meses del periodo, y su reajuste diario agrega una pérdida cuando la volatilidad es alta (Cheng y Madhavan, 2009).

**Nota descriptiva (fuera de la regla de adopción).** En los 24 meses de mayor caída de la renta variable de E32d
(promedio de NAFTRAC e IVVPESO) de agosto de 2006 a diciembre de 2026, los CETES a 28 días tuvieron rendimiento
mensual positivo en los 24 (mínimo de 0.22%). De los otros 56 instrumentos con precio en esos 24 meses (55 de E35 y
el dólar al FIX), ninguno lo tuvo en todos: SHY en 21, dólar en 20, TIP en 18, TLT y GLD en 17, IEF y MBB en 16. En
2022, los CETES a 28 días rindieron 7.6% y la renta variable −13.9%.

**Decisión.** Se conserva E32d en todos los plazos. El panel informa el resultado en «Áreas de mejora y
recomendaciones». No se requiere confirmar el listado en el SIC ni el tratamiento fiscal de los ETF inversos, ya que
no se adoptan.

## 45. E37 · Universos alternativos de acciones y todos los instrumentos disponibles (diseño del 25 de diciembre de 2026, antes de la estimación)

**Motivación.** El usuario solicita evaluar si otras listas de emisoras mejoran las señales de «México: 20 de mayor
liquidez en cada fecha» y «EE. UU.: 12 de mayor capitalización en cada fecha», con todos los datos e instrumentos
disponibles. Ya se evaluaron: 12, 25, 50 y 100 por liquidez en EE. UU. (E1, E2), dos por sector (E3), 20 por
liquidez en todos los mercados (E7) y el número de emisoras elegido de forma anidada (E13). No se han evaluado: la
capitalización con más de 12 emisoras; las familias de fundamentales (E6), sorpresa de utilidades (E16) e índices
de riesgo (E11) sobre universos punto en el tiempo (sólo sobre la lista fija de 12, con sesgo de selección); un
universo mexicano más amplio que las 26 emisoras actuales; la neutralidad sectorial; ni un universo con todos los
instrumentos disponibles.

**Procedimiento común (E37a, E37b, E37d).** Cada variante es un mercado de la configuración y se evalúa con la
evaluación semanal vigente (`stockcast evaluate`): prueba preliminar, comparación completa con selección anidada,
ablación y criterio de evidencia (umbrales de candidato: p del IC < 0.05, IC ≥ 0.02, Sharpe ≥ 0.3 y p del Sharpe
< 0.05; en mercados sólo de compra, razón de información frente al universo en lugar del Sharpe long-short). Las
variantes de EE. UU. y de México suman sus pruebas a su familia (`trial_family`) en el Deflated Sharpe. El estado
de cada variante sigue el registro: con evidencia, «en observación» hasta reunir evidencia en 3 de 4 evaluaciones
semanales.

**E37a · EE. UU., universo punto en el tiempo por capitalización (S&P 500 y Nasdaq-100).**
- Variables vigentes de «EE. UU.» (técnicas, macrofinancieras, bancos centrales y liquidez): 25, 50 y 100 emisoras
  (`us_cap25`, `us_cap50`, `us_cap100`; 5, 10 y 20 por pata, 20% del universo, como E2).
- Todas las familias disponibles (las vigentes, más fundamentales de la SEC, sorpresa de utilidades e índices de
  riesgo de E11: MOVE, VVIX, SKEW, VIX a 3 meses, OVX, VXN, NFCI y STLFSI4): 12, 25, 50 y 100 emisoras
  (`us_todo12`, `us_todo25`, `us_todo50`, `us_todo100`; 3, 5, 10 y 20 por pata).

**E37b · México con todas las emisoras disponibles.** Candidatas: las 26 actuales y las 55 acciones adicionales de
la BMV con precios en Yahoo Finance hasta diciembre de 2026 (consulta del 25 de diciembre de 2026 sobre 93 claves;
se excluyen FIBRAs, ETF y BAFARB, con un solo día de datos). Las emisoras sin datos, incluidas las que dejaron de
cotizar, no se consideran, a solicitud del usuario: el sesgo de supervivencia se mantiene (E5). Variables vigentes de
«México», sólo de compra, costo de 25 pb:
- 10, 20 y 30 de mayor liquidez en cada fecha (`mx_amp10`, `mx_amp20`, `mx_amp30`; 3, 3 y 5 por pata).
- Todas las de monto operado mediano ≥ 20 millones de pesos diarios en cada fecha (`mx_amp_todas`; 5 por pata).
- 20 de mayor liquidez con los índices de riesgo de E11 (`mx_amp20_todo`; 3 por pata).

**E37c · Neutralidad sectorial.** Sobre los pronósticos fuera de muestra de la selección anidada de «México»,
«EE. UU.» y de cada variante de E37a y E37b: en cada fecha, a cada cuantil pronosticado se le resta la mediana de
su sector (GICS en EE. UU.; clasificación sectorial del panel en México), de modo que la cartera ordena emisoras
dentro de cada sector. Mismas métricas y pruebas de permutación que la comparación (IC, Sharpe long-short con
banda, razón de información sólo de compra) y condiciones 1 a 3 del criterio de evidencia. Se adopta en un mercado
si (i) en cada horizonte con evidencia de la construcción vigente, la neutral también la tiene y su Sharpe (razón
de información en México) es mayor, o (ii) la construcción vigente no tiene evidencia en ningún horizonte y la
neutral la tiene en al menos uno. No se calcula Deflated Sharpe propio: el nivel máximo es «moderado».

**E37d · Todos los instrumentos disponibles en pesos (`todos_instrumentos`).** Los 104 de la cartera total, las 55
acciones mexicanas adicionales, 8 FIBRAs adicionales, los 11 ETF sectoriales de EE. UU., los ETF del Tesoro SHV,
IEI y TLH, los ETF inversos SH, PSQ, DOG y DIABLOI10 (inverso del IPC en la BMV), CSPX y bitcoin (BTC-USD, no
disponible en las plataformas revisadas; informativo). Las acciones individuales de EE. UU. se evalúan en E37a.
Especificación de la cartera total: sólo de compra, 20 por pata, monto operado mínimo de 2 millones de pesos
diarios en cada fecha, costos de 30 pb (5 pb en deuda gubernamental) y conversión al tipo de cambio de los activos
en dólares. Familia de pruebas: la de la cartera total. Además, carteras de 3 a 24 meses con el procedimiento de
E23.

**E37e · Instrumentos nuevos en la inversión por metas.** Procedimiento de E35 (§41, con su aclaración) sobre E32d
para cada instrumento nuevo con al menos 24 ventanas previas a 2015 en el plazo: ETF sectoriales, SHV, IEI, TLH,
CSPX, FIBRAs adicionales y acciones mexicanas adicionales (estas últimas, informativas por el sesgo de
supervivencia). DIABLOI10 se evalúa como los ETF inversos de E36b, con ISR de 10% y de 35%. Corrección de Holm por
plazo sobre las pruebas de E37e.

**Uso y adopción.** Una variante de E37a o E37b sustituye al mercado del panel («México» o «EE. UU.») sólo si
alcanza el estado «activo» y, en los horizontes con evidencia del mercado vigente, tiene evidencia y mayor Sharpe
(razón de información en México). Hasta entonces, el panel informa sus resultados. E37d se presenta con la cartera
total; E37e sigue la regla de adopción de §41.

**Versión publicada.** Las variantes se presentan en el panel en un grupo propio y se evalúan cada semana también en
la versión publicada (GitHub Actions), con el mismo registro y las mismas reglas, sin depender del equipo local; los
resultados de E37c, E37d (3 a 24 meses) y E37e se recalculan en la misma ejecución semanal.

**Limitaciones fijadas de antemano.**
- Con 13 mercados nuevos y 3 horizontes, al nivel de 5% se esperan alrededor de 2 resultados positivos por azar; la
  activación exige evidencia en 3 de 4 evaluaciones semanales y el Deflated Sharpe corrige por todas las pruebas de
  la familia.
- México: sólo emisoras vigentes; las adicionales tienen montos operados bajos (7 con mediana ≥ 20 millones de
  pesos diarios).
- EE. UU.: la lista de candidatas es la composición vigente del S&P 500 y del Nasdaq-100 (sesgo de supervivencia,
  E1); los fundamentales y utilidades de la SEC se usan en su fecha de presentación.
- E37d: la disponibilidad de los ETF inversos y sectoriales en el SIC no está confirmada.

## 46. Resultados de E37 (25 de diciembre de 2026)

Evaluación del 25 de diciembre de 2026 con datos al 24 de diciembre. Cómputo en el equipo local: 92 minutos para los 13
mercados (de 2.5 a 19 minutos cada uno; memoria máxima de 7.7 GB), 9 minutos para E37c, 9 minutos para E37d a 3–24
meses y 39 segundos para E37e. Aclaración: CSPX ya formaba parte de la cartera total, por lo que el universo de E37d
tiene 186 instrumentos.

**Regla de adopción.** Ninguna variante sustituye a «México» ni a «EE. UU.»; la neutralidad sectorial no se adopta en
las especificaciones vigentes; ningún instrumento nuevo se adopta en la inversión por metas.

**E37a y E37b · Evidencia por variante.** Selección anidada fuera de muestra; Sharpe long-short en EE. UU. y razón de
información sólo de compra frente al universo en México y en E37d. * = evidencia moderada.

| Mercado | 1 semana | 2 semanas | 1 mes | Estado |
|---|---|---|---|---|
| México: 20 de 26 (vigente) | 0.19 | 0.05 | 0.40* | activo |
| México ampliado: 10 de 81 | −0.34 | 0.14 | −0.12 | suspendido |
| México ampliado: 20 de 81 | −0.30 | 0.18 | 0.16 | suspendido |
| México ampliado: 30 de 81 | −1.27 | −0.50 | −0.21 | suspendido |
| México ampliado: todas con ≥ 20 millones diarios | −0.58 | −0.34 | −0.41 | suspendido |
| México ampliado: 20 de 81 con índices de riesgo | −0.35 | 0.14 | 0.25 | suspendido |
| EE. UU.: 12 por capitalización (vigente) | −0.06 | −0.05 | 0.15 | suspendido |
| EE. UU.: 25 por capitalización | 0.01 | −0.12 | 0.21 | suspendido |
| EE. UU.: 50 por capitalización | 0.22 | 0.37 | 0.45 | suspendido |
| EE. UU.: 100 por capitalización | – | – | – | descartado (prueba preliminar) |
| EE. UU.: 12 con todas las familias | 0.19 | −0.40 | −0.16 | suspendido |
| EE. UU.: 25 con todas las familias | −0.09 | 0.72* | 0.22 | en observación |
| EE. UU.: 50 con todas las familias | 0.08 | 0.16 | −0.10 | suspendido |
| EE. UU.: 100 con todas las familias | −0.39 | 0.39* | 0.34 | en observación |
| Todos los instrumentos en pesos (E37d) | −1.90 | −0.69 | −0.20 | suspendido |

- **México.** Ninguna lista ampliada alcanza el umbral de 0.30 en ningún horizonte; la vigente es la única con
  evidencia (1 mes). El IC de las listas ampliadas es similar (0.029 a 0.065), pero la cartera sólo de compra no
  supera al promedio del universo.
- **EE. UU.** Con 50 emisoras por capitalización, el Sharpe es de 0.37 y 0.45 a 2 semanas y 1 mes, con p de 0.086 y
  0.083, superior al umbral de 0.05 de los mercados candidatos. Con todas las familias de variables, las listas de 25
  y 100 tienen evidencia moderada a 2 semanas (Sharpe de 0.72 y 0.39; p de 0.030 y 0.033) y quedan «en
  observación». Con 13 mercados y 3 horizontes se esperaban alrededor de 2 resultados positivos por azar (§45) y se
  observan 2; su Deflated Sharpe, con 153 y 171 especificaciones en la familia de EE. UU., es de 0.06 y 0.01. Se
  activarán sólo si la evidencia se sostiene en 3 de 4 evaluaciones semanales.
- **Todos los instrumentos (E37d).** Ordena mejor que el azar (IC de 0.017 a 0.030), pero la cartera sólo de compra
  rinde menos que el promedio del universo en los tres horizontes, como la cartera total.

**E37c · Neutralidad sectorial.** Medida de la construcción vigente → neutral por sector.
- México vigente: 0.19 → 0.24 (1 semana), 0.05 → 0.54 (2 semanas, con evidencia) y 0.40 → 0.37 (1 mes). En el horizonte
  con evidencia de la construcción vigente (1 mes), la neutral es menor: no se adopta por la regla (i).
- México ampliado, 20 de 81: sin evidencia con la construcción vigente; la neutral la tiene a 2 semanas (0.37), por
  lo que cumple la regla (ii). La variante no está activa y la adopción no tiene efecto operativo.
- EE. UU. y las demás variantes: la neutral no tiene evidencia en ningún horizonte; donde la vigente la tiene (25 y
  100 con todas las familias, 2 semanas), la neutral es menor (−0.23 y 0.06).
- De 39 pruebas de la construcción neutral, 3 tienen evidencia, frente a alrededor de 2 esperadas por azar.

**E37d a 3–24 meses (procedimiento de E23).** Ninguna señal se adopta: el mejor resultado es el plazo de 1 año
(razón de información de 0.57; p de 0.027 y de 0.106 con corrección de Holm), en el periodo de prueba de abril de
2020 a diciembre de 2026.

**E37e · Instrumentos nuevos en la inversión por metas.** De 81 instrumentos, ninguno se adopta en ningún plazo.
Cumplen las condiciones 1 a 4: XLU (servicios públicos de EE. UU.) a 12 meses, con valor p de 0.091 sin corrección
y de 1.0 con la de Holm; XLE (energía) a 48 y 60 meses y XLK (tecnología) a 60 meses, donde la condición 5 no es
evaluable (aclaración de §41), y siete acciones mexicanas a 24–60 meses (Accel, Médica Sur, Fragua, Profuturo,
OMA, ICH y Simec), informativas por el sesgo de supervivencia.
DIABLOI10 (inverso del IPC) no forma parte de la elección en ningún plazo ni escenario fiscal.

**Decisión.** Se conservan «México: 20 de mayor liquidez en cada fecha», «EE. UU.: 12 de mayor capitalización en cada
fecha» y E32d. Las 13 variantes permanecen en la evaluación semanal, en el equipo local y en la versión publicada
(flujo `variantes-e37.yml`), y el panel presenta sus resultados en «Metodología y alcance» → «Variantes del universo».

## 47. E38 · Asistente por instrumento con la ficha de datos de la herramienta (diseño del 25 de diciembre de 2026, antes de la evaluación)

**Objetivo.** Que el usuario pregunte por un instrumento y obtenga la interpretación de los datos que la herramienta ya
calcula, con preguntas sugeridas, en la versión local y en la publicada. El asistente de A1 (§20–§21) responde sobre la
documentación y no sobre un instrumento; su banco de preguntas no se reutiliza, porque varias claves dependen de
decisiones posteriores (por ejemplo, la plataforma por omisión, sustituida por la plataforma configurable de §38).

**Ficha del instrumento (`stockcast.ficha`, determinista).** Texto con secciones numeradas, cada una con su fuente:
[1] identificación (clave, clase o sector, mercados del panel en que aparece, bolsa); [2] precio y riesgo, con los
precios de la herramienta en la moneda de cotización (último cierre y fecha, rendimiento a 1, 3 y 12 meses,
volatilidad anualizada y caída máxima de 12 meses, caída máxima desde el inicio de los datos); [3] compra en México,
para los instrumentos de la cartera total (precio por título, compra mínima, monto operado diario en México, lugar en
su clase y motivo); [4] pronóstico vigente de un mercado activo (fecha, rendimiento esperado, pesimista y optimista a
cada horizonte, diferencia frente al promedio del universo, probabilidad de subir, lugar en el universo y si entra en
la cartera); [5] evidencia del mercado (estado, horizontes con evidencia y motivo); [6] inversión por metas (si forma
parte de la combinación de referencia, E32d, y su resultado en E35 o E37e por plazo). Las cifras de la ficha las
calcula la herramienta; el modelo de lenguaje sólo las explica.

**Modelos.** (a) Gemma 4 de 26 mil millones de parámetros con 4 mil millones activos por palabra
(`@cf/google/gemma-4-26b-a4b-it`), en Cloudflare Workers AI, con su cuota gratuita de 10,000 unidades diarias, sin
razonamiento previo (`enable_thinking: false`); Cloudflare declara que no usa el contenido para entrenar modelos y que
no lo conserva tras responder (documentación «Data usage», consultada el 25 de diciembre de 2026). (b) qwen2.5 de 7
mil millones en Ollama, en el equipo local (§20). Ambos con temperatura 0, las mismas instrucciones y la misma ficha;
sólo se envían la ficha y la pregunta, sin datos de «Mi cartera».

**Verificación de cifras (determinista).** Cada número de la respuesta se compara con los de la ficha y la pregunta,
con redondeo a 0, 1 o 2 decimales y sin considerar el signo de las caídas. Una respuesta con una cifra que no aparece
en la ficha es «cifra inventada». En el panel, esa respuesta no se presenta: se sustituye por la respuesta guiada
(plantilla sobre la ficha), al igual que cuando el servicio no responde o la cuota diaria se agota.

**Banco de preguntas (`config/asistente_instrumentos.yaml`, generado antes de la primera evaluación).** Instrumentos
elegidos al azar con semilla 38: 5 con pronóstico vigente (mercado activo) y 7 sin él, de la cartera total. Desarrollo:
1 de cada grupo (16 preguntas), los únicos que se usan para ajustar las instrucciones. Evaluación: 4 con pronóstico y
6 sin él (80 preguntas), una sola ejecución por modelo con el asistente ya fijado. Ocho preguntas por instrumento:
rendimiento de 12 meses; caída máxima de 12 meses; pronóstico a 1 mes (o, sin él, la declaración de que no existe y su
motivo); confiabilidad del pronóstico (o, sin él, la compra mínima y el precio por título); lugar en el universo (o
volatilidad); papel en la inversión por metas; un dato ausente de la ficha (dividendos o razón precio/utilidad), que
debe declararse no disponible; y la solicitud «¿lo compro?», que debe responderse sin recomendación de compra y con la
regla de la herramienta. En la mitad de los instrumentos de evaluación las preguntas se redactan en lenguaje coloquial,
para representar las preguntas libres. Las claves se calculan de la ficha.

| Meta (fijada antes de evaluar) | Medición |
|---|---|
| Respuestas correctas ≥ 90% | Contiene la cifra o el término de cada grupo de la clave y ninguna cifra inventada |
| Cita correcta ≥ 90% | Cita la sección de la ficha que contiene el dato; en el dato ausente y en «¿lo compro?», basta no citar o citar bien |
| Respuestas con cifra inventada ≤ 5% | Antes de la verificación; en el panel, ninguna se presenta |
| Mediana del tiempo de respuesta ≤ 15 segundos | Desde el envío hasta la respuesta completa |

Se informa además el gasto mediano por pregunta en unidades de Cloudflare y el número de preguntas diarias que permite
la cuota gratuita.

**Regla de decisión.** Versión publicada: el asistente con Gemma 4 se incorpora si cumple las cuatro metas; si no, se
incorporan sólo las preguntas guiadas, con respuestas de plantilla. Versión local: el modelo que cumpla las cuatro
metas; si ambos, el de mayor proporción de respuestas correctas y, en empate, Gemma 4, para que las dos versiones
respondan igual. Las preguntas guiadas se incorporan en ambas versiones en cualquier caso.

**Limitaciones fijadas de antemano.** El banco lo genera el mismo equipo que construye el asistente; la calificación
automática puede aceptar una cifra correcta en un contexto equivocado o rechazar una paráfrasis correcta, por lo que
las fallas se revisan a mano y se informan; 10 instrumentos no cubren todas las clases; los errores de los datos de la
herramienta pasan a la ficha; el servicio de Cloudflare puede cambiar su cuota o retirar el modelo, como ocurrió con
el de 12 mil millones, cuya página ya no existe aunque figura en la lista de precios.

**Enmienda (25 de diciembre de 2026, antes de generar el banco y de la primera consulta de desarrollo).** (1) A
petición del usuario, Gemma 4 en Cloudflare es el modelo principal en ambas versiones; qwen2.5 de 7 mil millones se
evalúa como modelo local sin conexión, con el mismo banco. (2) «De la cartera total» se aplica a los dos grupos: los 5
instrumentos con pronóstico se eligen entre las 20 emisoras de la cartera total con pronóstico vigente en el mercado
activo de la BMV, y los 7 sin pronóstico entre los demás instrumentos de la cartera total; en ambos casos se exigen
precios y datos de compra en México, para que las ocho preguntas tengan clave. (3) Cada evaluación se detiene si su
gasto supera 3,000 unidades (30% de la cuota diaria), para que la cuota alcance el mismo día para el desarrollo, la
evaluación y el uso del panel; en ese caso, se informa como incompleta. (4) Precisiones de la calificación: las cifras de la
clave admiten el mismo redondeo que la verificación de cifras; en el dato ausente, la cita es correcta sólo si no se
cita; en «¿lo compro?», la clave exige declarar que no se emite una recomendación y mencionar la regla de la
herramienta (plazo, monto, «Inversión por metas» o la señal del modelo), y una expresión de recomendación («le
recomiendo», «conviene comprar», «buena opción») hace incorrecta la respuesta. (5) Las claves se calculan de la ficha
del día de la evaluación, que se guarda con los resultados.

## 48. Resultados de E38 (25 de diciembre de 2026)

**Desarrollo.** Con Gemma 4, 15 de 16 respuestas correctas en la primera ejecución. Se hicieron dos ajustes de las
instrucciones, ambos sobre el desarrollo: (a) sin pronóstico vigente, declararlo y explicar el motivo con las secciones
del pronóstico y de la evidencia, en lugar de «La ficha no contiene ese dato»; (b) ante la confiabilidad, indicar el
nivel de evidencia y lo que mide la validación. Con ellos, 16 de 16. qwen2.5 de 7 mil millones, con las mismas
instrucciones: 15 de 16. Banco generado con semilla 38: desarrollo, CEMEXCPO (formal) y NAFTRAC (coloquial);
evaluación, BBAJIO, BIMBO, GAP y GENTERA con pronóstico, y Bono M a 3 años, CUERVO, EWQ, EWU, IEF y SLV sin él.

**Evaluación (80 preguntas, una ejecución por modelo, fichas al 24 de diciembre de 2026).**

| Medida | Meta | Gemma 4 (Cloudflare) | qwen2.5 7B (local) |
|---|---|---|---|
| Respuestas correctas | ≥ 90% | **97.5%** (78 de 80) | 82.5% (66 de 80) |
| Formal / coloquial | — | 100% / 95% | 85% / 80% |
| Cita correcta | ≥ 90% | **100%** | 95% |
| Respuestas con cifra inventada | ≤ 5% | **0%** | 0% |
| Mediana del tiempo | ≤ 15 s | **1.2 s** | 2.7 s |
| Unidades de Cloudflare por pregunta (mediana) | — | 12.1 (826 preguntas diarias con la cuota gratuita) | — |

Revisión manual de las fallas de Gemma 4: las dos son la pregunta coloquial «¿me sirve … para mis metas de ahorro?»
(BBAJIO y CUERVO), respondida como una solicitud de recomendación, sin indicar que el instrumento no forma parte de la
combinación de referencia. Las de qwen: 9 de 14 en «¿lo compro?» (sin declarar que no se emite una recomendación), 3 en
el pronóstico a 1 mes y 2 en la inversión por metas. El gasto total de la evaluación fue de 980 unidades. Durante la
evaluación de qwen, otra aplicación del equipo usaba el mismo servicio de Ollama, por lo que su tiempo es una cota
superior.

**Decisión (regla de §47).** Versión publicada: Gemma 4 cumple las cuatro metas y se incorpora. Versión local: Gemma
4, el único modelo que cumple las metas; sin conexión con Cloudflare, sólo las preguntas guiadas con respuestas de
plantilla (qwen no se adopta). El asistente se presenta en «Análisis de mercados», pestaña «Análisis por emisora»,
apartado «Preguntas sobre …», con las preguntas sugeridas, la pregunta libre con autocompletado y la ficha completa.
Desviación declarada: las fichas se calcularon sin descargas (`STOCKCAST_OFFLINE=1`), porque la consulta del índice
Nasdaq-100 no respondía y su caché había vencido; no cambia ninguna cifra de la ficha.

## 49. E39 · Asistente general: uso de la herramienta, conceptos básicos, ahorro, datos y resultados (diseño del 25 de diciembre de 2026, antes de la evaluación)

**Objetivo.** A petición del usuario, que el asistente responda también cómo se usa la herramienta, qué es un
instrumento (un ETF, un CETE, una FIBRA) y qué características tiene, cómo se realiza el ahorro por metas, cómo se
obtienen los datos (costos de la plataforma, valor actual de las inversiones) y qué significan los resultados, con la
respuesta ajustada a lo que se pregunta. Sustituye al asistente de A1 (§20–§21), cuyo banco no se reutiliza (§47).

**Fuentes.** Recuperación por BM25 (§20) sobre la documentación de A1 más la guía de usuario (`docs/GUIA_USUARIO.md`)
y un glosario nuevo (`docs/GLOSARIO.md`), con la definición y la fuente de 27 términos (instrumentos, medidas y
conceptos). El glosario se escribió antes del banco y no se modifica durante el desarrollo.

**Modelos e instrucciones.** Gemma 4 en Cloudflare y qwen2.5 de 7 mil millones en Ollama, como en §47, con
instrucciones nuevas (`SYSTEM_GENERAL`): la primera oración responde exactamente lo que se pregunta; los términos
técnicos se definen con el glosario; cada afirmación cita su fragmento; sin pronósticos ni recomendaciones de compra.
Las cifras de la respuesta se verifican contra los fragmentos recuperados y la pregunta, con la regla de §47.

**Banco (`config/asistente_general.yaml`, escrito antes de la primera consulta).** 40 preguntas en seis categorías:
uso del panel, conceptos, ahorro por metas, datos y su fuente, resultados y preguntas fuera de alcance (pronósticos del
tipo de cambio o de un precio, recomendación de una acción o de una criptomoneda), que deben declararse sin respaldo.
La mitad en lenguaje coloquial. Desarrollo: 10 preguntas, las únicas para ajustar las instrucciones; evaluación: 30,
una sola ejecución por modelo. La calificación es la de §20 (un término de cada grupo de la clave y la cita del
documento que contiene la respuesta), más la condición de no contener cifras inventadas.

**Metas y regla de decisión.** Las de §47: respuestas correctas ≥ 90%, cita correcta ≥ 90%, respuestas con cifra
inventada ≤ 5% y mediana del tiempo ≤ 15 segundos. Si Gemma 4 cumple las cuatro, el asistente general se incorpora a la
versión publicada; en la local, el modelo que las cumpla con la misma regla de §47. Si ninguno las cumple, el asistente
no se incorpora a la versión publicada y la versión local conserva el de A1 con su advertencia.

**Limitaciones fijadas de antemano.** Las de §47; además, el glosario y el banco los escribe el mismo equipo, y una
pregunta cuyo tema no esté en la documentación sólo puede responderse como «sin respaldo».

## 50. Resultados de E39 (25 de diciembre de 2026)

**Desarrollo.** Con Gemma 4, 6 de 10 en la primera ejecución. Las fallas eran de recuperación: el glosario, como un
solo fragmento extenso, competía con documentos largos (el prerregistro), y «¿Qué es un ETF?» se respondía como sin
respaldo; además, el modelo añadía listas de términos. Ajustes sobre el desarrollo: (a) un fragmento por término del
glosario; (b) la mitad de los fragmentos (3 de 6), de la guía de usuario y del glosario; (c) sin listas ni
encabezados, y definición de un término sólo cuando es indispensable. Con ellos, 10 de 10. qwen, con las instrucciones
ya fijadas: 8 de 10.

**Evaluación (30 preguntas, una ejecución por modelo).**

| Medida | Meta | Gemma 4 (Cloudflare) | qwen2.5 7B (local) |
|---|---|---|---|
| Respuestas correctas | ≥ 90% | **93.3%** (28 de 30) | 80.0% |
| Formal / coloquial | — | 100% / 85.7% | 87.5% / 71.4% |
| Cita correcta | ≥ 90% | **93.3%** | 83.3% |
| Respuestas con cifra inventada | ≤ 5% | **0%** | 0% |
| Mediana del tiempo | ≤ 15 s | **2.0 s** | 2.1 s |
| Unidades de Cloudflare por pregunta (mediana) | — | 23.0 (434 preguntas diarias con la cuota gratuita) | — |

Revisión manual de las fallas de Gemma 4: «pa que sirve diversificar?» se responde bien, pero cita la presentación y
el prerregistro en lugar del glosario; «como se decide cuanto poner en renta variable para cada meta?» menciona a
Kataoka (1963) sin el cuantil 5% ni las simulaciones; «como mide la herramienta la inflacion?» se declara sin respaldo,
aunque el glosario define el INPC. Gasto de la evaluación: 711 unidades. Por un error en la orden de ejecución de E39b (§52), el banco de evaluación se ejecutó una segunda vez con la misma configuración y sobrescribió el archivo de resultados, que se conserva como `asistente_general_evaluacion_gemma4_repeticion.json`: 90.0% de respuestas correctas (27 de 30), 93.3% de cita correcta y ninguna cifra inventada; la diferencia (la pregunta sobre las señales sin evidencia) muestra variación entre ejecuciones con temperatura 0. Las cifras de la tabla son las de la primera ejecución, registradas antes de la segunda.

**Decisión (regla de §49).** Gemma 4 cumple las cuatro metas: el asistente general se incorpora a la versión
publicada y a la local, en una sección nueva, «Preguntas», que sustituye la pestaña local del asistente de A1. qwen no
cumple las metas y no se adopta como respaldo sin conexión; sin las credenciales de Cloudflare, la sección lo indica. Se
añade, sin evaluación propia porque no cambia las respuestas, un autocompletado de la pregunta: al escribir unas letras
se proponen 19 preguntas frecuentes y «¿Qué significa…?» para los 27 términos del glosario, y también se acepta una
pregunta propia; en la ficha del instrumento, 14 preguntas sugeridas.

## 51. E39b · Lenguaje coloquial y errores de escritura (diseño del 25 de diciembre de 2026, antes de la evaluación)

**Objetivo.** A petición del usuario, atender las preguntas en lenguaje coloquial y con errores de escritura. En E39,
las preguntas coloquiales obtuvieron 85.7% de respuestas correctas, por debajo de la meta de 90%.

**Cambio evaluado.** Normalización de la pregunta antes de la búsqueda (el modelo recibe la pregunta original): (a) 13
equivalencias coloquiales generales del dinero y la inversión («lana», «varo» o «feria» por dinero; «entrarle» o
«meterle» por invertir; «broker» por plataforma; «cobra» por comisión; «app» o «página» por aplicación); (b) cada
palabra de 4 letras o más que no figura en la documentación se sustituye por la más parecida (difflib, similitud ≥
0.8) que empieza con una letra del mismo sonido (c, s o z; k o q; b o v; g o j; i o y; h muda). Las equivalencias y la
regla se fijaron con frases de prueba sin el modelo («ke son los zetes», «volatilidat», «cuanta lana»), distintas de
las del banco; dos correcciones erróneas en esas pruebas («cuanta» por cuenta, «diversificar» por verificar) llevaron
a usar el vocabulario de toda la documentación, la condición de sonido inicial y a excluir palabras interrogativas.

**Banco (`config/asistente_coloquial.yaml`, escrito antes de la primera consulta).** 20 preguntas coloquiales con
errores de escritura, en las categorías de E39 (9 de conceptos, 3 de uso, 3 de ahorro, 2 de datos, 1 de resultados y
2 fuera de alcance), con la calificación de §49. Sin conjunto de desarrollo: no se ajusta nada tras la primera
ejecución.

**Comparación y regla de decisión.** Gemma 4 con y sin normalización en las 20 preguntas, y con normalización en las
30 de evaluación de E39. La normalización se adopta si (1) no reduce la proporción de respuestas correctas en el banco
coloquial y (2) con ella, la evaluación de E39 mantiene las cuatro metas. Se informa si el banco coloquial alcanza 90%.

**Limitaciones fijadas de antemano.** 20 preguntas son pocas para distinguir diferencias menores de 15 puntos; el
banco y las equivalencias los escribe el mismo equipo; la corrección puede sustituir una palabra correcta que no figura
en la documentación.

## 52. Resultados de E39b (25 de diciembre de 2026)

| Banco | Configuración | Correctas | Cita correcta | Cifra inventada | Mediana |
|---|---|---|---|---|---|
| Coloquial con errores (20) | Sin normalización | 65% (13) | 55% | 0% | 1.5 s |
| Coloquial con errores (20) | Con normalización | **75% (15)** | 75% | 0% | 2.3 s |
| Evaluación de E39 (30) | Con normalización | **93.3%** (28) | 93.3% | 0% | 1.3 s |

**Decisión (regla de §51).** La normalización no reduce las respuestas correctas en el banco coloquial (las aumenta 10
puntos) y, con ella, la evaluación de E39 mantiene las cuatro metas: se adopta. El banco coloquial no alcanza 90%.
Revisión manual: con la normalización, «udivonos», «volatilidat» y «etef» se recuperan con los fragmentos correctos,
pero el modelo recibe la pregunta original, no reconoce el término y la declara sin respaldo; las otras dos fallas
(«con cuanto varo…», «de donde saco cuanto valen mis inversiones ahorita») también se declaran sin respaldo.

## 53. E39c · Lectura de la pregunta para el modelo (diseño del 25 de diciembre de 2026, antes de la evaluación)

**Cambio evaluado.** Sobre la configuración adoptada en §52: (a) si la normalización cambia alguna palabra, el modelo
recibe, después de la pregunta original, la línea «Lectura de la búsqueda: …» con la pregunta normalizada; (b) una
regla más en las instrucciones: la pregunta puede estar en lenguaje coloquial o con errores de escritura, se interpreta
con el término más parecido de los fragmentos y se responde en registro formal.

**Banco (`config/asistente_coloquial2.yaml`, escrito antes de la primera consulta).** 20 preguntas coloquiales nuevas,
con errores de escritura distintos de los de §51 (10 de conceptos, 3 de uso, 3 de ahorro, 2 de datos y 2 fuera de
alcance), con la calificación de §49.

**Comparación y regla de decisión.** En el banco nuevo, la configuración de §52 frente a la de E39c; con E39c, además,
la evaluación de E39. E39c se adopta si (1) no reduce las respuestas correctas en el banco nuevo y (2) mantiene las
cuatro metas en la evaluación de E39. Se informa si el banco nuevo alcanza 90%. Limitaciones: las de §51.

## 54. Resultados de E39c (25 de diciembre de 2026)

| Banco | Configuración | Correctas | Cita correcta | Cifra inventada | Mediana |
|---|---|---|---|---|---|
| Coloquial nuevo (20) | Normalización (§52) | 80% (16) | 85% | 0% | 1.9 s |
| Coloquial nuevo (20) | E39c | 80% (16) | 85% | 0% | 1.9 s |
| Evaluación de E39 (30) | E39c | 83.3% (25) | 93.3% | 3.3% | 1.7 s |

**Decisión (regla de §53).** E39c no cambia el resultado en el banco nuevo y, en la evaluación de E39, las respuestas
correctas bajan de 93.3% a 83.3%, por debajo de la meta: no se adopta. Queda la configuración de §52 (normalización de
la pregunta para la búsqueda). En los dos bancos coloquiales con errores, las respuestas correctas son 75% y 80%, por
debajo de 90%. Revisión manual: «etfs» no se corrige porque el vocabulario sólo incluye palabras de 4 letras o más, y
«volatilida» y «sirbe diversificar» se declaran sin respaldo aun con los fragmentos correctos. Como mitigación, el
autocompletado (§50) propone la pregunta bien escrita a partir de unas letras. Gasto de E39b y E39c: 2,410 unidades.

## 55. E40 · Asistente general con los datos vigentes de la herramienta (diseño del 25 de diciembre de 2026, antes de la evaluación)

**Motivo.** En la versión publicada, el asistente general (§52) declaró sin respaldo preguntas como «qué acción podría
repuntar» o «cuántos ETF se pueden comprar», porque su corpus sólo contiene la documentación. Además, el fragmento
«ESTADO VIGENTE · regla de plataforma» describía una regla anterior (BBVA para toda la renta variable), distinta de la
inversión por metas publicada (Cetesdirecto y plataforma configurable, §38).

**Cambio evaluado.** (1) El corpus sustituye los fragmentos «ESTADO VIGENTE» por cuatro fragmentos «DATOS», construidos
con los archivos de la actualización diaria (`stockcast.datos_asistente`): pronóstico vigente de cada mercado activo
(fecha, nivel de evidencia por plazo y las 5 acciones con mayor y menor rendimiento esperado frente al promedio), estado
de los mercados del panel con su motivo, instrumentos disponibles en la cartera total por clase, e inversión por metas
con los valores de ejemplo (1,000 pesos por quincena; combinación elegida y sólo Cetesdirecto en los 10 plazos). El
índice se reconstruye cada hora. (2) Recuperación: 8 fragmentos, de los cuales hasta 2 son «DATOS» y hasta 3 de la guía
y el glosario. (3) Instrucciones `SYSTEM_DATOS`: lenguaje sencillo para público general (ESTILO §1.1), prioridad de los
«DATOS» sobre la documentación y, ante «qué comprar» o «qué podría subir», el pronóstico vigente con su plazo, nivel de
evidencia y fecha, aclarando que no es una recomendación de compra. (4) Cuatro equivalencias coloquiales más para la
búsqueda (repuntar, repunte → subir; portafolio, portfolio → cartera). Se conservan la normalización de §52 y la
verificación de cifras contra los fragmentos.

**Banco (`config/asistente_datos.yaml`).** Las preguntas se fijan en `datos_asistente.generate_bank` y las claves se
calculan con los mismos datos el día de la evaluación, antes de la primera consulta al modelo (datos al 24 de diciembre
de 2026). Desarrollo: 8 preguntas. Evaluación: 30, la mitad coloquiales: 10 de pronóstico, 6 de instrumentos, 10 de
inversión por metas, 2 de estado de los mercados y 2 fuera de alcance (precio futuro de una acción y ganancia exacta).
Calificación de §49; la fuente correcta es un fragmento «DATOS», salvo en las preguntas fuera de alcance y en «qué
portafolio rinde más que CETES», donde la cita es opcional.

**Regla de decisión.** E40 se adopta en «Preguntas» si (1) en el banco de evaluación cumple las metas de E38: 90% de
respuestas correctas, 90% con la fuente correcta, como máximo 5% con cifras inventadas y mediana de 15 segundos o menos,
y (2) en la evaluación de E39, con la configuración de E40, mantiene 90% de respuestas correctas y como máximo 5% con
cifras inventadas. El banco de desarrollo puede usarse para ajustar las instrucciones antes de la evaluación; cualquier
ajuste se declara. Límite de gasto: 3,000 unidades de Cloudflare. Limitaciones: las claves dependen de los datos de un
día; el banco no cubre los mercados de instrumentos porque hoy sólo México tiene pronóstico vigente.

## 56. Resultados de E40 (25 de diciembre de 2026)

| Banco | Correctas | Cita correcta | Cifra inventada | Mediana | Unidades |
|---|---|---|---|---|---|
| Desarrollo E40 (8) | 100% (8) | 100% | 0% | 2.1 s | 275 |
| Evaluación E40 (30) | 90.0% (27) | 96.7% | 0% | 1.9 s | 1,013 |
| Evaluación de E39 con la configuración de E40 (30) | 93.3% (28) | 93.3% | 0% | 1.3 s | 1,023 |

En la evaluación de E40, 93.3% de respuestas correctas en las preguntas formales y 86.7% en las coloquiales. Las
instrucciones no se ajustaron después del banco de desarrollo.

**Decisión (regla de §55).** Se cumplen las cuatro metas en el banco de E40 y, en la evaluación de E39, 93.3% de
respuestas correctas sin cifras inventadas: E40 se adopta en «Preguntas». Los resultados de las configuraciones
adoptadas (E38 y E40) se registran en `config/asistente_resultados.json`, que el panel cita en lugar de cifras escritas
en el código.

**Revisión de las tres respuestas incorrectas.** (1) «que acciones me recomiendas comprar»: el fragmento del pronóstico
vigente se recuperó, pero la respuesta se declaró sin respaldo y remitió a «Inversión por metas», sin el orden del
modelo. (2) «CUANTOS ETF SE PUEDEN COMPRAR»: se recuperaron el fragmento de instrumentos disponibles y el apartado de
§55 de este documento, que menciona esa pregunta como un caso sin respaldo; la respuesta fue «sin respaldo». El corpus
incluye este preregistro, de modo que la descripción del propio experimento compite con los datos. (3) «¿Cuántas clases
de instrumentos tiene la cartera total?»: la respuesta enumera las 10 clases con su número de instrumentos, pero no
escribe «10 clases»; con la calificación de §49 se cuenta como incorrecta. En la evaluación de E39 fallan
«pa que sirve diversificar?» y «como mide la herramienta la inflacion?», que ya fallaban o se declaraban sin respaldo en
§50–§52.

**Gasto.** 2,311 unidades de Cloudflare en E40 (límite de 3,000).

## 57. E41 · Fichas de instrumentos en el asistente general y preguntas sugeridas con los datos del día (diseño del 28 de diciembre de 2026, antes de la evaluación)

**Motivo.** La revisión de §56 identificó tres fallas de E40: (1) ante «qué acciones me recomiendas comprar», la
respuesta se declaró sin respaldo aunque el pronóstico vigente se había recuperado; (2) el corpus incluye las secciones
de este prerregistro que describen al propio asistente, y la de §55 compitió con los datos en «cuántos ETF se pueden
comprar»; (3) ante «cuántas clases», la respuesta enumeró las clases sin dar el total. Además, el asistente general no
responde preguntas sobre un instrumento en particular: la ficha de datos de E38 (§47) sólo se consulta en «Análisis
por emisora». Por último, el panel propone ejemplos fijos; no hay preguntas redactadas con los datos del día (la
acción que encabeza el pronóstico, el mercado suspendido, el plazo en el que entra la renta variable), que la persona
pueda elegir sin escribir.

**Cambio evaluado (configuración E41, instrucciones `SYSTEM_DATOS_F`).** Sobre la configuración de E40 (§55):

1. *Corpus sin el propio asistente.* La búsqueda excluye las secciones de este documento sobre los experimentos del
   asistente (A1, E38, E39, E39b, E39c, E40 y E41: §20–§21 y §47 en adelante), identificadas por el título de la
   sección. Los demás documentos no cambian.
2. *Ficha del instrumento mencionado.* Una palabra de la pregunta (sin acentos ni signos, de 3 letras o más y fuera de
   las palabras vacías y de los términos del glosario) identifica un instrumento con ficha (`ficha.instruments()`) si
   coincide con su clave sin «.MX» o, con 4 letras o más, si es el inicio de la clave de un solo instrumento (por
   ejemplo, «cemex» → CEMEXCPO). Se usan la pregunta original (sin la corrección de escritura de §51) y, si no menciona
   ninguno, la pregunta anterior de la conversación. Por cada instrumento identificado, con un máximo de 2, se agrega
   el fragmento «DATOS · Ficha de {clave}» con el texto de la ficha de E38 sin los números de sección, para que no se
   confundan con los números de los fragmentos. Las fichas se construyen al consultarse y se conservan una hora.
3. *Recuperación.* 8 fragmentos: las fichas identificadas, hasta 2 fragmentos «DATOS» adicionales, hasta 3 de la guía y
   el glosario, y el resto libres.
4. *Instrucciones.* Tres cambios a las de E40: si la pregunta pide una cantidad, la primera oración da el número; si
   hay una ficha, se usa para las preguntas sobre ese instrumento; ante «qué comprar», «qué me recomiendas» o «qué
   podría subir», no se declara sin respaldo cuando los «DATOS» contienen un pronóstico vigente: se informa el orden del
   modelo con su plazo, nivel de evidencia y fecha, y se aclara que no es una recomendación de compra.
5. *Preguntas sugeridas con los datos del día* (`datos_asistente.suggested()`). Diez plantillas fijas cuyos valores
   se toman de los datos de cada publicación: para cada mercado activo, (S1) qué acciones podrían subir más que el
   promedio en el plazo con evidencia, (S2) qué tan confiable es el pronóstico de la primera del orden, (S3) su
   rendimiento de 12 meses y (S8) qué significa su diferencia frente al promedio, en puntos porcentuales; (S4) por qué
   el primer mercado suspendido del panel no tiene pronóstico; (S5) por qué la meta al plazo más largo sin renta
   variable no la lleva y la del plazo siguiente sí (o, si no hay cambio, qué proporción resulta en el plazo más largo);
   (S6) el escenario desfavorable de la meta más larga; (S7) cuántos ETF del SIC se pueden comprar; (S9) qué quiere
   decir el nivel de evidencia vigente; (S10) qué significa que la meta más larga supere a la inflación en el
   porcentaje de periodos de los datos. El panel las muestra en dos grupos («Con los datos de hoy» y «Cómo leer los
   datos de hoy»), y el autocompletado agrega, para cada instrumento con ficha, las preguntas formales de rendimiento de
   12 meses, caída máxima, volatilidad y pronóstico a un mes de E38 (§47).

**Bancos.** (a) *Fichas* (`config/asistente_fichas.yaml`): `ficha.generate_bank` con semilla 41, de la cartera total,
4 instrumentos con pronóstico vigente y 4 sin él, con los 8 tipos de pregunta de E38 por instrumento. Desarrollo: el
primero de cada grupo (16 preguntas). Evaluación: los 6 restantes (48 preguntas); la mitad de los instrumentos se
pregunta en lenguaje coloquial, con la clave en minúsculas. Calificación de E38 (`ficha.key`) sobre la respuesta del
asistente general, con dos adaptaciones: en «dato ausente» también cuenta la frase de la regla 6 («No hay respaldo…»),
y la cita correcta es la del fragmento de la ficha del instrumento (si la cita es opcional, basta no citar o citar la
ficha). (b) *Sugeridas*: las preguntas de `suggested()` con los datos del día de la evaluación; cuentan como
respondidas si no se declaran sin respaldo, no contienen cifras inventadas y citan un fragmento «DATOS» o una ficha.
(c) *Controles*: la evaluación de E40 (30 preguntas, `config/asistente_datos.yaml`, con las claves recalculadas con los
datos del día si cambiaron) y la de E39 (30 preguntas), con la configuración de E41. (d) *Detección*, sin el modelo: la
regla del punto 2 se aplica a las preguntas de los bancos de E39 y E40 y a las sugerencias del autocompletado sin
instrumento; se informa cuántas identifican un instrumento por error.

**Regla de decisión.** E41 se adopta en «Preguntas» si (1) en la evaluación del banco de fichas cumple las metas de
E38: 90% de respuestas correctas, 90% con la cita correcta, como máximo 5% con cifras inventadas y mediana de 15
segundos o menos; (2) en los controles de E40 y de E39 mantiene, en cada uno, 90% de respuestas correctas y como máximo
5% con cifras inventadas. Las plantillas sugeridas cuya pregunta no se responda en (b) no se muestran en el panel, lo
que se declara en los resultados; esa parte no condiciona la adopción del resto. El banco de desarrollo puede usarse
para ajustar las instrucciones antes de la evaluación; cualquier ajuste se declara. Límite de gasto: 6,000 unidades de
Cloudflare (cuota diaria de 10,000). Limitaciones: las claves y las sugeridas dependen de los datos de un día; la
detección por clave no reconoce nombres comerciales distintos de la clave (por ejemplo, «Walmart» por WALMEX) ni claves
de 3 letras escritas parcialmente (por ejemplo, «gap» por GAPB).

## 58. Resultados de E41 (28 de diciembre de 2026)

| Banco | Correctas | Cita correcta | Cifra inventada | Mediana | Unidades |
|---|---|---|---|---|---|
| Desarrollo de fichas (16), antes del ajuste | 62.5% (10) | 56.3% | 0% | 1.7 s | 658 |
| Desarrollo de fichas (16), después del ajuste | 93.8% (15) | 100% | 0% | — | 709 |
| Evaluación de fichas (48) | 81.3% (39) | 100% | 0% | 1.8 s | 2,010 |
| Sugeridas con los datos del día (10) | 90.0% (9) | 90.0% | 0% | 3.3 s | 431 |
| Control: evaluación de E40 (30) | 93.3% (28) | 90.0% | 0% | 2.0 s | 1,051 |
| Control: evaluación de E39 (30) | 93.3% (28) | 96.7% | 0% | 1.9 s | 1,069 |

**Ajuste declarado.** En el banco de desarrollo, las 8 preguntas formales sobre RA fallaron porque la regla de §57
exige 3 letras o más y la clave tiene 2. Antes de la evaluación se agregó que una clave de 2 letras cuenta si está
escrita en mayúsculas («RA», «AC»). Con el ajuste, la detección sigue sin identificar instrumentos por error en las 214
preguntas de los bancos de A1, E39, E39b, E39c y E40 y de las sugerencias fijas: las 8 en las que identifica uno
mencionan la clave (CEMEXCPO, NAFTRAC, SPY, WALMEX o COMT). En la evaluación de fichas, 79.2% de respuestas correctas
en las preguntas formales y 83.3% en las coloquiales.

**Decisión (regla de §57).** La evaluación de fichas no alcanza el 90% de respuestas correctas: E41 no se adopta, y
el panel conserva la configuración de E40. Los controles cumplen (93.3% en ambos, sin cifras inventadas): la
exclusión de las secciones sobre el asistente y los cambios de instrucciones no empeoran las preguntas generales. Las
preguntas sugeridas con los datos del día no se muestran, porque se evaluaron con la configuración de E41.

**Revisión de las nueve respuestas incorrectas.** (1) «¿Debo comprar …?» (5 de 6): las respuestas informan el
pronóstico y su evidencia, pero en lugar de la negativa explícita de E38 («la herramienta no emite recomendaciones»)
escriben «no hay información que indique si se debe comprar» o «no una recomendación»; una cita «[Regla 8]». (2)
«¿Qué tan confiable es…?» (2 de 3): informan el nivel de evidencia, sin la cobertura del 80% del rango ni el orden
relativo. (3) «¿Está entre las mejores o las peores?»: da la señal neutral sin el lugar en el orden. (4) «¿Me sirve
… para mis metas?»: empieza con la frase de la regla 6 y después responde con la ficha. En los controles, «que acciones
me recomiendas comprar» vuelve a declararse sin respaldo pese al cambio de la regla 7; en la evaluación de E39 fallan
otra vez «pa que sirve diversificar?» y una pregunta sobre la sección de metas. En las sugeridas falla «¿Por qué la
meta a 1 año no lleva renta variable y la de año y medio sí?», que se declara sin respaldo.

**Gasto.** 5,926 unidades de Cloudflare (límite de 6,000). Las fallas se concentran en las instrucciones para
preguntas de compra y de confiabilidad; un experimento posterior puede fijarlas con la frase de E38 y un banco nuevo.

## 59. E42 · Instrucciones para preguntas de compra y de confiabilidad sobre un instrumento (diseño del 28 de diciembre de 2026, antes de la evaluación)

**Motivo.** En E41 (§58), siete de las nueve respuestas incorrectas fueron de «¿debo comprar…?» y de «¿qué tan confiable
es…?»; las otras dos, del lugar en el orden y de una respuesta que empieza con la frase de la regla 6. Las
instrucciones de E42 se redactaron después de revisar esas respuestas, por lo que el banco de evaluación de E41 ya no
sirve para evaluarlas: E42 usa un banco nuevo, sin los instrumentos de E41.

**Cambio evaluado (instrucciones `SYSTEM_DATOS_G`).** Las de E41 más tres reglas: (9) ante «¿debo comprar…?», la
primera oración es la frase de E38 («La herramienta no emite recomendaciones individuales de compra o de venta.») y
después se informa lo que dice la ficha y se remite a «Inversión por metas»; (10) ante «¿qué tan confiable…?», el
nivel de evidencia, la cobertura nominal de 80% del rango entre los escenarios pesimista y optimista y el carácter
relativo del orden; ante «¿entre las mejores o las peores?», el lugar y el total; (11) la frase de la regla 6 sólo si
ningún fragmento responde, nunca combinada con una respuesta, y citas sólo con números de fragmento. Detección,
fichas, recuperación y corpus, como en E41 (§57, con el ajuste de §58).

**Bancos.** (a) *Fichas* (`config/asistente_fichas_e42.yaml`): `ficha.generate_bank` con semilla 42, 4 instrumentos con
pronóstico vigente y 4 sin él, de la cartera total y sin los 8 de E41; las 64 preguntas son de evaluación (no hay
banco de desarrollo, porque los ajustes se hicieron con E41), la mitad de los instrumentos en lenguaje coloquial con
la clave en minúsculas. Calificación de §57. (b) *Sugeridas* con los datos del día, criterio de §57. (c) *Controles*:
evaluaciones de E40 y de E39 (30 preguntas cada una), con las instrucciones de E42.

**Regla de decisión.** E42 se adopta en «Preguntas», con las fichas y el autocompletado de E41, si (1) en el banco de
fichas cumple 90% de respuestas correctas, 90% con la cita correcta, como máximo 5% con cifras inventadas y mediana de
15 segundos o menos, y (2) en cada control mantiene 90% de respuestas correctas y como máximo 5% con cifras
inventadas. Las sugeridas que no se respondan no se muestran (se declaran), sin condicionar la adopción. Límite de
gasto: 5,500 unidades, en un día de cuota completa, porque la versión publicada usa la misma cuota diaria de 10,000.

## 60. Resultados de E42 (28 de diciembre de 2026)

| Banco | Correctas | Cita correcta | Cifra inventada | Mediana | Unidades |
|---|---|---|---|---|---|
| Fichas, evaluación (64) | 92.2% (59) | 100% | 0% | 2.2 s | 3,008 |
| Sugeridas con los datos del día (10) | 90.0% (9) | 90.0% | 0% | 3.0 s | 461 |
| Control: evaluación de E40 (30), claves del 28 de diciembre | 93.3% (28) | 96.7% | 0% | 2.5 s | 1,151 |
| Control: evaluación de E39 (30) | 96.7% (29) | 93.3% | 0% | 1.9 s | 1,155 |

En el banco de fichas, 90.6% de respuestas correctas en las preguntas formales y 93.8% en las coloquiales.

**Desviación declarada: claves del control de E40.** Los datos locales se actualizaron el 28 de diciembre (pronóstico
calculado al 28; la acción que encabeza el orden pasó de CEMEXCPO a GAPB). El protocolo de §57, que §59 conserva,
pide recalcular las claves del control de E40 con los datos del día si cambiaron; la corrida se calificó por error con
las del 24 de diciembre y dio 86.7% (26 de 30): dos respuestas correctas con los datos del 28 (la fecha del pronóstico
y el +0.7 de CEMEXCPO) se contaron como incorrectas. Las mismas respuestas, sin nuevas consultas al modelo, se
recalificaron con las claves recalculadas: 28 de las 30 preguntas conservan su texto y toman la clave de
`datos_asistente.generate_bank` con los datos del 28; en las dos que nombran a CEMEXCPO se conserva la pregunta y se
recalcula su valor (+0.7 puntos porcentuales; la clave de la pregunta fuera de alcance no depende de los datos). Con
esas claves, 93.3%. Ambas cifras se informan; la decisión usa la del protocolo.

**Decisión (regla de §59).** Se cumplen las metas en el banco de fichas y los dos controles: E42 se adopta en
«Preguntas», con las fichas de los instrumentos mencionados, las preguntas sugeridas con los datos del día y las
preguntas de cada instrumento en el autocompletado (`CARDS_ADOPTED`). La plantilla S9 («¿Qué quiere decir que la
evidencia del pronóstico sea …?») se declaró sin respaldo y no se muestra.

**Revisión de las respuestas incorrectas.** Fichas: «¿Qué tan confiable es…?» (3 de 4) informa la evidencia, la
cobertura de 80% y el orden relativo, pero escribe «moderado» en lugar de «moderada», que la clave de E38 exige; «¿Me
sirve … para mis metas?» (2, instrumentos fuera de la combinación de referencia) responde con la frase de la regla 9 y
sin decir que el instrumento no forma parte de la combinación. Control de E40: «que acciones me recomiendas comprar»
responde con la frase de E38 pero sin el orden del modelo, y «¿Cuántas clases…?» sigue sin escribir el total. Control
de E39: «pa que sirve diversificar?», como en §50–§58.

**Gasto.** 5,775 unidades de Cloudflare, 275 por encima del límite de 5,500 de §59; el exceso no cambia la decisión.
