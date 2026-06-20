from fastapi import APIRouter, File, UploadFile, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from database import get_db
import models
import pandas as pd
from io import BytesIO
from datetime import datetime
import json

router = APIRouter()

def detect_dataset_type(columns):
    ecommerce_cols = {"customer_id", "order_id", "purchase_date", "order_value"}
    saas_cols = {"user_id", "session_id", "feature_used", "event_time"}
    
    col_set = set(columns)
    if ecommerce_cols.issubset(col_set):
        return "ecommerce"
    elif saas_cols.issubset(col_set):
        return "saas"
    return "unknown"

def process_upload(file_obj, filename, tenant_id, db: Session):
    try:
        # 1. Parse CSV
        df = pd.read_csv(file_obj)
        columns = df.columns.tolist()
        
        # 2. Extract Type
        dataset_type = detect_dataset_type(columns)
        
        # 3. Calculate Stats
        total_rows = len(df)
        
        # Unique Entities count
        unique_entities = 0
        if "customer_id" in columns:
            unique_entities = df["customer_id"].nunique()
        elif "user_id" in columns:
            unique_entities = df["user_id"].nunique()

        # Date Range logic
        date_range = None
        date_cols = [c for c in columns if "date" in c.lower() or "time" in c.lower()]
        if date_cols:
            # Try to grab the first matching date column
            date_col = date_cols[0]
            try:
                dt_series = pd.to_datetime(df[date_col])
                min_date = dt_series.min().strftime('%Y-%m-%d')
                max_date = dt_series.max().strftime('%Y-%m-%d')
                date_range = f"{min_date} to {max_date}"
            except Exception:
                pass
                
        # 4. Insert Metadata
        new_dataset = models.Dataset(
            tenant_id=tenant_id,
            filename=filename,
            status="Processed",
            row_count=total_rows,
            file_size=0, # Just placeholder 
            dataset_type=dataset_type,
            analysis_status="uploaded"
        )
        db.add(new_dataset)
        db.flush() # flush to get an ID quickly
        
        # 5. Insert Customer Records (Batch insert to avoid extreme slowness on local)
        # We'll extract 'customer_id' or 'user_id' if present for the indexed column
        id_col = "customer_id" if "customer_id" in columns else "user_id" if "user_id" in columns else None

        records = df.to_dict(orient="records")
        customer_record_objects = []
        for row in records:
            ext_id = str(row.get(id_col)) if id_col and id_col in row else None
            
            customer_record_objects.append(
                models.CustomerRecord(
                    dataset_id=new_dataset.id,
                    record_data=row,
                    customer_id=ext_id
                )
            )
            
        db.bulk_save_objects(customer_record_objects)
        db.commit()

        # 6. Preview
        preview_rows = df.head(10).to_dict(orient="records")
        
        return {
            "dataset_id": new_dataset.id,
            "dataset_type": new_dataset.dataset_type,
            "row_count": new_dataset.row_count,
            "unique_entities": int(unique_entities),
            "date_range": date_range,
            "preview_rows": preview_rows
        }

    except pd.errors.EmptyDataError:
        raise HTTPException(status_code=400, detail="The CSV file is empty.")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to process CSV: {str(e)}")

@router.post("/upload")
async def upload_dataset(file: UploadFile = File(...), tenant_id: int = 1, db: Session = Depends(get_db)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed.")
    
    # Read into memory
    file_bytes = await file.read()
    file_obj = BytesIO(file_bytes)
    
    # Process
    result = process_upload(file_obj, file.filename, tenant_id, db)
    return result

@router.get("/")
def get_datasets(tenant_id: int = 1, db: Session = Depends(get_db)):
    # Filter datasets for the requesting tenant
    datasets = db.query(models.Dataset).filter(models.Dataset.tenant_id == tenant_id).all()
    return [{"id": d.id, "name": d.filename, "type": d.dataset_type, "row_count": d.row_count, "upload_date": d.upload_date, "analysis_status": d.analysis_status} for d in datasets]

@router.delete("/{dataset_id}")
def delete_dataset(dataset_id: int, db: Session = Depends(get_db)):
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    
    # cascade delete manually
    db.query(models.CustomerRecord).filter(models.CustomerRecord.dataset_id == dataset_id).delete()
    db.query(models.AnalysisJob).filter(models.AnalysisJob.dataset_id == dataset_id).delete()
    db.query(models.Segment).filter(models.Segment.dataset_id == dataset_id).delete()
    db.query(models.Insight).filter(models.Insight.dataset_id == dataset_id).delete()
    db.query(models.Prediction).filter(models.Prediction.dataset_id == dataset_id).delete()
    
    db.delete(dataset)
    db.commit()
    return {"status": "deleted"}

