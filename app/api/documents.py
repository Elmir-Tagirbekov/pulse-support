import logging
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile
)

from app.api.auth import get_current_user
from app.core.limiter import limiter
from app.schemas.documents import DocumentAnalysisResponse
from app.services.document_service import (
    analyze_document,
    DocumentServiceError,
    MAX_FILE_SIZE,
    ALLOWED_EXTENSIONS
)


router = APIRouter()

logger = logging.getLogger(__name__)


@router.post(
    "/documents/analyze",
    response_model=DocumentAnalysisResponse,
    tags=["Documents"],
    summary="Analyze an uploaded document with AI",
    description=(
        "Upload a PDF, TXT, or DOCX document and ask Gemini "
        "a question about its contents."
    )
)
@limiter.limit("5/minute")
async def analyze_uploaded_document(
    request: Request,
    file: UploadFile = File(...),
    question: str = Form(..., min_length=1, max_length=2000),
    current_user: dict = Depends(get_current_user)
):
    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, TXT, and DOCX files are supported."
        )

    content = await file.read(MAX_FILE_SIZE + 1)
    await file.close()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 10 MB limit."
        )

    try:
        answer = analyze_document(
            filename=filename,
            content=content,
            question=question.strip()
        )

        logger.info(
            "Document analyzed successfully for user_id=%s",
            current_user["id"]
        )

        return DocumentAnalysisResponse(
            filename=filename,
            file_type=extension.lstrip("."),
            answer=answer,
            status="success"
        )

    except DocumentServiceError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        ) from error

    except Exception as error:
        logger.exception("Unexpected document analysis error")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred."
        ) from error
