import streamlit as st

from agents.policy_qa_agent import (
    ask_policy_question
)


def display_answer(result):

    st.write(result["answer"])

    if result["status"] == "Answered":

        for citation in result["citations"]:

            with st.expander(
                f"Source: {citation['policy_id']}"
                f" - {citation['title']}"
            ):

                st.info(citation["source_text"])

                st.caption(
                    "Source quote verified "
                    "against approved policy"
                )

    else:

        st.warning("Insufficient policy evidence")

    if result.get("cached"):

        st.caption(
            "Cached response | No new API call"
        )

    elif result.get("api_used"):

        st.caption(
            "Generated using Gemini + RAG"
        )

    else:

        st.caption(
            "Local evidence check | No API call"
        )


def render_assistant():

    st.markdown("""
<div class="ai-banner">
<h3>RegulaGuard Policy Assistant</h3>
<p>Ask questions and receive answers grounded in approved internal policies.</p>
</div>
""", unsafe_allow_html=True)

    if "policy_chat" not in st.session_state:

        st.session_state.policy_chat = []

    left, right = st.columns([3, 1])

    with left:

        st.caption(
            "Internal policy intelligence | "
            "Gemini + RAG"
        )

    with right:

        if st.button("Clear Chat"):

            st.session_state.policy_chat = []

            st.rerun()

    st.info(
        "This assistant explains internal policies. "
        "It does not provide regulatory or legal "
        "approval. Contact the compliance team "
        "for clarification."
    )

    st.subheader("Suggested Questions")

    samples = [
        "Is MFA mandatory for privileged accounts?",
        "How often should privileged access be reviewed?",
        "How long should access logs be retained?",
        "When should security incidents be reported?"
    ]

    selected_question = None

    col1, col2 = st.columns(2)

    for index, sample in enumerate(samples):

        with col1 if index % 2 == 0 else col2:

            if st.button(
                sample,
                key=f"policy_sample_{index}",
                width="stretch"
            ):

                selected_question = sample

    st.divider()

    if not st.session_state.policy_chat:

        with st.chat_message("assistant"):

            st.write(
                "Hello! I am your RegulaGuard "
                "Policy Assistant. How can I help "
                "you understand our internal policies?"
            )

    for message in st.session_state.policy_chat:

        with st.chat_message(message["role"]):

            if message["role"] == "user":

                st.write(message["content"])

            else:

                display_answer(message["result"])

    typed_question = st.chat_input(
        "Ask about internal policies..."
    )

    question = (
        selected_question or typed_question
    )

    if question:

        st.session_state.policy_chat.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):

            st.write(question)

        with st.chat_message("assistant"):

            try:

                with st.spinner(
                    "Searching approved policies..."
                ):

                    result = ask_policy_question(
                        question
                    )

                display_answer(result)

                st.session_state.policy_chat.append({
                    "role": "assistant",
                    "result": result
                })

            except Exception as error:

                st.error(
                    f"Unable to answer: {error}"
                )