# Guía de estilo

Criterios de redacción para la documentación, el panel, los mensajes del sistema y los comentarios del código.

## 1. Registro

### 1.1 Panel (público general)

El panel se dirige a cualquier persona que ahorra, no a especialistas. Se redacta como la información al cliente de
un banco o de una aplicación financiera: sencilla, clara e informativa.

- Oraciones cortas, palabras de uso común y cifras concretas; sin palabras rebuscadas ni frases generales sin dato.
- Se usan los términos precisos (cuantil, mediana, ETF, venta en corto) y se explican en palabras sencillas la
  primera vez que aparecen; las palabras de uso común (desfavorable, rendimiento, plazo) no requieren explicación.
  Un término preciso no se sustituye por una paráfrasis vaga.
- Ideas separadas en viñetas o pasos numerados, con saltos de línea; un párrafo no pasa de tres oraciones.
- Sin coloquialismos. Redacción impersonal y títulos descriptivos sin preguntas («Pasos», «Contenido»).
- Las referencias a experimentos (E-n, §) van al final y entre paréntesis; el detalle técnico, en «Metodología y
  alcance».

| Evitar en el panel | Emplear |
|---|---|
| retornos de corte transversal | comparación entre acciones del mismo mercado |
| universo punto en el tiempo | lista que se actualiza cada día |
| mayor monto operado / mayor liquidez | más negociadas |
| quintil superior | el 20% con mejor pronóstico |
| cartera *long-short* | compra de las mejores y venta en corto de las peores |
| fuera de muestra | en periodos que el modelo no conoció |
| especificación | modelo o configuración |

### 1.2 Documentación técnica

Aplica a README, docs/, mensajes de la CLI, docstrings y comentarios.

- Redacción impersonal: «se estima», «se excluye», «se reevalúa». Sin segunda persona ni primera del plural.
- Sin preguntas ni interrogativos en títulos, encabezados de tabla, mensajes ni presentaciones; tampoco en la
  formulación del objetivo de investigación, que se enuncia de forma declarativa («Determinar si…»).
- Encabezados nominales: «Definición», «Uso», «Procesamiento y control de calidad», «Decisión», en lugar de «Qué
  mide», «Para qué sirve», «Qué se hizo» o «Cómo se procesa».
- En la presentación, lenguaje claro sin fórmulas; el detalle técnico se reserva a las notas del presentador.
- Sin expresiones coloquiales ni juicios informales. Las afirmaciones se sustentan en un criterio cuantitativo o en
  una referencia bibliográfica.
- Citas en formato autor-año: (Gu, Kelly y Xiu, 2020); referencias completas en formato APA.

## 2. Sustituciones

| Evitar | Emplear |
|---|---|
| ¿Vale la pena predecir? | Criterio de evidencia por horizonte |
| ¿Es mejor que el azar? / le gana al azar | Contraste frente a la hipótesis nula de ordenamiento aleatorio / supera la hipótesis nula |
| modelo barato | especificación de bajo costo computacional |
| lo que realmente se usa | especificación en uso |
| ganar dinero / ganancia real | rentabilidad neta de costos / Sharpe verdadero positivo |
| prueba rápida | prueba preliminar |
| en pausa | suspendido |
| corrida | ejecución |
| reentrenar | reestimar |
| cómo les fue de verdad | desempeño realizado |
| qué mide / qué es | definición |
| para qué sirve / para qué se usa | uso / aplicación en el proyecto |
| qué se hizo / qué se tomó | procedimiento / decisión de diseño |
| cómo funciona | procedimiento del sistema |
| qué tan confiable | grado de confiabilidad / grado de certeza |
| para ver cuánto | con el fin de medir |

## 3. Terminología

| Término | En lugar de |
|---|---|
| emisora | acción, ticker (salvo como identificador técnico) |
| horizonte | plazo (salvo para el vencimiento de un bono) |
| cartera | portafolio |
| variable explicativa | feature |
| variable dependiente | objetivo, target |
| especificación | motor, modelo (cuando se refiere a la alternativa evaluada) |
| panel | dashboard |
| simulación histórica (*backtest*) | backtest sin contexto |
| flujo de estimación | pipeline |
| intervalo de predicción p10–p90 | rango, bandas |
| rotación neta | rotación |

## 4. Cifras

- Unidades explícitas: puntos base (pb), puntos porcentuales (pp), días hábiles.
- Precisión fija: IC con tres decimales, Sharpe con dos, probabilidades en porcentaje entero.
- Separador de miles con coma y decimal con punto.
