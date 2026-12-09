# CSV preparados y controles

Estas exportaciones se generan desde [01_preparacion_csv.ipynb](../../notebooks/01_preparacion_csv.ipynb), celda `guardar-resultados-csv`. Son derivados de las descargas locales, con codificación UTF-8 y separador punto y coma.

## Archivos y significado

| Archivo | Contenido |
|---|---|
| [detalle_csv.csv](detalle_csv.csv) | Detalle por centro y prestación. Añade mes de corte, lista, grupo cuando aplique y ruta relativa de origen. |
| [catalogo_csv.csv](catalogo_csv.csv) | Metadatos de un archivo por fila. Es un catálogo de los CSV, no el manifiesto completo de ingesta de todos los formatos. |
| [conciliacion_totales.csv](conciliacion_totales.csv) | Compara los recuentos publicados y calculados por archivo y prestación. Incluye correspondencia y diferencias. |
| [totales_generales_pruebas.csv](totales_generales_pruebas.csv) | Totales de todas las pruebas de cada archivo de pruebas diagnósticas, separados de sus subtotales. |

El [notebook de preparación CSV](../../notebooks/01_preparacion_csv.ipynb) contiene los recuentos y las comprobaciones de cada exportación.

## Particularidades que deben conservarse

- La actividad está acumulada desde enero en los CSV de origen. `actividad_acumulada` reúne las etiquetas de visitas, pruebas e intervenciones. La columna `lista` conserva qué actividad representa cada fila.
- `espera_media_dias` expresa el tiempo medio de espera de los pacientes pendientes. Las comparaciones deben conservar lista y prestación.
- `grupo_intervencion` está vacío en consultas externas y pruebas diagnósticas porque el metadato viene así en sus RAW. Se documenta como no aplicable en esas dos listas.
- En los 12 CSV de pruebas revisados, el total general conserva la etiqueta de la última prestación, `Gammagrafia`. El notebook comprueba que equivale a la suma de los subtotales antes de separarlo.
- El auxiliar `totales_generales_pruebas.csv` conserva esa etiqueta original. No representa exclusivamente gammagrafías. Aclarar el nombre de esa columna y el nivel del total en una futura revisión de la exportación sigue pendiente.
- El orden de los archivos puede ser `1, 10, 11, 12, 2...`. Para análisis temporal utiliza `mes_corte` y orden cronológico.

## Lectura y procedencia

Ejemplo de lectura con pandas:

```python
pd.read_csv(ruta_csv, sep=";", encoding="utf-8", keep_default_na=False)
```

`keep_default_na=False` permite conservar las cadenas vacías de los metadatos cuando se necesite distinguirlas explícitamente. Comprueba los tipos antes de analizar.

Los separadores internos de los nombres, como la coma en `Cataractes,pròtesi...`, forman parte de un campo. Configura el visor para leer `;` como delimitador.

`ruta_relativa` se interpreta desde `code/data/raw_descargas/`. Los datos preparados no sustituyen a los RAW. Las reglas de conservación y las limitaciones de la trazabilidad están en [su README](../raw_descargas/README.md).
