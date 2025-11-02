import os
import shutil
import asyncio
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import List

from pipeline.ingestion import run_ingestion_pipeline

# Create the uploads directory if it doesn't exist
UPLOADS_DIR = "uploads"
os.makedirs(UPLOADS_DIR, exist_ok=True)

app = FastAPI()

class IngestRequest(BaseModel):
    file_paths: List[str] = []
    urls: List[str] = []
    yt_links: List[str] = []

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Uploads a file and saves it to the uploads directory.
    """
    file_path = os.path.join(UPLOADS_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"message": "File uploaded successfully", "file_path": file_path}

@app.post("/ingest")
async def ingest_data(request: IngestRequest, background_tasks: BackgroundTasks):
    """
    Triggers the ingestion pipeline in the background.
    """
    # Validate that at least one source is provided
    if not any([request.file_paths, request.urls, request.yt_links]):
        raise HTTPException(status_code=400, detail="No data sources provided for ingestion.")

    # Run the synchronous function in a separate thread to avoid blocking the event loop
    background_tasks.add_task(
        asyncio.to_thread,
        run_ingestion_pipeline,
        request.file_paths,
        request.urls,
        request.yt_links
    )

    return {"message": "Ingestion process started in the background."}

@app.get("/")
def read_root():
    return {"message": "RAG Ingestion Pipeline API is running."}
