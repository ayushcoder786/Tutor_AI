from pydantic import BaseModel, Field

class IngestionModel(BaseModel):
    chunkSize:int = Field(default=10,ge=1,le=50)
    chunkOverlap:int = Field(default=2,ge=0,le=20)

class IngestionSearchModel(BaseModel):
    query:str = Field(min_length=1, max_length=2000)
    topk: int = Field(default=3, ge=1, le=10)

