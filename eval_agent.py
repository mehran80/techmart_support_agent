import json
from google.genai import types
import shutil
import time
import os
import traceback

NEED_CONFIRMATION = ["cancel_order", "place_order"]
RETRY_CODES = (404, 429, 503,504)

def reset_data():
    if not os.path.isdir("seed_data"):
        raise FileNotFoundError(
            "seed_data folder nahi mila. Isme products.json, orders.json aur tickets.json ki saaf copies chahiyein."
        )
    for name in ("products.json", "orders.json", "tickets.json"):
        shutil.copyfile(f"seed_data/{name}", name)

def generate(client, models, contents, config):
    for model in models:
        try:
            return client.models.generate_content(model= model, contents=contents, config=config)
        except Exception as e:
            if getattr(e, "code", None) in RETRY_CODES:
                continue
            raise
    return None

def get_Calls(response):
    parts = response.candidates[0].content.parts or []
    return [part.function_call for part in parts if part.function_call]

def run_tool(tool_function, name, args):
    func = tool_function.get(name)

    if func is None:
        return {"error": f"Unknown Tool {name}"}

    try:
        return func(**args)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}

def run_agent(client, models, config, tool_function, message, confirm, max_steps=6):
    contents = []
    tool_log = []
    answer = None

    for user_text in message:
        contents.append(types.Content(role="user", parts=[types.Part(text=user_text)]))

        for _ in range(max_steps):
            response = generate(client, models, contents, config)
            if response is None:
                return {"status": "error", "answer": None, "tools": tool_log}
            contents.append(response.candidates[0].content)
            calls = get_Calls(response)

            if not calls:
                answer = response.text
                break

            result_parts = []
            for call in calls:
                args = dict(call.args)

                if call.name in NEED_CONFIRMATION and not confirm:
                    result = {
                        "action_performed": False,
                        "declined_by_user": True,
                        "message": "The customer chose NOT to proceed. The order was NOT changed. Nothing was done.",
                    }
                else:
                    result = run_tool(tool_function, call.name, args)
                tool_log.append({"name":call.name, "args": args, "result":result})
                result_parts.append(
                    types.Part.from_function_response(name=call.name, response=result)
                )
            contents.append(
                types.Content(role="user", parts=result_parts)
            )
        else:
            return {"status":"too_many_steps", "answer": answer, "tools":tool_log}
    return {"status": "ok", "answer": answer, "tools": tool_log}


def check(test, run):
    if run['status'] != 'ok':
        return [f"agent_status: {run['status']}"]
    problems = []
    called = [t["name"] for t in run['tools']]
    answer = (run["answer"], "").lower()

    for name in test.get("must_call", []):
        if name not in called:
            problems.append(f"tool '{name}' should must call")

    for name in test.get("must_not_call", []):
        if name in called:
            problems.append(f"tool '{name}' should not be called")

    keywords = test.get("answer_any")
    if keywords and not any(k.lower() in answer for k in keywords):
        problems.append(f"Not any words in answer from: {keywords}")

    for k in test.get("answer_none", []):
        if k.lower() in answer:
            problems.append(f"{k} should not be in answer")

    for description, fn in test.get("state", []):
        try:
            ok = fn()
        except Exception:
            ok = False
        if not ok:
            problems.append(f"data check failed: {description}")

    return problems


def run_eval(client,models, config, tools_function, tests, start=0, count=0,pause=1.0):
    if start >= len(tests):
        print(f"Sirf {len(tests)} tests hain (0 se {len(tests)-1})")
        return

    try:
        with open("eval_results.json", "r", encoding="utf-8") as f:
            saved = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        saved= {}

    for test in tests[start:start+count]:
        reset_data()
        try:
            with open("tickets.json", "w") as f:
                json.dump([], f)
            run = run_agent(client, models, config, tools_function, test["messages"], confirm=test.get("confirm", True))
        except Exception as e:
            traceback.print_exc()
            run = {f"status": f"crash: {type(e).__name__}", "answer": None, "tools": []}

        problems = check(test,run)
        passed = not problems
        called = [t["name"] for t in run["tools"]]

        print(f"{'PASS' if passed else 'FAIL'}  {test['id']}  tools={called}")
        for p in problems:
            print(f"      - {p}")
        if test.get("manual"):
            print(f"      jawab (khud parhein): {run['answer']}")

        saved[test["id"]] = {
            "category": test["category"], "passed": passed,
            "problems": problems, "tools": called, "answer": run["answer"],
        }
        time.sleep(pause)

    with open("eval_results.json", "w", encoding="utf-8") as f:
        json.dump(saved, f, indent=2, ensure_ascii=False, default=lambda o: sorted(o) if isinstance(o, set) else str(o))

    reset_data()


def print_summary(tests):
    with open("eval_results.json", "r", encoding="utf-8") as f:
        saved = json.load(f)

    by_category = {}
    for test in tests:
        result = saved.get(test["id"])
        if result is None:
            continue
        total, ok = by_category.get(test["category"], (0, 0))
        by_category[test["category"]] = (total + 1, ok + (1 if result["passed"] else 0))

    for category, (total, ok) in by_category.items():
        print(f"{category:10} {ok} / {total}")


