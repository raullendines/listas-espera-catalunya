"""Genera el prototipo HTML del dashboard con los datos reales del esquema dw.

Lee la vista dw.v_dashboard (code/sql/04_vistas_kpi.sql), guarda cada columna como un
vector binario, lo comprime con gzip y lo incrusta en base64 dentro de plantilla.html.
El resultado, prototipo_dashboard.html, funciona sin servidor ni conexión a PostgreSQL.

Uso, desde la carpeta code:
    .venv/bin/python dashboard/exportar_datos.py
"""
import base64
import gzip
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
from dotenv import load_dotenv

CARPETA = Path(__file__).resolve().parent
load_dotenv(CARPETA.parent / ".env")

CONSULTA = """
select month_id, list_code, specialty_id, specialty, center_id, center, published_region,
       volume_group_name, patients, wait_patient_days, avg_wait_days, monthly_activity,
       is_evaluable, is_alert, wait_change_pct, position_vs_group_days, group_median_wait_days
from dw.v_dashboard
order by specialty_id, center_id, month_id
"""


def leer():
    with psycopg.connect() as conn:
        cursor = conn.execute(CONSULTA)
        columnas = [c.name for c in cursor.description]
        datos = pd.DataFrame(cursor.fetchall(), columns=columnas)
    with psycopg.connect() as conn:
        publicados = [r[0].isoformat()[:7] for r in conn.execute(
            "select month_id from dw.time order by month_id").fetchall()]
        no_publicados = [r[0].isoformat()[:7] for r in conn.execute(
            "select month_id from dw.time where not is_published order by month_id").fetchall()]
        carga = conn.execute("select max(run_at) from dw.etl_run").fetchone()[0]
    return datos, publicados, no_publicados, carga


def codificar(datos, meses):
    """Pasa cada columna a un vector de tamaño fijo. Los vacíos son -1 o NaN."""
    def codigos(columna):
        valores = sorted(datos[columna].dropna().unique())
        indice = {v: i for i, v in enumerate(valores)}
        return valores, datos[columna].map(indice).fillna(255).astype(np.uint8)

    listas = ["consultas_externas", "pruebas_diagnosticas", "intervenciones_quirurgicas"]
    regiones, cod_region = codigos("published_region")
    grupos = ["Pequeño", "Mediano", "Grande", "Único"]
    cod_grupo = datos["volume_group_name"].map({g: i for i, g in enumerate(grupos)}).fillna(255).astype(np.uint8)

    mes_texto = pd.to_datetime(datos["month_id"]).dt.strftime("%Y-%m")
    cod_mes = mes_texto.map({m: i for i, m in enumerate(meses)}).astype(np.uint8)

    def numero(columna, tipo):
        return pd.to_numeric(datos[columna], errors="coerce").astype(float).to_numpy().astype(tipo)

    def entero(columna):
        return pd.to_numeric(datos[columna], errors="coerce").fillna(-1).astype(np.int32).to_numpy()

    marcas = (datos["is_evaluable"].astype(int) + 2 * datos["is_alert"].astype(int)).astype(np.uint8)

    vectores = [
        ("mes", cod_mes.to_numpy()),
        ("lista", datos["list_code"].map({l: i for i, l in enumerate(listas)}).astype(np.uint8).to_numpy()),
        ("especialidad", datos["specialty_id"].astype(np.uint8).to_numpy()),
        ("centro", datos["center_id"].astype(np.uint8).to_numpy()),
        ("region", cod_region.to_numpy()),
        ("grupo", cod_grupo.to_numpy()),
        ("marcas", marcas.to_numpy()),
        ("pacientes", entero("patients")),
        ("actividad", entero("monthly_activity")),
        ("dias_paciente", numero("wait_patient_days", np.float32)),
        ("espera", numero("avg_wait_days", np.float32)),
        ("variacion_pct", numero("wait_change_pct", np.float32)),
        ("posicion", numero("position_vs_group_days", np.float32)),
        ("mediana_grupo", numero("group_median_wait_days", np.float32)),
    ]
    # Cada vector empieza en un múltiplo de 4 bytes para poder leerlo como Float32Array o Int32Array
    binario, esquema = bytearray(), []
    for nombre, vector in vectores:
        while len(binario) % 4:
            binario.append(0)
        esquema.append({"nombre": nombre, "tipo": vector.dtype.name, "inicio": len(binario)})
        binario += vector.tobytes()

    especialidades = (datos[["specialty_id", "specialty", "list_code"]].drop_duplicates()
                      .sort_values("specialty_id"))
    centros = datos[["center_id", "center"]].drop_duplicates().sort_values("center_id")
    diccionarios = {
        "meses": meses,
        "listas": ["Consultas externas", "Pruebas diagnósticas", "Intervenciones quirúrgicas"],
        "regiones": regiones,
        "grupos": grupos,
        "especialidades": {int(r.specialty_id): [r.specialty, listas.index(r.list_code)]
                           for r in especialidades.itertuples()},
        "centros": {int(r.center_id): r.center for r in centros.itertuples()},
    }
    return bytes(binario), esquema, diccionarios


def main():
    datos, meses, no_publicados, carga = leer()
    binario, esquema, diccionarios = codificar(datos, meses)
    diccionarios["no_publicados"] = no_publicados
    diccionarios["generado"] = f"{datetime.now():%d/%m/%Y} con la carga del dw del {carga:%d/%m/%Y %H:%M}"
    metadatos = {"filas": len(datos), "esquema": esquema, **diccionarios}

    bloque = base64.b64encode(gzip.compress(binario, 9)).decode("ascii")
    plantilla = (CARPETA / "plantilla.html").read_text(encoding="utf-8")
    html = (plantilla.replace("__METADATOS__", json.dumps(metadatos, ensure_ascii=False))
                     .replace("__DATOS__", bloque))
    salida = CARPETA / "prototipo_dashboard.html"
    salida.write_text(html, encoding="utf-8")
    print(f"{len(datos)} filas, {len(binario) / 1e6:.1f} MB sin comprimir, "
          f"{len(html) / 1e6:.1f} MB en {salida.name}")


if __name__ == "__main__":
    main()
