from pdfminer.high_level import extract_text
from docx import Document
import tempfile
import os
import re
from typing import List

def extract_text_from_pdf_bytes(file_content: bytes) -> str:
    """Extract text from PDF bytes"""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(file_content)
        tmp_path = tmp.name
    try:
        text = extract_text(tmp_path)
        return text
    finally:
        os.remove(tmp_path)

def extract_text_from_docx_bytes(file_content: bytes) -> str:
    """BETTER DOCX extraction - handles tables, formatting"""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
        tmp.write(file_content)
        tmp_path = tmp.name
    try:
        doc = Document(tmp_path)
        full_text = []
        
        # Get all paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text.strip())
        
        # Get text from tables too
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        if para.text.strip():
                            full_text.append(para.text.strip())
        
        return "\n".join(full_text)
    finally:
        os.remove(tmp_path)

def clean_line(line: str) -> str:
    """Clean up messy DOCX lines"""
    # Remove extra spaces, weird characters
    line = re.sub(r'\s+', ' ', line.strip())
    # Remove underlines, styling artifacts
    line = re.sub(r'[_-]{2,}', '', line)
    # Remove page numbers, dates alone
    if re.match(r'^\d{4}$|^\d{1,2}/\d{1,2}/\d{4}$', line):
        return ""
    return line.strip()

def get_resume_lines(uploaded_file) -> List[str]:
    """Main function - now much more robust"""
    file_content = uploaded_file.read()
    uploaded_file.seek(0)  # Reset file pointer
    
    if uploaded_file.name.lower().endswith('.pdf'):
        text = extract_text_from_pdf_bytes(file_content)
    elif uploaded_file.name.lower().endswith('.docx'):
        text = extract_text_from_docx_bytes(file_content)
    else:
        raise ValueError(f"Unsupported file type: {uploaded_file.name}")
    
    # Split and clean lines
    lines = text.split('\n')
    clean_lines = []
    for line in lines:
        cleaned = clean_line(line)
        if cleaned and len(cleaned) > 2:  # Only keep meaningful lines
            clean_lines.append(cleaned)
    
    return clean_lines
