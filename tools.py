import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from chroma_database import search_collection

TZ = ZoneInfo("Asia/Karachi")
SHIPPING_FEE = 350
FREE_SHIPPING_ABOVE = 5000
ETA_DAYS = 5

SYNONYMS = {
    "mobile": {"smartphone"},
    "mobiles": {"smartphone"},
    "phones": {"smartphone"},
    "watch": {"smartwatch"},
    "earphones": {"earbuds", "headphones"},
    "notebook": {"laptop"},
}

CANCELLABLE = {"pending", "processing"}
PRODUCT_FILE = "products.json"
ORDERS_FILE = "orders.json"
TICKETS_FILE = "tickets.json"

def load_json(path, default_if_missing = None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default_if_missing
    except (json.JSONDecodeError, OSError):
        return None

def load_products():
        return load_json(PRODUCT_FILE)

def load_orders():
        return load_json(ORDERS_FILE, {})

def load_tickets():
        return load_json(TICKETS_FILE, {})

def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)

def next_order_id(orders):
    nums = [int(k) for k in orders if str(k).isdigit()]
    return max(nums, default=1000) + 1

def next_ticket_id(tickets):
    nums = [int(k) for k in tickets if str(k).isdigit()]
    return max(nums, default=10000) + 1

def has_answer(hits, threshold=0.61):
    return bool(hits) and hits[0]["distance"] >= threshold


def check_product(query, max_price=None):

    if not isinstance(query, str) or not query.strip():
        return {"error": "query cannot be empty"}

    if max_price is not None:
        try:
            max_price = float(max_price)
        except (TypeError, ValueError):
            return {"error": "max_price must be a number"}

    products = load_products()

    if products is None:
        return {"error": "Cannot load products"}

    words = query.lower().split()
    found = []

    for p in products:
        text = f"{p['name']} {p['category']} {p['description']}".lower()

        all_matches = all(
            any(option in text for option in ({w} | SYNONYMS.get(w, set())))
            for w in words
        )

        if not all_matches:
            continue

        if max_price is not None and p['price'] > max_price:
            continue

        found.append({
            "id": p['id'],
            "name": p['name'],
            "price": p['price'],
            "in_stock": p['stock'] > 0,
            "stock": p['stock'],
        
        })

    return {"count": len(found), "products": found[:5]}


def get_order_status(order_id, phone_last4):

    if not order_id or not phone_last4:
        return {"error": "Provide Order id and phone last 4 digit"}

    phone_last4 = str(phone_last4).strip()

    if len(phone_last4) != 4 or not phone_last4.isdigit():
        return {"error": "Provide phone last 4 digit in right format"}

    orders = load_orders()

    if orders is None:
        return {"error": "Cannot load orders"}

    if not order_id.isdigit():
        return {"error": "Order id must be a number"}

    order = orders.get(order_id)

    if order is None or str(order.get("phone_last4",""))[-4:] != phone_last4:
        return {"error": "order is not found or phone not matched"}

    return {"order_id": int(order_id), "status": order["status"]}


def place_order(product_id,quantity, customer_name, phone, city):

    product_id = str(product_id or "").strip().upper()
    if not product_id:
        return {"error": "Provide a product id"}

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return {"error": "quantity must be in integer"}

    if quantity < 1:
        return {"error": "quantity must be 1 or greater"}

    phone = "".join(ch for ch in str(phone or "") if ch.isdigit())
    if len(phone) < 10:
        return {"error": "Provide right phone number"}

    customer_name = str(customer_name or "").strip()
    city = str(city or "").strip()

    if not customer_name or not city:
        return {"error": "Please provide name and city"}
    

    products = load_products()
    orders = load_orders()

    if products is None or orders is None:
        return {"error": "Data can't load"}
    
    product = next((p for p in products if p['id'] == product_id), None)

    if product is None:
        return {"error": "Product is not found"}

    if product['stock'] < quantity:
        return {"error": f"Only {product['stock']} available"}

    subtotal = product['price'] * quantity
    shipping_fee = 0 if product['price'] * quantity > FREE_SHIPPING_ABOVE else SHIPPING_FEE
    total = subtotal + shipping_fee


    order_id = next_order_id(orders)
    orders[order_id] = {
        "customer_name": customer_name,
        "phone_last4":phone[-4:],
        "product_id":product['id'],
        "quantity": quantity,
        "subtotal": subtotal,
        "shipping_fee": shipping_fee,
        "total": total ,
        "city": city,
        "status": "pending",
        "placed_on": datetime.now(TZ).isoformat(timespec="seconds"),
        "eta_days": ETA_DAYS,
    }
    product['stock'] -= quantity

    try:
        save_json(ORDERS_FILE, orders)
        save_json(PRODUCT_FILE, products)
    except OSError:
        return {"error": "Order can't be placed. Try again"}

    return {
        "success": True,
        "order_id": order_id,
        "product_name": product['name'],
        "quantity": quantity,
        "total": total,
        "eta_days": ETA_DAYS
    }


def cancel_order(order_id, phone_last4):
    order_id = str(order_id or "").strip()

    if not order_id.isdigit():
        return {"error": "Enter order id in numbers"}

    phone_last4 = str(phone_last4 or "").strip()
    
    if len(phone_last4) != 4 or not phone_last4.isdigit():
        return {"error": "Please enter last 4 digit of your phone"}

    orders = load_orders()
    products = load_products()

    if orders is None or products is None:
        return {"error": "Data can't load"}
    
    order = orders.get(order_id)
    stored_last4 = str(order.get("phone_last4") or order.get("phone", ""))[-4:] if order else ""

    if order is None or stored_last4 != phone_last4:
        return {"error": "order not found or phone not matched"}

    status = order['status']

    if status == "cancelled":
        return {"error": "This order is already cancelled"}

    if status not in CANCELLABLE:
        return {"error": f"Order is  {status} and can't be cancelled"}
    
    order["status"] = "cancelled"

    product = next((p for p in products if p["id"] == order["product_id"]), None)

    if product is not None:
        product["stock"] += order["quantity"]

    try:
        save_json(ORDERS_FILE, orders)
        save_json(PRODUCT_FILE, products)
    except OSError:
        return {"error": "Cancel order can't be save"}

    return {"success": True, "order_id": int(order_id), "status": "cancelled"}


def create_ticket(summary, contact):
    if not isinstance(summary, str) or not summary.strip():
        return {"error": "Summary can't be empty"}

    if not isinstance(contact, str) or not contact.strip():
        return {"error": "contact can't be empty"}

    tickets = load_tickets()
    if tickets is None:
        return {"error": "Tickets can't be loaded"}

    ticket_id = next_ticket_id(tickets)

    tickets[ticket_id] = {"summary": summary, "contact": contact, "status": "open"}

    try:
        save_json(TICKETS_FILE, tickets)
    except OSError:
        return {"error": "Ticket can't be saved"}

    return {"success": True, "ticket_no": int(ticket_id), "status": "open"}


def make_search_documents(client, embedding_model, collection, threshold=0.61, max_chunks=3):

    def search_documents(query):
        if not isinstance(query, str) or not query.strip():
            return {"error": "query cannot be empty"}

        try:
            hits = search_collection(client, embedding_model, collection, query.strip(), top_k=3)
        except Exception as e:
            return {"error": f"Search failed {type(e).__name__} {e}"}

        if not has_answer(hits, threshold=threshold):
            return {"found": False}

        chunks=[]
        for hit in hits:
            if hit["distance"] < threshold:
                continue
            chunks.append({
                "text": hit["document"],
                "source": hit["metadata"]["source"],
            })

            if len(chunks) >= max_chunks:
                break

        return {"found": True, "chunks": chunks}
    return search_documents