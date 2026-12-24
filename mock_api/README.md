# Mock API — Mercado Libre ETL

Simulador local en Flask para demostrar consumo REST sin depender de la autorización de Mercado Libre. No es un servicio oficial. No contiene información real ni credenciales y no reproduce OAuth 2.0. Todos los resultados, ventas y cotizaciones son sintéticos. El objetivo es validar la lógica técnica; no obtener conclusiones de mercado.

## Instalación (Windows, PowerShell)

Copiar la carpeta `mock_api` dentro del repositorio `mercadolibre-etl`. Abrir la raíz del repositorio desde Cursor:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r mock_api/requirements.txt
python mock_api/app.py
```

Si PowerShell impide activar el entorno, no es necesario modificar la política del sistema: usar `.\.venv\Scripts\python.exe -m pip install -r mock_api/requirements.txt` y `.\.venv\Scripts\python.exe mock_api/app.py`.

Mantener la terminal abierta. La API escucha solo en `http://127.0.0.1:5000`. En Postman crear una solicitud nueva sin autorización (Auth Type: No Auth).

## Endpoints de prueba

| Método | Ruta | Resultado |
|---|---|---|
| GET | /health | Estado del servidor |
| GET | /sites/MLA/search?q=Samsung+Galaxy+S25&condition=new&category=MLA1055&limit=50&offset=0 | Primera página de publicaciones |
| GET | /items/MLA-MOCK-0002 | Detalle del artículo |
| GET | /currencies | ARS y USD |
| GET | /currency_conversions/search?from=ARS&to=USD | Tasa ficticia 0.0008 |

La respuesta search tiene paging.total = 125 para el filtro anterior. Los offsets 0, 50 y 100 devuelven 50, 50 y 25 registros respectivamente. El dataset completo contiene 150 registros: 125 S25 nuevos, 10 S25 usados, 10 S24 nuevos y 5 fundas. Se incluyen vendedores repetidos, garantías desconocidas y ventas faltantes. La búsqueda usa coincidencia simple por palabras, no reproduce el algoritmo de Mercado Libre.

La API devuelve 400 para paginación inválida, 404 para ítems inexistentes y, opcionalmente, 401 para credenciales locales inválidas. Todas las respuestas llevan el encabezado X-Data-Source: mock-synthetic.

## Autenticación local opcional

Para comprobar el manejo de HTTP 401 localmente, antes de arrancar el servidor, ejecutar `$env:MOCK_API_TOKEN = "mi-token-local-de-prueba"`. En Postman seleccionar Bearer Token e ingresar ese mismo valor. No usar un token real de Mercado Libre. Para volver al modo sin autenticación, detener el servidor, ejecutar `Remove-Item Env:MOCK_API_TOKEN` y reiniciarlo.

## Tests

```powershell
python -m unittest discover -s mock_api -p "test_*.py" -v
```

## Integración posterior con ETL

Usar `api_base_url = http://127.0.0.1:5000` en un perfil de configuración mock. El ETL realizará peticiones HTTP GET con requests, paginará por bloques de 50, recuperará el detalle por ID, consultará las tasas, transformará y cargará a PostgreSQL. Registrar la fuente mock explícitamente; no mezclar resultados sintéticos con datos reales. Cambiar a la API real requiere autorización, validar contratos y disponibilidad de los endpoints y probar de nuevo. El mock no garantiza compatibilidad completa con la API oficial.

## Colección de Postman

Importar `mock_api/MercadoLibre_Mock.postman_collection.json` desde Import en Postman. La colección ofrece las tres páginas de búsqueda, consultas de detalle, monedas y conversión, y casos de error; incluye aserciones sobre los estados HTTP y la paginación. No enviar credenciales reales.
