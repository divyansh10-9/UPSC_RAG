import streamlit as st
import time
from .backend import get_answer  # CORRECTED IMPORT for new structure

st.set_page_config(page_title="UPSC Assistant", page_icon="📘", layout="wide")

# --- Session State ---
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "processing" not in st.session_state:
    st.session_state.processing = False
if "last_query" not in st.session_state:
    st.session_state.last_query = None
if "answer_length" not in st.session_state:
    st.session_state.answer_length = "standard"

# --- Sidebar ---
with st.sidebar:
    st.title("⚙️ Settings")
    st.radio(
        "Answer length:",
        ["concise", "standard", "detailed"],
        key="answer_length",
        index=1
    )
    if st.button("🗑️ Clear Chat History"):
        st.session_state.chat_history = []
        st.session_state.last_query = None
        st.session_state.processing = False
        st.rerun()

# --- Chat Display ---
st.title("📘 UPSC AI Assistant")

# Display chat history
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] == "assistant" and (message.get("citations") or message.get("government_data")):
            with st.expander("📑 Sources Used"):
                if message.get("citations"):
                    st.markdown("**UPSC Notes:**")
                    for c in message["citations"]:
                        st.write(f"- {c}")
                if message.get("government_data", {}).get("sources"):
                    st.markdown("**Government Sources:**")
                    for src in message["government_data"]["sources"]:
                        st.write(f"- {src}")

# --- Handle Query ---
def handle_query(user_input: str):
    if st.session_state.processing or not user_input or user_input == st.session_state.last_query:
        return

    st.session_state.last_query = user_input
    st.session_state.processing = True

    # Append user query
    st.session_state.chat_history.append({
        "role": "user",
        "content": user_input
    })

    # Display user message immediately
    with st.chat_message("user"):
        st.markdown(user_input)

    # Display assistant placeholder
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown("🧠 Analyzing your question...")

        try:
            final_result = get_answer(user_input, st.session_state.answer_length)
            
            # Display the answer
            message_placeholder.markdown(final_result.get("final_answer", "No response generated."))
            
            # Update chat history
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": final_result.get("final_answer", "No response."),
                "citations": final_result.get("citations", []),
                "government_data": final_result.get("government_data", {"sources": []})
            })

        except Exception as e:
            error_msg = f"⚠️ Sorry, I encountered an error: {str(e)}"
            message_placeholder.markdown(error_msg)
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": error_msg,
                "citations": [],
                "government_data": {"sources": []}
            })

    st.session_state.processing = False

# --- Chat Input ---
if prompt := st.chat_input("Ask your UPSC question:"):
    handle_query(prompt)

# --- Sidebar Tips ---
st.sidebar.markdown("---")
st.sidebar.markdown("""
**💡 Tips:**
- Ask about constitutional articles, policies, or current affairs
- Use specific terms for better results
- Check sources for citation details
- Adjust answer length as needed
""")