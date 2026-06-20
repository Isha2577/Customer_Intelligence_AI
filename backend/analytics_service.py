from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from database import get_db, SessionLocal
import models
from pydantic import BaseModel
from datetime import datetime
import pandas as pd
from sklearn.cluster import KMeans

router = APIRouter()

class RunAnalysisRequest(BaseModel):
    dataset_id: int

def execute_analytics_pipeline(dataset_id: int, job_id: int):
    db = SessionLocal()
    try:
        print(f"[{datetime.utcnow()}] Step 0: Initializing pipeline for dataset {dataset_id}, job {job_id}")
        # Fetch dataset & job
        dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
        job = db.query(models.AnalysisJob).filter(models.AnalysisJob.id == job_id).first()
        
        job.status = "running"
        job.started_at = datetime.utcnow()
        dataset.analysis_status = "running"
        db.commit()

        print(f"[{datetime.utcnow()}] Step 1: Fetching records for dataset {dataset_id}")
        # Step 1: Fetch records
        records = db.query(models.CustomerRecord).filter(models.CustomerRecord.dataset_id == dataset_id).all()
        if not records:
            raise ValueError("No records found for dataset.")
        
        # Convert to DataFrame
        data = [r.record_data for r in records]
        df = pd.DataFrame(data)

        print(f"[{datetime.utcnow()}] Step 2: Data Cleaning ({len(df)} records)")

        # 2 Run prediction
        from services.prediction_service import run_prediction, save_predictions

        predictions = run_prediction(df, dataset_id, db)
        save_predictions(predictions, dataset_id, db)

        print("Predictions saved")
        # Step 2: Data Cleaning
        df = df.drop_duplicates()
        # Normalizing columns first
        df.columns = [str(c).lower().strip().replace(' ', '_') for c in df.columns]

        print(f"[{datetime.utcnow()}] Step 3: Feature Engineering")
        # Step 3: Feature Engineering
        features_df = None
        
        if dataset.dataset_type == "ecommerce":
            if not all(col in df.columns for col in ["customer_id", "order_id", "purchase_date", "order_value"]):
                raise ValueError("Missing required ecommerce columns")
            
            df['purchase_date'] = pd.to_datetime(df['purchase_date'], errors='coerce')
            df = df.dropna(subset=['purchase_date']) # drop rows with invalid dates
            if df.empty:
                raise ValueError("No valid purchase dates found")
            max_date = df['purchase_date'].max()
            
            # Create RFM table
            rfm = df.groupby('customer_id').agg({
                'purchase_date': lambda x: (max_date - x.max()).days,
                'order_id': 'count',
                'order_value': 'sum'
            }).reset_index()
            rfm.rename(columns={'purchase_date': 'recency', 'order_id': 'frequency', 'order_value': 'monetary'}, inplace=True)
            features_df = rfm
            cluster_features = features_df[['recency', 'frequency', 'monetary']]

        elif dataset.dataset_type == "saas":
            if not all(col in df.columns for col in ["user_id", "session_id", "feature_used", "event_time"]):
                raise ValueError("Missing required saas columns (user_id, session_id, feature_used, event_time)")
            
            df['event_time'] = pd.to_datetime(df['event_time'], errors='coerce')
            df = df.dropna(subset=['event_time'])
            if df.empty:
                raise ValueError("No valid event times found")
            
            saas_features = df.groupby('user_id').agg({
                'session_id': 'nunique',
                'feature_used': 'count',
                'event_time': lambda x: (x.max() - x.min()).days + 1
            }).reset_index()
            saas_features.rename(columns={'session_id': 'session_count', 'feature_used': 'feature_usage_count', 'event_time': 'active_days'}, inplace=True)
            features_df = saas_features
            cluster_features = features_df[['session_count', 'feature_usage_count', 'active_days']]
            
            # Alias for uniform logic below
            features_df['recency'] = 0 # Dummy to avoid missing column errors in prediction pass
            features_df.rename(columns={'user_id': 'customer_id'}, inplace=True)

        else:
            raise ValueError(f"Unsupported dataset type for automatic analytics: {dataset.dataset_type}")

        print(f"[{datetime.utcnow()}] Step 4: Customer Segmentation (KMeans)")
        # Step 4: Customer Segmentation (KMeans)
        kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
        features_df['cluster'] = kmeans.fit_predict(cluster_features)
        
        # Mapping clusters to labels
        label_map = {0: "Champion", 1: "Loyal", 2: "At Risk", 3: "Lost"}
        segments_created = 0

        for cluster_id, label in label_map.items():
            size = int((features_df['cluster'] == cluster_id).sum())
            if size > 0:
                seg = models.Segment(
                    dataset_id=dataset_id,
                    name=label,
                    description=f"Automated K-Means Cluster {cluster_id} for segment {label}",
                    size=size
                )
                db.add(seg)
                segments_created += 1

        print(f"[{datetime.utcnow()}] Step 5: Prediction (Simple Churn Model)")
        # Step 5: Prediction (Simple Churn Model Placeholder)
        for _, row in features_df.iterrows():
            recency = row.get('recency', 0)
            if recency > 60:
                churn_risk = "high"
            elif 30 <= recency <= 60:
                churn_risk = "medium"
            else:
                churn_risk = "low"
            
            pred = models.Prediction(
                dataset_id=dataset_id,
                model_used="Rule-Based Recency threshold",
                target_metric="churn_risk",
                prediction_data={"customer_id": str(row['customer_id']), "risk_level": churn_risk, "recency": int(recency)}
            )
            db.add(pred)

        print(f"[{datetime.utcnow()}] Step 6: Insight Generation")
        # Step 6: Insight Generation
        insights_generated = 0
        i1 = models.Insight(
            dataset_id=dataset_id,
            title="Analysis Completed",
            description=f"Successfully segmented {len(features_df)} entities into {segments_created} clusters based on historical behaviors.",
            actionability_score=0.9
        )
        db.add(i1)
        insights_generated += 1
        
        if dataset.dataset_type == "ecommerce":
            top_value = int(features_df['monetary'].max())
            highest_freq = int(features_df['frequency'].max())
            
            i2 = models.Insight(
                dataset_id=dataset_id,
                title="Revenue Champion Found",
                description=f"The highest spending customer generated ${top_value} in total lifetime value.",
                actionability_score=0.95
            )
            i3 = models.Insight(
                dataset_id=dataset_id,
                title="Highest Frequency Customer",
                description=f"A single champion user placed {highest_freq} distinct orders.",
                actionability_score=0.8
            )
            db.add(i2)
            db.add(i3)
            insights_generated += 2

        print(f"[{datetime.utcnow()}] Step 7: Finalizing pipeline and updating status")
        # Step 7: Update Analysis Job Status
        job.status = "completed"
        job.completed_at = datetime.utcnow()
        dataset.analysis_status = "completed"
        db.commit()
        print(f"[{datetime.utcnow()}] Pipeline completed successfully.")

    except Exception as e:
        db.rollback()
        print(f"[{datetime.utcnow()}] Pipeline executed exception: {str(e)}")
        dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
        job = db.query(models.AnalysisJob).filter(models.AnalysisJob.id == job_id).first()
        if job:
            job.status = "failed"
            job.completed_at = datetime.utcnow()
        if dataset:
            dataset.analysis_status = "failed"
        db.commit()
    finally:
        db.close()


@router.post("/run")
def run_analysis(request: RunAnalysisRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    # Check if dataset exists
    dataset = db.query(models.Dataset).filter(models.Dataset.id == request.dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
        
    dataset.analysis_status = "pending_analysis"

    new_job = models.AnalysisJob(
        dataset_id=request.dataset_id,
        status="pending"
    )
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    
    # Delegate heavy calculation to endpoint background task to return instantaneously
    background_tasks.add_task(execute_analytics_pipeline, request.dataset_id, new_job.id)
    
    return {"job_id": new_job.id, "status": new_job.status}

@router.get("/status")
def get_analysis_status(dataset_id: int, db: Session = Depends(get_db)):
    job = db.query(models.AnalysisJob).filter(models.AnalysisJob.dataset_id == dataset_id).order_by(models.AnalysisJob.id.desc()).first()
    if not job:
        raise HTTPException(status_code=404, detail="No analysis job found for this dataset")
    return {"job_id": job.id, "status": job.status, "started_at": job.started_at, "completed_at": job.completed_at}

@router.get("/{dataset_id}/results")
def get_analysis_results(dataset_id: int, db: Session = Depends(get_db)):
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
        
    segments = db.query(models.Segment).filter(models.Segment.dataset_id == dataset_id).all()
    insights = db.query(models.Insight).filter(models.Insight.dataset_id == dataset_id).all()
    
    return {
        "status": dataset.analysis_status,
        "segments": [{"name": s.name, "size": s.size, "description": s.description} for s in segments],
        "insights": [{"title": i.title, "description": i.description, "score": i.actionability_score} for i in insights]
    }

