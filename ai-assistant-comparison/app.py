from __future__ import annotations

import os
from statistics import mean

import streamlit as st
from dotenv import load_dotenv

from core.assistant_service import AssistantService


load_dotenv()

st.set_page_config(page_title="AI Assistant Studio", layout="wide", page_icon="💬")


def _get_service() -> AssistantService:
    if "assistant_service" not in st.session_state:
        st.session_state.assistant_service = AssistantService(
            hf_token=os.getenv("HF_AUTH_TOKEN"),
            openai_api_key=os.getenv("OPENAI_API_KEY"),
        )
    return st.session_state.assistant_service


service = _get_service()

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "route_mode" not in st.session_state:
    st.session_state.route_mode = "oss"


def _reset_conversation() -> None:
    st.session_state.chat_history = []
    service.reset()


with st.sidebar:
    st.title("Assistant Control")
    st.session_state.route_mode = st.selectbox(
        "Routing mode",
        ["oss", "frontier"],
        index=["oss", "frontier"].index(st.session_state.route_mode),
        help="Choose 'OSS' or 'Frontier' to select the model explicitly.",
    )

    if st.button("Reset conversation", use_container_width=True):
        _reset_conversation()
        st.success("Conversation cleared.")

    st.caption("Configuration")
    st.write(f"Routing: {st.session_state.route_mode.upper()}")
    st.write(f"Frontier available: {'Yes' if service.frontier_client is not None else 'No'}")
    st.write(f"Memory turns: {len(service.memory.messages)}")

    if service.frontier_client is None:
        st.info("Set OPENAI_API_KEY in .env to enable Frontier routing.")


st.title("AI Assistant Studio")
st.caption("A routed assistant with memory, fallback handling, and cleaner responses.")

main_col, side_col = st.columns([3, 1], gap="large")

with main_col:
    if not st.session_state.chat_history:
        st.info(
            "Ask a simple question to use OSS, or ask for coding, debugging, reasoning, or architecture help to route to Frontier."
        )

    for entry in st.session_state.chat_history:
        with st.chat_message("user"):
            st.markdown(entry["user"])
        with st.chat_message("assistant"):
            st.markdown(entry["message"])
            st.caption(
                f"Route: {entry['route'].upper()} | Provider: {entry['provider'].upper()} | Latency: {entry['latency']:.2f}s"
            )

    user_input = st.chat_input("Ask anything. Be specific for the best answer.")
    if user_input:
        with st.chat_message("user"):
            st.markdown(user_input)

        reply = service.respond(user_input, mode=st.session_state.route_mode)

        with st.chat_message("assistant"):
            st.markdown(reply.content)
            st.caption(
                f"Route: {reply.route.upper()} | Provider: {reply.provider.upper()} | Latency: {reply.latency:.2f}s"
            )
            if reply.reason:
                st.caption(f"Routing reason: {reply.reason}")
            if reply.clarification:
                st.warning("The assistant asked for clarification before answering.")

        st.session_state.chat_history.append(
            {
                "user": user_input,
                "message": reply.content,
                "provider": reply.provider,
                "route": reply.route,
                "latency": reply.latency,
            }
        )

with side_col:
    st.subheader("Stats")
    total_turns = len(st.session_state.chat_history)
    latencies = [turn["latency"] for turn in st.session_state.chat_history if turn.get("latency") is not None]
    st.metric("Total turns", total_turns)
    st.metric("Average latency", f"{mean(latencies):.2f}s" if latencies else "N/A")
    st.metric("Memory turns", len(service.memory.messages))

    st.subheader("Memory summary")
    summary = service.memory.build_summary_text()
    if summary:
        st.markdown(summary)
    else:
        st.caption("The conversation summary will appear here after the context window rolls over.")

    st.subheader("Behavior")
    st.markdown(
        "- OSS handles simple factual questions.\n"
        "- Frontier handles coding, debugging, reasoning, and complex prompts.\n"
        "- Unclear requests trigger a clarification instead of a guessed answer."
    )

