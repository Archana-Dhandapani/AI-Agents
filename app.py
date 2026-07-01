# import streamlit as st
# import requests

# # -------------------------
# # CONFIG
# # -------------------------
# OLLAMA_URL = "http://localhost:11434/api/generate"
# MODEL = "mistral"

# # -------------------------
# # PAGE SETUP
# # -------------------------
# st.set_page_config(page_title="Open Source Chatbot", layout="wide")

# st.title("💬 Open Source Chatbot (Local LLM)")
# st.caption("No API key • Runs locally using Ollama")

# # -------------------------
# # SESSION STATE (Memory)
# # -------------------------
# if "messages" not in st.session_state:
#     st.session_state.messages = []

# # -------------------------
# # FUNCTION TO CALL MODEL
# # -------------------------
# def get_response(prompt):
#     try:
#         response = requests.post(
#             OLLAMA_URL,
#             json={
#                 "model": MODEL,
#                 "prompt": prompt,
#                 "stream": False
#             }
#         )
#         if response.status_code == 200:
#             return response.json()["response"]
#         else:
#             return "⚠️ Error from model"
#     except Exception as e:
#         return f"❌ Connection error: {e}"

# # -------------------------
# # BUILD PROMPT WITH MEMORY
# # -------------------------
# def build_prompt(user_input):
#     history = ""
#     for msg in st.session_state.messages:
#         role = "User" if msg["role"] == "user" else "Bot"
#         history += f"{role}: {msg['content']}\n"

#     history += f"User: {user_input}\nBot:"
#     return history

# # -------------------------
# # DISPLAY CHAT HISTORY
# # -------------------------
# for msg in st.session_state.messages:
#     if msg["role"] == "user":
#         with st.chat_message("user"):
#             st.write(msg["content"])
#     else:
#         with st.chat_message("assistant"):
#             st.write(msg["content"])

# # -------------------------
# # USER INPUT
# # -------------------------
# user_input = st.chat_input("Hi")

# if user_input:
#     # Show user message
#     st.session_state.messages.append({"role": "user", "content": user_input})
    
#     with st.chat_message("user"):
#         st.write(user_input)

#     # Generate response
#     prompt = build_prompt(user_input)
#     response = get_response(prompt)

#     # Show bot response
#     st.session_state.messages.append({"role": "assistant", "content": response})
    
#     with st.chat_message("assistant"):
#         st.write(response)

import streamlit as st
import requests

# -------------------------
# CONFIG
# -------------------------
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "mistral"

# -------------------------
# PAGE SETUP
# -------------------------
st.set_page_config(page_title="Chatbot", layout="wide")
st.title("💬 AI Chatbot (Local - No API Key)")
st.caption("Powered by Ollama")

# -------------------------
# SESSION STATE
# -------------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

# -------------------------
# SIDEBAR
# -------------------------
with st.sidebar:
    st.header("⚙️ Settings")
    
    if st.button("🗑️ Clear Chat"):
        st.session_state.messages = []
        st.rerun()

# -------------------------
# FUNCTION: CALL MODEL
# -------------------------
def get_response(prompt):
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False
            }
        )
        if response.status_code == 200:
            return response.json()["response"]
        else:
            return "⚠️ Model error"
    except Exception as e:
        return f"❌ Connection error: {e}"

# -------------------------
# FUNCTION: BUILD PROMPT
# -------------------------
def build_prompt():
    prompt = "You are a helpful AI assistant.\n\n"
    
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            prompt += f"User: {msg['content']}\n"
        else:
            prompt += f"Assistant: {msg['content']}\n"
    
    prompt += "Assistant:"
    return prompt

# -------------------------
# DISPLAY CHAT
# -------------------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# -------------------------
# INPUT BOX
# -------------------------
user_input = st.chat_input("Ask anything for user need...")

if user_input:
    # Add user message
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    # Display user message
    with st.chat_message("user"):
        st.write(user_input)

    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("Thinking... 🤔"):
            prompt = build_prompt()
            response = get_response(prompt)
            st.write(response)

    # Save assistant response
    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })