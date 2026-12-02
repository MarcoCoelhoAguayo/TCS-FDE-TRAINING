"""A simple chat screen; the learning steps live in rag.py and app.py."""

import asyncio

import streamlit as st

from app import add_user_message, run_conversation
from config import KNOWLEDGE_FILE, load_settings
from rag import build_index, retrieve
from styles import CSS, HEADER


def main():
    st.set_page_config(page_title="IT Support Chatbot", page_icon="🛠️")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(HEADER, unsafe_allow_html=True)
    settings = load_settings()
    st.session_state.setdefault("messages", [])  # The list sent to Claude, like the lessons.
    st.session_state.setdefault("chat_history", [])  # Text displayed in the UI.
    st.session_state.setdefault("store", None)
    st.session_state.setdefault("store_model", None)
    if st.session_state.store_model != settings["VOYAGE_MODEL"]:
        st.session_state.store = None

    with st.sidebar:
        st.header("IT Support")
        st.caption("Ask about your IT issue or request a support ticket.")
        use_web = st.toggle("Allow web search", value=False)
        if st.session_state.store:
            st.caption(f"Knowledge base: {len(st.session_state.store.documents)} FAQs")
        else:
            st.caption("The FAQ is loaded automatically with your first question.")
        if st.button("New conversation"):
            st.session_state.messages = []
            st.session_state.chat_history = []
            st.rerun()
        with st.expander("Try asking"):
            st.write("My laptop is running slowly.")
            st.write("What is the current date and time?")
            st.write("What is the status of IT-102?")

    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):
            st.markdown(item["content"])
            if item.get("sources"):
                with st.expander("FAQ sources"):
                    for document, distance in item["sources"]:
                        st.caption(f"{document['id']} · cosine distance {distance:.3f}")
                        st.text(document["content"])
            if item.get("activity"):
                with st.expander("Tool activity"):
                    st.json(item["activity"])

    # Keep input available. Missing keys are explained on submit, rather than
    # disabling typing. Keys in the repository-root .env are picked up on rerun.
    question = st.chat_input("How can I help with your IT issue?")
    if question:
        missing = [name for name in ("ANTHROPIC_API_KEY", "VOYAGE_API_KEY") if not settings.get(name)]
        if missing:
            st.error(f"Add {', '.join(missing)} to the repository-root .env and submit again.")
            return
        try:
            with st.spinner("Checking your question..."):
                if st.session_state.store is None:
                    st.session_state.store = build_index(
                        KNOWLEDGE_FILE.read_text(encoding="utf-8-sig"),
                        settings["VOYAGE_API_KEY"], settings["VOYAGE_MODEL"],
                    )
                    st.session_state.store_model = settings["VOYAGE_MODEL"]
                sources = retrieve(question, st.session_state.store,
                                   settings["VOYAGE_API_KEY"], settings["VOYAGE_MODEL"])
                context = "\n\n".join(f"[{doc['id']}] {doc['content']}" for doc, _ in sources)
                add_user_message(st.session_state.messages, question)
                answer, activity = asyncio.run(run_conversation(
                    st.session_state.messages, context, settings, use_web,
                ))
            st.session_state.chat_history.extend([
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer, "sources": sources, "activity": activity},
            ])
            st.rerun()
        except Exception as exc:
            st.error(f"Could not complete the request: {exc}")


if __name__ == "__main__":
    main()
