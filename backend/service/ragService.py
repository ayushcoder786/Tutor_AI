import uuid
from datetime import datetime, timezone
from pathlib import Path

import re
from pypdf import PdfReader

from functools import lru_cache
from sentence_transformers import SentenceTransformer
# from database.chromadb import chromaRagCollection

from google import genai
from core.config import settings

client = genai.Client(api_key=settings.gemini_apikey)
UPLOAD_DIR = Path("uploads/academicDocuments")
MAX_FILE_SIZE = 10 * 1024 * 1024 #10MB

async def uploadDocument(data, file, db):
    try:
        #Step 1: Validate the file extension
        if Path(file.filename).suffix.lower() != ".pdf":
            raise Exception("Only PDF files are allowed")

        #Step 2: Read file content
        fileContent = await file.read()

        #Step 3: Validate file size
        if len(fileContent) > MAX_FILE_SIZE:
            raise Exception("PDF file size must not exceed the 10MB")

        #Step 4: Create upload directory
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

        #Step 5: Generate unique filename
        documentId = str(uuid.uuid4())
        storedFilename = f"{documentId}.pdf"
        filePath = UPLOAD_DIR / storedFilename

        #Step 6: Save pdf locally
        with open(filePath, "wb") as pdfFile:
            pdfFile.write(fileContent)

        #Step 7: Prepare metadata for MongoDB
        document = {
            "documentID": documentId,
            "title": data.title,
            "category": data.category,
            "description": data.description,
            "originalFileName": file.filename,
            "storedFileName": storedFilename,
            "filePath": str(filePath),
            "fileSize": len(fileContent),
            "contentType": "application/pdf",
            "uploadedAt": datetime.now(timezone.utc)
        }

        #Step 8: Store metadata in MongoDB
        acadoc_collection = db["academicdocuments"]
        await acadoc_collection.insert_one(document)

        return {
            "status": True,
            "message": "PDF file uploaded successfully",
            "documentId": documentId
        }

    except Exception as e:
        return {"status": False, "message": str(e)}