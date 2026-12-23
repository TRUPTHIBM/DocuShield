
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.database.connection import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String, unique=True, index=True, nullable=False)
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    detector = Column(String, nullable=True)
    upload_date = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    detections = relationship(
        "Detection",
        back_populates="document",
        cascade="all, delete-orphan"
    )

    anonymization_records = relationship(
        "AnonymizationRecord",
        back_populates="document",
        cascade="all, delete-orphan"
    )


class Detection(Base):
    __tablename__ = "detections"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String, ForeignKey("documents.document_id"), nullable=False)
    entity_type = Column(String, nullable=False)
    detected_text = Column(Text, nullable=False)
    start = Column(Integer, nullable=False)
    end = Column(Integer, nullable=False)
    confidence = Column(Float, nullable=True)

    document = relationship("Document", back_populates="detections")


class AnonymizationRecord(Base):
    __tablename__ = "anonymization_records"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(String, ForeignKey("documents.document_id"), nullable=False)
    selected_categories = Column(Text, nullable=False)
    detector = Column(String, nullable=True)
    processed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    document = relationship("Document", back_populates="anonymization_records")
