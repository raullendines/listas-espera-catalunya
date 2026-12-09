# Excel preparados y controles

Estas exportaciones se generan desde [02_preparacion_xml_excel.ipynb](../../notebooks/02_preparacion_xml_excel.ipynb), celda `excel-guardar`. Son derivados de los Excel de `code/data/raw_descargas/`, con codificación UTF-8 y separador punto y coma.

## Archivos y significado

| Archivo | Contenido |
|---|---|
| [detalle_excel.csv](detalle_excel.csv) | Una fila por centro, tipo de intervención y mes. 129.989 filas, de 2017-06 a 2025-09. |
| [controles_excel.csv](controles_excel.csv) | Totales publicados, separados del detalle. `tipo_fila` indica el nivel. 31.715 filas. |
| [conciliacion_excel.csv](conciliacion_excel.csv) | Suma del detalle frente al total publicado, por nivel, para pacientes y actividad. |
| [catalogo_excel.csv](catalogo_excel.csv) | Un archivo por fila, con estado `leido`, `duplicado` o `no_leido`, motivo y SHA-256. |

## Particularidades que deben conservarse

- Cubren 90 Excel de 2017 a 2025, de los que se leen 88. Hay 2 copias idénticas por SHA-256 que no se leen dos veces. Los 13 Excel de 2016 están en RAW pero no se usan: se publican cada seis meses con otra estructura y la serie empieza en 2017-06 (decisión del 11/11/2026).
- `agrupacion` solo existe en intervenciones quirúrgicas. En las otras dos listas está vacía.
- `actividad_acumulada` crece dentro de cada año y baja en enero en los totales generales. Es coherente con una cifra acumulada desde enero. La fuente la define como acumulada desde el 1 de enero (CatSalut, «Com es calculen?», comprobada el 27/10/2026).
- `etiqueta_actividad` conserva el nombre original (`Baixes per ... realitzada` o `... realitzades`). Que midan lo mismo está sin comprobar [VERIFICAR].
- No hay incidencias de conciliación en los Excel de 2017 a 2025. Tampoco hay columnas `espera_atendidos_dias` ni `nota_origen`, que solo existían en 2016.
- Los marcadores `--` son valores ausentes en las métricas (`pacientes` o `actividad_acumulada`). Su significado está pendiente [VERIFICAR]. No se han imputado ceros.
- En la conciliación, una diferencia cero con valores desconocidos figura como `cobertura_incompleta` y no confirma el valor ausente.
- Los nombres de región, centro, agrupación y tipo no están armonizados entre épocas.

`archivo_origen` se interpreta desde `code/data/raw_descargas/`. Los datos preparados no sustituyen a los RAW. Las reglas de conservación están en [su README](../raw_descargas/README.md).
