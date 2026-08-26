from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.connection import get_db
from app.schemas.documents import AskRequest, AskResponse, DocumentUploadResponse
from app.services.document_parser import parse_document
from app.services.rag import answer_question, index_document

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/documents", response_model=DocumentUploadResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    tenant_id: str = Form(..., min_length=1, max_length=128),
    db: Session = Depends(get_db),
) -> DocumentUploadResponse:
    settings = get_settings()
    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件超过大小限制")
    try:
        filename = file.filename or "document.txt"
        documents = parse_document(filename, content)
        document_id, chunks = index_document(
            db, tenant_id, filename, file.content_type or "application/octet-stream", documents
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return DocumentUploadResponse(document_id=document_id, filename=filename, chunks=chunks)


@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, db: Session = Depends(get_db)) -> AskResponse:
    return answer_question(db, request.question, request.tenant_id, request.top_k)
