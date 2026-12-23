
import pymupdf as fitz # PyMuPDF
from docx import Document
from pathlib import Path


def extract_text(file_path: str) -> str:
    """
    Extract text from PDF, DOCX, or TXT documents.

    Args:
        file_path: Path to the uploaded document.

    Returns:
        Extracted text as a string.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    extension = path.suffix.lower()

    # Extract text from PDF
    if extension == ".pdf":
        extracted_text = []

        with fitz.open(file_path) as pdf:
            for page in pdf:
                extracted_text.append(page.get_text())

        return "\n".join(extracted_text)

    # Extract text from DOCX
    elif extension == ".docx":
        document = Document(file_path)

        extracted_text = []

        # Extract paragraphs
        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                extracted_text.append(paragraph.text)

        # Extract tables
        for table in document.tables:
            for row in table.rows:
                row_text = [
                    cell.text.strip()
                    for cell in row.cells
                    if cell.text.strip()
                ]

                if row_text:
                    extracted_text.append(" | ".join(row_text))

        return "\n".join(extracted_text)

    # Extract text from TXT
    elif extension == ".txt":
        return path.read_text(encoding="utf-8")

    else:
        raise ValueError(
            "Unsupported file format. "
            "Please upload PDF, DOCX, or TXT."
        )
