import streamlit as st
import requests
import pandas as pd

# ── Config ────────────────────────────────────────────────────────────────────
API_BASE = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="RAG Document Q&A",
    page_icon="📄",
    layout="wide"
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #f8fafc; }
    .stApp { font-family: 'Segoe UI', sans-serif; }
    .header-box {
        background: linear-gradient(135deg, #1e3a5f, #2563eb);
        padding: 2rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: white;
        padding: 1.2rem;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
        text-align: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }
    .metric-number {
        font-size: 2rem;
        font-weight: 700;
        color: #2563eb;
    }
    .metric-label {
        font-size: 13px;
        color: #64748b;
        margin-top: 4px;
    }
    .answer-box {
        background: white;
        border: 1px solid #e2e8f0;
        border-left: 4px solid #2563eb;
        border-radius: 8px;
        padding: 1.2rem 1.5rem;
        margin: 1rem 0;
    }
    .source-box {
        background: #f1f5f9;
        border: 1px solid #cbd5e1;
        border-radius: 6px;
        padding: 0.8rem 1rem;
        margin: 4px 0;
        font-size: 13px;
        color: #475569;
    }
    .not-found {
        background: #fef2f2;
        border-left: 4px solid #ef4444;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        color: #b91c1c;
    }
    .latency-tag {
        background: #f0fdf4;
        color: #166534;
        font-size: 12px;
        padding: 3px 10px;
        border-radius: 10px;
        display: inline-block;
        margin-top: 8px;
    }
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="header-box">
    <h1 style="margin:0; font-size:1.8rem;">📄 RAG Document Q&A System</h1>
    <p style="margin:6px 0 0; opacity:0.85;">AWS Customer Agreement — Powered by Groq LLM + ChromaDB</p>
</div>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "ingested" not in st.session_state:
    st.session_state.ingested = False

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Setup")

    # Ingest button
    if not st.session_state.ingested:
        st.warning("Document not loaded yet.")
        if st.button("📥 Load AWS Agreement PDF", use_container_width=True):
            with st.spinner("Processing PDF..."):
                try:
                    response = requests.post(f"{API_BASE}/ingest")
                    data = response.json()

                    if response.status_code == 200:
                        st.session_state.ingested = True
                        st.success(f"✅ {data['chunks_stored']} chunks indexed!")
                        st.rerun()
                    else:
                        st.error(f"Error: {data.get('detail', 'Unknown error')}")
                except Exception as e:
                    st.error(f"Cannot connect to API: {e}")
    else:
        st.success("✅ Document loaded and ready")
        if st.button("🔄 Reload Document", use_container_width=True):
            with st.spinner("Reloading..."):
                try:
                    response = requests.post(f"{API_BASE}/ingest")
                    if response.status_code == 200:
                        st.session_state.messages = []
                        st.rerun()
                except Exception as e:
                    st.error(str(e))

    st.markdown("---")
    st.markdown("### 📊 Navigation")
    page = st.radio(
        "Go to",
        ["💬 Chat", "📊 Analytics"],
        label_visibility="collapsed"
    )

    st.markdown("---")
    st.markdown("### ℹ️ Architecture")
    st.markdown("""
    <div style="font-size:12px; color:#64748b; line-height:1.8;">
    📄 PDF → Chunks (500 chars)<br>
    🧠 ChromaDB embeddings<br>
    🔍 Semantic search (top-3)<br>
    ⚡ Groq LLM generation<br>
    💾 SQLite usage logging<br>
    🚀 FastAPI backend
    </div>
    """, unsafe_allow_html=True)

# ── Chat Page ─────────────────────────────────────────────────────────────────
if "Chat" in page:
    st.markdown("### 💬 Ask a Question")

    if not st.session_state.ingested:
        st.info("👈 Please load the PDF document first using the sidebar button.")
    else:
        # Display chat history
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                with st.chat_message("user"):
                    st.write(msg["content"])
            else:
                with st.chat_message("assistant"):
                    if msg.get("answer_found", True):
                        st.markdown(f"""
                        <div class="answer-box">
                            {msg["content"]}
                            <div class="latency-tag">
                                ⚡ {msg.get("latency", 0)}ms
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div class="not-found">
                            ❌ {msg["content"]}
                        </div>
                        """, unsafe_allow_html=True)

                    # Show source chunks
                    if msg.get("sources"):
                        with st.expander("📎 Source chunks used"):
                            for i, chunk in enumerate(msg["sources"]):
                                st.markdown(f"""
                                <div class="source-box">
                                    <strong>Chunk {i+1}:</strong> {chunk[:300]}...
                                </div>
                                """, unsafe_allow_html=True)

        # Question input
        question = st.chat_input("Ask anything about the AWS Customer Agreement...")

        if question:
            st.session_state.messages.append({
                "role": "user",
                "content": question
            })

            with st.spinner("Searching document and generating answer..."):
                try:
                    response = requests.post(
                        f"{API_BASE}/ask",
                        json={"query": question}
                    )
                    data = response.json()

                    if response.status_code == 200:
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": data["answer"],
                            "answer_found": data["answer_found"],
                            "sources": data["source_chunks"],
                            "latency": data["response_time_ms"]
                        })
                    else:
                        st.error(f"API Error: {data.get('detail', 'Unknown error')}")

                except Exception as e:
                    st.error(f"Cannot connect to API: {e}")

            st.rerun()

        # Clear chat button
        if st.session_state.messages:
            if st.button("🗑️ Clear Chat"):
                st.session_state.messages = []
                st.rerun()

# ── Analytics Page ─────────────────────────────────────────────────────────────
elif "Analytics" in page:
    st.markdown("### 📊 Usage Analytics")

    try:
        response = requests.get(f"{API_BASE}/analytics")

        if response.status_code == 200:
            data = response.json()

            # Metric cards
            col1, col2, col3 = st.columns(3)

            with col1:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-number">{data['total_queries']}</div>
                    <div class="metric-label">Total Queries</div>
                </div>
                """, unsafe_allow_html=True)

            with col2:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-number">{data['average_latency_ms']}ms</div>
                    <div class="metric-label">Avg Response Time</div>
                </div>
                """, unsafe_allow_html=True)

            with col3:
                unanswered_count = len(data['unanswered_queries'])
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-number">{unanswered_count}</div>
                    <div class="metric-label">Unanswered Queries</div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("---")

            # Most frequent questions
            st.markdown("#### 🔥 Most Frequently Asked Questions")
            if data['frequent_questions']:
                df_frequent = pd.DataFrame(data['frequent_questions'])
                st.dataframe(
                    df_frequent,
                    use_container_width=True,
                    hide_index=True
                )
                st.bar_chart(
                    df_frequent.set_index("query")["count"]
                )
            else:
                st.info("No queries logged yet. Ask some questions first.")

            st.markdown("---")

            # Unanswered queries
            st.markdown("#### ❌ Queries Where No Answer Was Found")
            if data['unanswered_queries']:
                df_unanswered = pd.DataFrame(data['unanswered_queries'])
                st.dataframe(
                    df_unanswered,
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.success("All queries were answered successfully!")

        else:
            st.error(f"Analytics error: {response.json().get('detail')}")

    except Exception as e:
        st.error(f"Cannot connect to API. Make sure FastAPI is running: {e}")