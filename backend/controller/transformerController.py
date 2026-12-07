from fastapi import APIRouter, Depends
from models.transformerModel import TransformerModel
from service.jwtService import validateToken
import service.transformerService as transformer

router = APIRouter(prefix="/transformer",tags=["Transformers"])

@router.post("/bertencoder")
async def bertEncoder(data: TransformerModel, payload: dict=Depends(validateToken)):
    return await transformer.analyzeBERTEncoder(data)