from io import BytesIO

import fitz
from docx import Document


def extract_text(filename: str, content: bytes) -> str:
    """Extract text from supported resume documents."""
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if suffix == "pdf":
        with fitz.open(stream=content, filetype="pdf") as document:
            return "\n".join(page.get_text() for page in document).strip()
    if suffix == "docx":
        document = Document(BytesIO(content))
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            paragraphs.extend(" | ".join(cell.text for cell in row.cells) for row in table.rows)
        return "\n".join(line for line in paragraphs if line.strip()).strip()
    raise ValueError("Upload a PDF or DOCX file.")
