-- Dimensiones sin dependencias del esquema dw (tarea a6, capitulo 5 de la memoria).
-- Es idempotente: se puede ejecutar varias veces sin error.

CREATE TABLE IF NOT EXISTS dw.health_region (
    health_region_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name             text NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS dw.service_type (
    service_type_id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code            text NOT NULL UNIQUE,
    name            text NOT NULL
);
