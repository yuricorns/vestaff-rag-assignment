# RAG Document Q&A System
### Junior AI Developer Assignment — Vestaff

A production-style Retrieval-Augmented Generation (RAG) system that answers 
questions about the AWS Customer Agreement, built with FastAPI, ChromaDB, 
Groq LLM, and Streamlit.

## Architecture Overview

aws_agreement.pdf
↓
PDF Parser (pypdf)
↓
Text Chunker (500 chars, 50 overlap)
↓
ChromaDB Vector Store (embeddings)
↓
FastAPI Backend (/ingest, /ask, /analytics)
↓          ↓
SQLite DB    Groq LLM
(logging)   (generation)
↓
Streamlit Frontend
(chat + analytics)

## Key Design Decisions

### Chunking Strategy
- **Chunk size: 500 characters** — Large enough to contain meaningful 
  context from a legal document, small enough for precise retrieval. 
  Legal documents have dense information — smaller chunks improve 
  retrieval accuracy.
- **Overlap: 50 characters** — Prevents losing context at chunk 
  boundaries. Legal sentences are long and may split across chunks — 
  overlap ensures both chunks retain enough context.

### Retrieval (top-k=3)
- Retrieves 3 most relevant chunks per query
- Enough context for accurate answers without overwhelming the prompt
- Configurable if needed for different document types

### LLM Choice — Groq (llama-3.3-70b-versatile)
- Free tier available — no cost required
- Fast inference — low latency responses
- Strong instruction following for grounded prompting

### Hallucination Prevention
- System prompt explicitly instructs the LLM to answer ONLY from 
  provided context
- If answer not found — returns "I don't have that information 
  in the document"
- answer_found flag tracked in database for analytics

### SQL Schema Design
```sql
CREATE TABLE query_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query TEXT NOT NULL,
    answer TEXT,
    source_chunks TEXT,
    answer_found INTEGER DEFAULT 1,
    response_time_ms REAL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)


## Project Structure

vestaff-rag/

├── main.py          # FastAPI backend — all endpoints

├── rag.py           # RAG pipeline — PDF parsing, chunking, retrieval

├── database.py      # SQLite — logging and analytics queries

├── frontend.py      # Streamlit — chat UI and analytics dashboard

├── aws_agreement.pdf # Source document

├── rag_logs.db      # Auto-created SQLite database

└── README.md        # This file


## Setup Instructions

### Prerequisites
- Python 3.10+
- Groq API key (free at console.groq.com)

### Installation

```bash
# Clone the repository
git clone https://github.com/yuricorns/vestaff-rag-assignment
cd vestaff-rag-assignment

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install fastapi uvicorn chromadb groq pypdf streamlit requests pydantic python-multipart pandas
```

### Configuration

API_KEY = ""
```

### Running the Application

**Terminal 1 — Start FastAPI backend:**
```bash
python -m uvicorn main:app --reload
```
API runs at: http://127.0.0.1:8000
API docs at: http://127.0.0.1:8000/docs

**Terminal 2 — Start Streamlit frontend:**
```bash
python -m streamlit run frontend.py
```
UI runs at: http://localhost:8501

### Usage

1. Open http://localhost:8501
2. Click "Load AWS Agreement PDF" in sidebar
3. Wait for confirmation — chunks indexed
4. Type any question about the AWS Customer Agreement
5. View answers with source chunks
6. Click Analytics tab to see usage statistics

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | / | Health check |
| POST | /ingest | Process and embed the PDF |
| POST | /ask | Query the RAG pipeline |
| GET | /analytics | Fetch usage analytics |

### POST /ask — Request
```json
{
  "query": "What is the AWS Customer Agreement?"
}
```

### POST /ask — Response
```json
{
  "answer": "The AWS Customer Agreement is...",
  "source_chunks": ["chunk 1...", "chunk 2...", "chunk 3..."],
  "answer_found": true,
  "response_time_ms": 1243.5
}
```

### GET /analytics — Response
```json
{
  "total_queries": 30,
  "average_latency_ms": 1456.2,
  "frequent_questions": [...],
  "unanswered_queries": [...]
}

## Analytics Features

Backed by SQL queries using GROUP BY, COUNT, AVG:

- **Most frequently asked questions** — GROUP BY query, ORDER BY count DESC
- **Queries where no answer was found** — WHERE answer_found = 0
- **Average response latency** — AVG(response_time_ms)
- **Total query count** — COUNT(*)

## Assumptions & Limitations

- Single document system — designed for one static PDF
- ChromaDB runs in-memory — embeddings reset on server restart
- API key stored in code — use environment variables in production
- Chunk size optimized for AWS agreement — may need tuning for other docs


