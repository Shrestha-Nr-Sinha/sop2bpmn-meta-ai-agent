import os
import io
from PyPDF2 import PdfReader
from PIL import Image
from docx import Document  

def extract_content(file_path):
    """Determines file type and extracts content accordingly."""
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.pdf':
        return _read_pdf(file_path)
    elif ext in ['.docx', '.doc']: 
        return _read_docx(file_path)
    elif ext in ['.png', '.jpg', '.jpeg']:
        return {"type": "image", "path": file_path}
    else:
        return _read_text(file_path)

def _read_pdf(path):
    reader = PdfReader(path)
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"
    return {"type": "text", "content": text}

def _read_docx(path):
    """Reads text from a Word Document."""
    doc = Document(path)
    full_text = []
    for para in doc.paragraphs:
        full_text.append(para.text)
    # Join all paragraphs with a newline
    return {"type": "text", "content": "\n".join(full_text)}

def _read_text(path):
    with open(path, 'r', encoding='utf-8') as f:
        return {"type": "text", "content": f.read()}