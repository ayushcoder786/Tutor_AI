from fastapi import APIRouter, Request, Depends
from models.ingestionModel import IngestionModel, IngestionSearchModel
import service.ingestionService as ingestion
from service.jwtService import validateToken


router = APIRouter(prefix="/ingestion", tags=["Ingestion"])

@router.post("/loadbooks")
async def loadBooks(data: IngestionModel, request: Request, 
                    payload: dict = Depends(validateToken)):
    return await ingestion.loadBooksForingestion(data, request.app.state.db)

@router.post("/storechunks")
async def storeChunks(data: IngestionModel, request: Request, payload: dict = Depends(validateToken)):
    return await ingestion.storeChunksInChroma(data, request.app.state.db)

@router.post("/search")
async def searchChroma(data: IngestionSearchModel, request: Request, payload: dict = Depends(validateToken)):
    return await ingestion.searchinChroma(data)

