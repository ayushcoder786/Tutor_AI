from pydantic import BaseModel, Field
class PromptModel(BaseModel):
    prompt: str
    systemPrompt: str = None
    context: str = None

