import re

from pypdf import PdfReader
import os

def read_pdf(file_path):
    """
    Extracts text from a PDF file.

    Args:
        file_path (str): The path to the PDF file.
    """
    pages=[]

    reader = PdfReader(file_path)
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text)
    return "\n".join(pages)

def read_text(file_path):
    """
    Extracts text from a TXT file.

    Args:
        file_path (str): The path to the TXT file.
    """
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()

READERS = {
    ".pdf": read_pdf,
    ".txt": read_text,
}

def load_documents(path):
    ext = os.path.splitext(path)[1].lower()
    reader = READERS.get(ext)
    if reader is None:
        print(f"Skipping {path}: Unsupported file type {ext}")
        return None
    try:
        text = reader(path)
    except Exception as e:
        print(f"Could not read {path}: {type(e).__name__} - {e}")
        return None

    if text is None or not text.strip():
        print(f"Skipping {path}: no text found (MAy be a saccaned PDF or an image-based Pdf)")
        return None
    return text


def split_by_headings(text, headings):
    current = []
    sections = []

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue
        if line.casefold() in {heading.casefold() for heading in headings}:
            if current:
                sections.append(" ".join(current))
            current = [line]
        else:
            current.append(line)

    if current:
        sections.append(" ".join(current))

    return sections

def split_by_blank_lines(text):
    paragraphs = []

    for block in re.split(r'\n\s*\n', text):
        cleaned = " ".join(block.split())
        if cleaned:
            paragraphs.append(cleaned)

    return paragraphs


HEADINGS = {
    "faq.pdf": ["Refund Policy", "Shipping", "Shop Timings","Warranty", "Payment Methods", "Contact Support"],
}

def split_section(name, text):
    headings = HEADINGS.get(name, [])

    if not text or not text.strip():
        return []

    if headings:
        return split_by_headings(text, headings)
    
    if re.search(r"\n\s*\n", text):
        return split_by_blank_lines(text)

    return [text]


def chunk_text(text, max_size, overlap):
    if overlap >= max_size:
        raise ValueError("Overlap must be smaller than max_size")

    pieces = []
    start = 0
    while start < len(text):
        piece = text[start: start + max_size]
        if piece:
            pieces.append(piece)
        start += max_size - overlap
    return pieces

def chunks_by_paragraph(paragraphs, max_size):
    chunks = []

    for para in paragraphs:
        if len(para) <= max_size:
            chunks.append(para)
        else:
            chunks.extend(chunk_text(para, max_size, overlap=50))
    return chunks