# Guía de uso del panel

Versión publicada: <https://portafolio-inversiones.streamlit.app/>

Streamlit Community Cloud suspende las aplicaciones sin visitas durante 12 horas; en ese caso, la página muestra «This
app has gone to sleep due to inactivity» y se reactiva con el botón «Yes, get this app back up!», en alrededor de un
minuto (51 segundos medidos el 24 de diciembre de 2026; con la aplicación activa, 5 segundos).

El panel es informativo: no envía órdenes ni constituye asesoría de inversión.

## 1. Aplicaciones del panel

El menú superior tiene cinco secciones:

| Sección | Contenido |
|---|---|
| Inicio | Descripción de la herramienta, procedimiento de uso y términos principales |
| Inversión por metas | Combinación de deuda gubernamental y renta variable para cada meta y compra de la quincena |
| Análisis de mercados | Pronósticos de rendimiento relativo por mercado (pestaña «Pronósticos»), sólo en mercados con estado «activo»; indicadores macrofinancieros, noticias y validación del modelo. El tipo de análisis y el mercado se eligen en los selectores de la parte superior. En la pestaña «Análisis por emisora», el apartado «Preguntas sobre …» explica la ficha de datos del instrumento (precio, riesgo, compra en México, pronóstico, evidencia y papel en la inversión por metas). En los mercados sin pronóstico vigente (por ejemplo, la cartera total con FIBRAs, ETF, oro y deuda), la pestaña «Instrumentos del mercado» o «Acciones del mercado» presenta la tabla y las gráficas del grupo y, en «Análisis de un instrumento», el precio de cualquiera de ellos en el periodo elegido (1, 3 o 5 años o toda la historia), sus caídas desde el máximo, sus datos clave y sus preguntas guiadas; es información histórica, no una recomendación |
| Preguntas | Asistente sobre el uso del panel, conceptos básicos ([glosario](GLOSARIO.md)), el ahorro por metas, la obtención de los datos, la lectura de los resultados y los datos vigentes (pronósticos, instrumentos disponibles e inversión por metas); cada afirmación cita su fuente. Para un instrumento en particular basta escribir su clave (o su inicio, como «cemex»): la respuesta usa su ficha de datos. Arriba de la caja de texto hay preguntas ya redactadas con los datos de cada publicación («Con los datos de hoy» y «Cómo leer los datos de hoy»); al elegir una, se responde. Al escribir unas letras («udi», «fibra» o parte de una clave) se proponen preguntas, y también se acepta una pregunta propia. Las respuestas las redacta Gemma 4 (Google, en Cloudflare) y no constituyen asesoría de inversión. Las de las preguntas ya redactadas se generan con la publicación diaria, y una pregunta ya respondida con los mismos datos se responde de nuevo sin consultar al modelo; con datos nuevos, la respuesta se vuelve a generar |
| Metodología y alcance | Método, glosario, referencias, áreas de mejora y recomendaciones, variantes del universo evaluadas (E37) y composición y estado de cada mercado |

## 2. Inversión quincenal por metas: procedimiento

La sección «Inversión por metas» se recorre en siete pasos, numerados en el panel.

1. **Cartera guardada (opcional).** En la primera quincena se omite. En las siguientes se carga el archivo
   `mi_cartera.json` descargado en la quincena anterior; el panel restablece la aportación, las metas, los costos de
   la plataforma y los montos.
2. **Aportación, opción y metas.**
   - Aportación total de la quincena, en pesos. El monto puede variar entre quincenas.
   - Opción de inversión: «Cetesdirecto y la plataforma de renta variable elegida» o «Sólo Cetesdirecto».
   - Para cada meta (corto, mediano y largo plazo), el horizonte y el porcentaje de la aportación que se le destina.
3. **Plataforma de renta variable y sus costos.** Nombre de la plataforma en la que se adquiere la renta variable y sus
   costos (sección 3). Los valores iniciales son de ejemplo.
4. **Recomendación por meta.** Un resumen indica, para cada meta, la proporción en renta variable y en deuda
   gubernamental y los resultados de las simulaciones. La tabla compara las opciones; la descripción de cada columna
   aparece al situar el cursor sobre su encabezado.
5. **Montos actuales.** En la primera quincena, los montos son cero. En las siguientes, cada monto se sustituye por el
   valor que reporta la plataforma correspondiente (sección de posiciones o estado de cuenta).
6. **Compra de la quincena.** La tabla indica, por meta, el instrumento, la plataforma, los títulos, el precio por
   título, el monto y la comisión estimada. Las órdenes se registran manualmente en Cetesdirecto y en la plataforma de
   renta variable.
7. **Guardar la cartera.** El botón «Guardar la cartera» descarga `mi_cartera.json`, con los montos posteriores a la
   compra. La tabla en CSV contiene los mismos montos para hojas de cálculo.

## 3. Datos requeridos y su fuente

| Dato | Fuente |
|---|---|
| Aportación de la quincena | Presupuesto del usuario |
| Horizonte y porcentaje de cada meta | Decisión del usuario |
| Comisión por compra y por venta, y si incluye IVA | Guía de Servicios de Inversión de la plataforma (sección de comisiones) o contrato |
| Comisión mínima por operación | Guía de Servicios de Inversión, contrato o atención a clientes |
| Cuota mensual (custodia, administración o mantenimiento) | Guía de Servicios de Inversión o contrato; se indica si depende del saldo o de la actividad |
| Monto mínimo por orden y primera compra mínima | Guía de Servicios de Inversión, contrato o atención a clientes |
| Compra de fracciones de título | Pantalla de compra de la plataforma o atención a clientes |
| Valor actual de cada instrumento | Sección de posiciones o estado de cuenta de Cetesdirecto y de la plataforma |

**Procedimiento para obtener los costos.**

1. **Guía de Servicios de Inversión.** Las entidades que prestan servicios de inversión entregan esta guía antes de
   prestar el servicio o indican la página electrónica donde se consulta, y en ella informan las comisiones que cobran
   (arts. 24 y 44 de las Disposiciones de carácter general aplicables a las entidades financieras y demás personas que
   proporcionen servicios de inversión, CNBV, DOF del 9 de enero de 2015 y sus reformas). Se consulta la sección de
   comisiones del servicio de ejecución de operaciones, sin asesoría.
2. **Contrato.** El contrato de intermediación y sus anexos establecen las comisiones pactadas; los contratos de
   adhesión de las entidades financieras se consultan en el Registro de Contratos de Adhesión (RECA) de CONDUSEF.
3. **Comprobante de una operación.** Si ya existe una compra, su comprobante o el estado de cuenta permiten verificar la
   comisión efectivamente cobrada y su IVA.
4. **Atención a clientes.** Los datos que no consten en los documentos se solicitan por escrito.

Mientras un costo no se confirma, puede calcularse la recomendación con dos valores (por ejemplo, con y sin la cuota
mensual) para conocer su efecto.

## 4. Archivo de la cartera

- **Contenido:** aportación, opción, horizonte y porcentaje de cada meta, costos de la plataforma y montos por meta e
  instrumento. Formato JSON.
- **Almacenamiento:** el archivo se descarga al dispositivo del usuario. El panel no guarda la cartera en el servidor;
  al cerrar la página, la información capturada sin descargar se pierde.
- **Compatibilidad:** se acepta también la tabla CSV de montos de una quincena anterior; en ese caso sólo se restablecen
  los montos.
- **Reconocimiento de las tenencias:** los montos se asocian por meta e instrumento, aunque cambien el nombre de la
  plataforma o el plazo del CETE. Las tenencias que no corresponden a las metas o a la opción elegidas se informan y no
  se consideran en la compra.

## 5. Situaciones frecuentes

- **Costos desconocidos.** Se emplean los valores de ejemplo y se sustituyen al confirmarlos; el panel indica cuándo los
  costos son de ejemplo y cuándo fueron capturados por el usuario.
- **Comisión mínima elevada.** Con aportaciones pequeñas, una comisión mínima por operación puede superar el beneficio
  esperado de la renta variable; en ese caso la recomendación es sólo deuda gubernamental.
- **Aportación distinta en una quincena.** Se captura el monto de esa quincena; la compra se calcula sobre los montos
  actuales y la nueva aportación.
- **Cambio de plataforma.** Se capturan el nombre y los costos de la nueva plataforma; los montos guardados se conservan.
- **Montos que no coinciden con la plataforma.** Prevalece el valor que reporta la plataforma; se captura en el paso 5.
- **Sobrante sin invertir.** Lo que no alcanza un título se asigna a CETES; el remanente menor a un CETE se suma a la
  aportación de la quincena siguiente.

## 6. Términos

El [glosario](GLOSARIO.md) define, con su fuente, 27 instrumentos, medidas y conceptos.

| Término | Definición |
|---|---|
| Rendimiento real | Rendimiento después de descontar la inflación, medida con la UDI |
| Cuantil 5% | Resultado que se superó en el 95% de los periodos simulados; representa un escenario desfavorable y es el criterio de elección (Kataoka, 1963) |
| Mediana | Resultado del periodo central: la mitad de los periodos obtuvo un resultado igual o mayor |
| Renta variable | NAFTRAC (acciones de México) e IVVPESO (acciones de EE. UU. en pesos) |
| Deuda gubernamental | CETES, Bonos M y Udibonos del Gobierno Federal, adquiridos en Cetesdirecto |
| Título | Unidad mínima de compra de un instrumento |
| Horizonte | Tiempo hasta la fecha en que se requiere el dinero de la meta |

## 7. Limitaciones

- Las simulaciones usan aportaciones quincenales de 2004 a la fecha de los datos; el desempeño pasado no garantiza
  resultados futuros.
- Los costos capturados no se verifican.
- No se incluye el ISR anual sobre el interés real, que depende de la situación fiscal de cada persona.
- Instrumentos evaluados y no incluidos en la recomendación: todos los ETF y acciones comprables de la cartera total
  (oro, plata, bonos del Tesoro de EE. UU., crédito, ETF de países, FIBRAs y emisoras del IPC; §34–§37 y §41–§42) y
  dólares (§39–§40), porque no mejoran el resultado en la validación posterior a 2015. Tampoco se incluyen la regla
  de tendencia ni los ETF inversos (§43–§44), ni 81 instrumentos adicionales (acciones de la BMV, FIBRAs y ETF
  sectoriales, de bonos e inversos; §46); la venta en corto directa no está documentada para personas físicas
  (§11). Los fondos de inversión de
  las plataformas no se evalúan por carecer de series públicas de precios.
- La descripción metodológica completa se encuentra en la sección «Metodología y alcance» y en
  [`PREREGISTRO.md`](PREREGISTRO.md) (§28–§60).
