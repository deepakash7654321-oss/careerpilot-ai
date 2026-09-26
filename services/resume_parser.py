"""
Resume Ingestion & Text Extraction Service
Supports PDF and DOCX files with robust fallback cleaning.
"""
import io
import re
from typing import Dict, Any, Tuple
import pypdf
import docx


def clean_extracted_text(text: str) -> str:
    """Clean and normalize extracted resume text."""
    if not text:
        return ""
    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Replace weird unicode whitespace
    text = re.sub(r"[\xa0\u200b\u200e\u200f]", " ", text)
    # Remove multiple sequential spaces
    text = re.sub(r"[ \t]+", " ", text)
    # Collapse excessive line breaks (more than 2 into 2)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(file_bytes: bytes) -> Tuple[str, int]:
    """
    Extract raw text from a PDF file using pypdf.
    Returns (cleaned_text, page_count).
    """
    stream = io.BytesIO(file_bytes)
    reader = pypdf.PdfReader(stream)
    page_count = len(reader.pages)
    
    extracted_pages = []
    for idx, page in enumerate(reader.pages):
        page_text = page.extract_text() or ""
        extracted_pages.append(page_text)
    
    combined_text = "\n\n".join(extracted_pages)
    return clean_extracted_text(combined_text), page_count


def extract_text_from_docx(file_bytes: bytes) -> Tuple[str, int]:
    """
    Extract raw text from a DOCX file using python-docx.
    Returns (cleaned_text, paragraph_count).
    """
    stream = io.BytesIO(file_bytes)
    doc = docx.Document(stream)
    
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    
    # Also extract any text from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_text:
                paragraphs.append(" | ".join(row_text))
                
    combined_text = "\n".join(paragraphs)
    return clean_extracted_text(combined_text), len(paragraphs)


def parse_resume_file(uploaded_file) -> Dict[str, Any]:
    """
    Dispatcher function to ingest uploaded Streamlit file (PDF or DOCX).
    Returns structured ingestion result.
    """
    try:
        filename = uploaded_file.name
        file_bytes = uploaded_file.read()
        file_size_kb = len(file_bytes) / 1024.0
        
        lower_name = filename.lower()
        if lower_name.endswith(".pdf"):
            text, count = extract_text_from_pdf(file_bytes)
            file_type = "PDF"
            meta_label = f"{count} Page{'s' if count != 1 else ''}"
        elif lower_name.endswith(".docx") or lower_name.endswith(".doc"):
            text, count = extract_text_from_docx(file_bytes)
            file_type = "DOCX"
            meta_label = f"{count} Paragraphs/Blocks"
        else:
            # Try as utf-8 text
            text = clean_extracted_text(file_bytes.decode("utf-8", errors="ignore"))
            file_type = "TXT"
            meta_label = f"{len(text.splitlines())} Lines"
            
        words = len(text.split())
        chars = len(text)
        
        if not text.strip():
            return {
                "success": False,
                "error": "The uploaded file appears to be empty or contains scanned images without extractable text.",
                "raw_text": "",
                "filename": filename
            }
            
        return {
            "success": True,
            "filename": filename,
            "file_type": file_type,
            "file_size_kb": round(file_size_kb, 1),
            "meta_label": meta_label,
            "word_count": words,
            "char_count": chars,
            "raw_text": text
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to extract document contents: {str(e)}",
            "raw_text": "",
            "filename": getattr(uploaded_file, "name", "unknown")
        }
