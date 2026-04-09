"""
HR Resume Chatbot — FastAPI Backend
Provides API endpoints for resume search, listing, and upload.
"""

import os
import shutil
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from resume_parser import load_all_resumes, parse_resume
from matcher import find_matching_resumes

# Configuration
RESUMES_FOLDER = os.path.join(os.path.dirname(__file__), "resumes")
os.makedirs(RESUMES_FOLDER, exist_ok=True)

# Initialize FastAPI
app = FastAPI(
    title="HR Resume Chatbot API",
    description="AI-powered resume matching for HR teams",
    version="1.0.0"
)

# CORS middleware to allow frontend communication
ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory cache for parsed resumes
resume_cache: dict[str, str] = {}
last_cache_update: float = 0


def refresh_resume_cache():
    """Reload and parse all resumes from the folder."""
    global resume_cache, last_cache_update
    folder_mod_time = os.path.getmtime(RESUMES_FOLDER) if os.path.exists(RESUMES_FOLDER) else 0

    # Only refresh if folder has been modified
    if folder_mod_time > last_cache_update or not resume_cache:
        print("[*] Refreshing resume cache...")
        resume_cache = load_all_resumes(RESUMES_FOLDER)
        last_cache_update = datetime.now().timestamp()
        print(f"[+] Cached {len(resume_cache)} resumes")


# --- Pydantic Models ---

class ChatRequest(BaseModel):
    query: str


class ResumeMatch(BaseModel):
    filename: str
    score: float
    excerpt: str


class ChatResponse(BaseModel):
    message: str
    matches: list[ResumeMatch]
    total_resumes: int


# --- API Endpoints ---

@app.on_event("startup")
async def startup_event():
    """Load resumes on startup."""
    refresh_resume_cache()
    print(f"[OK] HR Resume Chatbot API started with {len(resume_cache)} resumes")


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint. Accepts a query and returns matching resumes.
    """
    query = request.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    # Refresh cache to pick up new files
    refresh_resume_cache()

    if not resume_cache:
        return ChatResponse(
            message="No resumes found in the resumes folder. Please upload some resumes first!",
            matches=[],
            total_resumes=0
        )

    # Find matching resumes
    matches = find_matching_resumes(query, resume_cache, top_n=5)

    if matches:
        count = len(matches)
        message = f"Found {count} matching resume{'s' if count > 1 else ''} for your query!"
    else:
        message = "No closely matching resumes found. Try different keywords or a broader search."

    return ChatResponse(
        message=message,
        matches=[ResumeMatch(**m) for m in matches],
        total_resumes=len(resume_cache)
    )


@app.get("/api/resumes")
async def list_resumes():
    """List all available resumes."""
    refresh_resume_cache()

    resumes = []
    for filename in resume_cache.keys():
        filepath = os.path.join(RESUMES_FOLDER, filename)
        size = os.path.getsize(filepath) if os.path.exists(filepath) else 0
        resumes.append({
            "filename": filename,
            "size": size,
            "size_formatted": f"{size / 1024:.1f} KB"
        })

    return {"resumes": resumes, "total": len(resumes)}


@app.post("/api/upload")
async def upload_resume(file: UploadFile = File(...)):
    """Upload a new resume file."""
    # Validate file extension
    allowed_extensions = {".pdf", ".docx", ".doc", ".txt"}
    ext = os.path.splitext(file.filename)[1].lower()

    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(allowed_extensions)}"
        )

    # Save file
    filepath = os.path.join(RESUMES_FOLDER, file.filename)
    try:
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Parse the new resume and add to cache
    text = parse_resume(filepath)
    if text.strip():
        resume_cache[file.filename] = text
        return {
            "message": f"Resume '{file.filename}' uploaded successfully!",
            "filename": file.filename
        }
    else:
        return {
            "message": f"Resume '{file.filename}' was saved but no text could be extracted.",
            "filename": file.filename
        }


@app.get("/api/download/{filename}")
async def download_resume(filename: str):
    """Download a resume file."""
    filepath = os.path.join(RESUMES_FOLDER, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Resume not found")
    return FileResponse(filepath, filename=filename)


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "resumes_loaded": len(resume_cache),
        "timestamp": datetime.now().isoformat()
    }
