from fastapi import APIRouter, Depends
from models.promptModel import PromptModel
import service.promptService as pe
from service.jwtService import validateToken

router = APIRouter(prefix="/prompt", tags=["Prompt Engineering"])

@router.post("/analyze")
async def analyzePromptEngineering(data: PromptModel, 
                payload: dict = Depends(validateToken)):
    return await pe.analyzePromptEngineering(data)

