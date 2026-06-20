from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    subscription_plan = Column(String, default="freemium")

    datasets = relationship("Dataset", back_populates="tenant")

class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), index=True)
    filename = Column(String, index=True)
    upload_date = Column(DateTime, default=datetime.utcnow)
    status = Column(String)
    row_count = Column(Integer)
    file_size = Column(Integer)
    dataset_type = Column(String, default="unknown")
    analysis_status = Column(String, default="uploaded")
    created_by = Column(Integer, nullable=True) # User ID placeholder

    tenant = relationship("Tenant", back_populates="datasets")
    records = relationship("CustomerRecord", back_populates="dataset")
    analysis_jobs = relationship("AnalysisJob", back_populates="dataset")

class CustomerRecord(Base):
    __tablename__ = "customer_records"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), index=True)
    record_data = Column(JSON)
    customer_id = Column(String, index=True, nullable=True) # Extracted if available

    dataset = relationship("Dataset", back_populates="records")

class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), index=True)
    status = Column(String, default="pending")
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    dataset = relationship("Dataset", back_populates="analysis_jobs")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    is_active = Column(Integer, default=1)

    tenant = relationship("Tenant")

class Segment(Base):
    __tablename__ = "segments"
    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), index=True)
    name = Column(String)
    description = Column(String)
    size = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

    dataset = relationship("Dataset")

class Insight(Base):
    __tablename__ = "insights"
    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), index=True)
    title = Column(String)
    description = Column(String)
    actionability_score = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

    dataset = relationship("Dataset")

class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), index=True)
    model_used = Column(String)
    target_metric = Column(String)
    prediction_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    dataset = relationship("Dataset")

class ChatHistory(Base):
    __tablename__ = "chat_history"
    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    message_role = Column(String) # user or assistant
    message_content = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)
