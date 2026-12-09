# Descargas RAW y trazabilidad

Esta carpeta conserva el contenido de las descargas locales del CatSalut. La catalogación obtiene periodo, lista, grupo y alcance del contenido y mantiene el vínculo con cada fichero.

## Criterio de nombres vigente

Los CSV del formulario se nombran `llistesEspera (N).csv`, donde N representa el mes leído en la cabecera, de 1 a 12. El año se conserva en los metadatos. Las carpetas separan las listas y los cuatro grupos quirúrgicos.

El contador que asignó el navegador al descargar no debe confundirse con esta convención mensual. Si un mismo mes corresponde a años distintos, se separarán por año para conservar ambos archivos.

Los históricos conservan sus nombres de la organización local actual. Su periodo y lista deben verificarse en el contenido antes de normalizarlos o incorporarlos al análisis.

## Conservación

1. Conserva los bytes de los RAW. Las correcciones y nuevas descargas se registran de forma independiente.
2. Antes de renombrar, registra ruta, nombre recibido cuando esté acreditado y SHA-256. Verifica el hash después.
3. Investiga duplicados y su procedencia antes de excluirlos del análisis.
4. Guarda catálogos, datos preparados y controles fuera de RAW.
5. Conserva la referencia a la ruta de origen en los derivados.
6. Registra fechas de descarga y publicación solo cuando exista evidencia. Los tiempos del sistema de archivos no acreditan una descarga.
7. Git debe conservar los bytes de estas descargas sin normalizar sus saltos de línea. La regla está en `.gitattributes` de la raíz.

## Catálogo y manifiesto

El catálogo CSV actual se genera desde [el notebook CSV](../../notebooks/01_preparacion_csv.ipynb) y se guarda en [code/data/procesados_csv](../procesados_csv/README.md).

Ese catálogo cubre los metadatos utilizados en la preparación de los CSV. El manifiesto de ingesta de todos los formatos se generó el 02/12/2026 en `code/data/manifiesto/manifiesto_raw.csv` (ruta, formato, lista, tamaño, SHA-256 y periodo, sin fecha de descarga por falta de evidencia). Deberá identificar fichero, ruta, nombre recibido cuando esté documentado, lista, grupo, periodo leído, formato, filtros, tamaño, SHA-256 y fuentes o fechas acreditadas.

## Cobertura de los históricos e incidencias de descarga

Revisión del 04/11/2026. El periodo se ha leído en el contenido de cada archivo (celdas de fecha de los XML y columna de mes de los Excel), no en el nombre. Hay 103 Excel y 205 XML. Cálculo propio sobre `code/data/procesados_excel/detalle_excel.csv` y sobre las fechas de los XML.

**Cobertura.** Las tres listas tienen mensual de 2017-06 a 2026-09 (Excel 2017-2018, XML 2018-2024, Excel 2024-2025 y CSV de 2025-10 a 2026-09), salvo los meses de la tabla siguiente. Antes de 2017-06 solo existen los cortes semestrales de 2016-06 y 2016-12. No es un hueco de descarga: la fuente no publicaba otros meses. La confirmación procede de la comprobación manual del usuario en el portal.

| Mes | Lista | Situación | Evidencia |
|---|---|---|---|
| 2018-05 | las tres | No disponible en origen | Comprobación manual del usuario en el portal (04/11/2026) |
| 2019-06 | consultas externas | No disponible en origen. El enlace entrega el archivo de 2019-07 | Lo descargado contiene solo 2019-07 y es idéntico por SHA-256 a `externes-2019-07.xml` |
| 2023-12 | consultas externas | No disponible en origen. El enlace entrega el archivo de 2023-11 | Lo descargado contiene solo 2023-11 y es idéntico por SHA-256 a `externes-2023-11.xml` |
| 2025-08 | pruebas diagnósticas | No disponible en origen | Comprobación manual del usuario (04/11/2026) |
| 2025-09 | pruebas diagnósticas | No disponible en origen. El enlace de pruebas entrega el archivo de consultas externas de 2025-09 | `externes-2025-09.xlsx` descargado desde pruebas es idéntico por SHA-256 (`d2d84ebe…45fafe`) al de consultas, y su hoja es `0301_Dades per web_Consultes ex` con la columna `Especialitat` (comprobado el 06/11/2026). Prueba lo que entrega el enlace, no que el CatSalut no publique ese mes por otra vía |

Las pruebas diagnósticas tienen por tanto un hueco entre el Excel de 2025-07 y el CSV de 2025-10. En los últimos 12 meses (2025-10 a 2026-09) hay 12 CSV por cada una de las seis series, sin huecos.

**Incidencias y decisiones.**

- **Dos XML en la carpeta equivocada.** `diagnostiques-2023-11.xml` (contenido: pruebas) estaba en `intervenciones_quirurgicas` y `quirurgiques-2023-11.xml` (contenido: quirúrgicas) en `pruebas_diagnosticas`. Se movieron con `git mv` a la carpeta de su contenido. El SHA-256 se verificó antes y después: `382104c7…e892` y `fa257d07…f998`.
- **Copias idénticas conservadas.** `consultas_externas/.../externes-2025-07 (1).xlsx` duplica a `externes-2025-07.xlsx`. `pruebas_diagnosticas/.../externes-2025-09.xlsx` duplica al de consultas. Se conservan los bytes y el notebook 02 las trata como duplicados.
- **Descargas añadidas el 04/11/2026.** 12 XML de pruebas de 2021, `diagnostiques-2022-06.xml`, `quirurgiques-2018-10.xml` y `quirurgiques-2021-09.xml`. Las cuatro descargas repetidas de `Descargas` (`externes-2023-11.xml`, `externes-2019-07.xml`, `externes-2025-09.xlsx` y `diagnostiques-2022-06.xml`) se compararon por SHA-256. Solo la última era nueva.
- **Cuando se pide un mes inexistente, el portal puede devolver otro.** Hay que comprobar siempre el mes dentro del archivo antes de guardarlo con ese nombre.

## Continuación

Después de incorporar o reorganizar descargas, vuelve a ejecutar el inventario y los metadatos. Selecciona archivos por ruta o metadatos, ya que los índices de las filas pueden cambiar.

Los notebooks de preparación documentan los controles de los tres formatos. Las nuevas descargas de CatSalut se incorporan manualmente.
