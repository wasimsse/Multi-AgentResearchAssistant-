"""Parse PDF, DOCX, and TXT files into raw text."""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple


def parse_file(file_path: Path, content: bytes | None = None) -> Tuple[str, str]:
    """
    Parse a file and return (text, source_title).
    content: raw bytes (for uploads); if None, reads from file_path.
    """
    suffix = (file_path.suffix or "").lower()
    if content is None:
        content = file_path.read_bytes()

    if suffix == ".pdf":
        return _parse_pdf(content), file_path.stem
    if suffix == ".docx":
        return _parse_docx(content), file_path.stem
    if suffix == ".txt":
        return _parse_txt(content), file_path.stem
    raise ValueError(f"Unsupported file type: {suffix}")


def _parse_pdf(content: bytes) -> str:
    try:
        import fitz  # pymupdf
        doc = fitz.open(stream=content, filetype="pdf")
        parts: List[str] = []
        for page in doc:
            text = page.get_text()
            if text.strip():
                parts.append(text.strip())
        doc.close()
        return "\n\n".join(parts)
    except ImportError:
        raise ValueError("PDF support requires pymupdf. Run: pip install pymupdf")
    except Exception as e:
        raise ValueError(f"PDF parse error: {e}")


def _parse_docx(content: bytes) -> str:
    try:
        from docx import Document
        from io import BytesIO
        doc = Document(BytesIO(content))
        parts: List[str] = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_text = [c.text.strip() for c in row.cells if c.text.strip()]
                if row_text:
                    parts.append(" | ".join(row_text))
        return "\n\n".join(parts)
    except ImportError:
        raise ValueError("DOCX support requires python-docx. Run: pip install python-docx")
    except Exception as e:
        raise ValueError(f"DOCX parse error: {e}")


def _parse_txt(content: bytes) -> str:
    try:
        return content.decode("utf-8", errors="replace")
    except Exception as e:
        raise ValueError(f"TXT parse error: {e}")
