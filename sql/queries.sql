-- ==========================================================
-- PROYECTO: Mercado Libre Analytics ETL
-- OBJETIVO: Análisis de publicaciones de Samsung Galaxy S25
-- ORIGEN: Mock API - Datos simulados
-- MOTOR DE BASE DE DATOS: PostgreSQL
-- ==========================================================


-- ==========================================================
-- 1. VALIDACIÓN DE REGISTROS ALMACENADOS
-- ==========================================================

SELECT 'monedas' AS tabla, COUNT(*) AS registros
FROM monedas

UNION ALL

SELECT 'tipos_cambio', COUNT(*)
FROM tipos_cambio

UNION ALL

SELECT 'publicaciones', COUNT(*)
FROM publicaciones;


-- ==========================================================
-- 2. VALIDACIÓN DEL HISTÓRICO DE EJECUCIONES (JOB_RUN)
-- Permite identificar la cantidad de registros por corrida.
-- ==========================================================

SELECT
    job_run,
    source,
    COUNT(*) AS publicaciones
FROM publicaciones
GROUP BY job_run, source
ORDER BY job_run DESC;


-- ==========================================================
-- 3. VISTA DE LA ÚLTIMA EJECUCIÓN
-- Evita contabilizar publicaciones de corridas anteriores
-- y garantiza que solo se analicen datos simulados.
-- ==========================================================

CREATE OR REPLACE VIEW publicaciones_actuales_mock AS
SELECT *
FROM publicaciones
WHERE source = 'mock'
AND job_run = (
    SELECT MAX(job_run)
    FROM publicaciones
    WHERE source = 'mock'
);


-- ==========================================================
-- PREGUNTA 1:
-- ¿Hay vendedores con múltiples publicaciones?
-- En caso afirmativo, ¿cuántas tienen?
-- ==========================================================

SELECT
    seller_id,
    COUNT(*) AS cantidad_publicaciones
FROM publicaciones_actuales_mock
GROUP BY seller_id
HAVING COUNT(*) > 1
ORDER BY cantidad_publicaciones DESC, seller_id;


-- ==========================================================
-- PREGUNTA 2:
-- ¿Cuál es el promedio de ventas por vendedor?
-- Se consideran únicamente los datos de ventas disponibles.
-- ==========================================================

SELECT
    seller_id,
    COUNT(*) AS publicaciones,
    COUNT(sold_quantity) AS publicaciones_con_dato,
    SUM(sold_quantity) AS ventas_totales_conocidas,
    ROUND(AVG(sold_quantity), 2) AS promedio_ventas
FROM publicaciones_actuales_mock
GROUP BY seller_id
ORDER BY promedio_ventas DESC;


-- Consulta complementaria:
-- Promedio de ventas acumuladas conocidas entre vendedores.

SELECT
    ROUND(AVG(ventas_totales), 2)
        AS promedio_ventas_por_seller
FROM (
    SELECT
        seller_id,
        SUM(sold_quantity) AS ventas_totales
    FROM publicaciones_actuales_mock
    GROUP BY seller_id
) AS ventas;


-- ==========================================================
-- PREGUNTA 3:
-- ¿Cuál es el precio promedio en dólares?
-- ==========================================================

SELECT
    ROUND(AVG(price_usd), 2) AS precio_promedio_usd
FROM publicaciones_actuales_mock;


-- ==========================================================
-- PREGUNTA 4:
-- ¿Qué porcentaje de artículos tiene garantía?
-- Se diferencia entre garantías existentes, inexistentes
-- y aquellas cuya información no está disponible.
-- ==========================================================

SELECT
    COUNT(*) AS total_publicaciones,

    COUNT(*) FILTER (
        WHERE has_warranty = TRUE
    ) AS con_garantia,

    COUNT(*) FILTER (
        WHERE has_warranty = FALSE
    ) AS sin_garantia,

    COUNT(*) FILTER (
        WHERE has_warranty IS NULL
    ) AS garantia_desconocida,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE has_warranty = TRUE
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS porcentaje_sobre_total,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE has_warranty = TRUE
        ) / NULLIF(COUNT(has_warranty), 0),
        2
    ) AS porcentaje_sobre_datos_conocidos

FROM publicaciones_actuales_mock;


-- ==========================================================
-- PREGUNTA 5:
-- ¿Qué métodos de shipping ofrecen los vendedores?
-- Incluye modalidad, tipo logístico, envío gratuito
-- y disponibilidad de retiro en tienda.
-- ==========================================================

SELECT
    shipping_mode,
    logistic_type,
    COUNT(*) AS cantidad_publicaciones,
    COUNT(DISTINCT seller_id) AS vendedores,

    COUNT(*) FILTER (
        WHERE free_shipping = TRUE
    ) AS envio_gratis,

    COUNT(*) FILTER (
        WHERE store_pick_up = TRUE
    ) AS retiro_en_tienda

FROM publicaciones_actuales_mock
GROUP BY shipping_mode, logistic_type
ORDER BY cantidad_publicaciones DESC, logistic_type;


-- ==========================================================
-- FIN DEL SCRIPT
-- ==========================================================