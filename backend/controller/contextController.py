from fastapi import APIRouter, Depends
from models.contextModel import ZeroshotModel
import service.contextService as ce
from service.jwtService import validateToken

router = APIRouter(prefix="/context", tags=["In-Context Engineering"])

@router.post("/zero-shot")
async def zeroShot(data: ZeroshotModel, 
                   payload: dict=Depends(validateToken)):
    return await ce.zeroShot(data)