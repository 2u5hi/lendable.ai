import json
import re
import base64
import boto3
from app.config import settings


def _parse_json(text: str) -> dict:
    """Strip markdown fences then parse JSON."""
    text = text.strip()
    # Remove ```json ... ``` or ``` ... ``` wrappers
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return json.loads(text.strip())


def get_bedrock_client():
    return boto3.client(
        "bedrock-runtime",
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )


def get_s3_client():
    return boto3.client(
        "s3",
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )


def _fetch_b64(s3_key: str) -> tuple[str, str]:
    """Returns (base64_data, media_type) for a document in S3."""
    s3 = get_s3_client()
    obj = s3.get_object(Bucket=settings.s3_bucket_name, Key=s3_key)
    file_bytes = obj["Body"].read()
    b64 = base64.standard_b64encode(file_bytes).decode("utf-8")
    ext = s3_key.rsplit(".", 1)[-1].lower()
    media_type = {
        "pdf": "application/pdf",
        "png": "image/png",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "tiff": "image/tiff",
        "tif": "image/tiff",
    }.get(ext, "application/pdf")
    return b64, media_type


def analyze_loan_document(s3_key: str, document_type: str) -> dict:
    """Analyze a single document via Claude on Bedrock."""
    b64, media_type = _fetch_b64(s3_key)
    bedrock = get_bedrock_client()

    prompt = """You are an expert mortgage underwriting assistant. Analyze this loan document and return a JSON object with these exact fields:
- document_type: what type of document this is (w2, pay_stub, bank_statement, tax_return, form_1003, credit_report, or other)
- extracted_income: annual income as a number (null if not found or not applicable)
- employer_name: employer name string (null if not found or not applicable)
- tax_year: tax year string (null if not applicable)
- gross_monthly_income: monthly gross income as a number (null if not calculable or not applicable)
- monthly_debts: total monthly debt obligations in dollars as a number — from form 1003 liabilities section (null if not a 1003 or not found)
- total_assets: total assets in dollars as a number — from form 1003 assets section (null if not a 1003 or not found)
- loan_amount: requested loan amount in dollars as a number — from form 1003 (null if not a 1003 or not found)
- property_value: purchase price or estimated property value in dollars as a number — from form 1003 (null if not a 1003 or not found)
- loan_purpose: one of "purchase", "refinance", "cash_out_refinance" — from form 1003 (null if not a 1003 or not found)
- fico_score: credit score as a number — from credit report (null if not a credit report)
- fico_tier: credit tier string — "exceptional" (800+), "very_good" (740-799), "good" (670-739), "fair" (580-669), "poor" (below 580) — from credit report (null if not a credit report)
- credit_utilization_pct: revolving credit utilization percentage as a number — from credit report (null if not a credit report)
- payment_history_clean: true if no late payments, collections, or derogatory marks; false otherwise — from credit report (null if not a credit report)
- flags: array of strings listing any red flags or items needing attention
- summary: 2-3 sentence plain-English summary for the loan officer

Respond ONLY with valid JSON. No markdown, no explanation."""

    response = bedrock.invoke_model(
        modelId=settings.bedrock_model_id,
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1024,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "document", "source": {"type": "base64", "media_type": media_type, "data": b64}},
                    {"type": "text", "text": prompt},
                ],
            }],
        }),
        contentType="application/json",
        accept="application/json",
    )

    body = json.loads(response["body"].read())
    return _parse_json(body["content"][0]["text"])


def analyze_application(documents: list[dict]) -> dict:
    """
    Combined analysis across all documents in an application.
    documents: list of {s3_key, document_type, analysis} dicts
    """
    bedrock = get_bedrock_client()

    # Build content blocks — one document block per file
    content = []
    for i, doc in enumerate(documents, 1):
        b64, media_type = _fetch_b64(doc["s3_key"])
        content.append({
            "type": "document",
            "source": {"type": "base64", "media_type": media_type, "data": b64},
        })
        content.append({
            "type": "text",
            "text": f"Document {i} type: {doc.get('document_type', 'unknown')}. Prior analysis: {json.dumps(doc.get('analysis', {}))}",
        })

    content.append({"type": "text", "text": """You are an expert mortgage underwriting assistant reviewing a complete loan application package.

Based on all the documents above, return a JSON object with these exact fields:
- verified_monthly_income: best verified gross monthly income as a number (cross-reference all income docs)
- income_consistency: "consistent", "inconsistent", or "insufficient_data"
- income_sources: array of strings describing each income source found
- total_months_employment: number of months of documented employment (null if unknown)
- fico_score: credit score as a number extracted from credit report if present, otherwise null
- fico_tier: credit tier from credit report if present, otherwise null
- dti_ratio: back-end debt-to-income ratio as a percentage (all monthly debts including proposed housing payment / verified_monthly_income * 100). Use the proposed monthly housing payment (PITI) from form 1003 if available. If form 1003 shows total monthly obligations including PITI use that directly. Conventional guideline: <=36% excellent, 37-43% acceptable, >43% high risk. Null if cannot be calculated.
- ltv_ratio: loan-to-value ratio as a percentage number (loan_amount / property_value * 100), calculated only if a form 1003 with loan amount and property value is present, otherwise null. Conventional guideline: <=80% no PMI, 81-97% requires PMI, >97% typically ineligible.
- flags: array of strings (maximum 12) for the most important red flags across the full application, prioritized by severity (e.g. "Income discrepancy between W2 and pay stub", "Employment gap detected", "Insufficient documentation", "DTI exceeds 43% guideline", "LTV above 80% — PMI required", "FICO below 620 — ineligible for conventional loan")
- qualification_notes: 3-4 sentence underwriting summary covering income stability, credit score, DTI/LTV if available, documentation completeness, and any concerns
- recommended_action: one of "approve_for_review", "request_additional_docs", "decline"
- remediation_plan: an object that gives the loan officer a clear path forward regardless of outcome:
  - blockers: array of objects, each with:
    - issue: short title of the problem (e.g. "FICO Score Too Low", "Asset Shortfall", "Missing Gift Letter")
    - action: specific actionable step the borrower must take (1-2 sentences, concrete)
    - timeline: realistic timeframe as a short string (e.g. "12-18 months", "30-60 days", "Immediate", "At filing")
    - priority: "critical" (disqualifying), "high" (blocks approval), or "medium" (advisory)
  - earliest_reapply: realistic date or timeframe when the borrower should reapply (e.g. "Q3 2027", "After 2025 tax returns filed", "30 days once gift funds documented") — for approvals use "Ready to proceed"
  - alternative_products: array of alternative loan products or paths the borrower might qualify for (e.g. "FHA loan (580+ FICO)", "Non-QM / portfolio loan", "Down payment assistance program") — empty array if already approved
  - conditions_to_close: array of remaining items needed before closing — for approvals list outstanding conditions, for declines/request_docs leave empty array

Respond ONLY with valid JSON. No markdown, no explanation."""})

    response = bedrock.invoke_model(
        modelId=settings.bedrock_model_id,
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 4096,
            "messages": [{"role": "user", "content": content}],
        }),
        contentType="application/json",
        accept="application/json",
    )

    body = json.loads(response["body"].read())
    return _parse_json(body["content"][0]["text"])
