"""
Resume Parser Module
Extracts text content from PDF and DOCX resume files.
"""

import os
from PyPDF2 import PdfReader
from docx import Document


def parse_pdf(filepath: str) -> str:
    """Extract text from a PDF file."""
    try:
        reader = PdfReader(filepath)
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return "\n".join(text_parts)
    except Exception as e:
        print(f"Error parsing PDF '{filepath}': {e}")
        return ""


def parse_docx(filepath: str) -> str:
    """Extract text from a DOCX file."""
    try:
        doc = Document(filepath)
        text_parts = []
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text_parts.append(cell.text)
        return "\n".join(text_parts)
    except Exception as e:
        print(f"Error parsing DOCX '{filepath}': {e}")
        return ""


def parse_resume(filepath: str) -> str:
    """Auto-detect file format and extract text."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".pdf":
        return parse_pdf(filepath)
    elif ext in (".docx", ".doc"):
        return parse_docx(filepath)
    elif ext == ".txt":
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            print(f"Error reading text file '{filepath}': {e}")
            return ""
    else:
        print(f"Unsupported file format: {ext}")
        return ""


def load_all_resumes(folder_path: str) -> dict[str, str]:
    """
    Load and parse all resume files from a folder.
    Returns a dict mapping filename -> extracted text.
    """
    resumes = {}
    supported_extensions = {".pdf", ".docx", ".doc", ".txt"}

    if not os.path.exists(folder_path):
        os.makedirs(folder_path, exist_ok=True)
        print(f"Created resumes folder: {folder_path}")
        return resumes

    for filename in os.listdir(folder_path):
        ext = os.path.splitext(filename)[1].lower()
        if ext in supported_extensions:
            filepath = os.path.join(folder_path, filename)
            text = parse_resume(filepath)
            if text.strip():
                resumes[filename] = text
                print(f"[+] Parsed: {filename} ({len(text)} chars)")
            else:
                print(f"[-] Empty or failed: {filename}")

    return resumes
