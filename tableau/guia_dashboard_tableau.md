# Dashboard en Tableau: guía de construcción

Abre el [libro principal](<TFG - Business Intelligence para el análisis de la presión asistencial en Cataluña.twb>) en Tableau Desktop para explorar los indicadores con la extracción incluida. Para actualizar los datos desde la vista `dw.v_dashboard` o construir las hojas en Tableau Desktop Free Edition 2026.3, sigue los pasos de esta guía.

## 0. Conectar Tableau a PostgreSQL

1. PostgreSQL debe estar en marcha. Abre Postgres.app o comprueba en una terminal:
   `/Applications/Postgres.app/Contents/Versions/17/bin/pg_isready -h localhost`
2. Abre `code/tableau/dw_tfg_listas_espera.tds` con doble clic. Tableau pide la contraseña de `tfg_etl`, que está en `code/.env` (`PGPASSWORD`).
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
| 3. Actividad | `month_id` (mes) | `SUM(monthly_activity)` | Barras |
| 4. Posición en grupo | `position_vs_group_days` | `center` | Barras horizontales. Color: `volume_group_name`. Filtro `Es el último mes` = Verdadero. Ordena por la posición |
| 5. Señales | — | Nivel, días más en 3 meses, `center`, `specialty`, `list_name` y ámbito | Tabla de texto con `avg_wait_days`, `patients`, `position_vs_group_days` y `wait_change_pct`. Ordenada por nivel, de crítico a bajo. Filtros: `is_alert` = Verdadero y `Es el último mes` = Verdadero |
| 6. KPIs | — | — | Seis hojas pequeñas de texto, una por KPI, con filtro `Es el último mes` = Verdadero |

| 7. Dónde se espera más | `Espera media ponderada` | `specialty` (o `center` si hay una prestación elegida) | Barras horizontales ordenadas de mayor a menor. Filtro `Es el último mes`. Filtro sobre `SUM(patients)` ≥ 20. Para el top 15, filtro `specialty` > Superior > Por campo, 15 por `Espera media ponderada` |
| 8. Calendario de alertas | `MONTH(month_id)` (discreto) | `YEAR(month_id)` (discreto) | Tabla de resaltado: marca Cuadrado, color y texto `% series en alerta`. Paleta roja secuencial con el final fijado en 0,12 |
| 9. Volumen y espera | `SUM(patients)` | `Espera media ponderada` | Dispersión: `center` en detalle, color `volume_group_name`. Eje X logarítmico (Editar eje > Logarítmica). Filtro `Es el último mes` |
| 13. Espera y plazo garantizado | Espera media | Centro e intervención | Barras con las diez series más cerca de su plazo o por encima. La línea roja marca `guaranteed_deadline_days` |

KPI adicional cuando se elige un centro: la prestación con más espera. Es la primera barra de la hoja 7. En una hoja de texto se obtiene con `specialty` en texto, orden descendente por `Espera media ponderada` y filtro superior 1.

Los seis KPIs (apartado 5.4 de la PEC2):

1. Pacientes pendientes: `SUM(patients)`.
2. Espera media ponderada: el campo calculado.
3. Actividad mensual: `SUM(monthly_activity)`.
4. Variación mensual de la espera: `MEDIAN(wait_change_pct)` sobre las filas evaluables. Para una sola serie es su valor.
5. % series en alerta: el campo calculado.
6. Posición en su grupo: `position_vs_group_days` de la serie elegida. Sin serie elegida, `MEDIAN(position_vs_group_days)` con el filtro `is_alert` = Verdadero.

## 3. Dashboard

1. Nuevo dashboard, tamaño **Automático**.
2. Arriba, los KPIs en una fila horizontal. Debajo, Evolución a todo el ancho. Luego, por parejas: Dónde se espera más y Calendario, Alertas y Actividad, Posición en grupo y Volumen y espera. Al final, la tabla de Señales.
3. Filtros: `list_name`, `published_region`, `specialty`, `center` y un rango de `month_id`. En cada filtro, menú > Aplicar a hojas de cálculo > **Todas las que usan esta fuente de datos**. En `specialty` y `center` marca **Solo valores relevantes**.
4. En Dashboard > Acciones > Añadir acción > Filtrar, elige Señales como hoja de origen. Configura la acción para que, al seleccionar una fila, filtre las demás hojas por `specialty` y `center`.
5. Añade un objeto Texto para la nota metodológica de RF10. Empieza con la frase **«Las señales son propuestas de revisión, no recomendaciones clínicas»**.

## 4. Comprobación

Con los filtros vacíos y el último mes, 2026-09, deben salir estas cifras (comprobadas en SQL el 06/12/2026):

| Cifra | Valor |
|---|---|
| Pacientes pendientes | 898.315 |
| Espera media ponderada | 124,6 días |
| Series evaluables | 2.644 |
| Series en alerta | 68 (2,6 %) |
| Mediana de la variación evaluable | 0,0 % |
| Mediana de la posición de las series en alerta | +19 días |
| Pico de alertas | 2020-05, 41,7 % (1.038 de 2.487) |

## 5. Limitaciones de la Free Edition

Según la [comparativa oficial de ediciones](https://help.tableau.com/current/pro/desktop/en-us/desktop_comparison.htm), la Free Edition conecta con PostgreSQL, pero no publica en Tableau Public, Cloud ni Server, y no permite compartir libros empaquetados. Para la memoria y el vídeo bastan las capturas y la grabación de pantalla. Si hay que entregar el libro al tutor, conviene la licencia académica de Tableau [VERIFICAR condiciones].

## 6. Ilustración 23 de la memoria

Abre la pestaña **Ilustración 23 - Ecografías de Sant Pau** del libro principal. Las hojas **11. Sant Pau - Ecografía abdominal** y **12. Sant Pau - Ecografía ginecológica** permiten inspeccionar las marcas por mes. Las dos utilizan la extracción local de `dw.v_dashboard`.

En la ecografía abdominal, compara las variaciones de marzo, abril y mayo de 2026 con el umbral estricto del 10 %. En la ecografía ginecológica, compara los 30 pacientes pendientes de junio y los 19 de julio con el mínimo de 20. Mayo aporta una serie al denominador de ese mes. Julio queda fuera del denominador del suyo. El origen son los [CSV de pruebas diagnósticas](../data/raw_descargas/pruebas_diagnosticas/) de febrero a julio de 2026, las filas 107 de los ficheros (2) a (5) y las filas 157 de los ficheros (6) y (7).

Para obtener la ilustración, activa la pestaña del dashboard y elige **Dashboard > Exportar imagen** en Tableau Desktop.
