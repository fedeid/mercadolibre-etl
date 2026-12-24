# Mercado Libre Analytics ETL | Samsung Galaxy S25

Proyecto de integración de APIs REST, procesamiento ETL con Python, almacenamiento histórico en PostgreSQL y análisis comercial mediante SQL y Google Data Studio (anteriormente Looker Studio).

> **Alcance de la entrega:** el pipeline está validado de punta a punta con una API Mock local y datos completamente sintéticos. No se presentan como datos reales de Mercado Libre ni como indicadores del mercado argentino.

## 1. Objetivo y limitación de acceso

El objetivo original fue consultar las APIs oficiales de Mercado Libre para analizar publicaciones nuevas de Samsung Galaxy S25 en Argentina. Durante la configuración de OAuth 2.0 se encontró un bloqueo de autorización de la aplicación, por lo que no fue posible validar la integración con la API real.

Para evitar depender de ese bloqueo, se implementó un servidor Flask que simula los endpoints necesarios. Esto permite reproducir la extracción HTTP, paginación, transformación, persistencia y análisis de datos de forma local y determinista. La simulación no implementa OAuth 2.0 ni garantiza compatibilidad completa con la API oficial. Una integración real requiere obtener autorización y volver a validar los contratos, permisos y disponibilidad de los endpoints.

## 2. Arquitectura

```mermaid
flowchart LR
    A["Mock API REST · Flask"] --> B["Extract · Python"]
    B --> C["Transform · Python"]
    C --> D["Load · psycopg2"]
    D --> E[("PostgreSQL")]
    E --> F["Consultas SQL"]
    F --> G["CSV · exportación manual"]
    G --> H["Google Sheets"]
    H --> I["Data Studio"]
```

- **Extract:** consulta por HTTP GET, pagina de a 50 registros y recupera el detalle, las monedas y la cotización.
- **Transform:** filtra publicaciones nuevas del modelo y categoría buscados, normaliza precios en USD y conserva los valores desconocidos como nulos.
- **Load:** carga las tres tablas mediante una transacción PostgreSQL; ante errores, revierte la operación.
- **Trazabilidad:** todas las filas de una ejecución comparten un `job_run` en UTC y una fuente `source = 'mock'`. Se conserva el histórico sin mezclar ejecuciones en los indicadores actuales.
- **Visualización:** exportación de la última ejecución a CSV y carga manual en Google Sheets. El dashboard no está conectado directamente a PostgreSQL ni se actualiza automáticamente con cada ejecución del ETL.

## 3. Tecnologías

Python 3.12, Flask, requests, psycopg2-binary, python-dotenv, PostgreSQL, SQL, Postman, DBeaver, Git/GitHub, Google Sheets y Google Data Studio.

## 4. Requisitos e instalación

Requisitos: Python 3.12, PostgreSQL local, Git y un cliente SQL (DBeaver o psql). Postman es opcional.

Clonar este repositorio mediante su URL de GitHub y abrir su carpeta raíz. Los comandos siguientes están preparados para Windows PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Ejecutar `Copy-Item` solamente si todavía no existe un archivo `.env`. Si PowerShell impide activar el entorno virtual, se puede utilizar directamente `.\.venv\Scripts\python.exe` en lugar de modificar la política del sistema.

### Configurar la base de datos

1. Iniciar PostgreSQL.
2. Conectarse a la base de datos administrativa `postgres` desde DBeaver y ejecutar:

```sql
CREATE DATABASE mercadolibre;
```

Si la base ya existe, no es necesario volver a crearla.

3. Abrir un editor SQL conectado a la base `mercadolibre` (esquema `public`) y ejecutar el script completo [sql/create_tables.sql](sql/create_tables.sql).
4. Completar el archivo local `.env` con los datos de conexión de la instalación:

```dotenv
DB_HOST=localhost
DB_PORT=5432
DB_NAME=mercadolibre
DB_USER=postgres
DB_PASSWORD=your_password_here
```

Reemplazar el ejemplo de contraseña por la contraseña local. No subir `.env` a GitHub. Se proporciona [.env.example](.env.example) como plantilla.

### Configuración de extracción

El archivo [config.json](config.json) centraliza los parámetros del ETL. La configuración de prueba utiliza el servidor local `http://127.0.0.1:5000`, el sitio `MLA`, la búsqueda Samsung Galaxy S25, la categoría `MLA1055`, condición `new`, paginación de 50 registros y moneda objetivo USD.

## 5. Ejecutar el ETL

Abrir dos terminales en la raíz del proyecto con el entorno virtual activado.

**Terminal 1 — iniciar la API Mock:**

```powershell
.\.venv\Scripts\Activate.ps1
python mock_api/app.py
```

Mantener esta terminal abierta. El servidor escucha en `http://127.0.0.1:5000`. Se utiliza el modo local sin autenticación por defecto.

**Terminal 2 — comprobar la conexión y ejecutar:**

```powershell
.\.venv\Scripts\Activate.ps1
python src/load.py
python src/main.py
```

El resultado esperado de una ejecución exitosa es de 125 publicaciones extraídas, transformadas y cargadas, dos monedas y un tipo de cambio. Cada nueva ejecución genera su propio `job_run`.

Luego, en DBeaver, ejecutar [sql/queries.sql](sql/queries.sql) en la base `mercadolibre` para validar las filas, crear la vista de última ejecución y consultar los indicadores.

## 6. Endpoints de la API Mock

| Método | Endpoint | Propósito |
|---|---|---|
| GET | `/health` | Verificar disponibilidad |
| GET | `/sites/MLA/search` | Buscar publicaciones y paginar |
| GET | `/items/{id}` | Obtener detalle de una publicación |
| GET | `/currencies` | Consultar monedas |
| GET | `/currency_conversions/search?from=ARS&to=USD` | Consultar tasa de conversión |

Ejemplo de búsqueda:

```text
http://127.0.0.1:5000/sites/MLA/search?q=Samsung%20Galaxy%20S25&condition=new&category=MLA1055&limit=50&offset=0
```

El conjunto sintético contiene 150 registros: 125 Samsung Galaxy S25 nuevos, 10 S25 usados, 10 S24 nuevos y 5 fundas. Los filtros seleccionan 125 publicaciones en páginas de 50, 50 y 25. La tasa ficticia ARS → USD es 0,0008 (1 USD = 1.250 ARS). Los valores en USD se conservan y los precios en ARS se convierten multiplicando por la tasa. No es una cotización real.

Las respuestas incluyen el encabezado `X-Data-Source: mock-synthetic`. Para explorar los endpoints, importar la [colección de Postman](mock_api/MercadoLibre_Mock.postman_collection.json). La documentación específica del servidor está en [mock_api/README.md](mock_api/README.md).

## 7. Modelo de datos

El DDL completo y ejecutable se encuentra en [sql/create_tables.sql](sql/create_tables.sql).

| Tabla | Clave primaria | Contenido |
|---|---|---|
| monedas | currency_id, job_run, source | Identificador y descripción de moneda por ejecución |
| tipos_cambio | currency_from, currency_to, job_run, source | Cotización y par de monedas |
| publicaciones | item_id, job_run, source | Vendedor, título, precios, moneda, ventas, condición, garantía y modalidad de envío |

```mermaid
erDiagram
    MONEDAS ||--o{ PUBLICACIONES : "moneda original"
    MONEDAS ||--o{ TIPOS_CAMBIO : "moneda origen"
    MONEDAS ||--o{ TIPOS_CAMBIO : "moneda destino"
    MONEDAS {
        varchar currency_id PK
        text description
        timestamptz job_run PK
        varchar source PK
    }
    TIPOS_CAMBIO {
        varchar currency_from PK,FK
        varchar currency_to PK,FK
        numeric rate
        timestamptz job_run PK,FK
        varchar source PK,FK
    }
    PUBLICACIONES {
        varchar item_id PK
        bigint seller_id
        text title
        numeric price
        varchar currency_id FK
        numeric price_usd
        integer sold_quantity
        varchar condition
        boolean has_warranty
        varchar shipping_mode
        varchar logistic_type
        boolean free_shipping
        boolean store_pick_up
        timestamptz job_run PK,FK
        varchar source PK,FK
    }
```

Las claves foráneas incluyen moneda, ejecución y fuente para mantener consistencia. Los precios y las cantidades vendidas no pueden ser negativos cuando se conocen, la tasa debe ser positiva y las publicaciones deben ser nuevas. Los valores nulos de ventas y garantía se mantienen como desconocidos, no como cero ni como false.

<details>
<summary>Ver DDL de las tres tablas</summary>

```sql
CREATE TABLE IF NOT EXISTS monedas (
    currency_id VARCHAR(10) NOT NULL,
    description TEXT,
    job_run TIMESTAMPTZ NOT NULL,
    source VARCHAR(20) NOT NULL,
    PRIMARY KEY (currency_id, job_run, source)
);

CREATE TABLE IF NOT EXISTS tipos_cambio (
    currency_from VARCHAR(10) NOT NULL,
    currency_to VARCHAR(10) NOT NULL,
    rate NUMERIC(20,10) NOT NULL,
    job_run TIMESTAMPTZ NOT NULL,
    source VARCHAR(20) NOT NULL,
    PRIMARY KEY (currency_from, currency_to, job_run, source),
    FOREIGN KEY (currency_from, job_run, source)
        REFERENCES monedas(currency_id, job_run, source),
    FOREIGN KEY (currency_to, job_run, source)
        REFERENCES monedas(currency_id, job_run, source),
    CHECK (rate > 0)
);

CREATE TABLE IF NOT EXISTS publicaciones (
    item_id VARCHAR(30) NOT NULL,
    seller_id BIGINT NOT NULL,
    title TEXT NOT NULL,
    price NUMERIC(18,2) NOT NULL,
    currency_id VARCHAR(10) NOT NULL,
    price_usd NUMERIC(18,2) NOT NULL,
    sold_quantity INTEGER,
    condition VARCHAR(20) NOT NULL,
    has_warranty BOOLEAN,
    shipping_mode VARCHAR(30),
    logistic_type VARCHAR(50),
    free_shipping BOOLEAN,
    store_pick_up BOOLEAN,
    job_run TIMESTAMPTZ NOT NULL,
    source VARCHAR(20) NOT NULL,
    PRIMARY KEY (item_id, job_run, source),
    FOREIGN KEY (currency_id, job_run, source)
        REFERENCES monedas(currency_id, job_run, source),
    CHECK (condition = 'new'),
    CHECK (price >= 0),
    CHECK (price_usd >= 0),
    CHECK (sold_quantity >= 0)
);
```

</details>

## 8. Consultas SQL y resultados

Para no duplicar publicaciones al analizar el histórico, se utiliza la vista:

```sql
CREATE OR REPLACE VIEW publicaciones_actuales_mock AS
SELECT *
FROM publicaciones
WHERE source = 'mock'
AND job_run = (
    SELECT MAX(job_run)
    FROM publicaciones
    WHERE source = 'mock'
);
```

Las consultas completas se encuentran en [sql/queries.sql](sql/queries.sql). Los resultados siguientes corresponden exclusivamente al dataset sintético.

### 1. ¿Hay vendedores con múltiples publicaciones? ¿Cuántas tienen?

```sql
SELECT
    seller_id,
    COUNT(*) AS cantidad_publicaciones
FROM publicaciones_actuales_mock
GROUP BY seller_id
HAVING COUNT(*) > 1
ORDER BY cantidad_publicaciones DESC, seller_id;
```

**Resultado:** cinco vendedores (900001 a 900005), con 25 publicaciones cada uno.

### 2. ¿Cuál es el promedio de ventas por vendedor?

```sql
SELECT
    seller_id,
    COUNT(*) AS publicaciones,
    COUNT(sold_quantity) AS publicaciones_con_dato,
    SUM(sold_quantity) AS ventas_totales_conocidas,
    ROUND(AVG(sold_quantity), 2) AS promedio_ventas
FROM publicaciones_actuales_mock
GROUP BY seller_id
ORDER BY promedio_ventas DESC;
```

| Vendedor | Publicaciones | Con dato de ventas | Ventas acumuladas conocidas | Promedio por publicación con dato |
|---|---:|---:|---:|---:|
| 900004 | 25 | 24 | 1.276 | 53,17 |
| 900001 | 25 | 23 | 1.190 | 51,74 |
| 900003 | 25 | 23 | 1.176 | 51,13 |
| 900005 | 25 | 23 | 1.162 | 50,52 |
| 900002 | 25 | 24 | 1.180 | 49,17 |

117 publicaciones tienen datos de ventas y ocho no. La suma conocida es 5.984 unidades. Como indicador adicional, el promedio de las ventas acumuladas conocidas entre los cinco vendedores es 1.196,80 unidades.

```sql
SELECT ROUND(AVG(ventas_totales), 2) AS promedio_ventas_por_seller
FROM (
    SELECT seller_id, SUM(sold_quantity) AS ventas_totales
    FROM publicaciones_actuales_mock
    GROUP BY seller_id
) AS ventas;
```

Las ventas son acumuladas según el dato simulado, no ventas por día ni por período.

### 3. ¿Cuál es el precio promedio en dólares?

```sql
SELECT ROUND(AVG(price_usd), 2) AS precio_promedio_usd
FROM publicaciones_actuales_mock;
```

**Resultado:** USD 773,66 por publicación.

### 4. ¿Qué porcentaje de artículos tiene garantía?

```sql
SELECT
    COUNT(*) AS total_publicaciones,
    COUNT(*) FILTER (WHERE has_warranty = TRUE) AS con_garantia,
    COUNT(*) FILTER (WHERE has_warranty = FALSE) AS sin_garantia,
    COUNT(*) FILTER (WHERE has_warranty IS NULL) AS garantia_desconocida,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE has_warranty = TRUE)
        / NULLIF(COUNT(*), 0), 2
    ) AS porcentaje_sobre_total,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE has_warranty = TRUE)
        / NULLIF(COUNT(has_warranty), 0), 2
    ) AS porcentaje_sobre_datos_conocidos
FROM publicaciones_actuales_mock;
```

| Estado | Publicaciones | Porcentaje del total |
|---|---:|---:|
| Con garantía | 86 | 68,80% |
| Sin garantía | 26 | 20,80% |
| Desconocida | 13 | 10,40% |

El porcentaje con garantía sobre los 112 registros cuya garantía se conoce es 76,79%.

### 5. ¿Qué métodos de shipping ofrecen los vendedores?

```sql
SELECT
    shipping_mode,
    logistic_type,
    COUNT(*) AS cantidad_publicaciones,
    COUNT(DISTINCT seller_id) AS vendedores,
    COUNT(*) FILTER (WHERE free_shipping = TRUE) AS envio_gratis,
    COUNT(*) FILTER (WHERE store_pick_up = TRUE) AS retiro_en_tienda
FROM publicaciones_actuales_mock
GROUP BY shipping_mode, logistic_type
ORDER BY cantidad_publicaciones DESC, logistic_type;
```

| Modalidad | Tipo logístico | Publicaciones | Vendedores | Envío gratis | Retiro en tienda |
|---|---|---:|---:|---:|---:|
| me2 | cross_docking | 25 | 5 | 17 | 6 |
| me2 | drop_off | 25 | 5 | 17 | 6 |
| me2 | fulfillment | 25 | 5 | 17 | 7 |
| me2 | self_service | 25 | 5 | 16 | 6 |
| me2 | xd_drop_off | 25 | 5 | 16 | 7 |

83 publicaciones ofrecen envío gratuito (66,40%) y 32 ofrecen retiro en tienda (25,60%). Ambos atributos pueden coexistir.

## 9. Dashboard

[Ver dashboard interactivo en Google Data Studio](https://datastudio.google.com/reporting/d5c4befe-d3fc-4881-9856-96579d0cdb52)

### Vista del dashboard

#### Resumen general de publicaciones y vendedores

![Dashboard - Resumen general](docs/dashboard_resumen.png)

#### Análisis logístico y opciones de entrega

![Dashboard - Análisis logístico](docs/dashboard_logistica.png)


El informe incluye siete indicadores, gráficos de ventas, garantías y logística, tabla comparativa de vendedores y filtros de vendedor, garantía, tipo logístico y moneda original.

Para reproducir la fuente, exportar el siguiente resultado desde PostgreSQL en formato CSV con encabezados, coma como delimitador, UTF-8 y valores nulos vacíos:

```sql
SELECT
    item_id,
    seller_id::TEXT AS seller_id,
    title,
    price,
    currency_id,
    price_usd,
    sold_quantity,
    condition,
    CASE
        WHEN has_warranty = TRUE THEN 'Con garantía'
        WHEN has_warranty = FALSE THEN 'Sin garantía'
        ELSE 'Desconocida'
    END AS garantia,
    shipping_mode,
    logistic_type,
    free_shipping,
    store_pick_up,
    job_run,
    source
FROM publicaciones_actuales_mock
ORDER BY item_id;
```

Importar el CSV en Google Sheets (utilizar punto decimal y separador coma) y conectar la hoja a Data Studio, usando la primera fila como encabezados. Para actualizar el informe tras una nueva ejecución, repetir la exportación y reemplazar los datos anteriores de la hoja, sin anexar filas de corridas históricas.

## 10. Validaciones y pruebas

| Prueba | Resultado observado durante el desarrollo |
|---|---|
| Endpoints REST y paginación mediante Postman | Respuestas válidas y 125 publicaciones filtradas |
| Pruebas unitarias de la API Mock | 6 pruebas exitosas |
| Ejecución completa del ETL | 125 publicaciones, 2 monedas, 1 tipo de cambio |
| Persistencia histórica | Dos ejecuciones de 125 publicaciones cada una |
| API detenida | Error de conexión y código de salida 1 |
| Rollback por clave duplicada | 0 filas persistidas en las tres tablas para la ejecución de prueba |
| Consultas SQL y dashboard | Indicadores coincidentes; filtro por vendedor y restablecimiento validados |

Ejecutar las pruebas desde la raíz del proyecto:

```powershell
python -m unittest discover -s mock_api -p "test_*.py" -v
python -m unittest discover -s tests -p "test_*.py" -v
```

La segunda suite requiere PostgreSQL activo, las tablas creadas y el archivo `.env` configurado. Se recomienda una base de prueba local. Esta prueba provoca intencionalmente una violación de clave única y verifica que ninguna fila de esa transacción permanezca en la base de datos.

## 11. Estructura del repositorio

```text
mercadolibre-etl/
├── mock_api/
│   ├── app.py
│   ├── test_app.py
│   ├── requirements.txt
│   ├── README.md
│   └── MercadoLibre_Mock.postman_collection.json
├── src/
│   ├── extract.py
│   ├── transform.py
│   ├── load.py
│   └── main.py
├── sql/
│   ├── create_tables.sql
│   └── queries.sql
├── tests/
│   └── test_load_integration.py
├── .env.example
├── .gitignore
├── config.json
├── requirements.txt
└── README.md
```

## 12. Seguridad y consideraciones

- Las credenciales de PostgreSQL se gestionan mediante variables de entorno. El archivo `.env` no se publica.
- El entorno virtual, archivos temporales de Python y logs locales quedan excluidos del repositorio.
- La API Mock escucha únicamente en la interfaz local y no requiere credenciales reales de Mercado Libre.
- El pipeline consume datos mediante operaciones HTTP de lectura, sin modificar recursos remotos.
- Las solicitudes incorporan tiempo de espera y reintentos configurados ante fallos transitorios; la carga utiliza transacciones con commit y rollback.
- Los datos y tipos de cambio son ficticios. Los resultados demuestran el funcionamiento técnico y no deben utilizarse para decisiones comerciales reales.
- La actualización de Google Sheets es manual; la integración real con Mercado Libre y una actualización automatizada del dashboard quedan fuera del alcance validado.

**Autor:** Federico Villar  
**Finalidad:** evaluación técnica y demostración de integración de APIs, automatización, ETL, bases de datos y análisis de información.
