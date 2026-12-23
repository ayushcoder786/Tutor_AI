from pydantic import BaseModel, Field

class DocumentModel(BaseModel):
    title: str
    category: str
    description: str