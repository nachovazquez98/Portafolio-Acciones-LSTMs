# Registro de experimentos y decisiones

Registro de cada experimento evaluado: fecha de definición, hipótesis, especificación, regla de decisión y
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
