# High-Throughput RAG Ingestion Pipeline

This project implements a high-throughput, metadata-aware ingestion pipeline for Retrieval-Augmented Generation (RAG) applications, wrapped in a FastAPI service.

## Setup

### 1. Environment Variables

Create a `.env` file in the root of the project and add the following environment variables:

```
GOOGLE_API_KEY="YOUR_GOOGLE_API_KEY"
AZURE_AI_SEARCH_ENDPOINT="https://your-azure-search-service.search.windows.net"
AZURE_AI_SEARCH_KEY="YOUR_AZURE_AI_SEARCH_KEY"
```

### 2. Install Dependencies

This project uses `uv` for package management. To install the dependencies, run:

```bash
uv pip sync
```

## Running the Application

To run the FastAPI server, use the following command:

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

### Upload a File

- **URL:** `/upload`
- **Method:** `POST`
- **Body:** `multipart/form-data` with a `file` field.

**Example:**
```bash
curl -X POST -F "file=@./path/to/your/file.pdf" http://127.0.0.1:8000/upload
```

### Trigger Ingestion

- **URL:** `/ingest`
- **Method:** `POST`
- **Body:** JSON with the following structure:
  ```json
  {
    "file_paths": ["uploads/your-file.pdf"],
    "urls": ["https://example.com"],
    "yt_links": ["https://www.youtube.com/watch?v=..."]
  }
  ```

**Example:**
```bash
curl -X POST -H "Content-Type: application/json" -d '{
    "file_paths": ["uploads/test.txt"],
    "urls": ["http://example.com"],
    "yt_links": ["https://www.youtube.com/watch?v=dQw4w9WgXcQ"]
}' http://127.0.0.1:8000/ingest
```
