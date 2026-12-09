-- Dimensiones del esquema dw que dependen de otras o no tienen clave subrogada (tarea a6).
-- Requiere haber ejecutado antes 01_dimensiones.sql. Es idempotente.

-- Un mes por fila. month_id es el primer dia del mes. Año y mes se derivan de month_id para que no se contradigan.
CREATE TABLE IF NOT EXISTS dw.time (
    month_id     date PRIMARY KEY CHECK (extract(day FROM month_id) = 1),
    year         integer GENERATED ALWAYS AS (extract(year FROM month_id)::integer) STORED,
    month        integer GENERATED ALWAYS AS (extract(month FROM month_id)::integer) STORED,
    is_published boolean NOT NULL
);

CREATE TABLE IF NOT EXISTS dw.center (
    center_id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    canonical_name    text NOT NULL UNIQUE,
    current_region_id integer NOT NULL REFERENCES dw.health_region (health_region_id)
);

-- Un mismo nombre de tipo puede existir en listas distintas, por eso la unicidad es por lista.
CREATE TABLE IF NOT EXISTS dw.specialty (
    specialty_id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    service_type_id         integer NOT NULL REFERENCES dw.service_type (service_type_id),
    canonical_name          text NOT NULL,
    guaranteed_deadline_days integer,
    first_month             date,
    last_month              date,
    UNIQUE (service_type_id, canonical_name)
);

-- Cada nombre publicado de un centro. Motivo y confianza solo existen en las equivalencias no triviales.
CREATE TABLE IF NOT EXISTS dw.center_alias (
    published_name text PRIMARY KEY,
    center_id      integer NOT NULL REFERENCES dw.center (center_id),
    reason         text,
    confidence     text
);
