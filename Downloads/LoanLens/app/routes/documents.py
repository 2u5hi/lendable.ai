from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from app.models.document import UploadResponse, LoanAnalysis, AnalyzeRequest, DocumentStatus
from app.services import s3 as s3_service
from app.services import bedrock as bedrock_service
from app.services import dynamo
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/documents", tags=["documents"], dependencies=[Depends(get_current_user)])


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    allowed_types = {"application/pdf", "image/jpeg", "image/png", "image/tiff"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Only PDF and image files are supported.")

    document_id, s3_key = await s3_service.upload_document(file)
    dynamo.put_document(document_id, s3_key)

    return UploadResponse(document_id=document_id, s3_key=s3_key, status=DocumentStatus.UPLOADED)


@router.post("/{document_id}/analyze", response_model=LoanAnalysis)
async def analyze_document(document_id: str, body: AnalyzeRequest):
    record = dynamo.get_document(document_id)
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")

    dynamo.update_document_status(document_id, "processing")

    try:
        analysis = bedrock_service.analyze_loan_document(record["s3_key"], body.document_type.value)
        dynamo.update_document_status(document_id, "complete", analysis)

        return LoanAnalysis(
            document_id=document_id,
            document_type=analysis.get("document_type"),
            extracted_income=analysis.get("extracted_income"),
            employer_name=analysis.get("employer_name"),
            tax_year=analysis.get("tax_year"),
            gross_monthly_income=analysis.get("gross_monthly_income"),
            flags=analysis.get("flags", []),
            summary=analysis.get("summary", ""),
        )
    except Exception as e:
        dynamo.update_document_status(document_id, "failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}/status")
async def get_status(document_id: str):
    record = dynamo.get_document(document_id)
    if not record:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"document_id": document_id, "status": record["status"]}
