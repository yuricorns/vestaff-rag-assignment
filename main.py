import time
import os
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator
from database import init_db, save_log, get_analytics
from rag import ingest_pdf, ask_question

# Initialize FastAPI app
app = FastAPI(
    title="RAG Document Q&A API",
    description="Junior AI Developer Assignment — Vestaff",
    version="1.0.0"
)

# Allow Streamlit frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
init_db()

# Store API key in memory
API_KEY = ""
PDF_PATH = "aws_agreement.pdf"

# ── Pydantic Models ───────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str

@field_validator("query")
@classmethod
def query_must_not_be_empty(cls, v):
    if not v or not v.strip():
        raise ValueError("Query cannot be empty")
    return v.strip()

class QueryResponse(BaseModel):
    answer: str
    source_chunks: list
    answer_found: bool
    response_time_ms: float

class IngestResponse(BaseModel):
    message: str
    chunks_stored: int

class AnalyticsResponse(BaseModel):
    total_queries: int
    average_latency_ms: float
    frequent_questions: list
    unanswered_queries: list

# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    """Health check endpoint"""
    return {
        "message": "RAG Q&A API is running",
        "endpoints": ["/ingest", "/ask", "/analytics"]
    }

@app.post("/ingest", response_model=IngestResponse)
def ingest():
    """
    Process and embed the AWS Customer Agreement PDF.
    Must be called before /ask will work.
    """
    try:
        # Check if PDF exists
        if not os.path.exists(PDF_PATH):
            raise HTTPException(
                status_code=404,
                detail=f"PDF not found at {PDF_PATH}. Please add aws_agreement.pdf to the project folder."
            )

        chunks_stored = ingest_pdf(PDF_PATH)

        return IngestResponse(
            message=f"PDF successfully ingested and indexed",
            chunks_stored=chunks_stored
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error ingesting PDF: {str(e)}"
        )

@app.post("/ask", response_model=QueryResponse)
def ask(request: QueryRequest):
    """
    Accept a query, run RAG pipeline,
    return answer + source chunks,
    log everything to SQLite.
    """
    try:
        # Run RAG pipeline
        result = ask_question(
            query=request.query,
            api_key=API_KEY,
            top_k=3
        )

        # Save to database
        save_log(
            query=request.query,
            answer=result["answer"],
            source_chunks=result["source_chunks"],
            answer_found=result["answer_found"],
            response_time_ms=result["response_time_ms"]
        )

        return QueryResponse(
            answer=result["answer"],
            source_chunks=result["source_chunks"],
            answer_found=result["answer_found"],
            response_time_ms=result["response_time_ms"]
        )

    except ValueError as e:
        # Handle "no document ingested" error
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )

@app.get("/analytics", response_model=AnalyticsResponse)
def analytics():
    """
    Return SQL analytics from query logs.
    - Most frequent questions
    - Unanswered queries
    - Average response latency
    """
    try:
        data = get_analytics()
        return AnalyticsResponse(**data)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching analytics: {str(e)}"
        )