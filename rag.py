import chromadb
from pypdf import PdfReader
from groq import Groq
import time
import hashlib

chroma_client = chromadb.EphemeralClient()
collection = None

def load_pdf(pdf_path):
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        extracted = page.extract_text()
        if extracted:
            text += extracted + "\n"
    return text

def chunk_text(text, chunk_size=500, overlap=50):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if len(chunk) > 50:
            chunks.append(chunk)
        start = end - overlap
    return chunks

def simple_embed(text):
    """
    Simple keyword based embedding using character frequencies.
    No ML model needed — works on any hardware.
    Returns a 128 dimensional vector.
    """
    vector = [0.0] * 128
    text_lower = text.lower()
    for i, char in enumerate(text_lower[:128]):
        vector[i % 128] += ord(char) / 1000.0
    # Normalize
    magnitude = sum(x**2 for x in vector) ** 0.5
    if magnitude > 0:
        vector = [x / magnitude for x in vector]
    return vector

def ingest_pdf(pdf_path):
    global collection

    try:
        chroma_client.delete_collection("aws_docs")
    except:
        pass

    collection = chroma_client.create_collection("aws_docs")

    text = load_pdf(pdf_path)
    if not text:
        raise ValueError("Could not extract text from PDF")

    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("No chunks generated")

    # Generate embeddings manually
    embeddings = [simple_embed(chunk) for chunk in chunks]

    collection.add(
        documents=chunks,
        embeddings=embeddings,
        ids=[f"chunk_{i}" for i in range(len(chunks))]
    )

    return len(chunks)

def ask_question(query, api_key, top_k=3):
    global collection

    if collection is None:
        raise ValueError("No document ingested yet. Call /ingest first.")

    start_time = time.time()

    # Embed query the same way
    query_embedding = simple_embed(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )
    relevant_chunks = results["documents"][0]
    context = "\n\n".join(relevant_chunks)

    prompt = f"""You are a helpful assistant that answers questions about the AWS Customer Agreement.
Answer the question using ONLY the context provided below.
If the answer cannot be found in the context, respond with exactly:
"I don't have that information in the document."
Do not make up answers. Be precise and concise.

Context:
{context}

Question: {query}

Answer:"""

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )

    answer = response.choices[0].message.content
    response_time_ms = (time.time() - start_time) * 1000
    answer_found = "i don't have that information" not in answer.lower()

    return {
        "answer": answer,
        "source_chunks": relevant_chunks,
        "answer_found": answer_found,
        "response_time_ms": round(response_time_ms, 2)
    }