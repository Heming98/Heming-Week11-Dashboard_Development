from __future__ import annotations

import streamlit as st

import agent

st.set_page_config(page_title="AI Agent Dashboard", layout="wide")

st.title("AI Agent Dashboard")
st.caption("Interact with a local AI agent using configurable response settings.")
st.divider()

if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.header("Configuration")
    model_mode = st.selectbox("Response mode", ["Balanced", "Concise", "Detailed"], index=0)
    temperature = st.slider("Temperature", min_value=0.0, max_value=1.0, value=0.3, step=0.1)
    max_tokens = st.slider("Max output length", min_value=50, max_value=1000, value=300, step=50)
    show_debug = st.checkbox("Show debug info", value=False)

st.subheader("Ask a Question")
query = st.text_area(
    "Your prompt",
    height=120,
    placeholder="Example: Explain the difference between supervised and unsupervised learning.",
)

st.caption(f"Maximum prompt length: {agent.MAX_QUERY_CHARS} characters.")

col_submit, col_clear = st.columns([1, 1])
with col_submit:
    submit = st.button("Submit", type="primary", use_container_width=True)
with col_clear:
    clear = st.button("Clear history", use_container_width=True)

if clear:
    st.session_state.history = []
    st.info("Conversation history cleared.")

validation_error = None
if submit:
    if not query.strip():
        validation_error = "Please enter a question before submitting."
    elif len(query.strip()) > agent.MAX_QUERY_CHARS:
        validation_error = f"Please shorten your question to {agent.MAX_QUERY_CHARS} characters or fewer."
    elif not 0.0 <= temperature <= 1.0:
        validation_error = "Temperature must be between 0.0 and 1.0."
    elif not 50 <= max_tokens <= 1000:
        validation_error = "Max output length must be between 50 and 1000."

if validation_error:
    st.warning(validation_error)
elif submit:
    with st.spinner("Processing your request..."):
        try:
            result = agent.process(
                query=query,
                model_mode=model_mode,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            st.session_state.history.append({"query": query.strip(), "result": result})
            st.success("Response generated successfully.")
            st.markdown("### Agent Response")
            st.markdown(result)
        except ValueError as exc:
            st.error(str(exc))
        except RuntimeError as exc:
            st.error(str(exc))
        except Exception:
            st.error("Something went wrong while processing your request. Please try again.")
else:
    st.info("Ready. Enter a prompt and click Submit.")

st.divider()

if show_debug:
    st.markdown("### Debug Info")
    st.json(
        {
            "model_mode": model_mode,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "query_length": len(query),
            "history_items": len(st.session_state.history),
            "deepseek_api_configured": agent.deepseek_configured(),
        }
    )

if st.session_state.history:
    st.markdown("### Recent History")
    for idx, item in enumerate(reversed(st.session_state.history[-5:]), start=1):
        with st.expander(f"Item {idx}: {item['query'][:60]}"):
            st.markdown("**Prompt**")
            st.write(item["query"])
            st.markdown("**Response**")
            st.markdown(item["result"])
