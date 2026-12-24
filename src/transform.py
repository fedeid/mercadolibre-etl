from decimal import Decimal


# 1. Convertir el precio original a dólares
def convert_price_to_usd(price, currency, exchange_rate):

    price = Decimal(str(price))

    if currency == "USD":
        return price.quantize(Decimal("0.01"))

    if currency == "ARS":

        rate = Decimal(str(exchange_rate["rate"]))

        if rate <= 0:
            raise ValueError("Tipo de cambio inválido")

        return (price * rate).quantize(Decimal("0.01"))

    raise ValueError(f"Moneda no soportada: {currency}")


# 2. Identificar si la publicación tiene garantía
def extract_warranty(item):

    sale_terms = item.get("sale_terms") or []

    for term in sale_terms:

        if term.get("id") == "WARRANTY_TYPE":

            warranty_id = term.get("value_id")

            if warranty_id in ("2230279", "2230280"):
                return True

            if warranty_id == "6150835":
                return False

    return None


# 3. Transformar y normalizar las publicaciones
def transform_items(items, exchange_rate, job_run, config):

    transformed_items = []

    for item in items:

        # Validar que el producto sea nuevo
        if item.get("condition") != "new":
            continue

        # Validar la categoría del producto
        if item.get("category_id") != config["category_id"]:
            continue

        # Validar el modelo exacto
        model = next(
            (
                attr.get("value_name")
                for attr in item.get("attributes", [])
                if attr.get("id") == "MODEL"
            ),
            None
        )

        if model != config["search_query"]:
            continue

        # Obtener los datos de envío
        shipping = item.get("shipping") or {}

        # Convertir el precio a dólares
        price_usd = convert_price_to_usd(
            item["price"],
            item["currency_id"],
            exchange_rate
        )

        # Crear el registro normalizado
        transformed_item = {
            "item_id": item["id"],
            "seller_id": item["seller_id"],
            "title": item["title"],
            "price": item["price"],
            "currency_id": item["currency_id"],
            "price_usd": price_usd,
            "sold_quantity": item.get("sold_quantity"),
            "condition": item["condition"],
            "has_warranty": extract_warranty(item),
            "shipping_mode": shipping.get("mode"),
            "logistic_type": shipping.get("logistic_type"),
            "free_shipping": shipping.get("free_shipping"),
            "store_pick_up": shipping.get("store_pick_up"),
            "job_run": job_run,
            "source": config["source"]
        }

        transformed_items.append(transformed_item)

    return transformed_items