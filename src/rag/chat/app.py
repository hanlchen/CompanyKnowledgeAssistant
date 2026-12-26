"""The chat window. It has no AWS access: it can only call the API with the user's own token."""

import os
import time
from typing import Any

import httpx
import streamlit as st

API = os.environ.get("RAG_API_URL", "http://localhost:8000")
MESSAGES = {
    404: "This conversation has ended. Ask again to start a new one.",
    403: "This account has no access. Ask an administrator.",
    422: "This question can't be used. Try a shorter one, up to 1,000 characters.",
    429: "The question limit is reached. Wait a minute. If it still doesn't work, try tomorrow.",
}
TRY_AGAIN = "Something went wrong. Please try again."


def call(path: str, token: str, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    try:
        reply = httpx.post(
            f"{API}/{path}",
            json=body,
            headers={"Authorization": f"Bearer {token}"},
            timeout=70,
        )
        return reply.status_code, reply.json() if reply.content else {}
    except (httpx.HTTPError, ValueError):
        return 503, {}


def rate(trace_id: str) -> None:
    """Thumbs down is 0, thumbs up is 1, and None takes the rating back."""
    thumb = st.session_state.get(f"rating-{trace_id}")
    helpful = None if thumb is None else thumb == 1
    body = {"trace_id": trace_id, "helpful": helpful}
    status, _ = call("feedback", st.user.tokens["id"], body)
    if status != 204:
        st.toast("Your rating wasn't saved. Please try again.")


def show(answer: dict[str, Any]) -> None:
    """Uses st.text only. Markdown in a document could load a picture from a stranger's server."""
    for statement in answer["answer"]:
        numbers = "".join(f" [{n}]" for n in statement["citations"])
        st.text(statement["text"] + numbers)
        if statement["conflict"]:
            st.caption("The documents disagree about this.")
    if answer["sources"]:
        with st.expander(f"Sources ({len(answer['sources'])})"):
            for source in answer["sources"]:
                day = f", {source['updated_at']}" if source["updated_at"] else ""
                st.text(f"[{source['n']}] {source['title']}")
                st.text(f"{source['source']} / {source['container']}{day}")
                st.text(source["excerpt"])
                st.divider()
    trace_id = answer["trace_id"]
    st.feedback("thumbs", key=f"rating-{trace_id}", on_change=rate, args=(trace_id,))


def start_again() -> None:
    st.session_state["turns"], st.session_state["conversation"] = [], None


def main() -> None:
    st.set_page_config(page_title="Company knowledge assistant")
    st.title("Company knowledge assistant")
    if not st.user.is_logged_in:
        st.session_state.clear()
        st.text("Sign in to ask questions about the company's documents.")
        st.button("Sign in", on_click=st.login, type="primary")
        return
    # The login cookie lasts 30 days, but the token only 60 minutes.
    if st.user.get("exp", 0) <= time.time():
        st.session_state.clear()
        st.logout()
        return
    if st.session_state.get("owner") != st.user["sub"]:
        st.session_state.clear()
        st.session_state["owner"] = st.user["sub"]
        start_again()

    with st.sidebar:
        st.text(f"Signed in as {st.user['cognito:username']}")
        st.button("New conversation", on_click=start_again)
        st.button("Sign out", on_click=st.logout)
        st.caption("You only get answers from documents you may see. Check the sources.")

    for question, answer in st.session_state["turns"]:
        st.chat_message("user").text(question)
        with st.chat_message("assistant"):
            show(answer)

    question = st.chat_input("Ask a question", max_chars=1000)
    if not question:
        return
    st.chat_message("user").text(question)
    with st.chat_message("assistant"):
        with st.spinner("Searching and checking the sources…"):
            status, reply = call(
                "chat",
                st.user.tokens["id"],
                {"question": question, "conversation_id": st.session_state["conversation"]},
            )
        if status == 200:
            st.session_state["conversation"] = reply["conversation_id"]
            st.session_state["turns"].append((question, reply))
            st.rerun()
        elif status == 401:
            st.session_state.clear()
            st.logout()
        else:
            if status == 404:
                st.session_state["conversation"] = None
            st.error(MESSAGES.get(status, TRY_AGAIN))


main()
