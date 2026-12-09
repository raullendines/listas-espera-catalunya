-- Vistas de indicadores del esquema dw (tarea c1, apartados 5.4 a 5.6 de la PEC2).
-- Requiere 01, 02 y 03. Son vistas: no guardan datos y se recalculan con cada consulta.
-- Las usan el dashboard de Tableau y las comprobaciones de la memoria.

-- 1. Una fila por serie y mes con los nombres de las dimensiones y la variación evaluable (KPI 4).
--    Es la fuente principal del dashboard. Una serie es un tipo de atención en un centro.
CREATE OR REPLACE VIEW dw.v_serie_mensual AS
WITH base AS (
    SELECT
        w.*,
        lag(w.month_id)      OVER s AS prev_month_id,
        lag(w.avg_wait_days) OVER s AS prev_avg_wait_days
    FROM dw.waiting_list w
    WINDOW s AS (PARTITION BY w.specialty_id, w.center_id ORDER BY w.month_id)
)
SELECT
    b.month_id,
    st.code                    AS list_code,
    st.name                    AS list_name,
    sp.specialty_id,
    sp.canonical_name          AS specialty,
    sp.guaranteed_deadline_days,
    c.center_id,
    c.canonical_name           AS center,
    rc.name                    AS current_region,
    rp.name                    AS published_region,
    b.grouping,
    b.patients,
    b.avg_wait_days,
    b.wait_patient_days,
    b.monthly_activity,
    b.cumulative_activity,
    b.activity_label,
    b.is_evaluable,
    b.is_alert,
    -- La variación solo existe en los meses evaluables (consecutivos y con 20 pacientes en ambos)
    CASE WHEN b.is_evaluable THEN b.avg_wait_days - b.prev_avg_wait_days END AS wait_change_days,
    CASE WHEN b.is_evaluable THEN 100 * (b.avg_wait_days - b.prev_avg_wait_days) / b.prev_avg_wait_days END AS wait_change_pct,
    b.source,
    b.source_file
FROM base b
JOIN dw.service_type  st ON st.service_type_id = b.service_type_id
JOIN dw.specialty     sp ON sp.specialty_id = b.specialty_id
JOIN dw.center        c  ON c.center_id = b.center_id
JOIN dw.health_region rc ON rc.health_region_id = c.current_region_id
JOIN dw.health_region rp ON rp.health_region_id = b.published_region_id;


-- 2. KPIs 1, 2, 3 y 5 por mes y lista. La espera se pondera con días-paciente (RF07).
--    Los pacientes son semiaditivos: se suman dentro del mes, nunca entre meses.
CREATE OR REPLACE VIEW dw.v_kpi_mensual_lista AS
SELECT
    w.month_id,
    st.code AS list_code,
    st.name AS list_name,
    sum(w.patients)                                              AS patients,
    sum(w.wait_patient_days) / nullif(sum(w.patients) FILTER (WHERE w.wait_patient_days IS NOT NULL), 0)
                                                                 AS weighted_wait_days,
    sum(w.monthly_activity)                                      AS monthly_activity,
    count(*)                                                     AS series,
    count(*) FILTER (WHERE w.is_evaluable)                       AS evaluable_series,
    count(*) FILTER (WHERE w.is_alert)                           AS alert_series,
    100.0 * count(*) FILTER (WHERE w.is_alert)
          / nullif(count(*) FILTER (WHERE w.is_evaluable), 0)    AS pct_alert_series
FROM dw.waiting_list w
JOIN dw.service_type st ON st.service_type_id = w.service_type_id
GROUP BY w.month_id, st.code, st.name;


-- 3. KPI 5 para toda Cataluña: series en alerta entre series evaluables del mes.
CREATE OR REPLACE VIEW dw.v_alerta_mensual AS
SELECT
    month_id,
    count(*) FILTER (WHERE is_evaluable) AS evaluable_series,
    count(*) FILTER (WHERE is_alert)     AS alert_series,
    100.0 * count(*) FILTER (WHERE is_alert) / nullif(count(*) FILTER (WHERE is_evaluable), 0) AS pct_alert_series
FROM dw.waiting_list
GROUP BY month_id;


-- 4. Grupo de volumen de cada centro dentro de su tipo de atención (apartado 5.5).
--    Volumen: mediana de pacientes del centro en los últimos doce meses publicados.
--    Tres grupos iguales por tipo. Los tipos con menos de seis centros forman un único grupo.
CREATE OR REPLACE VIEW dw.v_grupo_volumen AS
WITH ultimos AS (
    SELECT month_id FROM dw.time WHERE is_published ORDER BY month_id DESC LIMIT 12
),
volumen AS (
    SELECT w.specialty_id, w.center_id,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY w.patients) AS median_patients_12m,
           count(w.patients) AS months_with_data
    FROM dw.waiting_list w
    JOIN ultimos u USING (month_id)
    WHERE w.patients IS NOT NULL
    GROUP BY w.specialty_id, w.center_id
),
con_tamano AS (
    SELECT v.*,
           count(*) OVER (PARTITION BY v.specialty_id) AS centers_in_specialty,
           ntile(3) OVER (PARTITION BY v.specialty_id ORDER BY v.median_patients_12m, v.center_id) AS tercile
    FROM volumen v
)
SELECT
    specialty_id,
    center_id,
    median_patients_12m,
    months_with_data,
    centers_in_specialty,
    CASE WHEN centers_in_specialty < 6 THEN 0 ELSE tercile END AS volume_group,
    CASE WHEN centers_in_specialty < 6 THEN 'Único'
         WHEN tercile = 1 THEN 'Pequeño'
         WHEN tercile = 2 THEN 'Mediano'
         ELSE 'Grande' END AS volume_group_name
FROM con_tamano;


-- 5. KPI 6: posición del centro en su grupo. Diferencia en días entre la espera del centro y la
--    mediana de las esperas de los centros evaluables de su grupo, en el mismo tipo y mes.
CREATE OR REPLACE VIEW dw.v_posicion_grupo AS
WITH evaluables AS (
    SELECT w.month_id, w.specialty_id, w.center_id, w.avg_wait_days, w.patients,
           g.volume_group, g.volume_group_name
    FROM dw.waiting_list w
    JOIN dw.v_grupo_volumen g USING (specialty_id, center_id)
    WHERE w.is_evaluable
),
medianas AS (
    SELECT month_id, specialty_id, volume_group,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY avg_wait_days) AS group_median_wait_days,
           count(*) AS centers_in_group
    FROM evaluables
    GROUP BY month_id, specialty_id, volume_group
)
SELECT
    e.month_id, e.specialty_id, e.center_id, e.volume_group, e.volume_group_name,
    e.patients, e.avg_wait_days,
    m.group_median_wait_days,
    m.centers_in_group,
    e.avg_wait_days - m.group_median_wait_days AS position_vs_group_days
FROM evaluables e
JOIN medianas m USING (month_id, specialty_id, volume_group);


-- 6. Vista plana para Tableau: la serie mensual con su grupo de volumen y su posición en el grupo.
CREATE OR REPLACE VIEW dw.v_dashboard AS
SELECT
    s.*,
    g.volume_group_name,
    g.median_patients_12m,
    p.group_median_wait_days,
    p.centers_in_group,
    p.position_vs_group_days
FROM dw.v_serie_mensual s
LEFT JOIN dw.v_grupo_volumen  g USING (specialty_id, center_id)
LEFT JOIN dw.v_posicion_grupo p USING (month_id, specialty_id, center_id);
