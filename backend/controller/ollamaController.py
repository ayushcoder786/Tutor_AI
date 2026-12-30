from fastapi import APIRouter, Depends
from models.ollamaModel import OllamaModel
import service.ollamaService as ollama
from service.jwtService import validateToken

router = APIRouter(prefix="/ollama", tags=["Ollama Service"])

@router.post("/generate")
async def generateResponse(data: OllamaModel, 
                payload: dict = Depends(validateToken)):
    return await ollama.generateOllamaResponse(data.prompt) 