import logging

from pathlib import Path
from datetime import datetime, timezone

from extract import (
    config,
    extract_items,
    extract_item_details,
    extract_currencies,
    extract_exchange_rate,
    session
)

from transform import transform_items
from load import load_data


# 1. Configurar el registro de ejecuciones
log_path = Path(__file__).resolve().parent.parent / "etl.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(log_path, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


# 2. Orquestar el proceso ETL
def main():

    job_run = datetime.now(timezone.utc)

    logger.info("Inicio del proceso ETL")
    logger.info("JOB_RUN: %s", job_run)
    logger.info("Origen de datos: %s", config["source"])


    # 3. Etapa Extract
    logger.info("Iniciando extracción")

    items = extract_items()
    details = extract_item_details(items)
    currencies = extract_currencies()
    exchange_rate = extract_exchange_rate()

    logger.info(
        "Publicaciones extraídas: %s",
        len(details)
    )


    # 4. Etapa Transform
    logger.info("Iniciando transformación")

    transformed_items = transform_items(
        details,
        exchange_rate,
        job_run,
        config
    )

    logger.info(
        "Publicaciones transformadas: %s",
        len(transformed_items)
    )


    # 5. Etapa Load
    logger.info("Iniciando carga en PostgreSQL")

    load_data(
        currencies,
        exchange_rate,
        transformed_items,
        job_run,
        config["source"]
    )

    logger.info(
        "Publicaciones cargadas: %s",
        len(transformed_items)
    )

    logger.info("ETL finalizado correctamente")


# 6. Manejo general de errores
if __name__ == "__main__":

    try:

        main()

    except Exception:

        logger.exception(
            "Error durante la ejecución del ETL"
        )

        raise SystemExit(1)

    finally:

        session.close()