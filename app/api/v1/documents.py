from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.dependencies import get_client_ip, get_current_user
from app.db.session import get_db
from app.models.document import ClaimDocument
from app.models.user import User
from app.schemas.document import DocumentResponse
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Claim Documents"])


@router.post(
    "/claims/{claim_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a supporting document for a claim",
)
async def upload_claim_document(
    claim_id: int,
    request: Request,
    file: UploadFile = File(...),
    document_type: str = Form(default="SUPPORTING_DOCUMENT"),
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClaimDocument:
    return await DocumentService(db).upload_document(
        claim_id=claim_id,
        file=file,
        document_type=document_type,
        actor=actor,
        ip_address=get_client_ip(request),
    )


@router.get(
    "/claims/{claim_id}",
    response_model=list[DocumentResponse],
    summary="List document metadata attached to a claim",
)
def list_claim_documents(
    claim_id: int,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ClaimDocument]:
    return DocumentService(db).list_claim_documents(claim_id, actor=actor)


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Retrieve metadata for a specific claim document",
)
def get_document_metadata(
    document_id: int,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClaimDocument:
    return DocumentService(db).get_document(document_id, actor=actor)


@router.get(
    "/{document_id}/download",
    summary="Download a claim document securely",
)
def download_document(
    document_id: int,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    doc, path = DocumentService(db).get_document_file_path(document_id, actor=actor)
    return FileResponse(
        path=path,
        media_type=doc.content_type,
        filename=doc.original_filename,
    )


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a claim document",
)
def delete_document(
    document_id: int,
    request: Request,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    DocumentService(db).delete_document(
        document_id, actor=actor, ip_address=get_client_ip(request)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
