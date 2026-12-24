-- Historial de cargas (RF03). Vive en el esquema control porque dw se borra en cada reconstruccion.
-- Es idempotente y nunca borra filas: una carga nueva solo añade registros.

CREATE SCHEMA IF NOT EXISTS control;

-- Una fila por ejecucion, tambien si falla. Una fila que se queda en 'running' es una carga interrumpida.
CREATE TABLE IF NOT EXISTS control.etl_run (
    run_id      integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    started_at  timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    status      text NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'completed', 'failed')),
    first_month date,
    last_month  date,
    notes       text,
    error       text
);

-- Filas leidas, cargadas y descartadas de cada formato en cada ejecucion.
CREATE TABLE IF NOT EXISTS control.etl_run_source (
    run_id         integer NOT NULL REFERENCES control.etl_run (run_id),
    source         text NOT NULL CHECK (source IN ('csv', 'excel', 'xml')),
    source_files   integer NOT NULL,
    rows_read      integer NOT NULL,
    rows_loaded    integer NOT NULL,
    rows_discarded integer NOT NULL,
    PRIMARY KEY (run_id, source)
);
