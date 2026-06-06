import boto3
from app.config import settings


def get_textract_client():
    return boto3.client(
        "textract",
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )


def analyze_lending_document(s3_key: str) -> dict:
    """
    Uses Textract's AnalyzeLending API — purpose-built for mortgage docs
    (W2s, pay stubs, 1003s, bank statements, tax returns).
    """
    textract = get_textract_client()

    response = textract.analyze_lending_document(
        Document={
            "S3Object": {
                "Bucket": settings.s3_bucket_name,
                "Name": s3_key,
            }
        }
    )

    extracted = {}
    for result in response.get("DocumentMetadata", {}).get("Pages", []):
        pass

    lending_fields = {}
    for block in response.get("Blocks", []):
        if block.get("BlockType") == "KEY_VALUE_SET":
            pass

    # Flatten lending results into a clean dict
    for lending_result in response.get("LendingResult", []):
        for extraction in lending_result.get("Extractions", []):
            doc_type = extraction.get("LendingDocument", {}).get("LendingFields", [])
            for field in doc_type:
                key = field.get("Type", {}).get("Text", "")
                value = field.get("ValueDetections", [{}])[0].get("Text", "")
                if key and value:
                    lending_fields[key] = value

    return {
        "lending_fields": lending_fields,
        "page_count": response.get("DocumentMetadata", {}).get("Pages", 1),
    }


def analyze_document_generic(s3_key: str) -> dict:
    """Fallback: general Textract for non-standard docs."""
    textract = get_textract_client()

    response = textract.analyze_document(
        Document={
            "S3Object": {
                "Bucket": settings.s3_bucket_name,
                "Name": s3_key,
            }
        },
        FeatureTypes=["FORMS", "TABLES"],
    )

    key_values = {}
    blocks_by_id = {b["Id"]: b for b in response.get("Blocks", [])}

    for block in response.get("Blocks", []):
        if block.get("BlockType") == "KEY_VALUE_SET" and "KEY" in block.get("EntityTypes", []):
            key_text = _get_text(block, blocks_by_id)
            value_block_id = None
            for rel in block.get("Relationships", []):
                if rel["Type"] == "VALUE":
                    value_block_id = rel["Ids"][0]
            if value_block_id:
                value_text = _get_text(blocks_by_id.get(value_block_id, {}), blocks_by_id)
                if key_text:
                    key_values[key_text] = value_text

    return {"key_values": key_values}


def _get_text(block: dict, blocks_by_id: dict) -> str:
    text = ""
    for rel in block.get("Relationships", []):
        if rel["Type"] == "CHILD":
            for child_id in rel["Ids"]:
                child = blocks_by_id.get(child_id, {})
                if child.get("BlockType") == "WORD":
                    text += child.get("Text", "") + " "
    return text.strip()
