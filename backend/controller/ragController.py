from fastapi import APIRouter, Depends, Request, UploadFile, Form, File
from models.ragModel import DocumentModel
import service.ragService as rag
from service.jwtService import validateToken
router = APIRouter(prefix="/rag", tags=["RAG Implementation"])
@router.post("/documentupload")
async def documentUpload(
    request: Request, file: UploadFile = File(...), 
    title: str = Form(...), category: str = Form(...), 
    description: str = Form(None),
    payload: dict = Depends(validateToken)
):
    data=DocumentModel(
        title=title, category=category, description=description )
    return await rag.uploadDocument(data, file, request.app.state.db)

