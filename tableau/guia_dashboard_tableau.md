# Dashboard en Tableau: guía de construcción

Abre el [libro principal](<TFG - Business Intelligence para el análisis de la presión asistencial en Cataluña.twb>) en Tableau Desktop para explorar los indicadores con la extracción incluida. Para actualizar los datos desde la vista `dw.v_dashboard` o construir las hojas en Tableau Desktop Free Edition 2026.3, sigue los pasos de esta guía.

## 0. Conectar Tableau a PostgreSQL

1. PostgreSQL debe estar en marcha. Abre Postgres.app o comprueba en una terminal:
   `/Applications/Postgres.app/Contents/Versions/17/bin/pg_isready -h localhost`
2. Abre `tableau/dw_tfg_listas_espera.tds` con doble clic. Tableau pide la contraseña de `tfg_etl`, que está en `.env` (`PGPASSWORD`).
3. La fuente ya trae la vista `v_dashboard` y seis campos calculados: espera ponderada, series evaluables, series en alerta, % series en alerta, estado de la serie y último mes.
4. En la pestaña Fuente de datos cambia la conexión a **Extracción** (arriba a la derecha). Cada consulta directa a la vista tarda unos 3 s. La extracción guarda una copia local de las 481.482 filas y se rehace con Datos > Actualizar.

Qué representa cada fila: una prestación (`specialty`) en un centro (`center`) y un mes (`month_id`). Es el grano de la tabla de hechos.

## 1. Reglas que no se pueden saltar

- `patients` es un recuento a fin de mes. Se suma entre centros o prestaciones de un mismo mes, **nunca entre meses**. En una hoja con varios meses, `month_id` tiene que estar en filas, columnas o filtro.
- La espera **no se promedia**. Usa siempre `Espera media ponderada (días)`, que divide la suma de días-paciente entre la suma de pacientes (RF07).
- En 2019-06 y 2023-12 faltan los datos de consultas externas, y en 2025-08 y 2025-09 faltan los de pruebas diagnósticas (comprobado en `dw.v_dashboard` el 09/12/2026). Con «todas las listas», el total de esos meses es parcial. Anótalo en el gráfico o filtra por lista.
- 2018-05 no se publicó.

## 2. Hojas

Pon `month_id` como **Mes continuo** (clic derecho > Mes, la opción con año) en las hojas de evolución.

| Hoja | Columnas | Filas | Marcas y detalle |
|---|---|---|---|
| 1. Evolución | `month_id` (mes) | `SUM(patients)` y `Espera media ponderada` | Eje doble: barras para pacientes, línea para espera. Clic derecho en el eje derecho > No sincronizar |
| 2. Alertas | `month_id` (mes) | `% series en alerta` | Línea. Formato porcentaje con un decimal. Añade `Series evaluables` a la descripción emergente |
| 5. Señales | — | Nivel, días más en 3 meses, `center`, `specialty`, `list_name` y ámbito | Tabla de texto con `avg_wait_days`, `patients`, `position_vs_group_days` y `wait_change_pct`. Ordenada por nivel, de crítico a bajo. Filtros: `is_alert` = Verdadero y `Es el último mes` = Verdadero |
| 6. Espera por lista | `Espera media ponderada` | `list_name` | Barras con la espera del cierre elegido |
| 7. Dónde se espera más | `Espera media ponderada` | `specialty` (o `center` si hay una prestación elegida) | Barras horizontales ordenadas de mayor a menor. Filtro `Es el último mes`. Filtro sobre `SUM(patients)` ≥ 20. Para el top 15, filtro `specialty` > Superior > Por campo, 15 por `Espera media ponderada` |
| 8. Calendario de alertas | `MONTH(month_id)` (discreto) | `YEAR(month_id)` (discreto) | Tabla de resaltado: marca Cuadrado, color y texto `% series en alerta`. Paleta roja secuencial con el final fijado en 0,12 |
| 9. Volumen y espera | `SUM(patients)` | `Espera media ponderada` | Dispersión: `center` en detalle, color `volume_group_name`. Eje X logarítmico (Editar eje > Logarítmica). Filtro `Es el último mes` |
| 13. Espera y plazo garantizado | Espera media | Centro e intervención | Barras con las diez series más cerca de su plazo o por encima. La línea roja marca `guaranteed_deadline_days` |

El panel «Detalle por centro» utiliza sus propias hojas:

| Hoja | Qué muestra |
|---|---|
| D1 a D6 | Los seis KPIs de la selección, uno por tarjeta |
| D7 Evolución | Pacientes en barras y espera en línea. Los meses en alerta aparecen en rojo y con ▲, y el plazo garantizado, si existe, como línea discontinua |
| D8 Actividad | Actividad mensual de la selección |
| D9 Prestaciones del centro | Prestaciones ordenadas por espera. La elegida va en azul. Las que están en alerta van en rojo y añaden «alerta» en el rótulo, también cuando son la elegida |
| D10 Centros comparables | Centros con la misma prestación y el mismo mes. Con un centro elegido, solo los de su grupo de volumen. `Actividad relativa` divide la actividad de cada centro entre la del elegido |

Las hojas T1 a T4 son los titulares, que cambian con los filtros. K1, K2, K3, K5 y K8 son las tarjetas de «Visión general». Las hojas 9 y 10 no están en ningún panel y se consultan en su pestaña.

Los seis KPIs (apartado 5.4 de la PEC2):

1. Pacientes pendientes: `SUM(patients)`.
2. Espera media ponderada: el campo calculado.
3. Actividad mensual: `SUM(monthly_activity)`.
4. Variación mensual de la espera: `MEDIAN(wait_change_pct)` sobre las filas evaluables. Para una sola serie es su valor.
5. % series en alerta: el campo calculado.
6. Posición en su grupo: `position_vs_group_days` de la serie elegida. Sin un centro y una prestación elegidos, la tarjeta queda con un guion.

## 3. Dashboard

El libro tiene cinco paneles, con botones en la parte superior para pasar de uno a otro.

| Panel | Pregunta que responde | Selectores |
|---|---|---|
| 1. Visión general | ¿Cómo evoluciona la presión asistencial en Cataluña? | Cierre, lista, región y mes |
| 2. Dónde está la presión | ¿Qué prestaciones esperan más y cuáles se acercan a su plazo? | Cierre, lista, región y centro |
| 3. Señales de alerta | ¿Qué conviene revisar primero? | Cierre, lista, región, centro y prestación |
| 4. Detalle por centro | ¿Qué ocurre en este centro y con quién se puede comparar? | Centro, prestación, cierre y periodo |
| 5. Método | ¿Cómo se leen las alertas y las comparaciones? | Ninguno |

**Parámetros.** `Cierre` fija el mes de las tarjetas, los titulares, los rankings y las alertas. `Centro`, `Prestación` y `Periodo` controlan el panel 4.

**Acciones.** Al pulsar una alerta del panel 3 o una barra de las hojas 7 y 13 del panel 2, dos acciones de parámetro guardan el centro y la prestación, y una acción de navegación abre el panel 4. En ese panel, pulsar una prestación o un centro comparable cambia la selección.

**Ejemplo.** Elige el cierre de abril de 2026 en el panel 3 y pulsa la fila del Hospital Residència Sant Camil, Tomografia computada (TC). El detalle debe mostrar 808 pacientes, 46 días de espera, una actividad de 999 y una alerta de nivel medio.

**Al cargar un mes nuevo.** Actualiza la extracción y vuelve a abrir el libro. `Cierre` carga la lista de meses desde `month_id` y se sitúa en el último, que calcula el campo `Último mes con datos`. Las listas de `Centro` y `Prestación` son fijas, porque incluyen las opciones «Todos los centros» y «Todas las prestaciones», que no están en los datos. Si aparece un centro o una prestación con un nombre nuevo, añádelo a mano en su parámetro.

## 4. Comprobación

Con los filtros en «(Todo)» y el cierre de septiembre de 2026, deben salir estas cifras (comprobadas en SQL el 06/12/2026, salvo las alertas críticas, comprobadas en el libro el 30/12/2026):

| Cifra | Valor |
|---|---|
| Pacientes pendientes | 898.315 |
| Espera media ponderada | 124,6 días |
| Series evaluables | 2.644 |
| Series en alerta | 68 (2,6 %) |
| Mediana de la variación evaluable | 0,0 % |
| Alertas críticas | 7 |
| Pico de alertas | 2020-05, 41,7 % (1.038 de 2.487) |

## 5. Limitaciones de la Free Edition

Según la [comparativa oficial de ediciones](https://help.tableau.com/current/pro/desktop/en-us/desktop_comparison.htm), la Free Edition conecta con PostgreSQL, pero no publica en Tableau Public, Cloud ni Server, y no permite compartir libros empaquetados. Para la memoria y el vídeo bastan las capturas y la grabación de pantalla. Si hay que entregar el libro al tutor, conviene la licencia académica de Tableau [VERIFICAR condiciones].

## 6. Ilustración 23 de la memoria

Abre la pestaña **Ilustración 23 - Ecografías de Sant Pau** del libro principal. Las hojas **11. Sant Pau - Ecografía abdominal** y **12. Sant Pau - Ecografía ginecológica** permiten inspeccionar las marcas por mes. Las dos utilizan la extracción local de `dw.v_dashboard`.

En la ecografía abdominal, compara las variaciones de marzo, abril y mayo de 2026 con el umbral estricto del 10 %. En la ecografía ginecológica, compara los 30 pacientes pendientes de junio y los 19 de julio con el mínimo de 20. Mayo aporta una serie al denominador de ese mes. Julio queda fuera del denominador del suyo. El origen son los [CSV de pruebas diagnósticas](../data/raw_descargas/pruebas_diagnosticas/) de febrero a julio de 2026, las filas 107 de los ficheros (2) a (5) y las filas 157 de los ficheros (6) y (7).

Para obtener la ilustración, activa la pestaña del dashboard y elige **Dashboard > Exportar imagen** en Tableau Desktop.
