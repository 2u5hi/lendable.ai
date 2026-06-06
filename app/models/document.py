from pydantic import BaseModel
from typing import Optional
from enum import Enum


class DocumentType(str, Enum):
    W2 = "w2"
    PAY_STUB = "pay_stub"
    BANK_STATEMENT = "bank_statement"
    TAX_RETURN = "tax_return"
    FORM_1003 = "form_1003"
    CREDIT_REPORT = "credit_report"
    OTHER = "other"


class DocumentStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETE = "complete"
    FAILED = "failed"


class UploadResponse(BaseModel):
    document_id: str
    s3_key: str
    status: DocumentStatus


class LoanAnalysis(BaseModel):
    document_id: str
    document_type: Optional[str]
    extracted_income: Optional[float]
    employer_name: Optional[str]
    tax_year: Optional[str]
    gross_monthly_income: Optional[float]
    flags: list[str]
    summary: str


class AnalyzeRequest(BaseModel):
    document_type: DocumentType = DocumentType.OTHER
