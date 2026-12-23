
from pathlib import Path
from uuid import uuid4
import json
import re

import textwrap
import pymupdf as fitz

from docx import Document
from fastapi.responses import FileResponse
from typing import Literal

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.services.document_processor import extract_text
from app.services.pii_detector import detect_pii
from app.services.llm_detector import detect_pii_llm
from app.services.pii_summary import generate_pii_summary
from app.services.anonymizer import anonymize_text
from app.services.document_highlighter import (
    highlight_pdf,
    highlight_docx
)

from app.database.connection import Base, engine
from app.database import models

from sqlalchemy.orm import Session
from fastapi import Depends
from app.database.connection import get_db
from app.database.models import Document as DocumentModel, Detection, AnonymizationRecord


app = FastAPI(
    title="AI-Powered Document Intelligence",
    description="Document analysis and PII anonymization API",
    version="1.0.0"
)

Base.metadata.create_all(bind=engine)

def validate_document_id(document_id: str):
    if not re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
        document_id,
        re.IGNORECASE
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid document ID."
        )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ANONYMIZED_DIR = BASE_DIR / "anonymized"
ANONYMIZED_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@app.get("/")
def home():
    return {
        "message": "Document Intelligence API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.post("/analyze")
async def analyze_document(
    file: UploadFile = File(...),
    detector: Literal["presidio", "llm"] = "presidio",
    db: Session = Depends(get_db)
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No filename provided."
        )

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX, and TXT files are supported."
        )

    document_id = str(uuid4())
    file_path = UPLOAD_DIR / f"{document_id}{extension}"

    try:
        # Save the uploaded document with a generated filename.
        file_size = 0

        with file_path.open("wb") as uploaded_file:
            while True:
                chunk = await file.read(1024 * 1024)

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File size exceeds the 10 MB limit."
                    )

                uploaded_file.write(chunk)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        # Extract document text.
        extracted_text = extract_text(str(file_path))

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="No readable text found in the document."
            )

        # Select the PII detection engine.
        if detector == "presidio":
            detections = detect_pii(extracted_text)

        elif detector == "llm":
            detections = detect_pii_llm(extracted_text)

        else:
            raise HTTPException(
                status_code=400,
                detail="Detector must be 'presidio' or 'llm'."
            )

        # Generate category-wise detection summary.
        summary = generate_pii_summary(detections)

        # Save document details to the database
        db_document = DocumentModel(
            document_id=document_id,
            filename=file.filename,
            file_type=extension.lstrip("."),
            detector=detector
        )

        db.add(db_document)
        db.flush()

        # Save detected PII entities
        for detection in detections:
            db_detection = Detection(
                document_id=document_id,
                entity_type=detection["entity_type"],
                detected_text=detection["text"],
                start=detection["start"],
                end=detection["end"],
                confidence=detection.get("score")
            )
            db.add(db_detection)

        db.commit()

        return {
            "document_id": document_id,
            "filename": file.filename,
            "detector": detector,
            "extracted_text": extracted_text,
            "detections": detections,
            "summary": summary
        }

    except HTTPException:
        file_path.unlink(missing_ok=True)
        raise

    except Exception:
        db.rollback()
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Document processing failed. Please try again."
        )

    finally:
        await file.close()


@app.post("/anonymize")
async def anonymize_document(
    document_id: str,
    selected_categories: list[str],
    detector: Literal["presidio", "llm"] = "presidio",
    db: Session = Depends(get_db)
):
    validate_document_id(document_id)

    allowed_categories = {
        "PERSON",
        "EMAIL_ADDRESS",
        "PHONE_NUMBER",
        "LOCATION",
        "DATE_TIME",
        "CREDIT_CARD",
        "IN_AADHAAR",
        "IN_PAN",
        "IN_PASSPORT",
        "IN_BANK_ACCOUNT",
        "IN_IFSC",
        "IN_PIN_CODE"
    }

    if not isinstance(selected_categories, list) or not all(
        isinstance(category, str) and category in allowed_categories
        for category in selected_categories
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid PII categories selected."
        )
    
    matching_files = list(UPLOAD_DIR.glob(f"{document_id}.*"))

    if not matching_files:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_path = matching_files[0]

    try:
        extracted_text = extract_text(str(file_path))

        if detector == "presidio":
            detections = detect_pii(extracted_text)

        elif detector == "llm":
            detections = detect_pii_llm(extracted_text)

        else:
            raise HTTPException(
            status_code=400,
            detail="Invalid detection engine."
    )

        anonymized_text = anonymize_text(
            extracted_text,
            detections,
            selected_categories
        )

        extension = file_path.suffix.lower()
        output_path = ANONYMIZED_DIR / f"{document_id}_anonymized{extension}"

        # Generate TXT output.
        if extension == ".txt":
            output_path.write_text(
                anonymized_text,
                encoding="utf-8"
            )

        # Generate DOCX output.
        elif extension == ".docx":
            document = Document()

            for line in anonymized_text.splitlines():
                document.add_paragraph(line)

            document.save(str(output_path))

        # Generate PDF output.
        elif extension == ".pdf":
            pdf = fitz.open()

            lines = []
            for line in anonymized_text.splitlines():
                wrapped = textwrap.wrap(
                    line,
                    width=95,
                    replace_whitespace=False,
                    drop_whitespace=False
                )
                lines.extend(wrapped if wrapped else [""])

            for i in range(0, len(lines), 45):
                page = pdf.new_page()
                page_text = "\n".join(lines[i:i + 45])

                page.insert_textbox(
                    fitz.Rect(50, 50, 545, 790),
                    page_text,
                    fontsize=10,
                    fontname="helv",
                    lineheight=1.4
                )

            pdf.save(str(output_path))
            pdf.close()

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported document format."
            )
        
        # Save anonymization activity to the database
        record = AnonymizationRecord(
            document_id=document_id,
            selected_categories=json.dumps(selected_categories),
            detector=detector
        )

        db.add(record)
        db.commit()

        return FileResponse(
            path=str(output_path),
            filename=f"anonymized_{file_path.stem}{extension}",
            media_type="application/octet-stream"
        )

    except HTTPException:
        raise

    except Exception:
        db.rollback()

        if "output_path" in locals():
            output_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Anonymization failed. Please try again."
        )
    

@app.post("/highlight")
async def highlight_document(
    document_id: str,
    detector: Literal["presidio", "llm"] = "presidio"
):
    validate_document_id(document_id)
    matching_files = list(UPLOAD_DIR.glob(f"{document_id}.*"))

    if not matching_files:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_path = matching_files[0]
    extension = file_path.suffix.lower()

    if extension not in {".pdf", ".docx"}:
        raise HTTPException(
            status_code=400,
            detail="Highlighting currently supports PDF and DOCX files."
        )

    try:
        extracted_text = extract_text(str(file_path))

        if detector == "presidio":
            detections = detect_pii(extracted_text)

        elif detector == "llm":
            detections = detect_pii_llm(extracted_text)

        else:
            raise HTTPException(
            status_code=400,
            detail="Invalid detection engine."
    )

        output_path = (
            ANONYMIZED_DIR /
            f"{document_id}_highlighted{extension}"
        )

        if extension == ".pdf":
            highlight_pdf(
                str(file_path),
                detections,
                str(output_path)
            )

        else:
            highlight_docx(
                str(file_path),
                detections,
                str(output_path)
            )

        return FileResponse(
            path=str(output_path),
            filename=f"highlighted_document{extension}",
            media_type="application/octet-stream"
        )

    except HTTPException:
        raise

    except Exception:
        if "output_path" in locals():
            output_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Document highlighting failed. Please try again."
        )


@app.get("/documents")
async def get_document_history(
    db: Session = Depends(get_db)
):
    documents = (
        db.query(DocumentModel)
        .order_by(DocumentModel.upload_date.desc())
        .all()
    )

    history = []

    for document in documents:
        history.append({
            "document_id": document.document_id,
            "filename": document.filename,
            "file_type": document.file_type,
            "detector": document.detector,
            "upload_date": document.upload_date,
            "detection_count": len(document.detections),
            "anonymization_count": len(document.anonymization_records),
            "anonymization_history": [
            {
                "detector": record.detector,
                "selected_categories": json.loads(record.selected_categories),
                "processed_at": record.processed_at
            }
            for record in document.anonymization_records
        ]
        })

    return {
        "total_documents": len(history),
        "documents": history
    }