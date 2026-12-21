Mercado Libre Analytics ETL

Descripción del proyecto

Desarrollo de una automatización ETL (Extract, Transform, Load) utilizando Python y las APIs oficiales de Mercado Libre, orientada a la extracción, transformación y almacenamiento de información de publicaciones autorizadas en Argentina.

El proyecto tiene como finalidad analizar publicaciones de productos Samsung Galaxy S25, generando indicadores que faciliten el análisis comercial y la toma de decisiones.

Funcionalidades previstas

Integración con las APIs REST de Mercado Libre mediante OAuth 2.0.

Extracción automatizada con paginación de 50 registros.

Filtrado de productos nuevos.

Identificación de vendedores con múltiples publicaciones.

Análisis del promedio de ventas por vendedor.

Conversión de precios de pesos argentinos a dólares.

Identificación de garantías y métodos de envío.

Almacenamiento de información histórica en PostgreSQL.

Generación de indicadores mediante consultas SQL.

Visualización de resultados mediante Looker Studio.

Tecnologías utilizadas

Python

REST API

OAuth 2.0

PostgreSQL

SQL

Postman

Git y GitHub

Looker Studio

Arquitectura

Mercado Libre API → Python ETL → PostgreSQL → SQL Analytics → Looker Studio.

Seguridad

Las credenciales y los datos de conexión serán administrados mediante variables de entorno, evitando su exposición en el código fuente.

La integración será exclusivamente de lectura, respetando los permisos y las restricciones de acceso establecidos por Mercado Libre.

Estado del proyecto

En desarrollo.

Proyecto realizado con fines de aprendizaje y evaluación técnica, orientado a demostrar conocimientos de automatización, integración de APIs, ingeniería de datos y análisis de información.
