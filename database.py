import sqlite3
import time

DB_PATH = "rag_logs.db"

def init_db():
    """Create the logs table if it doesn't exist"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS query_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT NOT NULL,
            answer TEXT,
            source_chunks TEXT,
            answer_found INTEGER DEFAULT 1,
            response_time_ms REAL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def save_log(query, answer, source_chunks, answer_found, response_time_ms):
    """Save every query and response to database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO query_logs 
        (query, answer, source_chunks, answer_found, response_time_ms)
        VALUES (?, ?, ?, ?, ?)
    """, (query, answer, str(source_chunks), int(answer_found), response_time_ms))
    conn.commit()
    conn.close()

def get_analytics():
    """Run analytics queries and return results"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Most frequently asked questions
    cursor.execute("""
        SELECT query, COUNT(*) as count 
        FROM query_logs 
        GROUP BY query 
        ORDER BY count DESC 
        LIMIT 10
    """)
    frequent_questions = [
        {"query": row[0], "count": row[1]} 
        for row in cursor.fetchall()
    ]

    # Queries where no answer was found
    cursor.execute("""
        SELECT query, timestamp 
        FROM query_logs 
        WHERE answer_found = 0
        ORDER BY timestamp DESC
    """)
    unanswered = [
        {"query": row[0], "timestamp": row[1]} 
        for row in cursor.fetchall()
    ]

    # Average response latency
    cursor.execute("""
        SELECT AVG(response_time_ms) as avg_latency
        FROM query_logs
    """)
    avg_latency = cursor.fetchone()[0] or 0

    # Total queries
    cursor.execute("SELECT COUNT(*) FROM query_logs")
    total_queries = cursor.fetchone()[0]

    conn.close()

    return {
        "total_queries": total_queries,
        "average_latency_ms": round(avg_latency, 2),
        "frequent_questions": frequent_questions,
        "unanswered_queries": unanswered
    }