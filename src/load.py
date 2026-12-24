import os
import psycopg2

from pathlib import Path
from dotenv import load_dotenv
from decimal import Decimal
from psycopg2.extras import execute_values


# 1. Cargar las variables de entorno
env_path = Path(__file__).resolve().parent.parent / ".env"

load_dotenv(env_path)


# 2. Establecer conexión con PostgreSQL
def connect_db():

    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        database=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"]
    )


# 3. Insertar las monedas disponibles
def load_currencies(cursor, currencies, job_run, source):

    records = [
        (
            currency["id"],
            currency.get("description"),
            job_run,
            source
        )
        for currency in currencies
    ]

    query = """
        INSERT INTO monedas (
            currency_id,
            description,
            job_run,
            source
        )
        VALUES %s
    """

    execute_values(cursor, query, records)

    print(f"Monedas procesadas: {len(records)}")


# 4. Insertar el tipo de cambio
def load_exchange_rate(cursor, exchange_rate, job_run, source):

    query = """
        INSERT INTO tipos_cambio (
            currency_from,
            currency_to,
            rate,
            job_run,
            source
        )
        VALUES (%s, %s, %s, %s, %s)
    """

    values = (
        exchange_rate["currency_base"],
        exchange_rate["currency_quote"],
        Decimal(str(exchange_rate["rate"])),
        job_run,
        source
    )

    cursor.execute(query, values)

    print("Tipo de cambio procesado correctamente")


# 5. Insertar las publicaciones transformadas
def load_items(cursor, items):

    columns = (
        "item_id",
        "seller_id",
        "title",
        "price",
        "currency_id",
        "price_usd",
        "sold_quantity",
        "condition",
        "has_warranty",
        "shipping_mode",
        "logistic_type",
        "free_shipping",
        "store_pick_up",
        "job_run",
        "source"
    )

    records = [
        tuple(item[column] for column in columns)
        for item in items
    ]

    query = """
        INSERT INTO publicaciones (
            item_id,
            seller_id,
            title,
            price,
            currency_id,
            price_usd,
            sold_quantity,
            condition,
            has_warranty,
            shipping_mode,
            logistic_type,
            free_shipping,
            store_pick_up,
            job_run,
            source
        )
        VALUES %s
    """

    execute_values(cursor, query, records)

    print(f"Publicaciones procesadas: {len(records)}")


# 6. Orquestar la carga y gestionar transacciones
def load_data(currencies, exchange_rate, items, job_run, source):

    if not items:
        raise ValueError("No hay publicaciones para cargar")

    connection = connect_db()

    try:

        with connection.cursor() as cursor:

            load_currencies(
                cursor, currencies, job_run, source
            )

            load_exchange_rate(
                cursor, exchange_rate, job_run, source
            )

            load_items(cursor, items)

        connection.commit()

        print("Transacción confirmada correctamente")

    except Exception as error:

        connection.rollback()

        print(f"Error durante la carga: {error}")
        print("Transacción revertida")

        raise

    finally:

        connection.close()


# 7. Prueba independiente de conexión
if __name__ == "__main__":

    connection = connect_db()

    try:

        with connection.cursor() as cursor:

            cursor.execute("SELECT current_database();")

            print("Conexión exitosa a PostgreSQL")
            print(f"Base de datos: {cursor.fetchone()[0]}")

    finally:

        connection.close()