# Listas de espera sanitarias en Cataluña

[etl.py](etl.py) reúne los lectores CSV, Excel y XML, las conciliaciones y la carga del esquema `dw`. Cada fila de detalle corresponde a una prestación en un centro y un mes. Las descargas conservan sus rutas relativas en [data/raw_descargas/](data/raw_descargas/README.md).

## Preparar el entorno

Se ha utilizado Python 3.14.4. Desde la raíz del repositorio, prepara un entorno en `code/.venv`.

**macOS**

```bash
cd code
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-macos.txt
.venv/bin/python -m pip check
```

**Windows (PowerShell)**

```powershell
cd code
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
```

## Ejecutar los notebooks

Abre JupyterLab desde `code/notebooks/` con el intérprete de `code/.venv`. En macOS puedes hacerlo con `../.venv/bin/python -m jupyter lab`. En Windows utiliza `..\.venv\Scripts\python.exe -m jupyter lab`.

| Notebook | Resultado |
|---|---|
| [01 · Preparación CSV](notebooks/01_preparacion_csv.ipynb) | Lee la cabecera de cada archivo y contrasta el detalle con los totales publicados. |
| [02 · Preparación Excel y XML](notebooks/02_preparacion_xml_excel.ipynb) | Interpreta las hojas históricas y separa filas de detalle y subtotales. |
| [03 · Análisis exploratorio](notebooks/03_analisis_exploratorio.ipynb) | Armoniza las tres fuentes, guarda la [serie unificada](data/procesados/serie_unificada.csv.gz) y genera las figuras en `data/figuras/`. |
| [04 · Carga del almacén](notebooks/04_carga_dw.ipynb) | Ejecuta y comprueba la carga del esquema `dw` por etapas. |
| [05 · Niveles de alerta](notebooks/05_niveles_alerta.ipynb) | Clasifica las alertas por gravedad y comprueba la cobertura de la actividad. Requiere el esquema `dw` cargado. |
| [06 · Grupos y utilidad de las alertas](notebooks/06_grupos_y_utilidad_alertas.ipynb) | Compara los grupos por pacientes pendientes y por actividad, y separa las alertas propias de las generalizadas. Requiere el esquema `dw` cargado. |

Los CSV preparados utilizan UTF-8 y punto y coma. La serie unificada utiliza gzip y se lee directamente con `pandas.read_csv(ruta, sep=";")`.

## Reconstruir el almacén

Utiliza una base PostgreSQL dedicada al proyecto y un usuario con permisos para crear esquemas. Copia [.env.example](.env.example) a `.env` dentro de `code/` y completa los datos de conexión. La reconstrucción sustituye el esquema `dw` de esa base. Los archivos de origen se leen desde el disco.

Desde `code/`, ejecuta `.venv/bin/python etl.py` en macOS o `.\.venv\Scripts\python.exe etl.py` en Windows. Los tres lectores preparan las exportaciones, se genera el manifiesto y se comprueban las huellas antes de la carga. Los scripts de [sql/](sql/) definen las tablas y las vistas de indicadores.

## Abrir el libro en Tableau

Abre el [libro principal](<tableau/TFG - Business Intelligence para el análisis de la presión asistencial en Cataluña.twb>) en Tableau Desktop. El libro utiliza la [extracción local](data/tableau_datos/dw_tfg_listas_espera.hyper) de la vista PostgreSQL `dw.v_dashboard`. La [guía de Tableau](tableau/guia_dashboard_tableau.md) explica cómo actualizar la extracción y comprobar los indicadores.
