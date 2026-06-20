from fastapi import FastAPI
from database import engine
from models import Base
import models
from dataset_service import router as dataset_router
from analytics_service import router as analytics_router
from auth_service import router as auth_router
from chat_service import router as chat_router
from services.prediction_service import router as prediction_router
from fastapi.middleware.cors import CORSMiddleware

# Create the DB tables (if they don't exist)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Customer Intelligence Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dataset_router, prefix="/datasets", tags=["Datasets"])
app.include_router(analytics_router, prefix="/analysis", tags=["Analytics"])
app.include_router(auth_router, prefix="/auth", tags=["Auth"])
app.include_router(chat_router, prefix="/chat", tags=["Chat"])
app.include_router(prediction_router, prefix="/predictions", tags=["Predictions"])

@app.get("/")
def read_root():
    return {"message": "AI Customer Intelligence API is running."}
