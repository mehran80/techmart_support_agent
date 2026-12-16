from tools import check_product, get_order_status, place_order, cancel_order, create_ticket
TOOL_FUNCTIONS = {
    "check_product": check_product,
    "get_order_status": get_order_status,
    "place_order": place_order,
    "cancel_order": cancel_order,
    "create_ticket": create_ticket,
}


search_documents_declaration = {
    "name": "search_documents",
    "description": "Search TechMart's documents: FAQ, returns policy, product guide. "
                   "Use it for questions about refunds, returns, shipping, shop timings, warranty, "
                   "payment methods and support contact. Do not answer such questions from memory.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "A short, complete search question, e.g. 'How long does a refund take?'",
            },
        },
        "required": ["query"],
    },
}

check_product_declaration = {
    "name": "check_product",
    "description": "user enter query for product and will return products",
    "parameters":{
        "type": "object",
        "properties":{
            "query":{"type": "string", "description": "query is in string e.g samsung mobiles"},
            "max_price":{"type": "integer", "description": "max_price is in integer e.g 15599"},
        },
        "required":["query"],
    },
}

get_order_status_declaration = {
    "name": "get_order_status",
    "description": "this will show order status",
    "parameters":{
        "type": "object",
        "properties":{
            "order_id": {"type": "integer", "description": "order_id is in numbers e.g 1002"},
            "phone_last4": {"type": "string", "description": "phone_last4 is in string and will be 4 numbers e.g 0549"},
        },
        "required":["order_id", "phone_last4"],
    },
}

place_order_declaration = {
    "name": "place_order",
    "description": "this will take five parameters and add an order",
    "parameters":{
        "type": "object",
        "properties":{
            "product_id": {"type": "string", "description": "product id is in string e.g P106"},
            "quantity": {"type":"integer", "description": "quantity is in integer e.g 5"},
            "customer_name": {"type":"string", "description": "customer name is in string e.g mehran ali"},
            "phone": {"type": "string", "description": "phone is in string e.g 03331234567"},
            "city": {"type": "string", "description": "city is in string e.g jampur"},
        },
        "required": ["product_id", "quantity", "customer_name", "phone", "city"],
    },
}

cancel_order_declaration = {
    "name": "cancel_order",
    "description": "this will cancel the order",
    "parameters": {
        "type": "object",
        "properties": {
            "order_id":{"type": "integer", "description": "order id is in integer e.g 1006"},
            "phone_last4": {"type":"string", "description": "phone_last4 is in string e.g 0546"},
        },
        "required":["order_id", "phone_last4"],
    },
}


create_ticket_declaration = {
    "name":"create_ticket",
    "description":"this will create ticket",
    "parameters": {
        "type": "object",
        "properties":{
            "summary":{"type": "string", "description": "summary is in string e.g 'can you give me detail for laptop specification'"},
            "contact": {"type": "integer", "description": "contact is in integer e.g 03331234567"},
        },
        "required": ["summary", "contact"],
    },
}


DECLARATIONS = [
    search_documents_declaration,
    check_product_declaration,
    get_order_status_declaration,
    place_order_declaration,
    cancel_order_declaration,
    create_ticket_declaration,
]