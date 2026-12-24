import json
import logging
import requests

from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# 1. Configurar el logger
logger = logging.getLogger(__name__)


# 2. Leer el archivo de configuración
config_path = Path(__file__).resolve().parent.parent / "config.json"

with open(config_path, encoding="utf-8") as file:
    config = json.load(file)


# 3. Configurar reintentos automáticos
retry_strategy = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
    raise_on_status=False
)


# 4. Crear una sesión HTTP reutilizable
session = requests.Session()

adapter = HTTPAdapter(max_retries=retry_strategy)

session.mount("http://", adapter)
session.mount("https://", adapter)


# 5. Función reutilizable para consumir la API
def api_get(endpoint, params=None):

    url = config["api_base_url"] + endpoint

    try:

        response = session.get(
            url,
            params=params,
            timeout=config["timeout"]
        )

        response.raise_for_status()

        # Validar el origen de datos
        if config["source"] == "mock":

            if response.headers.get(
                "X-Data-Source"
            ) != "mock-synthetic":

                raise ValueError(
                    "Origen de datos inesperado"
                )

        return response.json()

    except requests.exceptions.RequestException:

        logger.error(
            "Error HTTP consultando endpoint: %s",
            endpoint
        )

        raise


# 6. Extraer publicaciones mediante paginación
def extract_items():

    items = []
    offset = 0
    limit = config["page_size"]

    while offset < config["max_records"]:

        params = {
            "q": config["search_query"],
            "condition": config["condition"],
            "category": config["category_id"],
            "limit": limit,
            "offset": offset
        }

        data = api_get(
            config["search_endpoint"],
            params
        )

        results = data["results"]
        total = data["paging"]["total"]

        if not results:
            break

        items.extend(results)

        logger.info(
            "Offset: %s | Registros obtenidos: %s",
            offset,
            len(results)
        )

        offset += limit

        if offset >= total:
            break

    return items[:config["max_records"]]


# 7. Obtener el detalle de cada publicación
def extract_item_details(items):

    details = []
    processed_ids = set()

    for item in items:

        item_id = item["id"]

        if item_id in processed_ids:
            continue

        endpoint = (
            config["items_endpoint"] + "/" + item_id
        )

        detail = api_get(endpoint)

        details.append(detail)
        processed_ids.add(item_id)

    logger.info(
        "Detalles extraídos: %s",
        len(details)
    )

    return details


# 8. Consultar las monedas disponibles
def extract_currencies():

    return api_get(
        config["currencies_endpoint"]
    )


# 9. Consultar el tipo de cambio
def extract_exchange_rate():

    params = {
        "from": "ARS",
        "to": config["target_currency"]
    }

    return api_get(
        config["conversion_endpoint"],
        params
    )


# 10. Prueba independiente de extracción
if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO
    )

    items = extract_items()
    details = extract_item_details(items)
    currencies = extract_currencies()
    exchange_rate = extract_exchange_rate()

    logger.info("Publicaciones: %s", len(items))
    logger.info("Detalles: %s", len(details))
    logger.info("Monedas: %s", len(currencies))
    logger.info("Cambio: %s", exchange_rate["rate"])