# Glosario de conceptos básicos

Definiciones de los instrumentos y las medidas que emplea la herramienta, con la fuente de cada una. El asistente de
preguntas responde con este glosario y con la [guía de usuario](GUIA_USUARIO.md). Las cifras de cada instrumento
(precio, rendimiento, riesgo, pronóstico) figuran en su ficha, en «Análisis por instrumento».

## Instrumentos

| Término | Definición | Fuente |
|---|---|---|
| Acción | Título que representa una parte del capital de una empresa; su precio se determina en la bolsa en que cotiza. | Bolsa Mexicana de Valores (BMV) |
| CETES | Certificados de la Tesorería de la Federación: deuda del Gobierno Federal de corto plazo, con valor nominal de 10 pesos, que se compra a descuento; el rendimiento es la diferencia entre el precio de compra y el valor nominal al vencimiento. Plazos principales: 28, 91, 182 y 364 días. | Banco de México, valores gubernamentales |
| Bono M | Bono de Desarrollo del Gobierno Federal con tasa de interés fija, valor nominal de 100 pesos e intereses cada 182 días. Su precio cambia con las tasas de mercado antes del vencimiento. | Banco de México, valores gubernamentales |
| Udibono | Bono de Desarrollo del Gobierno Federal denominado en UDIS, con tasa de interés real fija e intereses cada 182 días; protege contra la inflación. | Banco de México, valores gubernamentales |
| UDI | Unidad de Inversión: unidad de cuenta cuyo valor publica el Banco de México y que se ajusta con la inflación medida por el INPC. | Banco de México |
| Cetesdirecto | Plataforma del Gobierno Federal para comprar valores gubernamentales (CETES, Bonos M, Udibonos) sin intermediario, desde 100 pesos. | Secretaría de Hacienda y Crédito Público, Cetesdirecto |
| ETF | Fondo cotizado en bolsa (*exchange-traded fund*): fondo que replica un índice o una canasta de activos y se compra y vende en la bolsa como una acción. En México también se denominan TRAC. NAFTRAC replica el índice S&P/BMV IPC de acciones mexicanas. | BMV; U.S. Securities and Exchange Commission, Investor.gov |
| SIC | Sistema Internacional de Cotizaciones de la BMV: permite comprar en México, en pesos, valores listados en el extranjero, como ETF de EE. UU. | BMV |
| FIBRA | Fideicomiso de Inversión en Bienes Raíces: invierte en inmuebles para arrendamiento y debe distribuir al menos 95% de su resultado fiscal; sus certificados cotizan en la bolsa. | Ley del Impuesto sobre la Renta, artículos 187 y 188; BMV |
| Fondo de inversión | Sociedad que reúne el dinero de varios inversionistas y lo invierte en una cartera de valores según su prospecto; se compra por monto, sin necesidad de adquirir títulos completos. | Ley de Fondos de Inversión; CNBV |
| Casa de bolsa o plataforma | Intermediario autorizado por la CNBV para comprar y vender valores por cuenta del cliente; cobra comisiones por operación, más IVA. | CNBV |

## Medidas y conceptos

| Término | Definición | Fuente |
|---|---|---|
| Rendimiento | Cambio porcentual del precio en un periodo: precio final entre precio inicial, menos 1. | Definición estándar; ficha del instrumento |
| Rendimiento real | Rendimiento después de descontar la inflación, medida con la UDI. | Guía de usuario, §6 |
| Inflación | Aumento generalizado de los precios; en México se mide con el Índice Nacional de Precios al Consumidor (INPC). | INEGI |
| Interés compuesto | Reinversión de los rendimientos, de modo que cada periodo genera rendimiento sobre el capital y sobre los rendimientos previos. | Definición estándar |
| Volatilidad anualizada | Desviación estándar de los rendimientos diarios (logarítmicos) multiplicada por la raíz de 252 días hábiles; mide cuánto varía el precio. | Cálculo de la ficha del instrumento |
| Caída máxima | Mayor pérdida desde un máximo previo hasta un mínimo posterior; mide el peor tramo que habría enfrentado quien compró en el punto más alto. | Cálculo de la ficha del instrumento |
| Diversificación | Distribución del dinero entre instrumentos cuyos precios no se mueven igual, para reducir la variación de la cartera sin reducir en la misma proporción el rendimiento esperado. | Markowitz (1952) |
| Liquidez | Facilidad para comprar o vender sin mover el precio; la herramienta la mide con el monto operado diario. | Ficha del instrumento, sección de compra en México |
| Tipo de cambio FIX | Tipo de cambio de pesos por dólar que publica el Banco de México cada día hábil; la herramienta lo usa para expresar en pesos los ETF del SIC. | Banco de México |
| Tasa objetivo | Tasa de interés interbancaria a un día que fija el Banco de México como instrumento de política monetaria. | Banco de México |
| Rendimiento esperado | Mediana del rendimiento que estima el modelo para un horizonte; la validación mide el orden relativo entre emisoras, no el nivel. | PREREGISTRO, ficha del instrumento |
| Escenario pesimista y optimista | Percentiles 10 y 90 del rendimiento estimado; el rango entre ambos tiene una cobertura nominal de 80%. | Ficha del instrumento |
| Señal del modelo | Compra para el 20% de las emisoras con mayor rendimiento esperado del universo, venta en corto para el 20% con menor y neutral para el resto, sólo en horizontes con evidencia. | Ficha del instrumento |
| Evidencia | Resultado de la evaluación semanal fuera de muestra de cada mercado; sin evidencia en un horizonte, la herramienta no emite señal. | PREREGISTRO; registro de experimentos |
| Sesgo de supervivencia | Error que surge al evaluar sólo las emisoras que siguen cotizando hoy, porque se omiten las que desaparecieron. | PREREGISTRO, E35 y E37e |
| Cuantil 5% | Resultado que se superó en el 95% de los periodos simulados; criterio de elección de la inversión por metas. | Guía de usuario, §6; Kataoka (1963) |

## Referencias

- Banco de México. Valores gubernamentales (CETES, Bonos M, Udibonos), UDI, tipo de cambio FIX y tasa objetivo.
- Bolsa Mexicana de Valores. Acciones, TRAC, FIBRAS y Sistema Internacional de Cotizaciones.
- Comisión Nacional Bancaria y de Valores (CNBV). Casas de bolsa y fondos de inversión.
- INEGI. Índice Nacional de Precios al Consumidor.
- Kataoka, S. (1963). A stochastic programming model. *Econometrica*, 31(1–2), 181–196.
- Markowitz, H. (1952). Portfolio selection. *The Journal of Finance*, 7(1), 77–91.
- Secretaría de Hacienda y Crédito Público. Cetesdirecto.
- U.S. Securities and Exchange Commission. Investor.gov, «Exchange-Traded Funds (ETFs)».
