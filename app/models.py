import uuid
from sqlalchemy import Column, String, Integer, Float, Text, DateTime, ForeignKey, func, JSON, TypeDecorator
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from app.database import Base
from pydantic import BaseModel
from typing import Optional, Dict, Any

# Универсальный тип UUID для SQLite и Postgres
class GUID(TypeDecorator):
    """Platform-independent GUID type.
    Uses PostgreSQL's UUID type, otherwise uses String(36).
    """
    impl = String
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        else:
            return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif dialect.name == 'postgresql':
            return str(value)
        else:
            if not isinstance(value, uuid.UUID):
                return str(uuid.UUID(value))
            else:
                return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        else:
            if not isinstance(value, uuid.UUID):
                return uuid.UUID(value)
            else:
                return value

# --- Таблицы БД (SQLAlchemy) ---

class Job(Base):
    __tablename__ = "jobs"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    property_id = Column(String(255), nullable=False)
    status = Column(String(50), default="QUEUED", index=True) # QUEUED, PROCESSING, CLASSIFIED, FAILED, MANUAL_REVIEW, FATAL_ERROR
    batch_id = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class Render(Base):
    __tablename__ = "renders"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    job_id = Column(GUID(), ForeignKey("jobs.id"))
    source_image_url = Column(Text, nullable=False)
    
    # Результаты анализа
    detected_shot_type = Column(String(50)) # SHOT_01...SHOT_11
    confidence = Column(Float)
    generated_prompt = Column(Text)
    # Используем универсальный JSON, который в Postgres станет JSONB
    technical_tags = Column(JSON().with_variant(JSONB, "postgresql"))
    motion_recommendation = Column(String(50)) # MOTION_A, MOTION_B и т.д.
    full_analysis = Column(JSON().with_variant(JSONB, "postgresql"))
    
    processing_time_sec = Column(Integer)
    error_message = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class GenerationAttempt(Base):
    __tablename__ = "generation_attempts"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    render_id = Column(GUID(), ForeignKey("renders.id"))
    attempt_number = Column(Integer, default=1)
    
    parameters = Column(JSON().with_variant(JSONB, "postgresql"))
    qc_verdict = Column(String(50)) # PASS, FAIL
    failure_reason = Column(Text)
    nano_banana_response = Column(JSON().with_variant(JSONB, "postgresql"))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# --- Схемы для API (Pydantic) ---

class WebhookRender(BaseModel):
    event: str
    property_id: str
    image_url: str
    context: Dict[str, Any]

class QcResult(BaseModel):
    verdict: str # FAIL или PASS
    reason: Optional[str] = None
    suggested_fix: Optional[str] = None # Например: "increase_structure_strength"

class WebhookQC(BaseModel):
    job_id: str
    render_id: str
    qc_result: QcResult