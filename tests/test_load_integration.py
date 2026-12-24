import unittest

from datetime import datetime, timezone
from decimal import Decimal
from psycopg2.errors import UniqueViolation

from src.load import load_data, connect_db


class TestLoadIntegration(unittest.TestCase):

    def test_rollback(self):

        # 1. Generar una corrida exclusiva para la prueba
        job_run = datetime.now(timezone.utc)
        source = "mock"

        currencies = [
            {"id": "ARS", "description": "Peso argentino"},
            {"id": "USD", "description": "Dólar"}
        ]

        exchange_rate = {
            "currency_base": "ARS",
            "currency_quote": "USD",
            "rate": 0.0008
        }


        # 2. Preparar una publicación de prueba
        item = {
            "item_id": "MLA-TEST-ROLLBACK",
            "seller_id": 999999,
            "title": "Publicación de prueba",
            "price": 1000,
            "currency_id": "ARS",
            "price_usd": Decimal("0.80"),
            "sold_quantity": 0,
            "condition": "new",
            "has_warranty": True,
            "shipping_mode": "me2",
            "logistic_type": "fulfillment",
            "free_shipping": True,
            "store_pick_up": False,
            "job_run": job_run,
            "source": source
        }


        # 3. Provocar una violación de clave primaria
        # Enviamos dos registros idénticos
        with self.assertRaises(UniqueViolation):

            load_data(
                currencies,
                exchange_rate,
                [item, item.copy()],
                job_run,
                source
            )


        # 4. Verificar que el rollback haya revertido todo
        connection = connect_db()

        try:

            with connection.cursor() as cursor:

                for table in (
                    "monedas",
                    "tipos_cambio",
                    "publicaciones"
                ):

                    cursor.execute(
                        f"""
                        SELECT COUNT(*)
                        FROM {table}
                        WHERE job_run = %s
                        AND source = %s
                        """,
                        (job_run, source)
                    )

                    count = cursor.fetchone()[0]

                    self.assertEqual(count, 0)

                    print(
                        f"{table}: {count} registros persistidos"
                    )

        finally:

            connection.close()


if __name__ == "__main__":
    unittest.main()