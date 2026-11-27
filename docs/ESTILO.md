# Guía de estilo

Criterios de redacción para la documentación, el panel, los mensajes del sistema y los comentarios del código.

## 1. Registro

- Redacción impersonal: «se estima», «se excluye», «se reevalúa». Sin segunda persona ni primera del plural.
- Sin preguntas retóricas en títulos, encabezados o mensajes. La única excepción es la pregunta de investigación.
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
