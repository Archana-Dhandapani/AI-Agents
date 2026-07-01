import streamlit as st
import requests
import faiss
import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
import logging

# -------------------------
# LOGGING
# -------------------------
logging.basicConfig(level=logging.INFO)
logging.getLogger("transformers").setLevel(logging.ERROR)

# -------------------------
# CONFIG
# -------------------------
OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "mistral"

# -------------------------
# CACHE EMBEDDING MODEL
# -------------------------
@st.cache_resource
def load_embedder():
    return SentenceTransformer("all-MiniLM-L6-v2")

embed_model = load_embedder()

# -------------------------
# PAGE CONFIG
# -------------------------
st.set_page_config(
    page_title="RAG Chatbot",
    page_icon="📄",
    layout="wide"
)

# -------------------------
# SESSION STATE
# -------------------------
def init_session():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "index" not in st.session_state:
        st.session_state.index = None
    if "chunks" not in st.session_state:
        st.session_state.chunks = []
    if "doc_loaded" not in st.session_state:
        st.session_state.doc_loaded = False

init_session()

# -------------------------
# PDF PROCESSING
# -------------------------
def extract_text(file):
    try:
        reader = PdfReader(file)
        text = ""
        for page in reader.pages:
            content = page.extract_text() or ""
            text += content
        return text.strip()
    except Exception as e:
        return ""

def chunk_text(text, size=500, overlap=100):
    chunks = []
    start = 0

    while start < len(text):
        end = start + size
        chunk = text[start:end]

        if chunk.strip():
            chunks.append(chunk)

        start += size - overlap

    return chunks

# -------------------------
# VECTOR STORE
# -------------------------
def create_vector_store(chunks):
    if not chunks:
        return None

    embeddings = embed_model.encode(
        chunks,
        batch_size=32,
        show_progress_bar=False
    )

    embeddings = np.array(embeddings)

    # FIX: Ensure 2D
    if len(embeddings.shape) == 1:
        embeddings = np.expand_dims(embeddings, axis=0)

    dim = embeddings.shape[1]

    index = faiss.IndexFlatL2(dim)
    index.add(embeddings)

    return index

# -------------------------
# RETRIEVAL
# -------------------------
def retrieve(query, k=3):
    if st.session_state.index is None:
        return []

    try:
        query_vec = embed_model.encode([query])
        query_vec = np.array(query_vec)

        D, I = st.session_state.index.search(query_vec, k)

        results = []
        for i in I[0]:
            if i < len(st.session_state.chunks):
                results.append(st.session_state.chunks[i])

        return results

    except Exception as e:
        return []

# -------------------------
# LLM CALL
# -------------------------
def ask_llm(context, question, model):
    context_text = "\n\n".join(context)

    prompt = f"""
You are a helpful AI assistant.

Use the context to answer clearly.
If unsure, say "I don't know".

Context:
{context_text}

Question:
{question}

Answer:
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": model,
                "prompt": prompt,
                "stream": False
            },
            timeout=180
        )

        data = response.json()

        if "response" in data:
            return data["response"]
        elif "error" in data:
            return f"❌ Model Error: {data['error']}"
        else:
            return "⚠️ Unexpected response"

    except requests.exceptions.ConnectionError:
        return "❌ Ollama not running"
    except Exception as e:
        return f"❌ Error: {e}"

# -------------------------
# SIDEBAR (CONFIG PANEL)
# -------------------------
with st.sidebar:
    st.title("⚙️ Settings")

    model = st.selectbox(
        "Select Model",
        ["mistral", "llama3", "phi"],
        index=0
    )

    k = st.slider("Top-K Chunks", 1, 5, 3)

    st.divider()

    st.subheader("📂 Upload PDF")
    uploaded_file = st.file_uploader("Choose PDF", type="pdf")

    if uploaded_file:
        with st.spinner("Processing document..."):
            text = extract_text(uploaded_file)

            if not text:
                st.error("❌ No readable text found (scanned PDF?)")
            else:
                chunks = chunk_text(text)

                if not chunks:
                    st.error("❌ Chunking failed")
                else:
                    index = create_vector_store(chunks)

                    if index is None:
                        st.error("❌ Index creation failed")
                    else:
                        st.session_state.index = index
                        st.session_state.chunks = chunks
                        st.session_state.doc_loaded = True

                        st.success("✅ Document Ready")
                        st.info(f"Chunks: {len(chunks)}")

    st.divider()

    if st.button("🧹 Clear Chat"):
        st.session_state.messages = []
        st.rerun()

    if st.button("♻️ Reset System"):
        st.session_state.clear()
        st.rerun()

# -------------------------
# MAIN UI
# -------------------------
st.title("💬 Production RAG Chatbot")
st.caption("Local • No API Key • Optimized")

# Chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# -------------------------
# INPUT
# -------------------------
query = st.chat_input("Ask a question...")

if query:
    st.session_state.messages.append({"role": "user", "content": query})

    with st.chat_message("user"):
        st.markdown(query)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):

            if not st.session_state.doc_loaded:
                response = "⚠️ Upload a document first."
                context = []
            else:
                context = retrieve(query, k=k)
                response = ask_llm(context, query, model)

            st.markdown(response)

            # Debug viewer
            if context:
                with st.expander("🔍 Retrieved Context"):
                    for i, chunk in enumerate(context):
                        st.write(f"Chunk {i+1}")
                        st.write(chunk[:400] + "...")

    st.session_state.messages.append({"role": "assistant", "content": response})


# import streamlit as st
# import requests
# import faiss
# import numpy as np
# from pypdf import PdfReader
# from sentence_transformers import SentenceTransformer
# import logging
# import json

# # -------------------------
# # CONFIG
# # -------------------------
# OLLAMA_URL = "http://localhost:11434/api/generate"
# MODEL = "mistral"  # faster model

# # -------------------------
# # LOGGING
# # -------------------------
# logging.getLogger("transformers").setLevel(logging.ERROR)

# # -------------------------
# # LOAD EMBEDDING MODEL
# # -------------------------
# @st.cache_resource
# def load_embedder():
#     return SentenceTransformer("all-MiniLM-L6-v2")

# embed_model = load_embedder()

# # -------------------------
# # PAGE CONFIG
# # -------------------------
# st.set_page_config(page_title="RAG Chatbot", page_icon="📄", layout="wide")

# # -------------------------
# # SESSION STATE
# # -------------------------
# if "messages" not in st.session_state:
#     st.session_state.messages = []

# if "index" not in st.session_state:
#     st.session_state.index = None
#     st.session_state.chunks = []
#     st.session_state.doc_loaded = False

# # -------------------------
# # FUNCTIONS
# # -------------------------

# def extract_text(file):
#     reader = PdfReader(file)
#     text = ""
#     for page in reader.pages:
#         text += page.extract_text() or ""
#     return text.strip()


# def chunk_text(text, size=300, overlap=50):
#     chunks = []
#     start = 0

#     while start < len(text):
#         chunk = text[start:start + size]
#         if chunk.strip():
#             chunks.append(chunk)
#         start += size - overlap

#     return chunks


# def create_vector_store(chunks):
#     if not chunks:
#         return None

#     embeddings = embed_model.encode(chunks, batch_size=32)
#     embeddings = np.array(embeddings)

#     # Fix 1D issue
#     if len(embeddings.shape) == 1:
#         embeddings = np.expand_dims(embeddings, axis=0)

#     index = faiss.IndexFlatL2(embeddings.shape[1])
#     index.add(embeddings)

#     return index


# def retrieve(query, k=2):
#     if st.session_state.index is None:
#         return []

#     query_vec = embed_model.encode([query])
#     D, I = st.session_state.index.search(np.array(query_vec), k)

#     return [st.session_state.chunks[i] for i in I[0] if i < len(st.session_state.chunks)]


# # 🔥 STREAMING LLM RESPONSE (NO TIMEOUT)
# def ask_llm_stream(context, question):
#     context_text = "\n\n".join(context)

#     prompt = f"""
# You are a helpful assistant.

# Use the context to answer clearly.

# Context:
# {context_text}

# Question:
# {question}

# Answer:
# """

#     try:
#         response = requests.post(
#             OLLAMA_URL,
#             json={
#                 "model": MODEL,
#                 "prompt": prompt,
#                 "stream": True
#             },
#             stream=True,
#             timeout=180
#         )

#         full_response = ""
#         placeholder = st.empty()

#         for line in response.iter_lines():
#             if line:
#                 try:
#                     data = json.loads(line.decode("utf-8"))
#                     token = data.get("response", "")
#                     full_response += token

#                     # Live typing effect
#                     placeholder.markdown(full_response)

#                 except:
#                     pass

#         return full_response

#     except Exception as e:
#         return f"❌ Error: {e}"


# # -------------------------
# # SIDEBAR
# # -------------------------
# with st.sidebar:
#     st.title("📂 Document")

#     uploaded_file = st.file_uploader("Upload PDF", type="pdf")

#     if uploaded_file:
#         with st.spinner("Processing..."):
#             text = extract_text(uploaded_file)

#             if not text:
#                 st.error("❌ No readable text found")
#             else:
#                 chunks = chunk_text(text)

#                 if not chunks:
#                     st.error("❌ Chunking failed")
#                 else:
#                     index = create_vector_store(chunks)

#                     if index is None:
#                         st.error("❌ Index failed")
#                     else:
#                         st.session_state.index = index
#                         st.session_state.chunks = chunks
#                         st.session_state.doc_loaded = True

#                         st.success("✅ Ready")
#                         st.info(f"Chunks: {len(chunks)}")

#     st.divider()

#     if st.button("🧹 Clear Chat"):
#         st.session_state.messages = []
#         st.rerun()

#     if st.button("♻️ Reset"):
#         st.session_state.clear()
#         st.rerun()


# # -------------------------
# # MAIN UI
# # -------------------------
# st.title("💬 RAG Chatbot (Fast + Local)")
# st.caption("Streaming • No API • Optimized")

# # Chat history
# for msg in st.session_state.messages:
#     with st.chat_message(msg["role"]):
#         st.markdown(msg["content"])

# # -------------------------
# # INPUT
# # -------------------------
# query = st.chat_input("Ask a question...")

# if query:
#     st.session_state.messages.append({"role": "user", "content": query})

#     with st.chat_message("user"):
#         st.markdown(query)

#     with st.chat_message("assistant"):

#         if not st.session_state.doc_loaded:
#             response = "⚠️ Upload a PDF first."
#             st.markdown(response)
#         else:
#             context = retrieve(query)
#             response = ask_llm_stream(context, query)

#             # Debug view
#             if context:
#                 with st.expander("🔍 Context"):
#                     for i, c in enumerate(context):
#                         st.write(f"Chunk {i+1}")
#                         st.write(c[:300] + "...")

#     st.session_state.messages.append({"role": "assistant", "content": response})