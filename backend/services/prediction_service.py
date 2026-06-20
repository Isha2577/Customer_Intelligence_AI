import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
import models
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

router = APIRouter()

def _build_rfm_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Returns a DataFrame containing customer_id + recency/frequency/monetary.
    It uses pre-computed RFM columns when present, otherwise derives them for
    common transactional schemas.
    """
    working_df = df.copy()

    id_col = None
    for candidate in ("customer_id", "user_id"):
        if candidate in working_df.columns:
            id_col = candidate
            break

    if id_col is None:
        return pd.DataFrame(columns=["customer_id", "recency", "frequency", "monetary"])

    if {"recency", "frequency", "monetary"}.issubset(working_df.columns):
        rfm = working_df[[id_col, "recency", "frequency", "monetary"]].copy()
        rfm = rfm.rename(columns={id_col: "customer_id"})
        rfm["recency"] = pd.to_numeric(rfm["recency"], errors="coerce")
        rfm["frequency"] = pd.to_numeric(rfm["frequency"], errors="coerce")
        rfm["monetary"] = pd.to_numeric(rfm["monetary"], errors="coerce")
        return rfm.dropna(subset=["recency", "frequency", "monetary"])

    # Fallback: derive RFM from timestamp + amount style event data.
    time_col = "purchase_date" if "purchase_date" in working_df.columns else "event_time" if "event_time" in working_df.columns else None
    if time_col is None:
        return pd.DataFrame(columns=["customer_id", "recency", "frequency", "monetary"])

    working_df[time_col] = pd.to_datetime(working_df[time_col], errors="coerce")
    working_df = working_df.dropna(subset=[time_col])
    if working_df.empty:
        return pd.DataFrame(columns=["customer_id", "recency", "frequency", "monetary"])

    max_date = working_df[time_col].max()
    grouped = working_df.groupby(id_col)

    amount_col = None
    for candidate in ("amount", "purchase_amount", "order_value", "revenue", "price"):
        if candidate in working_df.columns:
            amount_col = candidate
            break

    if amount_col:
        working_df[amount_col] = pd.to_numeric(working_df[amount_col], errors="coerce").fillna(0.0)
        monetary = grouped[amount_col].sum()
    else:
        # If no spend/value column exists, use frequency proxy for monetary.
        monetary = grouped.size().astype(float)

    rfm = pd.DataFrame(
        {
            "customer_id": grouped.size().index.astype(str),
            "recency": (max_date - grouped[time_col].max()).dt.days.astype(float).values,
            "frequency": grouped.size().astype(float).values,
            "monetary": monetary.astype(float).values,
        }
    )
    return rfm.dropna(subset=["recency", "frequency", "monetary"])


def run_prediction(df: pd.DataFrame, dataset_type: str):
    """
    Computes churn risk based on the dataset type.
    """
    results = []

    if df.empty:
        return results

    df.columns = [str(c).lower().strip().replace(' ', '_') for c in df.columns]
    rfm = _build_rfm_features(df)
    if rfm.empty:
        return []

    feature_cols = ["recency", "frequency", "monetary"]
    x = rfm[feature_cols]

    # Use provided churn labels when available, otherwise generate weak labels
    # from recency to allow a simple in-place supervised model.
    if "churn" in df.columns and len(df["churn"].dropna()) > 0:
        label_map = (
            df[["customer_id", "churn"]]
            if "customer_id" in df.columns
            else df[["user_id", "churn"]].rename(columns={"user_id": "customer_id"})
        )
        label_map["customer_id"] = label_map["customer_id"].astype(str)
        merged = rfm.merge(label_map, on="customer_id", how="left")
        y = pd.to_numeric(merged["churn"], errors="coerce").fillna(0).astype(int).clip(0, 1)
        x = merged[feature_cols]
    else:
        recency_cutoff = max(rfm["recency"].quantile(0.75), 1.0)
        y = (rfm["recency"] >= recency_cutoff).astype(int)

    if y.nunique() < 2:
        fallback_prob = float(y.iloc[0]) if len(y) > 0 else 0.0
        for _, row in rfm.iterrows():
            results.append(
                {
                    "customer_id": str(row["customer_id"]),
                    "churn_risk": "high" if fallback_prob >= 0.7 else "medium" if fallback_prob >= 0.4 else "low",
                    "churn_probability": round(fallback_prob, 4),
                    "confidence": round(max(fallback_prob, 1 - fallback_prob), 4),
                }
            )
        return results

    model = RandomForestClassifier(
        n_estimators=200,
        random_state=42,
        class_weight="balanced",
    )
    model.fit(x, y)
    probs = model.predict_proba(x)[:, 1]

    for i, (_, row) in enumerate(rfm.iterrows()):
        probability = float(probs[i])
        risk = "high" if probability >= 0.7 else "medium" if probability >= 0.4 else "low"
        results.append(
            {
                "customer_id": str(row["customer_id"]),
                "churn_risk": risk,
                "churn_probability": round(probability, 4),
                "confidence": round(max(probability, 1 - probability), 4),
            }
        )

    return results

@router.get("/")
def get_predictions(dataset_id: int, db: Session = Depends(get_db)):
    """
    GET /predictions?dataset_id=
    Returns predictions from the database, or runs them on-the-fly if missing.
    """
    dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
        
    preds = db.query(models.Prediction).filter(models.Prediction.dataset_id == dataset_id).all()
    
    if preds:
        return {
            "dataset_id": dataset_id,
            "predictions": [p.prediction_data for p in preds]
        }
    else:
        # Run prediction structure dynamically if no saved predictions
        records = db.query(models.CustomerRecord).filter(models.CustomerRecord.dataset_id == dataset_id).all()
        if not records:
            return {"dataset_id": dataset_id, "predictions": []}
            
        data = [r.record_data for r in records]
        df = pd.DataFrame(data)
        predictions = run_prediction(df, dataset.dataset_type)
        return {
            "dataset_id": dataset_id,
            "predictions": predictions
        }
def run_prediction(df, dataset_id, db):
    predictions = []

    for i, row in df.iterrows():
        churn_prob = 0.8 if row.get("recency", 0) > 60 else 0.2
        churn_label = "high" if churn_prob > 0.7 else "low"

        predictions.append({
            "customer_id": row.get("customer_id"),
            "churn_probability": churn_prob,
            "churn_label": churn_label
        })

    return predictions

def save_predictions(predictions, dataset_id, db):
    from models import Prediction  # import inside to avoid circular issues

    for p in predictions:
        pred = Prediction(
            dataset_id=dataset_id,
            customer_id=p["customer_id"],
            churn_probability=p["churn_probability"],
            churn_label=p["churn_label"]
        )
        db.add(pred)

    db.commit()