"""Local SQLite Metadata Store for PlantSathi AI.

Maintains document registry, indexing provenance, chunk counts,
OCR indicators, and query history for real dashboard metrics.
All operations are local and thread-safe.
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from src.core.config import settings
from src.utils.logging_config import logger


class MetadataStore:
    """Thread-safe SQLite metadata and document registry."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or settings.METADATA_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=20.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        """Create tables if they do not exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    document_name TEXT NOT NULL,
                    original_filename TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    content_hash TEXT UNIQUE NOT NULL,
                    file_size_bytes INTEGER NOT NULL,
                    total_pages INTEGER NOT NULL,
                    pages_with_text INTEGER NOT NULL,
                    pages_needing_ocr INTEGER NOT NULL,
                    total_chunks INTEGER NOT NULL,
                    document_type TEXT DEFAULT 'Manual',
                    equipment_id TEXT,
                    department TEXT,
                    version TEXT DEFAULT '1.0',
                    status TEXT DEFAULT 'pending',
                    error_message TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS query_logs (
                    query_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_question TEXT NOT NULL,
                    language TEXT DEFAULT 'en',
                    retrieved_chunks_count INTEGER NOT NULL,
                    citations_count INTEGER NOT NULL,
                    response_time_ms REAL NOT NULL,
                    timestamp TEXT NOT NULL
                )
            """)
            conn.commit()

    def get_document_by_hash(self, content_hash: str) -> Optional[Dict[str, Any]]:
        """Look up document by SHA-256 hash to detect duplicates."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM documents WHERE content_hash = ?", (content_hash,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_document_by_id(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Look up document by its unique ID."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM documents WHERE document_id = ?", (document_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def register_document(self, doc_data: Dict[str, Any]) -> None:
        """Register a newly ingested document."""
        now = datetime.now(timezone.utc).isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO documents (
                    document_id, document_name, original_filename, file_path,
                    content_hash, file_size_bytes, total_pages, pages_with_text,
                    pages_needing_ocr, total_chunks, document_type, equipment_id,
                    department, version, status, error_message, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                doc_data["document_id"],
                doc_data["document_name"],
                doc_data["original_filename"],
                doc_data["file_path"],
                doc_data["content_hash"],
                doc_data.get("file_size_bytes", 0),
                doc_data.get("total_pages", 0),
                doc_data.get("pages_with_text", 0),
                doc_data.get("pages_needing_ocr", 0),
                doc_data.get("total_chunks", 0),
                doc_data.get("document_type", "Manual"),
                doc_data.get("equipment_id", ""),
                doc_data.get("department", ""),
                doc_data.get("version", "1.0"),
                doc_data.get("status", "indexed"),
                doc_data.get("error_message", None),
                doc_data.get("created_at", now),
                now
            ))
            conn.commit()
            logger.info(f"Registered document {doc_data['document_id']} ({doc_data['document_name']})")

    def update_document_status(self, document_id: str, status: str, total_chunks: int = 0, error: Optional[str] = None) -> None:
        """Update indexing status and chunk count."""
        now = datetime.now(timezone.utc).isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE documents 
                SET status = ?, total_chunks = ?, error_message = ?, updated_at = ?
                WHERE document_id = ?
            """, (status, total_chunks, error, now, document_id))
            conn.commit()

    def list_documents(self) -> List[Dict[str, Any]]:
        """List all indexed documents ordered by creation time."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM documents ORDER BY created_at DESC")
            return [dict(row) for row in cursor.fetchall()]

    def delete_document(self, document_id: str) -> bool:
        """Remove a document record from metadata store."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM documents WHERE document_id = ?", (document_id,))
            conn.commit()
            return cursor.rowcount > 0

    def log_query(self, question: str, language: str, chunks_count: int, citations_count: int, response_time_ms: float) -> None:
        """Record query telemetry for dashboard metrics without storing sensitive model internal states."""
        now = datetime.now(timezone.utc).isoformat()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO query_logs (user_question, language, retrieved_chunks_count, citations_count, response_time_ms, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (question[:250], language, chunks_count, citations_count, response_time_ms, now))
            conn.commit()

    def get_dashboard_stats(self) -> Dict[str, Any]:
        """Compute real statistical metrics for the dashboard view."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*), SUM(total_pages), SUM(total_chunks), SUM(pages_needing_ocr) FROM documents WHERE status = 'indexed'")
            doc_row = cursor.fetchone()

            total_docs = doc_row[0] or 0
            total_pages = doc_row[1] or 0
            total_chunks = doc_row[2] or 0
            total_ocr_needed = doc_row[3] or 0

            cursor.execute("SELECT COUNT(*) FROM query_logs")
            total_queries = cursor.fetchone()[0] or 0

            cursor.execute("SELECT AVG(response_time_ms) FROM query_logs")
            avg_latency = cursor.fetchone()[0] or 0.0

            cursor.execute("SELECT * FROM documents ORDER BY updated_at DESC LIMIT 5")
            recent_docs = [dict(row) for row in cursor.fetchall()]

            return {
                "total_documents": total_docs,
                "total_pages": total_pages,
                "total_chunks": total_chunks,
                "total_ocr_needed": total_ocr_needed,
                "total_queries": total_queries,
                "avg_response_time_ms": round(avg_latency, 2),
                "recent_documents": recent_docs
            }
