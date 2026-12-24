"""Mock local de las API de Mercado Libre. Todos los datos son ficticios."""
import os
from flask import Flask, jsonify, request

app = Flask(__name__)

CURRENCIES = [
    {"id": "ARS", "description": "Peso argentino", "symbol": "$", "decimal_places": 2},
    {"id": "USD", "description": "Dólar estadounidense", "symbol": "US$", "decimal_places": 2},
]
# Cotización ficticia, fija y reproducible: no representa el mercado real.
RATES = {("ARS", "USD"): 0.0008, ("USD", "ARS"): 1250.0,
         ("ARS", "ARS"): 1.0, ("USD", "USD"): 1.0}
SELLERS = [900001, 900002, 900003, 900004, 900005]
LOGISTICS = ["fulfillment", "self_service", "cross_docking", "drop_off", "xd_drop_off"]


def build_items():
    """Construye una muestra determinista, con casos positivos y negativos."""
    items = {}
    for i in range(150):
        model = "Samsung Galaxy S25"
        condition = "new"
        category = "MLA1055"
        if 125 <= i < 135:
            condition = "used"
        elif 135 <= i < 145:
            model = "Samsung Galaxy S24"
        elif i >= 145:
            model = "Funda Samsung Galaxy S25"
            category = "MLA-MOCK-ACCESSORIES"
        warranty = i % 10
        if warranty == 0:
            terms, warranty_text = [], None
        elif warranty <= 2:
            terms = [{"id": "WARRANTY_TYPE", "value_id": "6150835", "value_name": "Sin garantía"}]
            warranty_text = "Sin garantía"
        else:
            factory = warranty % 2 == 0
            warranty_text = "Garantía de fábrica" if factory else "Garantía del vendedor"
            terms = [
                {"id": "WARRANTY_TYPE", "value_id": "2230279" if factory else "2230280", "value_name": warranty_text},
                {"id": "WARRANTY_TIME", "value_name": "12 meses" if factory else "6 meses"}
            ]
        currency = "USD" if i % 7 == 0 else "ARS"
        item_id = f"MLA-MOCK-{i+1:04d}"
        items[item_id] = {
            "id": item_id, "site_id": "MLA", "title": f"{model} 256 GB",
            "category_id": category, "seller_id": SELLERS[i % len(SELLERS)],
            "price": 700 + (i % 25) * 5 if currency == "USD" else 880000 + (i % 25) * 7500,
            "currency_id": currency, "condition": condition, "status": "active",
            "sold_quantity": None if i % 17 == 0 else (i * 13) % 111,
            "warranty": warranty_text, "sale_terms": terms,
            "shipping": {"mode": "me2", "logistic_type": LOGISTICS[(i // 5) % len(LOGISTICS)],
                         "free_shipping": i % 3 != 0, "store_pick_up": i % 4 == 0},
            "attributes": [{"id": "BRAND", "value_name": "Samsung"},
                           {"id": "MODEL", "value_name": model}],
        }
    return items


ITEMS = build_items()


def error(status, name, message):
    return jsonify({"message": message, "error": name, "status": status, "cause": []}), status


@app.after_request
def mark_mock(response):
    response.headers["X-Data-Source"] = "mock-synthetic"
    return response


@app.before_request
def optional_auth():
    # Solo token local opcional: NO emula OAuth ni usa credenciales reales.
    token = os.getenv("MOCK_API_TOKEN")
    if token and request.path != "/health" and request.headers.get("Authorization") != f"Bearer {token}":
        return error(401, "unauthorized", "Token local de prueba faltante o inválido")


@app.get("/health")
def health():
    return jsonify({"status": "ok", "source": "mock", "total_items": len(ITEMS)})


@app.get("/sites/MLA/search")
def search():
    try:
        limit = int(request.args.get("limit", 50))
        offset = int(request.args.get("offset", 0))
    except ValueError:
        return error(400, "bad_request", "limit y offset deben ser enteros")
    if not 1 <= limit <= 50 or offset < 0:
        return error(400, "bad_request", "limit debe estar entre 1 y 50; offset debe ser >= 0")

    q = request.args.get("q", "").casefold().split()
    condition = request.args.get("condition")
    category = request.args.get("category")
    if condition and condition not in {"new", "used"}:
        return error(400, "bad_request", "condition debe ser new o used")
    selected = [
        item for item in ITEMS.values()
        if all(word in item["title"].casefold() for word in q)
        and (not condition or item["condition"] == condition)
        and (not category or item["category_id"] == category)
    ]
    page = selected[offset:offset + limit]
    results = []
    for item in page:
        row = {k: item[k] for k in ("id", "title", "price", "currency_id", "condition",
                                     "category_id", "shipping")}
        row["seller"] = {"id": item["seller_id"]}
        results.append(row)
    return jsonify({"site_id": "MLA", "query": request.args.get("q", ""),
                    "paging": {"total": len(selected), "offset": offset, "limit": limit},
                    "results": results})


@app.get("/items/<item_id>")
def detail(item_id):
    item = ITEMS.get(item_id)
    if item is None:
        return error(404, "not_found", "Publicación de prueba inexistente")
    return jsonify(item)


@app.get("/currencies")
def currencies():
    return jsonify(CURRENCIES)


@app.get("/currency_conversions/search")
def conversion():
    source = request.args.get("from")
    target = request.args.get("to")
    rate = RATES.get((source, target))
    if rate is None:
        return error(400, "bad_request", "Se requieren monedas soportadas (ARS o USD)")
    return jsonify({"currency_base": source, "currency_quote": target,
                    "rate": rate, "inv_rate": 1 / rate,
                    "creation_date": "2026-01-01T00:00:00.000+00:00"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
