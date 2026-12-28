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

def cleanText(text):
    #Normalize whitespaces
    text = re.sub(r"\s+", " ", text).strip()
    return text

def createChunk(documentID, pageNumber, pageText, chunkSize, chunkOverlap):
    words = pageText.split()
    chunks = []
    start = 0
    chunkIndex = 0
    while start < len(words):
        end = start + chunkSize

        chunkText = " ".join(words[start:end])

        chunks.append({
            "documentID": documentID,
            "pageNumber": pageNumber,
            "chunkIndex": chunkIndex,
            "chunkText": chunkText,
            "wordCount": len(words[start:end])
        })

        chunkIndex += 1
        start = end - chunkOverlap

    return chunks

async def documentIngestion(data, db):
    try:
        #Step 1: Find document metadata
        acadoc_collection = db["academicdocuments"]
        document = await acadoc_collection.find_one({"documentID": data.documentID})
        if not document:
            raise Exception("Document not found")

        #Step 2: Get file path
        filePath = Path(document["filePath"])
        if not filePath.exists():
            raise Exception("Uploaded PDF not available")

        #Step 3: Extract text page by page and generate chunks
        pdf = PdfReader(str(filePath))
        generatedChunks = []
        for pageNumber, page in enumerate(pdf.pages, start=1):
            pageText = page.extract_text() or ""

            #Clean and normalize whitespaces
            pageText = cleanText(pageText)

            #Generate chunks
            if pageText:
                pageChunks = createChunk(
                    data.documentID, 
                    pageNumber, 
                    pageText, 
                    data.chunkSize,
                    data.chunkOverlap
                    )
                
                for chunk in pageChunks:
                    generatedChunks.append(chunk)

        #Step 4: Store generated chunks in MongoDB
        acachunk_collection = db["academicdocumentchunks"]
        await  acachunk_collection.delete_many({"documentID": data.documentID})

        if generatedChunks:
            chunkToInsert = [chunk.copy() for chunk in generatedChunks]
            await acachunk_collection.insert_many(chunkToInsert)
            await storeEmbeddingsInChromaDB(generatedChunks) #Call to store embeddings in ChromaDB

        return {
            "status": True,
            "message": "PDF text extraction and chunking completed",
            "documentID": data.documentID,
            "totalPages": len(pdf.pages),
            "totalChunks": len(generatedChunks),
            "chunks": generatedChunks
        }
    
    except Exception as e:
        return {"status": False, "message": str(e)}

@lru_cache(maxsize=1)
def loadEmbeddingModel():
    model = SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu"
    )
    return model

def generateEmbeddings(documents):
    model = loadEmbeddingModel()
    embeddings = model.encode(documents)
    return embeddings

def storeEmbeddingsInChromaDB(chunks):
    #Prepare ids, documents and metadata
    ids = []
    documents = []
    metadatas = []
    for chunk in chunks:
        ids.append(f"{chunk["documentID"]}_{chunk["pageNumber"]}_{chunk["chunkIndex"]}")
        documents.append(chunk["chunkText"])
        metadatas.append({
            "documentID": chunk["documentID"],
            "pageNumber": chunk["pageNumber"],
            "chunkIndex": chunk["chunkIndex"],
            "wordCount": chunk["wordCount"]
        })
    #Generate Embeddings
    embeddings = generateEmbeddings(documents)

    #Store vector embeddings in chromaDB
    chromaRagCollection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

async def generateRag(data):
    try:
        #Step 1: Generate query vector embeddings
        queryEmbeddings = generateEmbeddings(data.question)

        #Step 2: Search chromaDB
        results = chromaRagCollection.query(
            query_embeddings=[queryEmbeddings],
            n_results= data.topK,
            include=["documents", "metadatas", "distances"]
        )

        #Step 3: Prepare Context
        contextParts = []
        for index, chunkText in enumerate(results["documents"][0]):
            metadata = results["metadatas"][0][index]

            contextParts.append(f"""
                Source {index + 1}:
                DocumentID: {metadata["documentID"]}
                PageNumber: {metadata["pageNumber"]}
                ChunkIndex: {metadata["chunkIndex"]}

                Context:
                {chunkText}
            """)
        
        context = "\n\n".join(contextParts)

        #Step 4: Prepare Rag prompt
        prompt = f"""
            You are a University Academic Assistant.

            Answer the student's question using only the provided
            academic document context.

            Instructions:
            1. Answer in {data.language}.
            2. Use only information supported by the context.
            3. Do not invent or assume missing information.
            4. If the context does not contain the answer, clearly
            state that the information is not available in the
            provided documents.
            5. Provide a clear and concise answer.

            Academic Document Context:
            {context}

            Student Question:
            {data.question}

            Answer:
        """

        #Step 5: Generate answer using GeminiAI
        response = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents=prompt
        )

        return{
            "status": True,
            "question": data.question,
            "answer": response.text,
            "model": settings.gemini_model
        }

    except Exception as e:
        return {"status": False, "message": str(e)}

