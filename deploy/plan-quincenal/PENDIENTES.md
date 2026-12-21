# Pendientes y por confirmar

Estado al 20 de diciembre de 2026. Marcado: hecho o confirmado. Sin marcar: falta.

## Funciona en esta versión

- [x] Aportación total de la quincena, repartida entre metas de corto, mediano y largo plazo.
- [x] Plazo de cada meta, de 1 mes a 5 años.
- [x] Dos opciones por meta:
  - **A:** deuda en Cetesdirecto y acciones en BBVA.
  - **B:** todo dentro de BBVA.
- [x] Combinación de cada meta: la que tuvo el mejor resultado en el 5% de los peores periodos frente a la
  inflación, con datos de 2004 a 2026 (E32 y E32c; `docs/PREREGISTRO.md` §28–§30).
- [x] Compra de la quincena por instrumento: la aportación va a lo que está por debajo de su peso objetivo.
- [x] Una sola cuenta de BBVA Trader para las tres metas: la primera compra de 3 mil pesos se reúne con la parte de
  acciones de todas.
- [x] Registro de tenencias en archivo CSV para descargarlo y volver a cargarlo la siguiente quincena (la app
  publicada no guarda datos).
- [x] Respuesta sobre la custodia: «No se sabe», «Sí» o «No».

## Por confirmar en la app de BBVA (con el procedimiento detallado en la pestaña «Cómo confirmarlo»)

- [ ] **Custodia o cuota de supervisión de 200 + IVA al mes en BBVA Trader.**
  - Indicio de que no se cobra: la tabla de custodia de la Guía de Servicios de BBVA no incluye Banca Comercial, y la
    página de BBVA Trader sólo menciona 0.23% + IVA.
  - Lo confirma la carátula del contrato: RECA 0305-429-030875/10-01215-0524.
- [ ] **Compra por monto con fracciones** (prueba con 150 pesos de IVVPESO).
- [ ] **Comisión mínima por orden** (pantalla de resumen antes de confirmar).
- [ ] **Bloqueo de la primera compra menor a 3 mil pesos** (dato de un blog, no de bbva.mx).
- [ ] **Que NAFTRAC e IVVPESO estén disponibles para comprar** en BBVA Trader.
- [ ] **Fondo de renta variable de BBVA de acciones de México y otro de EE. UU.:** nombre, serie, índice de
  referencia, costo total (tabla de comisiones del DICI), mínimo, liquidación y permanencia. Hoy se supone un índice
  amplio con 2.6% anual.
- [ ] **Compras recurrentes** (programar la compra cada quincena) en fondos y en BBVA Trader.
- [ ] **Mínimo real y serie asignada** en los fondos de deuda de BBVA (opción B).
- [ ] **Permanencia real de GLP C** (las fichas dicen 1 o 3 años).
- [ ] **Cuenta de Cetesdirecto** abierta (opción A).

## Decisiones del usuario

- [x] «No perder» significa ganarle a la inflación.
- [x] Plazos corto, mediano y largo.
- [x] La deuda puede ir en Cetesdirecto, fuera de BBVA.
- [x] La pérdida tolerable la determina la herramienta: el 5% de los peores periodos.
- [ ] **Cómo repartir la quincena entre metas:**
  - (a) porcentajes propios;
  - (b) metas con monto y fecha;
  - (c) partes iguales, que es el valor inicial de esta versión.
- [ ] **Plazo de cada meta** (valores iniciales: 1 año, 3 años y 5 años).
- [ ] **Situación fiscal** (sólo sueldo o declaración anual), para el ISR anual sobre el interés real.

## Desarrollo siguiente

- [ ] **E33:** simular las tres metas juntas con una sola cuenta de BBVA Trader, que comparte custodia y primera
  compra. Hoy cada meta se simula con su parte de la aportación.
- [ ] **Reparto por metas con monto y fecha**, si se elige la opción (b).
- [ ] **Al confirmar lo anterior:** sustituir los supuestos y volver a correr E32 y E32c (custodia, fracciones,
  comisión mínima, costo real de los fondos de renta variable).
- [ ] **Actualización periódica de los resultados:** hoy se regeneran en local con
  `stockcast research --market cartera_total --exp E32`, después `--exp E32c`, y luego `plazos.export_plan`.
- [ ] **Precios del día en la app publicada:** hoy no hay precios en vivo; los montos actuales se capturan a mano
  desde las apps.

## Limitaciones conocidas

- La pérdida «en un mal caso» estimada con datos anteriores a 2015 se rebasó con más frecuencia de la esperada de
  2015 a 2026, por los repuntes de inflación de 2017 y 2021–2022. La cifra mostrada ya incluye esos años, pero un
  episodio peor podría dar pérdidas mayores.
- La compra de deuda se modela continua, aunque Cetesdirecto compra títulos enteros y deja el remanente en BONDDIA.
- No incluye el ISR anual sobre el interés real.
- Antes de 2015, EE. UU. se aproxima con SPY y cobertura cambiaria; el índice construido sobrestima unos 3 puntos
  anuales (sensibilidad en §29).
- A 4 y 5 años hay pocos periodos independientes.
- Resultado informativo: la app no envía órdenes ni constituye asesoría de inversión.
