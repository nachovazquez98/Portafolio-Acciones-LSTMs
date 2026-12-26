# Pendientes y por confirmar

Estado al 22 de diciembre de 2026. Marcado: hecho o confirmado. Sin marcar: falta.

## Funciona (panel, «Mi cartera», modo por plazo)

- [x] Aportación total de la quincena, repartida entre metas de corto, mediano y largo plazo.
- [x] Plazo de cada meta, de 1 mes a 5 años.
- [x] Dos opciones por meta:
  - **A:** deuda en Cetesdirecto y acciones en BBVA.
  - **B:** todo dentro de BBVA.
- [x] Combinación de cada meta: la que tuvo el mejor resultado en el 5% de los peores periodos frente a la
  inflación, con datos de 2004 a 2026 (E32 y E32c; `docs/PREREGISTRO.md` §28–§31).
- [x] Compra de la quincena por instrumento, con una sola cuenta de BBVA Trader para las tres metas (la primera
  compra de 3 mil pesos se reúne con la parte de acciones de todas).
- [x] Registro de tenencias en CSV para descargarlo y volver a cargarlo la siguiente quincena.
- [x] Respuesta sobre la custodia: «No se sabe», «Sí» o «No».
- [x] Versión publicada en Streamlit Community Cloud (rama `main` y datos en la rama `datos-publicados`),
  actualizada en GitHub Actions después de cada cierre; sin la pestaña «Preguntas».
- [x] Versión publicada sin BBVA: opciones **C** (Cetesdirecto y GBM+) y **D** (sólo Cetesdirecto), con
  condiciones de compra y venta de fuentes oficiales y compra en títulos completos (E32d; `docs/PREREGISTRO.md` §32).
- [x] Mercados sin estado «activo»: todos los resultados de la evaluación semanal (validación, seguimiento,
  simulaciones, ablación, importancia), sin pronósticos ni reestimación diaria.
- [x] Pestaña «Áreas de mejora y recomendaciones» en ambas versiones; los pendientes internos sólo en la local.

## Por confirmar en la app de BBVA (procedimiento en `docs/CONFIRMAR_BBVA.md`)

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

## Otras plataformas por confirmar (versión publicada)

- [x] **Plataforma de renta variable configurable** (PREREGISTRO §38, 22-dic-2026): el usuario captura los costos de
  su plataforma (cualquiera) y la recomendación se recalcula en vivo; valores de ejemplo = tarifa de GBM+, con los que
  coincide con E32d en las 230 combinaciones. Las revisiones siguientes quedan como guía para capturar costos.
- [x] **E34 · Dólar como instrumento candidato (23-dic-2026):** diseño en §39 y resultados en §40. No se adopta en
  ningún plazo, ni sin costos: fuera de muestra, la selección con dólares empeora el cuantil 5% (0.26 a 2.01 puntos).
- [x] **Venta en corto y protección ante caídas (E36, §43–§44):** regla de tendencia y ETF inversos SH, PSQ y DOG;
  ninguno se adopta. La venta en corto directa no está documentada para personas físicas (§11).
- [x] **Todos los ETF y acciones comprables (E35, §41–§42):** ninguno se adopta.
- [x] **Variantes del universo e instrumentos adicionales (E37, §45–§46, 25-dic-2026):** 13 mercados (México
  ampliado a 81 emisoras, EE. UU. de 25 a 100 con todas las familias, 186 instrumentos en pesos), neutralidad
  sectorial y 81 instrumentos nuevos en la inversión por metas. Ninguno sustituye a lo vigente.
- [ ] **Asistente en la versión publicada (E38–E39):** agregar en Streamlit Community Cloud (Settings → Secrets) las
  claves `STOCKCAST_LLM_BASE_URL` y `STOCKCAST_LLM_API_KEY` de Cloudflare, con el formato TOML de
  `.streamlit/secrets.toml`; sin ellas, la ficha responde sólo las preguntas sugeridas y «Preguntas» lo indica. Lo hace
  el usuario: la clave no debe pasar por el repositorio.
- [ ] **Preguntas coloquiales con errores (E39b–E39c):** 75% y 80% de respuestas correctas, por debajo de 90%.
  Opciones con banco nuevo: incluir en el vocabulario las siglas de 3 letras (ETF, SIC, UDI) y ampliar las
  equivalencias coloquiales; revisar por qué «volatilida» se declara sin respaldo con el fragmento correcto.
- [ ] **Ficha: «¿me sirve … para mis metas?»** (E38, las dos fallas de Gemma 4): se responde como solicitud de
  recomendación; probar una instrucción específica con un banco nuevo.
- [ ] **Seguimiento de E37:** EE. UU. con 25 y 100 emisoras y todas las familias, «en observación» (evidencia
  moderada a 2 semanas); se activan solos si la evidencia se sostiene en 3 de 4 evaluaciones semanales. Revisar
  también que la nube (`variantes-e37.yml`) termine dentro del límite de 6 horas por trabajo.
- [ ] **Dólar con rendimiento (ETF de bonos del Tesoro en el SIC: SHV, BIL, SGOV):** confirmar su tratamiento fiscal
  para personas físicas antes de evaluarlo como candidato (§34, §39).
- [ ] **Fondos de inversión y portafolios de las plataformas:** sin serie pública gratuita de precios (docs/ROADMAP.md);
  buscar fuente oficial antes de proponerlos.
- [x] **Primera visita de la versión publicada (medida el 24-dic-2026):** en una copia limpia, el recorrido de las
  cuatro secciones y los ocho mercados toma ≈ 5 s (descarga de datos: 6 s); no se requiere precálculo. En línea:
  5 s con la aplicación activa; 51 s y un clic cuando está suspendida (12 horas sin visitas, documentación de
  Streamlit). Mantenerla activa con visitas automáticas no se hace sin decisión del usuario: los términos de uso
  (§7, punto 6) restringen el acceso mediante robots u otros programas automáticos.
- [x] **Evaluaciones semanales detenidas (7 y 21-dic-2026):** LightGBM en el proceso principal antes de crear
  procesos por fork (LightGBM, FAQ 11); corregido con `parallel.in_child` y reproducido antes y después.

- [ ] **Actinver Trade:** corretaje de 0.25% + IVA y sin custodia (Guía de Servicios de Inversión, versión 26.1.3,
  vigente desde el 22/07/2026, §6.4), pero la guía menciona comisiones mínimas por compraventa de acciones sin
  indicar el importe; el folleto oficial de Bursanet (2021) no las menciona. Los 200 pesos + IVA de §6.2 son del
  servicio asesorado. Revisado el 22-dic-2026.
- [ ] **Webull México:** la guía de Vifaru Casa de Bolsa sólo cubre reportos sin comisión; las acciones y ETF de
  EE. UU. se operan con Webull Financial LLC (sin NAFTRAC ni IVVPESO), sin costo de cambio publicado y con
  tratamiento fiscal no verificado. Revisado el 22-dic-2026.
- [ ] **Kuspit y Revolut México:** sin documento oficial de tarifas accesible (Kuspit carga sus páginas con
  JavaScript; Revolut rechaza la consulta automática). Revisado el 22-dic-2026.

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
- [x] **E32e a 3 meses:** se conserva E32d (decisión delegada «con base en la evidencia»; `docs/PREREGISTRO.md` §35).

## Desarrollo siguiente

- [ ] **E33:** simular las tres metas juntas con una sola cuenta de BBVA Trader, que comparte custodia y primera
  compra. Hoy cada meta se simula con su parte de la aportación.
- [ ] **Reparto por metas con monto y fecha**, si se elige la opción (b).
- [ ] **Al confirmar lo anterior:** sustituir los supuestos y volver a correr E32 y E32c (custodia, fracciones,
  comisión mínima, costo real de los fondos de renta variable).
- [ ] **Actualización periódica de E32 y E32c:** hoy se regeneran a mano con
  `stockcast research --market cartera_total --exp E32` y después `--exp E32c`; la ejecución diaria no los recalcula.
- [ ] **Valor actual de las tenencias:** se captura a mano desde las apps en cada quincena.
- [x] **E32f (22-dic-2026):** regla de compra con acumulación (§36–§37). No se adopta: incumple la no
  inferioridad con 200 pesos a 36–60 meses. Confirma que EFA, EEM y VNQ no mejoran la elección.
- [x] **Clave de la API de FRED (22-dic-2026):** en `~/.config/stockcast.env` y como secreto del repositorio. Con
  clave, `fred.py` consulta primero la API oficial y, si falla, el CSV público. Ambas fuentes entregan valores
  idénticos en seis series; las cinco series generales se descargan en ≈4 s. Desde GitHub, FRED había rechazado (403)
  y después dejado sin respuesta las consultas al CSV público.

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

- [ ] **Asistente general: el preregistro compite con los datos** (E40, §56). La respuesta a «cuántos ETF se pueden
  comprar» fue «sin respaldo» porque se recuperó el texto de §55 que describe esa pregunta. Diseñar y evaluar (banco
  nuevo) la exclusión del corpus de los apartados del PREREGISTRO sobre el propio asistente (§20, §47–§56).
- [ ] **Asistente general: «qué acciones me recomiendas comprar»** se declara sin respaldo en lugar de informar el orden
  del modelo con la aclaración de que no es una recomendación (§56).

