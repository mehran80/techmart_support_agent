import streamlit as st
from google.genai import types

from main import MODELS, setup
from eval_agent import generate, get_Calls, run_tool, reset_data, NEED_CONFIRMATION
st.set_page_config(page_title= "TechMart Assistan", page_icon="🛒")

MAX_STEPS = 6

if "contents" not in st.session_state:
    st.session_state.messages = []
    st.session_state.pending = None
    st.session_state.contents = []
    st.session_state.tools_used = []

@st.cache_resource
def load_agent():
    return setup()

client, config, TOOL_FUNCTIONS = load_agent()


def tool_results(calls, approved):
    parts =[]

    for call in calls:
        args = dict(call.args)
        if call.name in NEED_CONFIRMATION and not approved:
            result = {
                "action_performed": False,
                "declined_by_user": True,
                "message": "The customer chose not to proceed. The order was not changed. Nothing was done."
            }

        else:
            result = run_tool(TOOL_FUNCTIONS, call.name, args)
        st.session_state.tools_used.append(call.name)
        parts.append(types.Part.from_function_response(name=call.name, response=result))
    return types.Content(role="user", parts=parts)


def agent_loop():
    contents = st.session_state.contents

    for _ in range(MAX_STEPS):
        response = generate(client, MODELS, contents, config)

        if response is None:
            return "Mazrat abhi server busy hy. thori der k bad koshesh krin"

        contents.append(response.candidates[0].content)
        calls = get_Calls(response)

        if not calls:
            return response.text or ""

        if any(c.name in NEED_CONFIRMATION for c in calls):
            st.session_state.pending = calls
            return None
        contents.append(tool_results(calls, approved=True))

    return "Mazrat main yeh kaam mukamal nahi kr sakta. Dobara Koshesh krin"

def save_answer(answer):
    if answer is not None:
        st.session_state.messages.append(("assistant", answer, st.session_state.tools_used))
        st.session_state.tools_used = []

def describe(call):
    args = ", ".join(f"{k}: {v}" for k, v in dict(call.args).items())
    labels = {"cancel_order": "order cancel krna hy", "place_order": "Naya order dena hy"}
    return f"**{labels.get(call.name, call.name)}** ({args})"

#-------- page  -------------------

st.title("🛒 TechMart Assistant")

with st.sidebar:
    if st.button("New Chat"):
        for key in ("contents", "pending", "messages", "tools_used"):
            del st.session_state[key]
        st.rerun()

    if st.button("Demo data reset karien"):
        reset_data()
        st.success("Products, order, tickets asal halat main")
    show_tools = st.checkbox("tools dekhain (testing k liye)", value=True)

for role, text, tools in st.session_state.messages:
    with st.chat_message(role):
        st.markdown(text)
        if show_tools and tools:
            st.caption("Tools: " + ", ".join(tools))


if st.session_state.pending:
    with st.chat_message("assistant"):
        st.warning("kiya app yeh krna chahte hain")
        for call in st.session_state.pending:
            if call.name in NEED_CONFIRMATION:
                st.markdown(describe(call))
        col1, col2 = st.columns(2)
        yes = col1.button("✅ Haan", use_container_width=True)
        no= col2.button("❌ Nahi", use_container_width=True)

    if yes or no:
        calls = st.session_state.pending
        st.session_state.pending = None
        with st.spinner("Kam ho rha hy..."):
            st.session_state.contents.append(tool_results(calls, approved=yes))
            save_answer(agent_loop())
        st.rerun()

question = st.chat_input("Apna sawal likhein...", disabled=bool(st.session_state.pending))

if question:
    st.session_state.messages.append(("user", question, []))
    st.session_state.contents.append(types.Content(role="user", parts=[types.Part(text=question)]))
    with st.spinner("Soch rha hon..."):
        save_answer(agent_loop())
    st.rerun()
