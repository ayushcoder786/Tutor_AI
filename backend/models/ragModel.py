from pydantic import BaseModel, Field

class DocumentModel(BaseModel):
    title: str
    category: str
    description: str

class IngestionModel(BaseModel):
    documentID: str
    chunkSize: int = Field(default=150, ge=50, le=1000)
    chunkOverlap: int = Field(default=50, ge=1, le=100)

class RagModel(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    top_k: int = Field(default=3, ge=1, le=10)
    language: str = Field(default="English")

