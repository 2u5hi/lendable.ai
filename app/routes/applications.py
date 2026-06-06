import csv
import io
import re
import uuid
import logging
from fastapi import APIRouter, BackgroundTasks, UploadFile, File, HTTPException, Depends
from fastapi.responses import Response
from pydantic import BaseModel
from app.services import s3 as s3_service
from app.services import bedrock as bedrock_service
from app.services import dynamo
from app.services import pdf as pdf_service
from app.services import notify as notify_service
from app.services.dynamo import _from_decimal
from app.middleware.auth import get_current_user
from app.config import settings

log = logging.getLogger(__name__)

_MAX_UPLOAD_BYTES = settings.max_upload_mb * 1024 * 1024


def _safe_filename(name: str) -> str:
    """Strip characters unsafe in Content-Disposition filenames."""
    return re.sub(r'[^\w\- ]', '', name).strip().replace(' ', '_') or 'document'

router = APIRouter(prefix="/applications", tags=["applications"])


class CreateApplicationRequest(BaseModel):
    borrower_name: str


class UpdateNotesRequest(BaseModel):
    notes: str


class UpdateProfileRequest(BaseModel):
    email: str | None = None
    phone: str | None = None
    loan_purpose: str | None = None


class ApplicationResponse(BaseModel):
    application_id: str
    borrower_name: str
    status: str
    document_ids: list[str]
    combined_analysis: dict | None = None
    document_analyses: list[dict] | None = None
    notes: str | None = None
    email: str | None = None
    phone: str | None = None
    loan_purpose: str | None = None
    recommended_action: str | None = None


@router.get("", response_model=list[ApplicationResponse])
def list_applications(user_id: str = Depends(get_current_user)):
    items = dynamo.list_applications(user_id)
    return [
        ApplicationResponse(
            application_id=item["application_id"],
            borrower_name=item["borrower_name"],
            status=item["status"],
            document_ids=item.get("document_ids", []),
            recommended_action=item.get("recommended_action") or None,
        )
        for item in items
    ]


@router.post("", response_model=ApplicationResponse)
def create_application(body: CreateApplicationRequest, user_id: str = Depends(get_current_user)):
    application_id = str(uuid.uuid4())
    dynamo.put_application(application_id, body.borrower_name, user_id)
    return ApplicationResponse(
        application_id=application_id,
        borrower_name=body.borrower_name,
        status="open",
        document_ids=[],
    )


@router.get("/analytics")
def get_analytics(user_id: str = Depends(get_current_user)):
    return dynamo.get_analytics(user_id)


@router.get("/export/csv")
def export_pipeline_csv(user_id: str = Depends(get_current_user)):
    items = dynamo.list_applications_full(user_id)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Borrower", "Application ID", "Status", "Recommendation",
        "FICO Score", "Monthly Income ($)", "DTI (%)", "LTV (%)",
        "Documents", "Created",
    ])
    for item in items:
        ca = _from_decimal(item.get("combined_analysis") or {})
        writer.writerow([
            item.get("borrower_name", ""),
            item.get("application_id", ""),
            item.get("status", ""),
            ca.get("recommended_action", ""),
            ca.get("fico_score", ""),
            ca.get("verified_monthly_income", ""),
            ca.get("dti_ratio", ""),
            ca.get("ltv_ratio", ""),
            len(item.get("document_ids", [])),
            (item.get("created_at", "") or "")[:10],
        ])

    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="lendable_pipeline.csv"'},
    )


@router.get("/{application_id}", response_model=ApplicationResponse)
def get_application(application_id: str, user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")

    doc_analyses = []
    for doc_id in record.get("document_ids", []):
        doc = dynamo.get_document(doc_id)
        if doc:
            doc_analyses.append({
                "document_id": doc_id,
                "filename": doc.get("filename", f"Document {doc_id[:8]}"),
                "analysis": _from_decimal(doc.get("analysis")),
                "status": doc.get("status", "uploaded"),
            })

    return ApplicationResponse(
        application_id=record["application_id"],
        borrower_name=record["borrower_name"],
        status=record["status"],
        document_ids=record.get("document_ids", []),
        combined_analysis=_from_decimal(record.get("combined_analysis")),
        document_analyses=doc_analyses if doc_analyses else None,
        notes=record.get("notes"),
        email=record.get("email"),
        phone=record.get("phone"),
        loan_purpose=record.get("loan_purpose"),
    )


@router.get("/{application_id}/export")
def export_pdf(application_id: str, user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")
    analysis = _from_decimal(record.get("combined_analysis"))
    if not analysis:
        raise HTTPException(status_code=400, detail="No analysis available. Run AI analysis first.")
    mlo = dynamo.get_user_settings(user_id)
    pdf_bytes = pdf_service.generate_application_pdf(
        borrower_name=record["borrower_name"],
        application_id=application_id,
        analysis=analysis,
        mlo_name=mlo.get("name", ""),
        mlo_nmls=mlo.get("nmls_id", ""),
        mlo_company=mlo.get("company", ""),
    )
    safe_name = _safe_filename(record["borrower_name"])
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="Lendable_{safe_name}.pdf"'},
    )


@router.get("/{application_id}/documents/{document_id}/preview")
def get_document_preview(application_id: str, document_id: str, user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")
    doc = dynamo.get_document(document_id)
    if not doc or doc.get("application_id") != application_id:
        raise HTTPException(status_code=404, detail="Document not found.")
    url = s3_service.get_presigned_url(doc["s3_key"], expires_in=300)
    return {"url": url}


@router.patch("/{application_id}/profile", status_code=204)
def update_profile(application_id: str, body: UpdateProfileRequest, user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")
    dynamo.update_application_profile(application_id, body.email, body.phone, body.loan_purpose)


@router.post("/{application_id}/notify/email", status_code=204)
def send_email(application_id: str, user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")
    if not record.get("email"):
        raise HTTPException(status_code=400, detail="No email address on file.")
    analysis = _from_decimal(record.get("combined_analysis"))
    if not analysis:
        raise HTTPException(status_code=400, detail="No analysis available. Run AI analysis first.")
    mlo = dynamo.get_user_settings(user_id)
    pdf_bytes = pdf_service.generate_application_pdf(
        borrower_name=record["borrower_name"],
        application_id=application_id,
        analysis=analysis,
        mlo_name=mlo.get("name", ""),
        mlo_nmls=mlo.get("nmls_id", ""),
        mlo_company=mlo.get("company", ""),
    )
    try:
        notify_service.send_email_report(
            to_email=record["email"],
            borrower_name=record["borrower_name"],
            pdf_bytes=pdf_bytes,
            analysis=analysis,
            from_email=mlo.get("from_email") or None,
            mlo_name=mlo.get("name", ""),
            mlo_nmls=mlo.get("nmls_id", ""),
            mlo_company=mlo.get("company", ""),
        )
    except Exception as e:
        log.error("Email send failed for application %s: %s", application_id, e)
        raise HTTPException(status_code=500, detail="Failed to send email. Check SES configuration.")


@router.patch("/{application_id}/notes", status_code=204)
def update_notes(application_id: str, body: UpdateNotesRequest, user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")
    dynamo.update_application_notes(application_id, body.notes)


@router.delete("/{application_id}/documents/{document_id}", status_code=204)
def delete_document_from_application(application_id: str, document_id: str, user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")
    doc = dynamo.get_document(document_id)
    if doc:
        s3_service.delete_document(doc["s3_key"])
        dynamo.delete_document(document_id)
    dynamo.remove_document_from_application(application_id, document_id)


@router.get("/{application_id}/history")
def get_history(application_id: str, user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")
    return dynamo.get_analysis_runs(application_id)


@router.delete("/{application_id}", status_code=204)
def delete_application(application_id: str, user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")
    dynamo.delete_analysis_runs(application_id)
    dynamo.delete_application(application_id)


@router.post("/{application_id}/upload")
async def upload_to_application(application_id: str, file: UploadFile = File(...), user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")

    allowed_types = {"application/pdf", "image/jpeg", "image/png", "image/tiff"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Only PDF and image files are supported.")

    try:
        document_id, s3_key = await s3_service.upload_document(file, max_bytes=_MAX_UPLOAD_BYTES)
    except ValueError as e:
        raise HTTPException(status_code=413, detail=str(e))
    except Exception:
        log.exception("S3 upload failed for application %s", application_id)
        raise HTTPException(status_code=500, detail="Upload failed. Please try again.")

    dynamo.put_document(document_id, s3_key, application_id=application_id, filename=file.filename)
    dynamo.add_document_to_application(application_id, document_id)

    return {"document_id": document_id, "status": "uploaded"}


def _run_analysis(application_id: str, document_ids: list[str]) -> None:
    """Background task: run per-doc + combined Bedrock analysis, update DynamoDB."""
    try:
        docs_for_combined = []
        for doc_id in document_ids:
            doc = dynamo.get_document(doc_id)
            if not doc:
                continue
            analysis = _from_decimal(doc.get("analysis"))
            if not analysis:
                analysis = bedrock_service.analyze_loan_document(doc["s3_key"], "other")
                dynamo.update_document_status(doc_id, "complete", analysis)
            docs_for_combined.append({
                "s3_key": doc["s3_key"],
                "document_type": analysis.get("document_type", "other"),
                "analysis": analysis,
            })

        combined = bedrock_service.analyze_application(docs_for_combined)
        dynamo.update_application(application_id, "complete", combined)
        dynamo.save_analysis_run(application_id, combined, len(docs_for_combined))
    except Exception:
        log.exception("Analysis failed for application %s", application_id)
        dynamo.update_application(application_id, "failed")


@router.post("/{application_id}/analyze")
def analyze_application(application_id: str, background_tasks: BackgroundTasks, user_id: str = Depends(get_current_user)):
    record = dynamo.get_application(application_id)
    if not record or record.get("user_id") != user_id:
        raise HTTPException(status_code=404, detail="Application not found.")

    document_ids = record.get("document_ids", [])
    if not document_ids:
        raise HTTPException(status_code=400, detail="No documents uploaded to this application.")

    dynamo.update_application(application_id, "analyzing")
    background_tasks.add_task(_run_analysis, application_id, document_ids)
    return {"application_id": application_id, "status": "analyzing"}
