import uuid
import boto3
from decimal import Decimal
from datetime import datetime, timezone
from app.config import settings


def _to_decimal(obj):
    """Recursively convert floats to Decimal for DynamoDB."""
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_decimal(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_decimal(i) for i in obj]
    return obj


def _from_decimal(obj):
    """Recursively convert Decimal back to int/float for JSON serialization."""
    if isinstance(obj, Decimal):
        return int(obj) if obj == obj.to_integral_value() else float(obj)
    if isinstance(obj, dict):
        return {k: _from_decimal(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_from_decimal(i) for i in obj]
    return obj

DOCUMENTS_TABLE    = "lendable-documents"
APPLICATIONS_TABLE = "lendable-applications"
SETTINGS_TABLE     = "lendable-settings"
RUNS_TABLE         = "lendable-analysis-runs"


def get_client():
    return boto3.client(
        "dynamodb",
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )


def ensure_tables():
    client = get_client()

    # Single hash-key tables
    for table_name, key_attr, key_type in [
        (SETTINGS_TABLE,      "user_id",        "S"),
        (APPLICATIONS_TABLE,  "application_id", "S"),
        (DOCUMENTS_TABLE,     "document_id",    "S"),
    ]:
        try:
            client.create_table(
                TableName=table_name,
                KeySchema=[{"AttributeName": key_attr, "KeyType": "HASH"}],
                AttributeDefinitions=[{"AttributeName": key_attr, "AttributeType": key_type}],
                BillingMode="PAY_PER_REQUEST",
            )
        except client.exceptions.ResourceInUseException:
            pass

    # Analysis runs: composite key — hash=application_id, range=created_at
    # Lets us query all runs for an app efficiently without a GSI.
    try:
        client.create_table(
            TableName=RUNS_TABLE,
            KeySchema=[
                {"AttributeName": "application_id", "KeyType": "HASH"},
                {"AttributeName": "created_at",     "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "application_id", "AttributeType": "S"},
                {"AttributeName": "created_at",     "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
    except client.exceptions.ResourceInUseException:
        pass


def get_dynamo():
    return boto3.resource(
        "dynamodb",
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )


def put_document(document_id: str, s3_key: str, application_id: str | None = None, filename: str | None = None):
    table = get_dynamo().Table(DOCUMENTS_TABLE)
    item = {
        "document_id": document_id,
        "s3_key": s3_key,
        "status": "uploaded",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if application_id:
        item["application_id"] = application_id
    if filename:
        item["filename"] = filename
    table.put_item(Item=item)


def get_document(document_id: str) -> dict | None:
    table = get_dynamo().Table(DOCUMENTS_TABLE)
    resp = table.get_item(Key={"document_id": document_id})
    return resp.get("Item")


def update_document_status(document_id: str, status: str, analysis: dict | None = None):
    table = get_dynamo().Table(DOCUMENTS_TABLE)
    expr = "SET #s = :s"
    names = {"#s": "status"}
    values = {":s": status}
    if analysis:
        expr += ", analysis = :a"
        values[":a"] = _to_decimal(analysis)
    table.update_item(
        Key={"document_id": document_id},
        UpdateExpression=expr,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )


def put_application(application_id: str, borrower_name: str, user_id: str):
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    table.put_item(Item={
        "application_id": application_id,
        "borrower_name": borrower_name,
        "status": "open",
        "document_ids": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "user_id": user_id,
    })


def get_application(application_id: str) -> dict | None:
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    resp = table.get_item(Key={"application_id": application_id})
    return resp.get("Item")


def add_document_to_application(application_id: str, document_id: str):
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    table.update_item(
        Key={"application_id": application_id},
        UpdateExpression="SET document_ids = list_append(if_not_exists(document_ids, :empty), :d)",
        ExpressionAttributeValues={":d": [document_id], ":empty": []},
    )


def delete_application(application_id: str):
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    table.delete_item(Key={"application_id": application_id})


def get_analytics(user_id: str) -> dict:
    from boto3.dynamodb.conditions import Attr
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    resp = table.scan(
        FilterExpression=Attr("user_id").eq(user_id),
        ProjectionExpression="application_id, #s, combined_analysis, document_ids",
        ExpressionAttributeNames={"#s": "status"},
    )
    items = resp.get("Items", [])

    complete     = [i for i in items if i.get("status") == "complete"]
    active       = [i for i in items if i.get("status") in ("open", "analyzing")]
    needs_attn   = [i for i in items if i.get("status") == "open" and i.get("document_ids")]

    approved = declined = request_docs = 0
    ficos = []

    for item in complete:
        ca = _from_decimal(item.get("combined_analysis") or {})
        action = ca.get("recommended_action")
        if action == "approve_for_review":        approved += 1
        elif action == "decline":                 declined += 1
        elif action == "request_additional_docs": request_docs += 1

        fico = ca.get("fico_score")
        if fico is not None:
            ficos.append(float(fico))

    return {
        "total":            len(items),
        "active":           len(active),
        "ready_to_close":   approved,
        "needs_attention":  len(needs_attn),
        "approved":         approved,
        "declined":         declined,
        "request_docs":     request_docs,
        "pull_through_rate": round(approved / len(complete) * 100, 1) if complete else None,
        "avg_fico":         round(sum(ficos) / len(ficos)) if ficos else None,
    }


def list_applications_full(user_id: str) -> list[dict]:
    """Full scan including combined_analysis — used for CSV export only."""
    from boto3.dynamodb.conditions import Attr
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    resp = table.scan(FilterExpression=Attr("user_id").eq(user_id))
    items = resp.get("Items", [])
    return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)


def list_applications(user_id: str) -> list[dict]:
    from boto3.dynamodb.conditions import Attr
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    resp = table.scan(
        FilterExpression=Attr("user_id").eq(user_id),
        ProjectionExpression="application_id, borrower_name, #s, created_at, document_ids, recommended_action",
        ExpressionAttributeNames={"#s": "status"},
    )
    items = resp.get("Items", [])
    return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)


def update_application_profile(application_id: str, email: str | None, phone: str | None, loan_purpose: str | None):
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    parts, names, values = [], {}, {}
    if email is not None:
        parts.append("email = :e"); values[":e"] = email
    if phone is not None:
        parts.append("phone = :p"); values[":p"] = phone
    if loan_purpose is not None:
        parts.append("loan_purpose = :lp"); values[":lp"] = loan_purpose
    if not parts:
        return
    table.update_item(
        Key={"application_id": application_id},
        UpdateExpression="SET " + ", ".join(parts),
        ExpressionAttributeValues=values,
    )


def update_application_notes(application_id: str, notes: str):
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    table.update_item(
        Key={"application_id": application_id},
        UpdateExpression="SET notes = :n",
        ExpressionAttributeValues={":n": notes},
    )


def delete_document(document_id: str):
    table = get_dynamo().Table(DOCUMENTS_TABLE)
    table.delete_item(Key={"document_id": document_id})


def remove_document_from_application(application_id: str, document_id: str):
    record = get_application(application_id)
    if not record:
        return
    doc_ids = [d for d in record.get("document_ids", []) if d != document_id]
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    table.update_item(
        Key={"application_id": application_id},
        UpdateExpression="SET document_ids = :d",
        ExpressionAttributeValues={":d": doc_ids},
    )


def get_user_settings(user_id: str) -> dict:
    defaults = {"name": "", "nmls_id": "", "company": "", "from_email": ""}
    try:
        table = get_dynamo().Table(SETTINGS_TABLE)
        resp = table.get_item(Key={"user_id": user_id})
        item = resp.get("Item", {})
        return {**defaults, **{k: item[k] for k in defaults if k in item}}
    except Exception:
        return defaults


def save_user_settings(user_id: str, data: dict):
    defaults = {"name": "", "nmls_id": "", "company": "", "from_email": ""}
    table = get_dynamo().Table(SETTINGS_TABLE)
    table.put_item(Item={"user_id": user_id, **{k: data.get(k, "") for k in defaults}})


# ── Analysis runs ─────────────────────────────────────────────────────────────

def save_analysis_run(application_id: str, combined_analysis: dict, doc_count: int) -> None:
    """Append a completed analysis run to the history table."""
    table = get_dynamo().Table(RUNS_TABLE)
    table.put_item(Item={
        "application_id":   application_id,
        "created_at":       datetime.now(timezone.utc).isoformat(),
        "run_id":           str(uuid.uuid4()),
        "recommended_action": combined_analysis.get("recommended_action") or "",
        "combined_analysis":  _to_decimal(combined_analysis),
        "doc_count":          doc_count,
    })


def get_analysis_runs(application_id: str) -> list[dict]:
    """Return all runs for an application, newest first."""
    from boto3.dynamodb.conditions import Key
    table = get_dynamo().Table(RUNS_TABLE)
    resp = table.query(
        KeyConditionExpression=Key("application_id").eq(application_id),
        ScanIndexForward=False,
    )
    return [_from_decimal(item) for item in resp.get("Items", [])]


def delete_analysis_runs(application_id: str) -> None:
    """Remove all run history when an application is deleted."""
    runs = get_analysis_runs(application_id)
    table = get_dynamo().Table(RUNS_TABLE)
    with table.batch_writer() as batch:
        for run in runs:
            batch.delete_item(Key={
                "application_id": run["application_id"],
                "created_at":     run["created_at"],
            })


def update_application(application_id: str, status: str, combined_analysis: dict | None = None):
    table = get_dynamo().Table(APPLICATIONS_TABLE)
    expr = "SET #s = :s"
    names = {"#s": "status"}
    values = {":s": status}
    if combined_analysis:
        expr += ", combined_analysis = :c, recommended_action = :ra"
        values[":c"] = _to_decimal(combined_analysis)
        values[":ra"] = combined_analysis.get("recommended_action") or ""
    table.update_item(
        Key={"application_id": application_id},
        UpdateExpression=expr,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )
