from pydantic import BaseModel, Field

class OllamaModel(BaseModel):
    prompt: str

