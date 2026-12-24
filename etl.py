import hashlib
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

import pandas as pd
import psycopg
from dotenv import load_dotenv

# Constantes del ETL

# Rutas y formatos de origen
CODIGO = Path(__file__).resolve().parent
DATOS = CODIGO / "data"
RAW = DATOS / "raw_descargas"
RUTA_MANIFIESTO = DATOS / "manifiesto" / "manifiesto_raw.csv"
RUTA_EQUIVALENCIAS = DATOS / "procesados" / "equivalencias_centros.csv"
RUTA_PLAZOS = DATOS / "procesados" / "plazos_garantizados.csv"
FORMATOS_HISTORICOS = ("excel", "xml")
FORMATOS = ("csv", *FORMATOS_HISTORICOS)

# Formato y claves de los CSV (primer notebook)
SEPARADOR_CSV = ";"
CODIFICACION_CSV_ORIGEN = "cp1252"
MESES_CATALAN = {
    "gener": "01", "febrer": "02", "març": "03", "abril": "04",
    "maig": "05", "juny": "06", "juliol": "07", "agost": "08",
    "setembre": "09", "octubre": "10", "novembre": "11", "desembre": "12",
}

NOMBRES_COMUNES_CSV = {
    "Primeres visites realitzades des de gener": "actividad_acumulada",
    "Proves realitzades des de gener": "actividad_acumulada",
    "Pacients intervinguts des de gener": "actividad_acumulada",
    "Dies d'espera dels pacients pendents de primera visita (temps mitjà)": "espera_media_dias",
    "Dies d'espera dels pacients pendents de prova (temps mitjà)": "espera_media_dias",
    "Dies d'espera dels pacients pendents d’intervenció (temps mitjà)": "espera_media_dias",
}

PREFIJOS_METADATOS = ("Mes:", "Tipus d'intervenció:", "Grup d'intervenció:", "Regió Sanitària:", "Centre Sanitari:")
INICIO_TABLA = "Tipus d'intervenció" + SEPARADOR_CSV

DIFERENCIAS_CSV = {
    "Pacients en llista d'espera": "diferencia_pacientes",
    "actividad_acumulada": "diferencia_actividad",
}
CLAVE_TOTAL_CSV = ["ruta_relativa", "Tipus d'intervenció"]
CLAVE_DETALLE_CSV = [
    "mes_corte", "lista", "grupo_intervencion", "Tipus d'intervenció", "Regió Sanitària", "Centre Sanitàri",
]

# Formato y controles de Excel y XML (segundo notebook)
NOMBRES_METRICAS = ["pacientes", "pct_hombres", "pct_mujeres", "espera_media_dias", "actividad_acumulada"]
METRICAS_SUMABLES = ["pacientes", "actividad_acumulada"]
MARCADORES_AUSENTE = ["'--", "--"]
CLAVE_DETALLE_HISTORICO = ["archivo_origen", "agrupacion", "tipus_intervencio", "regio_sanitaria", "centro"]

NIVELES = {
    "total_region": ["archivo_origen", "agrupacion", "tipus_intervencio", "regio_sanitaria"],
    "total_tipus_mes": ["archivo_origen", "agrupacion", "tipus_intervencio"],
    "total_tipus": ["archivo_origen", "agrupacion", "tipus_intervencio"],
    "total_agrupacion": ["archivo_origen", "agrupacion"],
    "total_general": ["archivo_origen"],
}
ESTADOS_GRAVES = ["discrepancia_completa", "sin_pareja", "publicado_ausente"]

COLUMNAS_SALIDA = [
    "lista", "agrupacion", "tipus_intervencio", "mes", "regio_sanitaria", "centro",
    *NOMBRES_METRICAS, "etiqueta_actividad", "archivo_origen",
]

# El segundo notebook documenta las incidencias de estos dos XML de 2020.
ARCHIVOS_CON_INCIDENCIAS_XML = {
    "intervenciones_quirurgicas/anys_anteriors/quirurgiques-2020-04.xml",
    "intervenciones_quirurgicas/anys_anteriors/quirurgiques-2020-07.xml",
}

ESPACIO_XML = {"ss": "urn:schemas-microsoft-com:office:spreadsheet"}
ATRIBUTO_INDICE = "{urn:schemas-microsoft-com:office:spreadsheet}Index"
ATRIBUTO_TIPO = "{urn:schemas-microsoft-com:office:spreadsheet}Type"

PALABRA_DE_LA_LISTA = {
    "consultas_externas": "visita",
    "pruebas_diagnosticas": "prova",
    "intervenciones_quirurgicas": "intervenci",
}

# Columnas de ruta y periodo en cada catálogo del manifiesto
CAMPOS_PERIODO_CATALOGO = (
    ("xml", "archivo_origen", "mes"),
    ("excel", "archivo_origen", "mes"),
    ("csv", "ruta_relativa", "mes_corte"),
)

# Nombres históricos de las regiones de Barcelona (tercer notebook, celda 22236f0c).
REGIONES_ANTIGUAS = {
    "Àmbit Barcelona Ciutat": "Barcelona Ciutat",
    "Àmbit Metropolità Nord": "Barcelona Metropolitana Nord",
    "Àmbit Metropolità Sud": "Barcelona Metropolitana Sud",
}
TIPOS_CORREGIDOS = {"Neoplàsia maligna de cap i coll": "Neoplàsia maligna de cap i de coll"}
TIPOS_LISTA = [
    ("consultas_externas", "Consultas externas"),
    ("pruebas_diagnosticas", "Pruebas diagnósticas"),
    ("intervenciones_quirurgicas", "Intervenciones quirúrgicas"),
]

# Regla de alerta
MIN_PACIENTES_EVALUABLES = 20
DENOMINADOR_UMBRAL_SUBIDA = 10  # El umbral es 1/10 de la espera del mes anterior.
MESES_SEGUIDOS_ALERTA = 3

# Columnas del detalle y de la conciliación al unir los tres formatos
RENOMBRES_DETALLE_CSV = {
    "Tipus d'intervenció": "tipus_intervencio",
    "Regió Sanitària": "regio_sanitaria",
    "Centre Sanitàri": "centro",
    "Pacients en llista d'espera": "pacientes",
    "% Homes": "pct_hombres",
    "% Dones": "pct_mujeres",
    "ruta_relativa": "archivo_origen",
    "grupo_intervencion": "agrupacion",
    "mes_corte": "mes",
}
RENOMBRES_CONCILIACION_CSV = {
    "ruta_relativa": "archivo_origen",
    "Tipus d'intervenció": "tipus_intervencio",
    "_merge": "origen_union",
    "Pacients en llista d'espera_publicado": "pacientes_publicado",
    "Pacients en llista d'espera_calculado": "pacientes_calculado",
    "diferencia_actividad": "diferencia_actividad_acumulada",
}

# Tablas y columnas del almacén de datos
TABLAS_DW = [
    "service_type", "health_region", "time", "center", "center_alias", "specialty",
    "waiting_list", "reconciliation", "etl_run",
]
CLAVE_SERIE = ["lista", "tipo_canonico", "centro_canonico"]
IDS_DIMENSIONES_HECHOS = ["center_id", "specialty_id", "service_type_id", "published_region_id"]

COLUMNAS_HECHOS_DW = {
    "mes": "month_id",
    "center_id": "center_id",
    "specialty_id": "specialty_id",
    "published_region_id": "published_region_id",
    "service_type_id": "service_type_id",
    "agrupacion": "grouping",
    "pacientes": "patients",
    "pct_hombres": "pct_men",
    "pct_mujeres": "pct_women",
    "espera_media_dias": "avg_wait_days",
    "dias_espera": "wait_patient_days",
    "actividad_acumulada": "cumulative_activity",
    "actividad_mensual": "monthly_activity",
    "etiqueta_actividad": "activity_label",
    "fuente": "source",
    "archivo_origen": "source_file",
    "evaluable": "is_evaluable",
    "alerta": "is_alert",
}

COLUMNAS_CONCILIACION_DW = {
    "archivo_origen": "source_file",
    "mes": "month_id",
    "service_type_id": "service_type_id",
    "specialty_id": "specialty_id",
    "health_region_id": "health_region_id",
    "nivel": "level",
    "agrupacion": "grouping",
    "origen_union": "join_origin",
    "filas_detalle": "detail_rows",
    "pacientes_publicado": "patients_published",
    "pacientes_calculado": "patients_computed",
    "pacientes_desconocidos": "patients_unknown",
    "diferencia_pacientes": "patients_difference",
    "estado_pacientes": "patients_status",
    "actividad_acumulada_publicado": "activity_published",
    "actividad_acumulada_calculado": "activity_computed",
    "actividad_acumulada_desconocidos": "activity_unknown",
    "diferencia_actividad_acumulada": "activity_difference",
    "estado_actividad_acumulada": "activity_status",
}

load_dotenv(CODIGO / ".env")


class FormatoNoReconocido(ValueError):
    """El archivo no tiene la estructura de los Excel y XML de 2017 a 2025."""


# Utilidades de archivos

# Calcula la huella SHA-256 a partir del contenido del archivo.
def huella_sha256(archivo):
    return hashlib.sha256(archivo.read_bytes()).hexdigest()


# Guarda cada tabla en un CSV con punto y coma y sin índice.
def exportar(tablas, carpeta):
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, tabla in tablas.items():
        tabla.to_csv(carpeta / nombre, index=False, sep=SEPARADOR_CSV, encoding="utf-8")
        print(f"  {carpeta.name}/{nombre}: {len(tabla)} filas")


# Lectura y conciliación de CSV

# Convierte a número un texto con punto de miles y coma decimal.
def a_numero(serie):
    texto = serie.str.strip().str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(texto, errors="raise")


# Lee los metadatos que preceden a la tabla del CSV.
def leer_metadatos_csv(archivo):
    metadatos = {}
    clave = ""
    for linea in archivo.read_text(encoding=CODIFICACION_CSV_ORIGEN).splitlines():
        if linea.startswith(INICIO_TABLA):
            break

        if linea.startswith(PREFIJOS_METADATOS):
            nombre, valor = linea.split(":", 1)
            clave = nombre.lower()
            metadatos[clave] = valor.strip(SEPARADOR_CSV).strip()
        elif clave:
            metadatos[clave] += " " + linea.strip(" " + SEPARADOR_CSV)

    return metadatos


# Devuelve la tabla completa y el detalle por centro con sus métricas numéricas.
def leer_tabla_csv(archivo):
    texto = archivo.read_text(encoding=CODIFICACION_CSV_ORIGEN)
    lineas = enumerate(texto.replace("%u2019", "’").splitlines(), start=1)
    for _, linea in lineas:
        if linea.startswith(INICIO_TABLA):
            encabezado = linea.split(SEPARADOR_CSV)
            break
    else:
        raise ValueError(f"No se ha encontrado el encabezado de la tabla en {archivo}")

    filas = []
    for numero_linea, linea in lineas:
        fila = linea.split(SEPARADOR_CSV)
        if len(fila) == len(encabezado) + 1 and fila[-1] == "":
            fila.pop()
        if len(fila) != len(encabezado):
            raise ValueError(f"{archivo.name}, línea {numero_linea}: "
                             f"se esperaban {len(encabezado)} campos y hay {len(fila)}")
        filas.append(fila)

    tabla = pd.DataFrame(filas, columns=encabezado)

    tiene_tipo = tabla["Tipus d'intervenció"].str.strip() != ""
    tiene_region = tabla["Regió Sanitària"].str.strip() != ""
    tiene_centro = tabla["Centre Sanitàri"].str.strip() != ""
    detalle = tabla[tiene_tipo & tiene_region & tiene_centro].copy()

    for columna in detalle.columns[3:]:
        detalle[columna] = a_numero(detalle[columna])

    return tabla, detalle


# Compara el detalle con los totales publicados y separa el total general de pruebas.
def conciliar_csv(tabla_completa, detalle, catalogo):
    metricas = list(DIFERENCIAS_CSV)

    es_tot_catalunya = tabla_completa["Regió Sanitària"].str.strip() == "TOT CATALUNYA"
    sin_centro = tabla_completa["Centre Sanitàri"].str.strip() == ""
    publicados = tabla_completa.loc[es_tot_catalunya & sin_centro, CLAVE_TOTAL_CSV + metricas].copy()
    for columna in metricas:
        publicados[columna] = a_numero(publicados[columna])

    # La última fila de totales de cada archivo de pruebas suma todas las pruebas.
    rutas_pruebas = catalogo.loc[catalogo["lista"] == "pruebas_diagnosticas", "ruta_relativa"]
    totales_pruebas = publicados[publicados["ruta_relativa"].isin(rutas_pruebas)]
    totales_generales = totales_pruebas.groupby("ruta_relativa", sort=False).tail(1).copy()
    subtotales = totales_pruebas.drop(index=totales_generales.index)

    pd.testing.assert_frame_equal(
        totales_generales.set_index("ruta_relativa")[metricas].sort_index(),
        subtotales.groupby("ruta_relativa")[metricas].sum().sort_index(),
    )
    publicados = publicados.drop(index=totales_generales.index)

    sumas = detalle.groupby(CLAVE_TOTAL_CSV, as_index=False)[metricas].sum()
    comparacion = sumas.merge(
        publicados,
        on=CLAVE_TOTAL_CSV,
        how="outer",
        suffixes=("_calculado", "_publicado"),
        indicator=True,
        validate="one_to_one",
    )

    incidencias = comparacion["_merge"] != "both"
    for metrica, columna in DIFERENCIAS_CSV.items():
        diferencia = comparacion[f"{metrica}_calculado"] - comparacion[f"{metrica}_publicado"]
        comparacion[columna] = diferencia
        incidencias = incidencias | (diferencia != 0)
    if incidencias.any():
        raise ValueError(f"Conciliación CSV: {incidencias.sum()} comparaciones no cuadran")

    return comparacion, totales_generales


# Prepara el detalle, el catálogo y las dos tablas de control de los CSV.
def leer_csv():
    catalogo = []
    for archivo in sorted(RAW.rglob("*"), key=Path.as_posix):
        if archivo.suffix != ".csv" or archivo.name == "manifiesto.csv" or not archivo.is_file():
            continue
        ruta = archivo.relative_to(RAW)
        metadatos = leer_metadatos_csv(archivo)
        nombre_mes, anio = metadatos["mes"].split()[:2]
        metadatos["mes_corte"] = f"{anio}-{MESES_CATALAN[nombre_mes.lower()]}"
        metadatos["lista"] = ruta.parts[0]
        metadatos["ruta_relativa"] = ruta.as_posix()
        catalogo.append(metadatos)
    catalogo = pd.DataFrame(catalogo)

    tablas = []
    detalles = []
    for ficha in catalogo.to_dict("records"):
        tabla, detalle = leer_tabla_csv(RAW / ficha["ruta_relativa"])
        contexto = {
            "ruta_relativa": ficha["ruta_relativa"],
            "grupo_intervencion": ficha["grup d'intervenció"],
            "mes_corte": ficha["mes_corte"],
            "lista": ficha["lista"],
        }
        tablas.append(tabla.rename(columns=NOMBRES_COMUNES_CSV).assign(**contexto))
        detalles.append(detalle.rename(columns=NOMBRES_COMUNES_CSV).assign(**contexto))

    detalle = pd.concat(detalles, ignore_index=True)
    tabla_completa = pd.concat(tablas, ignore_index=True)

    if detalle.duplicated(subset=CLAVE_DETALLE_CSV).any():
        raise ValueError("Detalle CSV con filas repetidas")

    conciliacion, totales_generales = conciliar_csv(tabla_completa, detalle, catalogo)

    return {
        "detalle_csv.csv": detalle,
        "catalogo_csv.csv": catalogo,
        "conciliacion_totales.csv": conciliacion,
        "totales_generales_pruebas.csv": totales_generales,
    }


# Lectura y conciliación de Excel y XML

# Lee la hoja de Excel con más celdas y conserva las filas de encabezado.
def leer_hoja_excel(archivo):
    hojas = pd.read_excel(archivo, sheet_name=None, header=None, engine="openpyxl")
    return max(hojas.values(), key=lambda hoja: hoja.size)


# Lee una celda XML como número, fecha, texto o valor vacío.
def leer_valor_celda_xml(celda):
    dato = celda.find("ss:Data", ESPACIO_XML)
    if dato is None or dato.text is None:
        return None

    tipo = dato.get(ATRIBUTO_TIPO)
    if tipo == "Number":
        numero = float(dato.text)
        return int(numero) if numero.is_integer() else numero
    if tipo == "DateTime":
        return datetime.fromisoformat(dato.text)
    return dato.text


# Lee la hoja XML con más celdas y elimina las columnas vacías.
def leer_hoja_xml(archivo):
    hojas = []
    raiz = ET.parse(archivo).getroot()

    for hoja in raiz.iterfind(".//ss:Worksheet", ESPACIO_XML):
        filas = []
        for fila in hoja.iterfind(".//ss:Row", ESPACIO_XML):
            valores = []
            for celda in fila.iterfind("ss:Cell", ESPACIO_XML):
                # El índice XML cuenta las columnas desde uno e incluye las celdas omitidas.
                indice = celda.get(ATRIBUTO_INDICE)
                if indice:
                    huecos = int(indice) - 1 - len(valores)
                    valores += [None] * huecos
                valores.append(leer_valor_celda_xml(celda))
            filas.append(valores)

        if filas:
            ancho = max(map(len, filas))
            filas = [fila + [None] * (ancho - len(fila)) for fila in filas]
            hojas.append(pd.DataFrame(filas))

    if not hojas:
        raise FormatoNoReconocido("el XML no tiene ninguna hoja con datos")

    tabla = max(hojas, key=lambda hoja: hoja.size)
    tabla = tabla.dropna(axis=1, how="all")
    tabla.columns = range(tabla.shape[1])
    return tabla


# Asigna nombres a las columnas y recupera el contexto de las celdas combinadas.
def preparar_hoja(tabla):
    n_claves = tabla.shape[1] - len(NOMBRES_METRICAS)
    contexto = ["tipus_intervencio", "mes", "regio_sanitaria"]
    if n_claves == 5:
        contexto.insert(0, "agrupacion")
    elif n_claves != 4:
        raise FormatoNoReconocido(f"{tabla.shape[1]} columnas en la hoja con más celdas")
    tabla.columns = [*contexto, "centro", *NOMBRES_METRICAS]

    es_fecha = tabla["mes"].map(type).isin([datetime, pd.Timestamp])
    if not es_fecha.any():
        raise FormatoNoReconocido("no hay ninguna fecha en la columna de mes")
    primera_fila = es_fecha.idxmax()

    encabezado_actividad = tabla.loc[: primera_fila - 1, "actividad_acumulada"].dropna().astype(str)
    tabla = tabla.loc[primera_fila:].copy()
    tabla["etiqueta_actividad"] = " ".join(encabezado_actividad)

    # Las celdas combinadas solo muestran el valor en la primera fila de cada bloque.
    tabla[contexto] = tabla[contexto].ffill()

    if "agrupacion" not in tabla.columns:
        tabla.insert(0, "agrupacion", "")
    return tabla


# Marca cada fila como detalle de un centro o como total de su nivel.
def clasificar_filas(tabla):
    tabla["tipo_fila"] = "revisar"

    tabla.loc[tabla["centro"] == "Total", "tipo_fila"] = "total_region"
    tabla.loc[tabla["regio_sanitaria"] == "Total", "tipo_fila"] = "total_tipus_mes"
    tabla.loc[tabla["mes"] == "Total", "tipo_fila"] = "total_tipus"

    # Algunos XML de 2020 escriben el subtotal de la agrupación en la columna del mes.
    mes_empieza_total = tabla["mes"].astype(str).str.startswith("Total ")
    tabla.loc[mes_empieza_total, "tipo_fila"] = "total_agrupacion"

    sin_agrupacion = tabla["agrupacion"].eq("").all()
    if sin_agrupacion:
        tabla.loc[tabla["tipus_intervencio"] == "Total", "tipo_fila"] = "total_general"
    else:
        tipo_empieza_total = tabla["tipus_intervencio"].astype(str).str.startswith("Total")
        agrupacion_empieza_total = tabla["agrupacion"].astype(str).str.startswith("Total")
        tabla.loc[tipo_empieza_total, "tipo_fila"] = "total_agrupacion"
        tabla.loc[agrupacion_empieza_total, "tipo_fila"] = "total_general"

    es_detalle = tabla["centro"].notna() & (tabla["centro"] != "Total")
    tabla.loc[es_detalle, "tipo_fila"] = "detalle"

    if (tabla["tipo_fila"] == "revisar").any():
        raise ValueError("Hay filas sin clasificar")

    es_total_general = tabla["tipo_fila"] == "total_general"
    tabla.loc[es_total_general, ["agrupacion", "tipus_intervencio"]] = ["", "Total"]
    return tabla


# Comprueba el mes del archivo y convierte las métricas respetando los valores ausentes.
def convertir_metricas_y_mes(tabla):
    meses = pd.to_datetime(tabla.loc[tabla["tipo_fila"] == "detalle", "mes"])
    meses = meses.dt.to_period("M").dt.to_timestamp()
    if meses.nunique() != 1:
        raise ValueError("El archivo no tiene un único mes")
    tabla["mes"] = meses.iloc[0]

    for metrica in NOMBRES_METRICAS:
        sin_marcador = tabla[metrica].replace(MARCADORES_AUSENTE, pd.NA)
        tabla[metrica] = pd.to_numeric(sin_marcador, errors="raise", dtype_backend="numpy_nullable")
    return tabla


# Aplica a las hojas históricas la misma clasificación de filas y conversión de métricas.
def preparar_historico(tabla):
    tabla = preparar_hoja(tabla)
    tabla = clasificar_filas(tabla)
    return convertir_metricas_y_mes(tabla)


# Lee y prepara la hoja principal de un archivo Excel.
def leer_archivo_excel(archivo):
    return preparar_historico(leer_hoja_excel(archivo))


# Lee y prepara la hoja principal de un archivo XML.
def leer_archivo_xml(archivo):
    return preparar_historico(leer_hoja_xml(archivo))


# Comprueba que la lista y el mes del XML coinciden con la carpeta y el nombre.
def comprobar_xml(archivo, ruta, tabla):
    lista = ruta.split("/")[0]
    etiqueta = tabla["etiqueta_actividad"].iloc[0].lower()
    if PALABRA_DE_LA_LISTA[lista] not in etiqueta:
        raise ValueError(f"{ruta}: el contenido no corresponde a su carpeta")

    mes_leido = tabla["mes"].iloc[0].strftime("%Y-%m")
    mes_del_nombre = re.search(r"\d{4}-\d{2}", archivo.name).group()
    if mes_del_nombre != mes_leido:
        raise ValueError(f"{ruta}: el mes leído ({mes_leido}) no coincide con el nombre")


# Cataloga los archivos por su huella y lee una sola copia de cada uno.
def recorrer(archivos, leer_archivo, lector, comprobar=None):
    tablas = []
    catalogo = []
    vistos = {}

    for archivo in archivos:
        ruta = archivo.relative_to(RAW).as_posix()
        huella = huella_sha256(archivo)
        fila = {"archivo_origen": ruta, "lista": ruta.split("/")[0], "sha256": huella}

        if huella in vistos:
            catalogo.append({**fila, "estado": "duplicado", "motivo": "idéntico a " + vistos[huella]})
            continue
        vistos[huella] = ruta

        try:
            tabla = leer_archivo(archivo)
        except FormatoNoReconocido as error:
            catalogo.append({**fila, "estado": "no_leido", "motivo": str(error)})
            continue
        if comprobar:
            comprobar(archivo, ruta, tabla)

        tabla["lista"] = fila["lista"]
        tabla["archivo_origen"] = ruta
        tablas.append(tabla)
        catalogo.append({
            **fila,
            "estado": "leido",
            "motivo": "",
            "lector": lector,
            "mes": tabla["mes"].iloc[0].strftime("%Y-%m"),
            "filas_detalle": int((tabla["tipo_fila"] == "detalle").sum()),
        })

    catalogo = pd.DataFrame(catalogo)

    no_leidos = catalogo.loc[catalogo["estado"] == "no_leido", "archivo_origen"]
    if not no_leidos.empty:
        raise ValueError(f"Archivos sin leer: {list(no_leidos)}")

    return catalogo, pd.concat(tablas, ignore_index=True)


# Compara pacientes y actividad con el total publicado de cada grupo y marca las diferencias.
def conciliar(detalle, controles, nivel, claves):
    publicado = controles.loc[controles["tipo_fila"] == nivel, claves + METRICAS_SUMABLES]

    detalle = detalle[detalle["archivo_origen"].isin(publicado["archivo_origen"])]
    grupos = detalle.groupby(claves)
    calculado = grupos[METRICAS_SUMABLES].sum(min_count=1).reset_index()
    conocidos = grupos[METRICAS_SUMABLES].count()
    filas = grupos.size().rename("filas_detalle")

    tabla = publicado.merge(
        calculado,
        on=claves,
        how="outer",
        suffixes=("_publicado", "_calculado"),
        indicator="origen_union",
        validate="one_to_one",
    )
    tabla = tabla.merge(filas.reset_index(), on=claves, how="left", validate="one_to_one")

    for metrica in METRICAS_SUMABLES:
        desconocidos = (filas - conocidos[metrica]).rename(f"{metrica}_desconocidos")
        tabla = tabla.merge(desconocidos.reset_index(), on=claves, how="left", validate="one_to_one")

        diferencia = tabla[f"{metrica}_calculado"] - tabla[f"{metrica}_publicado"]
        cobertura_completa = (tabla[f"{metrica}_desconocidos"] == 0).fillna(False)
        coinciden = (diferencia == 0).fillna(False)
        difieren = (diferencia != 0).fillna(False)

        # Un total sin pareja tiene prioridad sobre los demás estados.
        estado = pd.Series("cobertura_incompleta", index=tabla.index)
        estado[cobertura_completa & coinciden] = "coincidencia_completa"
        estado[cobertura_completa & difieren] = "discrepancia_completa"
        estado[tabla[f"{metrica}_publicado"].isna()] = "publicado_ausente"
        estado[tabla["origen_union"] != "both"] = "sin_pareja"

        tabla[f"diferencia_{metrica}"] = diferencia
        tabla[f"estado_{metrica}"] = estado

    tabla.insert(0, "nivel", nivel)
    return tabla


# Separa detalle y totales, valida la conciliación y reúne las cuatro tablas del formato.
def salidas_historico(nombre, catalogo, historico, admitidos):
    es_detalle = historico["tipo_fila"] == "detalle"
    detalle = historico[es_detalle].copy()
    controles = historico[~es_detalle].copy()

    if detalle.duplicated(subset=CLAVE_DETALLE_HISTORICO).any():
        raise ValueError(f"Detalle {nombre} con filas repetidas")

    conciliaciones = []
    for nivel, claves in NIVELES.items():
        if (controles["tipo_fila"] == nivel).any():
            conciliaciones.append(conciliar(detalle, controles, nivel, claves))
    conciliacion = pd.concat(conciliaciones, ignore_index=True)

    grave_pacientes = conciliacion["estado_pacientes"].isin(ESTADOS_GRAVES)
    grave_actividad = conciliacion["estado_actividad_acumulada"].isin(ESTADOS_GRAVES)
    incidencias = conciliacion[grave_pacientes | grave_actividad]
    if not incidencias["archivo_origen"].isin(admitidos).all():
        raise ValueError(f"Conciliación {nombre}: incidencias fuera de las ya explicadas")

    return {
        f"detalle_{nombre}.csv": detalle[COLUMNAS_SALIDA],
        f"controles_{nombre}.csv": controles[["tipo_fila"] + COLUMNAS_SALIDA],
        f"conciliacion_{nombre}.csv": conciliacion,
        f"catalogo_{nombre}.csv": catalogo,
    }


# Prepara las tablas de los Excel desde 2017 y excluye el formato de 2016.
def leer_excel():
    archivos = sorted(archivo for archivo in RAW.rglob("*.xlsx") if "2016" not in archivo.name)
    catalogo, historico = recorrer(archivos, leer_archivo_excel, lector="2017-2025")
    return salidas_historico("excel", catalogo, historico, admitidos=set())


# Prepara las tablas XML y comprueba sus incidencias de conciliación.
def leer_xml():
    archivos = sorted(RAW.rglob("*.xml"))
    catalogo, historico = recorrer(archivos, leer_archivo_xml, lector="xml", comprobar=comprobar_xml)
    return salidas_historico("xml", catalogo, historico, admitidos=ARCHIVOS_CON_INCIDENCIAS_XML)


# Manifiesto y verificación de huellas

# Guarda y devuelve el inventario de archivos RAW con su huella SHA-256 y su periodo.
def generar_manifiesto():
    filas = []
    for ruta in RAW.rglob("*"):
        if not ruta.is_file() or ruta.name == "README.md":
            continue
        relativa = ruta.relative_to(RAW)
        filas.append({
            "ruta_relativa": relativa.as_posix(),
            "formato": ruta.suffix.lstrip("."),
            "lista": relativa.parts[0],
            "tamano_bytes": ruta.stat().st_size,
            "sha256": huella_sha256(ruta),
        })
    manifiesto = pd.DataFrame(filas)

    periodos = []
    for formato, col_ruta, col_mes in CAMPOS_PERIODO_CATALOGO:
        ruta_catalogo = DATOS / f"procesados_{formato}" / f"catalogo_{formato}.csv"
        catalogo = pd.read_csv(ruta_catalogo, sep=SEPARADOR_CSV)
        columnas = {col_ruta: "ruta_relativa", col_mes: "periodo"}
        periodos.append(catalogo[[col_ruta, col_mes]].rename(columns=columnas))
    manifiesto = manifiesto.merge(pd.concat(periodos), on="ruta_relativa", how="left", validate="one_to_one")

    # Las copias idénticas comparten el periodo aunque solo una figure como leída.
    manifiesto["duplicado"] = manifiesto["sha256"].duplicated(keep=False)
    periodo_de_su_copia = manifiesto.groupby("sha256")["periodo"].transform("first")
    manifiesto["periodo"] = manifiesto["periodo"].fillna(periodo_de_su_copia)

    RUTA_MANIFIESTO.parent.mkdir(parents=True, exist_ok=True)
    manifiesto.to_csv(RUTA_MANIFIESTO, sep=SEPARADOR_CSV, index=False, encoding="utf-8")
    return manifiesto


# Verifica los SHA-256 del manifiesto y devuelve cuántos archivos de origen ha comprobado.
def comprobar_huellas(publicado):
    huella_guardada = pd.read_csv(RUTA_MANIFIESTO, sep=SEPARADOR_CSV).set_index("ruta_relativa")["sha256"]

    usados = pd.Series(publicado["archivo_origen"].unique())
    huella_actual = usados.map(lambda ruta: huella_sha256(RAW / ruta))
    huella_manifiesto = usados.map(huella_guardada)

    cambiados = usados[huella_actual != huella_manifiesto]
    if not cambiados.empty:
        raise ValueError(f"Ficheros que no coinciden con el manifiesto: {list(cambiados)}")
    return len(usados)


# Acceso a PostgreSQL

# Ejecuta la misma sentencia SQL para cada fila.
def cargar(sql, filas):
    with psycopg.connect() as conn:
        conn.cursor().executemany(sql, filas)


# Cuenta las filas de una tabla del esquema dw.
def contar(tabla):
    with psycopg.connect() as conn:
        return conn.execute(f"select count(*) from dw.{tabla}").fetchone()[0]


# Devuelve el resultado de una consulta SQL como DataFrame.
def leer(sql):
    with psycopg.connect() as conn:
        cursor = conn.execute(sql)
        nombres_columnas = [columna.name for columna in cursor.description]
        return pd.DataFrame(cursor.fetchall(), columns=nombres_columnas)


# Sustituye las filas de una tabla de dw con COPY en una sola transacción.
def copiar(tabla, df, columnas):
    texto = df[list(columnas)].to_csv(index=False, header=False)
    campos = ", ".join(columnas.values())
    with psycopg.connect() as conn:
        conn.execute(f"delete from dw.{tabla}")
        with conn.cursor().copy(f"copy dw.{tabla} ({campos}) from stdin with (format csv)") as copy:
            copy.write(texto)


# Preparación y carga de dimensiones

# Une el detalle de los tres formatos y añade los nombres canónicos de región, centro y tipo.
def leer_exportaciones():
    csv = pd.read_csv(DATOS / "procesados_csv/detalle_csv.csv", sep=SEPARADOR_CSV).rename(
        columns=RENOMBRES_DETALLE_CSV
    )
    tablas = [csv.assign(fuente="csv")]
    for fuente in FORMATOS_HISTORICOS:
        ruta = DATOS / f"procesados_{fuente}" / f"detalle_{fuente}.csv"
        historico = pd.read_csv(ruta, sep=SEPARADOR_CSV, low_memory=False)
        tablas.append(historico.assign(fuente=fuente))
    publicado = pd.concat(tablas, ignore_index=True)
    publicado["mes"] = pd.to_datetime(publicado["mes"], format="ISO8601")

    equivalencias = pd.read_csv(RUTA_EQUIVALENCIAS, sep=SEPARADOR_CSV)
    centro_original_a_canonico = dict(zip(equivalencias["centro_original"], equivalencias["centro_canonico"]))

    publicado["region"] = publicado["regio_sanitaria"].replace(REGIONES_ANTIGUAS)
    publicado["centro_canonico"] = publicado["centro"].replace(centro_original_a_canonico)
    publicado["tipo_canonico"] = publicado["tipus_intervencio"].replace(TIPOS_CORREGIDOS)
    return publicado


# Avisa de los nombres que aparecen por primera vez en el último mes, para revisar sus equivalencias.
def avisar_nombres_nuevos(publicado):
    ultimo_mes = publicado["mes"].max()
    for columna in ["region", "centro_canonico", "tipo_canonico"]:
        primer_mes = publicado.groupby(columna)["mes"].min()
        nuevos = list(primer_mes[primer_mes == ultimo_mes].index)
        if nuevos:
            print(f"  Revisar: {columna} sin publicar antes de {ultimo_mes:%Y-%m}: {nuevos}")


# Borra el esquema dw y lo vuelve a crear con los scripts SQL en orden. El esquema control se conserva.
def crear_esquema():
    scripts = sorted((CODIGO / "sql").glob("*.sql"))
    with psycopg.connect() as conn:
        conn.execute("drop schema if exists dw cascade")
        conn.execute("create schema dw")
        for script in scripts:
            conn.execute(script.read_text(encoding="utf-8"))


# Guarda el código y el nombre de cada lista de espera.
def cargar_tipos_lista():
    cargar("insert into dw.service_type (code, name) values (%s, %s)", TIPOS_LISTA)


# Carga las regiones sanitarias y devuelve sus nombres.
def cargar_regiones(publicado):
    regiones = sorted(publicado["region"].unique())
    filas = [(region,) for region in regiones]
    cargar("insert into dw.health_region (name) values (%s)", filas)
    return regiones


# Carga el calendario entre el primer y el último mes publicado y marca los meses con datos en alguna lista.
def cargar_calendario(publicado):
    meses_con_datos = publicado["mes"].unique()
    if meses_con_datos.max() > pd.Timestamp.today():
        raise ValueError(f"Hay datos de un mes futuro: {meses_con_datos.max():%Y-%m}")

    calendario = pd.DataFrame({"month_id": pd.date_range(meses_con_datos.min(), meses_con_datos.max(), freq="MS")})
    calendario["is_published"] = calendario["month_id"].isin(meses_con_datos)

    filas = [(mes.date(), bool(con_datos)) for mes, con_datos in calendario.itertuples(index=False, name=None)]
    cargar("insert into dw.time (month_id, is_published) values (%s, %s)", filas)
    return calendario


# Carga cada centro con su región más reciente y devuelve sus nombres publicados.
def cargar_centros(publicado):
    ultimo_mes = publicado.groupby("centro_canonico")["mes"].transform("max")
    filas_ultimo_mes = publicado[publicado["mes"] == ultimo_mes]
    regiones_ultimo_mes = filas_ultimo_mes.groupby("centro_canonico")["region"].unique()

    if (regiones_ultimo_mes.str.len() > 1).any():
        raise ValueError("Hay centros con dos regiones en su último mes")
    region_actual = regiones_ultimo_mes.str[0]

    cargar("""
        insert into dw.center (canonical_name, current_region_id)
        select %s, health_region_id from dw.health_region where name = %s
    """, list(region_actual.items()))

    equivalencias = pd.read_csv(RUTA_EQUIVALENCIAS, sep=SEPARADOR_CSV)
    nombres = publicado[["centro", "centro_canonico"]].drop_duplicates()
    alias = nombres.merge(
        equivalencias[["centro_original", "motivo", "confianza"]],
        left_on="centro",
        right_on="centro_original",
        how="left",
        validate="one_to_one",
    )
    # PostgreSQL recibe los campos opcionales vacíos como NULL.
    alias = alias.astype(object).where(alias.notna(), None)

    filas = list(alias[["centro", "motivo", "confianza", "centro_canonico"]].itertuples(index=False, name=None))
    cargar("""
        insert into dw.center_alias (published_name, center_id, reason, confidence)
        select %s, center_id, %s, %s from dw.center where canonical_name = %s
    """, filas)
    return alias


# Lee los plazos máximos garantizados, que solo existen en intervenciones quirúrgicas.
def leer_plazos():
    plazos = pd.read_csv(RUTA_PLAZOS, sep=SEPARADOR_CSV, dtype={"plazo_dias": "Int64"})
    return plazos[["tipo_canonico", "plazo_dias"]].assign(lista="intervenciones_quirurgicas")


# Carga los tipos de cada lista con su plazo garantizado y su primer y último mes de aparición.
def cargar_tipos_intervencion(publicado):
    tipos = publicado.groupby(["lista", "tipo_canonico"], as_index=False).agg(
        primer_mes=("mes", "min"), ultimo_mes=("mes", "max")
    )
    plazos = leer_plazos()
    desconocidos = set(plazos["tipo_canonico"]) - set(tipos["tipo_canonico"])
    if desconocidos:
        raise ValueError(f"Plazos de tipos que no existen en los datos: {sorted(desconocidos)}")
    tipos = tipos.merge(plazos, on=["lista", "tipo_canonico"], how="left", validate="one_to_one")

    filas = [
        (
            tipo.tipo_canonico,
            None if pd.isna(tipo.plazo_dias) else int(tipo.plazo_dias),
            tipo.primer_mes.date(),
            tipo.ultimo_mes.date(),
            tipo.lista,
        )
        for tipo in tipos.itertuples()
    ]
    cargar("""
        insert into dw.specialty (service_type_id, canonical_name, guaranteed_deadline_days, first_month, last_month)
        select service_type_id, %s, %s, %s, %s from dw.service_type where code = %s
    """, filas)
    return tipos


# Carga las dimensiones en el orden que requieren sus claves.
def cargar_dimensiones(publicado):
    cargar_tipos_lista()
    cargar_regiones(publicado)
    cargar_calendario(publicado)
    cargar_centros(publicado)
    cargar_tipos_intervencion(publicado)


# Hechos, registro y conciliación

# Calcula la actividad mensual y las alertas por centro y tipo, y asigna las claves de dw.
def preparar_hechos(publicado):
    hechos = publicado.sort_values(CLAVE_SERIE + ["mes"]).reset_index(drop=True)
    anterior = hechos.groupby(CLAVE_SERIE)[["mes", "pacientes", "espera_media_dias", "actividad_acumulada"]].shift()

    mes_actual = hechos["mes"].dt.to_period("M")
    mes_anterior = anterior["mes"].dt.to_period("M")
    consecutivo = mes_actual == mes_anterior + 1

    # En enero, la actividad mensual coincide con la acumulada.
    diferencia = hechos["actividad_acumulada"] - anterior["actividad_acumulada"]
    diferencia = diferencia.where(consecutivo)
    es_enero = hechos["mes"].dt.month == 1
    mensual = diferencia.where(~es_enero, hechos["actividad_acumulada"])
    hechos["actividad_mensual"] = mensual.where(mensual >= 0)

    hechos["dias_espera"] = hechos["pacientes"] * hechos["espera_media_dias"]

    hay_volumen = (
        (hechos["pacientes"] >= MIN_PACIENTES_EVALUABLES)
        & (anterior["pacientes"] >= MIN_PACIENTES_EVALUABLES)
    )
    hay_espera_anterior = anterior["espera_media_dias"] > 0
    hechos["evaluable"] = hay_volumen & consecutivo & hay_espera_anterior

    # La multiplicación permite comparar la subida con el umbral sin redondear.
    subida = hechos["espera_media_dias"] - anterior["espera_media_dias"]
    sube = hechos["evaluable"] & (DENOMINADOR_UMBRAL_SUBIDA * subida > anterior["espera_media_dias"])

    # Cada mes sin subida inicia una nueva racha dentro de la serie.
    claves = [hechos[columna] for columna in CLAVE_SERIE]
    tramo = (~sube).groupby(claves).cumsum()
    racha = sube.groupby(claves + [tramo]).cumsum()
    hechos["alerta"] = racha >= MESES_SEGUIDOS_ALERTA

    centros = leer("select published_name as centro, center_id from dw.center_alias")
    tipos = leer("""
        select s.specialty_id, s.canonical_name as tipo_canonico, t.code as lista, t.service_type_id
        from dw.specialty s join dw.service_type t using (service_type_id)
    """)
    regiones = leer("select name as region, health_region_id as published_region_id from dw.health_region")

    hechos = hechos.merge(centros, on="centro", how="left", validate="many_to_one")
    hechos = hechos.merge(tipos, on=["lista", "tipo_canonico"], how="left", validate="many_to_one")
    hechos = hechos.merge(regiones, on="region", how="left", validate="many_to_one")

    if len(hechos) != len(publicado):
        raise ValueError("Las uniones han cambiado el número de filas")

    if hechos[IDS_DIMENSIONES_HECHOS].isna().any().any():
        raise ValueError("Hay filas sin identificador de alguna dimensión")

    if hechos.duplicated(["mes", "center_id", "specialty_id"]).any():
        raise ValueError("Hay claves repetidas en la tabla de hechos")

    for columna in ["pacientes", "actividad_acumulada", "actividad_mensual"]:
        hechos[columna] = hechos[columna].astype("Int64")
    return hechos


# Carga los hechos mensuales en dw.waiting_list.
def cargar_hechos(hechos):
    copiar("waiting_list", hechos, COLUMNAS_HECHOS_DW)


# Abre una ejecución en el historial de cargas y devuelve su número.
def iniciar_ejecucion(notas):
    with psycopg.connect() as conn:
        conn.execute((CODIGO / "sql" / "00_control.sql").read_text(encoding="utf-8"))
        return conn.execute("insert into control.etl_run (notes) values (%s) returning run_id", (notas,)).fetchone()[0]


# Registra por formato cuántos ficheros y filas se leyeron, se cargaron y se descartaron.
def registrar_ejecucion(publicado, run_id):
    fuentes = publicado.groupby("fuente").agg(ficheros=("archivo_origen", "nunique"), leidas=("mes", "size"))
    cargadas = leer("select source, count(*) as n from dw.waiting_list group by source").set_index("source")["n"]

    filas = []
    for fuente in FORMATOS:
        n_leidas = int(fuentes.loc[fuente, "leidas"])
        n_cargadas = int(cargadas[fuente])
        n_ficheros = int(fuentes.loc[fuente, "ficheros"])
        filas.append((run_id, fuente, n_ficheros, n_leidas, n_cargadas, n_leidas - n_cargadas))
    cargar("""
        insert into control.etl_run_source (run_id, source, source_files, rows_read, rows_loaded, rows_discarded)
        values (%s, %s, %s, %s, %s, %s)
    """, filas)
    cargar("update control.etl_run set first_month = %s, last_month = %s where run_id = %s",
           [(publicado["mes"].min().date(), publicado["mes"].max().date(), run_id)])


# Cierra la ejecución como completada o, si recibe un error, como fallida.
def cerrar_ejecucion(run_id, error=None):
    estado = "failed" if error else "completed"
    cargar("update control.etl_run set status = %s, error = %s, finished_at = now() where run_id = %s",
           [(estado, error, run_id)])


# Reúne las conciliaciones de los tres formatos y las carga en dw.reconciliation.
def cargar_conciliacion():
    csv = pd.read_csv(DATOS / "procesados_csv/conciliacion_totales.csv", sep=SEPARADOR_CSV).rename(
        columns=RENOMBRES_CONCILIACION_CSV
    )
    csv["nivel"] = "total_tipus"
    excel = pd.read_csv(DATOS / "procesados_excel/conciliacion_excel.csv", sep=SEPARADOR_CSV, low_memory=False)
    xml = pd.read_csv(DATOS / "procesados_xml/conciliacion_xml.csv", sep=SEPARADOR_CSV, low_memory=False)
    conciliacion = pd.concat([csv, excel, xml], ignore_index=True)

    periodo = pd.read_csv(RUTA_MANIFIESTO, sep=SEPARADOR_CSV).set_index("ruta_relativa")["periodo"]
    conciliacion["mes"] = pd.to_datetime(conciliacion["archivo_origen"].map(periodo), format="ISO8601")
    conciliacion["lista"] = conciliacion["archivo_origen"].str.split("/").str[0]
    conciliacion["tipo_canonico"] = conciliacion["tipus_intervencio"].replace(TIPOS_CORREGIDOS)
    conciliacion["region"] = conciliacion["regio_sanitaria"].replace(REGIONES_ANTIGUAS)

    listas = leer("select code as lista, service_type_id from dw.service_type")
    tipos = leer("""
        select s.specialty_id, s.canonical_name as tipo_canonico, t.code as lista
        from dw.specialty s join dw.service_type t using (service_type_id)
    """)
    regiones = leer("select name as region, health_region_id from dw.health_region")

    conciliacion = conciliacion.merge(listas, on="lista", how="left", validate="many_to_one")
    conciliacion = conciliacion.merge(tipos, on=["lista", "tipo_canonico"], how="left", validate="many_to_one")
    conciliacion = conciliacion.merge(regiones, on="region", how="left", validate="many_to_one")

    sin_mes = conciliacion["mes"].isna()
    tipo_sin_id = conciliacion["tipo_canonico"].notna() & conciliacion["specialty_id"].isna()
    region_sin_id = conciliacion["region"].notna() & conciliacion["health_region_id"].isna()
    if (sin_mes | tipo_sin_id | region_sin_id).any():
        raise ValueError("Conciliación con mes, tipo o región sin identificador")

    for columna in conciliacion[list(COLUMNAS_CONCILIACION_DW)].select_dtypes("number").columns:
        conciliacion[columna] = conciliacion[columna].astype("Int64")

    copiar("reconciliation", conciliacion, COLUMNAS_CONCILIACION_DW)
    return conciliacion


# Ejecución del ETL

# Devuelve el número de filas de cada tabla de dw.
def resumen():
    return {tabla: contar(tabla) for tabla in TABLAS_DW}


# Comprueba las huellas antes de reconstruir dw desde las exportaciones.
def cargar_dw(run_id):
    publicado = leer_exportaciones()
    avisar_nombres_nuevos(publicado)
    comprobados = comprobar_huellas(publicado)
    print(f"  {comprobados} ficheros de origen con la huella del manifiesto")

    crear_esquema()
    cargar_dimensiones(publicado)
    hechos = preparar_hechos(publicado)
    cargar_hechos(hechos)
    registrar_ejecucion(publicado, run_id)
    cargar_conciliacion()


# Lee los archivos RAW, guarda las exportaciones y el manifiesto y reconstruye dw.
def reconstruir_dw(run_id):
    print("1. Lectores")
    # Las exportaciones empiezan cuando han terminado los tres lectores.
    salidas = {"csv": leer_csv(), "excel": leer_excel(), "xml": leer_xml()}
    for formato, tablas in salidas.items():
        exportar(tablas, DATOS / f"procesados_{formato}")

    print("2. Manifiesto")
    manifiesto = generar_manifiesto()
    print(f"  {len(manifiesto)} ficheros")

    print("3. Carga del esquema dw")
    cargar_dw(run_id)
    for tabla, filas in resumen().items():
        print(f"  dw.{tabla}: {filas}")


# Ejecuta el ETL completo y deja constancia en el historial tanto si termina como si falla.
def ejecutar():
    run_id = iniciar_ejecucion("Carga completa desde etl.py")
    try:
        reconstruir_dw(run_id)
    except BaseException as error:
        cerrar_ejecucion(run_id, f"{type(error).__name__}: {error}")
        raise
    cerrar_ejecucion(run_id)
    print(f"Ejecución {run_id} registrada en control.etl_run")


if __name__ == "__main__":
    ejecutar()
