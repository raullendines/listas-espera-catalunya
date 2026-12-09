# XML preparados y controles

Estas exportaciones se generan desde [02_preparacion_xml_excel.ipynb](../../notebooks/02_preparacion_xml_excel.ipynb), celda `xml-guardar`. Son derivados de los 205 XML de `code/data/raw_descargas/`, con codificación UTF-8 y separador punto y coma. Cubren de 2018-08 a 2024-04.

## Archivos y significado

| Archivo | Contenido |
|---|---|
| [detalle_xml.csv](detalle_xml.csv) | Una fila por centro, tipo de intervención y mes. 298.324 filas. |
| [controles_xml.csv](controles_xml.csv) | Totales publicados, separados del detalle. `tipo_fila` indica el nivel. 69.283 filas. |
| [conciliacion_xml.csv](conciliacion_xml.csv) | Suma del detalle frente al total publicado, por nivel, para pacientes y actividad. |
| [catalogo_xml.csv](catalogo_xml.csv) | Un archivo por fila, con estado, motivo y SHA-256. |

## Particularidades que deben conservarse

- Son hojas de Excel guardadas como XML (SpreadsheetML), con la misma estructura que los Excel de 2017 a 2025. Se leen con las mismas funciones del notebook.
- Hay 69 meses en quirúrgicas y en pruebas diagnósticas y 67 en consultas externas. Faltan consultas de 2019-06 y 2023-12 porque el portal entrega el archivo del mes contiguo. Detalle en [el README de RAW](../raw_descargas/README.md).
- Hay 4 incidencias de conciliación, todas en `quirurgiques-2020-04.xml` (el total de garantits de pacientes, 6.226, es igual al total del último tipo, «Pròtesi de genoll», y la suma real es 32.761. Probable repetición del último valor en la celda del total, sin confirmación de la fuente [VERIFICAR]) y `quirurgiques-2020-07.xml` (no publica los totales de tres agrupaciones, sin valores contradictorios).
- `agrupacion` solo existe en intervenciones quirúrgicas. En las otras dos listas está vacía.
- Los marcadores `--` son valores ausentes en pacientes y actividad. Su significado está pendiente [VERIFICAR]. No se han imputado ceros.
- `actividad_acumulada` se interpreta como en los Excel: cifra acumulada desde enero, definida por la fuente como acumulada desde el 1 de enero (CatSalut, «Com es calculen?», comprobada el 27/10/2026).
- Los nombres de región, centro, agrupación y tipo no están armonizados entre épocas.

`archivo_origen` se interpreta desde `code/data/raw_descargas/`. Los datos preparados no sustituyen a los RAW.
