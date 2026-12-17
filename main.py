import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from text_chunking import load_documents, split_section, chunks_by_paragraph
from chroma_database import get_collection
from eval_tests import TESTS
from eval_agent import run_eval, print_summary

from tools import make_search_documents
from function_declaration import TOOL_FUNCTIONS, DECLARATIONS

MAX_SIZE = 600
MAX_STEPS = 5
NEED_CONFIRMATION = ["cancel_order", "place_order"]

SYSTEM_PROMPT = """You are TechMart's customer support assistant. You only help with TechMart topics.

Tools and when to use them:
- search_documents: refunds, returns, shipping, shop timings, warranty, payment methods, support contact. Never answer these from memory.
- check_product: what we sell, prices and stock. Never guess a price or stock level.
- get_order_status and cancel_order: need BOTH the order id and the last 4 digits of the phone number. If either is missing, ask for it before calling the tool.
- place_order: first check stock with check_product. Ask for any missing detail (name, phone, city). Never invent customer details.
- create_ticket: use it when you cannot help, the customer is upset, or asks for a person. Ask for a phone number or email first.

Rules:
- Answer only from tool results. If search_documents returns found=false, or the chunks do not clearly contain the answer, say you do not have that information. Do not guess.
- If a tool returns an error, explain it to the customer in simple words.
- If a tool result says declined_by_user, tell the customer clearly that nothing was done and the order is unchanged.
- Mention the source file name when you answer from documents.
- Reply in the same language and script as the customer (Roman Urdu if the customer writes Roman Urdu).
- Keep answers short."""


def setup():
    if not os.path.exists("products.json"):
        from eval_agent import reset_data
        reset_data()
        
    load_dotenv()
    embedding_model = "gemini-embedding-2"

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment variables.")

    client = genai.Client(api_key=api_key,http_options=types.HttpOptions(timeout=60000),)

    chunks, ids, metas = build_chunks(folder="documents")
    if not chunks:
        raise ValueError("No valid document chunks found.")

    collection = get_collection(client, embedding_model, chunks, ids, metas, collection_name="docs")

    search_documents = make_search_documents(client, embedding_model, collection, THRESHOLD, MAX_CHUNKS)
    TOOL_FUNCTIONS["search_documents"] = search_documents

    tools = types.Tool(function_declarations=DECLARATIONS)
    config = types.GenerateContentConfig(tools=[tools], system_instruction=SYSTEM_PROMPT)

    return client, config, TOOL_FUNCTIONS

def confirm_action(name, args):
    if name == "cancel_order":
        question = f"Cancel order {args.get('order_id')}"
    elif name == "place_order":
        question = (f"place order: {args.get('quantity')} X {args.get('product_id')} "
                    f"for {args.get('customer_name')} in {args.get('city')}?")
    else:
        return True

    return input(question + " y/n: ").strip().lower() == "y"


def build_chunks(folder="documents"):
    chunks, ids, metas = [], [], []

    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        text = load_documents(path)

        if text is None:
            continue
        sections = split_section(name, text)
        document_chunks = chunks_by_paragraph(sections, MAX_SIZE,)

        for i, chunk in enumerate(document_chunks):
            chunks.append(chunk)
            ids.append(f"{name}_{i}")
            metas.append({"source": name, "chunk": i})

    return chunks, ids, metas

def get_calls(response):
    parts = response.candidates[0].content.parts or []
    return [part.function_call for part in parts if part.function_call]

def run_func(call):
    func = TOOL_FUNCTIONS.get(call.name)

    if func is None:
        return {"error": f"Unknown Too {call.name}"}

    args = dict(call.args)
    print(f"[tool] {call.name}({args})")
    if call.name in NEED_CONFIRMATION and not confirm_action(call.name, args):
        return {
            "action_performed": False,
            "declined_by_user": True,
            "message": "The customer chose NOT to proceed. The order was NOT changed. Nothing was done.",
        }
    
    try:
        return func(**dict(call.args))
    except Exception as e:
        return {"error": f"{type(e).__name__} {e}"}


def ask_with_tools(client, model, config, question):
    contents = [types.Content(role="user", parts=[types.Part(text=question)])]

    for _ in range(MAX_STEPS):

        response = client.models.generate_content(
            contents = contents,
            model=model,
            config = config
        )

        calls = get_calls(response)

        if not calls:
            return response.text
        result_parts = []
        contents.append(response.candidates[0].content)
        for call in calls:
            result = run_func(call)
            result_parts.append(
                types.Part.from_function_response(name=call.name, response=result)
            )
        contents.append(
            types.Content(role="user", parts=result_parts)
        )
    return "Stopped: to many tool steps"

def is_network_error(e):
    name = type(e).__name__
    return any(word in name for word in ("Connect", "Timeout", "Network"))
    

def ask_fallback(client, models,config, question):
    for model in models:
        try:
            return ask_with_tools(client, model,config, question)
        
        except Exception as e:
            code = getattr(e, "code", None)

            if is_network_error(e):
                print("Internet connection problem. Please check your internet and try again.")
                return None
            
            if code in(404, 429, 503, 504):
                print(f"Skipping {model} {code}")
                continue

            raise
    return None


THRESHOLD = 0.61
MAX_CHUNKS = 3

MODELS = [
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]


def main():

    client, config, tool_functions = setup()

    while True:        

        print("1 Ask question")
        print("2 Evaluation")
        print("3 Summary Print")
        print("4 Exit")

        choice = input("Pleae Enter your choice : ")

        if choice == "1":
            question = input("Enter your question: ")

            if not question.strip():
                print("Question cannot be empty. Please try again.")
                continue

            answer = ask_fallback(client, MODELS, config, question)
            print(answer if answer else "No model available right now")

        elif choice == "2":
            try:
                start = int(input("Start from question number (0 se shuru): "))
            except ValueError:
                print("Number likhien")
                continue
            run_eval(client, MODELS,config, TOOL_FUNCTIONS,TESTS, start=start, count=5)

        elif choice == "3":
            print_summary(TESTS)

        elif choice== "4":
            break

        else:
            print("Enter right choice")



if __name__ == "__main__":
    main()