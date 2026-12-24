-- Tabla de hechos, conciliacion y registro de ejecuciones del esquema dw (tarea a6b).
-- Requiere 00_control.sql, 01_dimensiones.sql y 02_dimensiones_dependientes.sql. Es idempotente.
-- Grano de waiting_list: un tipo de atencion en un centro y un mes (la lista la fija el tipo).
-- Comprobado en la serie unificada: no hay duplicados por mes, lista, tipo y centro con los nombres publicados.

CREATE TABLE IF NOT EXISTS dw.waiting_list (
    month_id            date    NOT NULL REFERENCES dw.time (month_id),
    center_id           integer NOT NULL REFERENCES dw.center (center_id),
    specialty_id        integer NOT NULL REFERENCES dw.specialty (specialty_id),
    published_region_id integer NOT NULL REFERENCES dw.health_region (health_region_id),
    service_type_id     integer NOT NULL REFERENCES dw.service_type (service_type_id),
    grouping            text,
    patients            integer CHECK (patients >= 0),
    pct_men             numeric(5,2) CHECK (pct_men BETWEEN 0 AND 100),
    pct_women           numeric(5,2) CHECK (pct_women BETWEEN 0 AND 100),
    avg_wait_days       numeric(8,2) CHECK (avg_wait_days >= 0),
    wait_patient_days   numeric(14,2),
    cumulative_activity integer CHECK (cumulative_activity >= 0),
    monthly_activity    integer,
    activity_label      text,
    source              text    NOT NULL CHECK (source IN ('csv', 'excel', 'xml')),
    source_file         text    NOT NULL,
    is_evaluable        boolean NOT NULL DEFAULT false,
    is_alert            boolean NOT NULL DEFAULT false,
    PRIMARY KEY (month_id, center_id, specialty_id)
);

-- Una fila por comparacion entre un total publicado y la suma del detalle (RF04).
-- Las claves a las dimensiones son opcionales porque cada nivel de total fija solo algunas.
CREATE TABLE IF NOT EXISTS dw.reconciliation (
    reconciliation_id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_file         text NOT NULL,
    month_id            date    REFERENCES dw.time (month_id),
    service_type_id     integer REFERENCES dw.service_type (service_type_id),
    specialty_id        integer REFERENCES dw.specialty (specialty_id),
    center_id           integer REFERENCES dw.center (center_id),
    health_region_id    integer REFERENCES dw.health_region (health_region_id),
    level               text NOT NULL,
    grouping            text,
    join_origin         text,
    detail_rows         integer,
    patients_published  integer,
    patients_computed   integer,
    patients_unknown    integer,
    patients_difference integer,
    patients_status     text,
    activity_published  integer,
    activity_computed   integer,
    activity_unknown    integer,
    activity_difference integer,
    activity_status     text
);

-- Recuento por formato de la ultima carga registrada (RF03). El historial completo esta en control.etl_run.
CREATE OR REPLACE VIEW dw.etl_run AS
SELECT
    r.run_id,
    r.started_at AS run_at,
    s.source,
    s.rows_read,
    s.rows_loaded,
    s.rows_discarded,
    r.notes
FROM control.etl_run r
JOIN control.etl_run_source s USING (run_id)
WHERE r.run_id = (SELECT max(run_id) FROM control.etl_run_source);
