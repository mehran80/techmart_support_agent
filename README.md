# TechMart Support Agent

An AI customer support agent for an online electronics shop ("TechMart"). It answers questions from the shop's documents (RAG), checks products and orders, cancels or places orders after asking the customer to confirm, and opens a support ticket when it cannot help.

Built with Google Gemini (tool calling), ChromaDB and Streamlit. It replies in the customer's own language, including Roman Urdu.

This is my first agent project, built while learning how AI agents work.

## What it can do

| Customer asks about | What the agent does | Tool |
|---|---|---|
| Refunds, returns, shipping, warranty, payment, shop timings | Searches the shop documents and answers only from them, with the source file name | `search_documents` |
| Products, prices, stock | Looks up the product list. Never guesses a price | `check_product` |
| "Where is my order?" | Checks the order. Needs the order ID **and** the last 4 digits of the phone number | `get_order_status` |
| Cancelling an order | Asks the customer "Yes / No" first, then cancels | `cancel_order` |
| Placing a new order | Checks stock, asks for any missing details, confirms, then places it | `place_order` |
| Something it cannot solve, or the customer wants a person | Creates a support ticket | `create_ticket` |

Safety rules:
- Only answers TechMart questions. Other topics are politely refused.
- If the documents do not contain the answer, it says so instead of guessing.
- `cancel_order` and `place_order` never run without the customer's confirmation.

## How it works

```
Customer message
      │
      ▼
 Gemini (with system prompt + tool list)
      │
      ├── answers in text ───────────────► shown to the customer
      │
      ├── calls a normal tool ───► tool runs ───► result goes back to Gemini
      │
      └── calls cancel_order / place_order
              │
              ▼
        Ask customer: Yes / No ───► tool runs (or is declined) ───► back to Gemini
```

**RAG part:** documents in `documents/` are split into chunks, turned into embeddings with `gemini-embedding-2`, and stored in ChromaDB. `search_documents` finds the closest chunks and gives them to Gemini.

## Project structure

```
├── app.py                    # Streamlit chat UI (with Yes/No confirmation)
├── main.py                   # setup() + terminal menu (ask, evaluation, summary)
├── tools.py                  # the tool functions (orders, products, tickets, search)
├── function_declaration.py   # tool descriptions sent to Gemini
├── text_chunking.py          # splits documents into chunks
├── embedding.py              # creates embeddings
├── chroma_database.py        # ChromaDB collection
├── eval_agent.py             # runs the agent on test cases and checks the results
├── eval_tests.py             # test cases
├── documents/                # FAQ, product guide, return policy
├── seed_data/                # clean copies of products, orders and tickets
└── requirements.txt
```

## Setup

1. Clone the repository and create a virtual environment:
   ```
   git clone https://github.com/mehran80/techmart_support_agent.git
   cd techmart_support_agent
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Get a Gemini API key from Google AI Studio and create a `.env` file:
   ```
   GEMINI_API_KEY=your_key_here
   ```
3. Copy the demo data (first time only):
   ```
   copy seed_data\*.json .
   ```

## Run

**Chat UI:**
```
streamlit run app.py
```
Then open http://localhost:8501

**Terminal menu (questions and evaluation):**
```
python main.py
```

## Evaluation

The project has its own test suite (`eval_tests.py`) of 18 test cases covering documents, products, order status, cancelling, placing orders, ticket handoff, prompt-injection safety and off-topic questions.

Each test checks:
- which tools the agent called (and which it must not call),
- words that must or must not appear in the answer,
- the data afterwards (for example, that exactly one ticket was created).

Before every test the data is reset from `seed_data/`, so tests do not affect each other. Results are saved in `eval_results.json`, and option 3 in `main.py` prints a summary by category.

## What I learned

- How tool calling works: the model asks for a tool, my code runs it, and the result goes back to the model.
- Building RAG: chunking, embeddings and a vector database.
- Why an agent needs tests, and how small prompt or code changes can break things.
- Asking for human confirmation before actions that change data.

## Next steps

- [ ] Move the backend to FastAPI so it can connect to a website or WhatsApp
- [ ] Use a real database instead of JSON files
- [ ] Add more test cases
