# LoanLens — AI-Powered Mortgage Document Analyzer

> Upload loan documents. Get instant income verification. Powered by AWS & AI.

---

## Project Overview

LoanLens helps loan officers cut through document review time by automatically extracting income data and generating underwriting recommendations from W2s, pay stubs, bank statements, and tax returns. Built on a serverless AWS backend with Claude on Amazon Bedrock as the reasoning engine.

---

## Key Highlights

- Upload mortgage documents (PDF, JPG, PNG, TIFF)
- Extract income, employer, and tax data using Claude (native PDF vision — no OCR preprocessing)
- Run combined multi-document analysis with automatic consistency checks
- Get a clear underwriting recommendation: **Approve for Review**, **Request Additional Docs**, or **Decline**
- Per-application document management with persistent DynamoDB state

---

## Features

| Feature | Description |
|---|---|
| Document Upload | Accepts W2s, pay stubs, bank statements, tax returns via drag-and-drop |
| AI Extraction | Claude reads PDFs natively via Bedrock — extracts income, employer, tax year, flags |
| Combined Analysis | Cross-document consistency check across all docs in an application |
| Underwriting Recommendation | Structured recommendation with qualification notes and income verification |
| Application Management | Create, view, and delete loan applications with borrower tracking |
| Secure API | X-API-Key header authentication on all endpoints |

---

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS v4, Axios |
| Backend | FastAPI (Python 3.10), Uvicorn |
| AI/ML | Amazon Bedrock (Claude Sonnet 4.6), Amazon Textract (lending-specific) |
| Database | DynamoDB (`loanlens-documents`, `loanlens-applications`) |
| Storage | S3 (`loanlens-dev-077905`, us-east-2) |
| Infrastructure | AWS (manual), IAM user `loanlens-dev` |
| Deployment | Local dev (API: localhost:8000, UI: localhost:5173) |

---

## Repository Structure

```
LoanLens/
├── frontend/                   # React + Vite application
│   ├── src/
│   │   ├── App.jsx             # Full SPA — all views and components
│   │   └── main.jsx            # React entry point
│   ├── vite.config.js          # Dev server with proxy to backend
│   └── package.json
│
├── app/                        # FastAPI backend
│   ├── main.py                 # App entry point, CORS, route registration
│   ├── config.py               # Pydantic settings (env vars)
│   ├── routes/
│   │   ├── documents.py        # Document upload & per-doc analysis
│   │   └── applications.py     # Application CRUD & combined analysis
│   ├── models/
│   │   └── document.py         # DocumentType, DocumentStatus, LoanAnalysis
│   ├── services/
│   │   ├── bedrock.py          # Claude AI analysis (primary reasoning engine)
│   │   ├── s3.py               # Document upload & presigned URLs
│   │   ├── dynamo.py           # DynamoDB CRUD for docs & applications
│   │   └── textract.py         # Textract lending analysis (secondary)
│   └── middleware/
│       └── auth.py             # API key authentication dependency
│
├── requirements.txt
├── .env.example
└── .env
```

---

## Architecture

### High-Level Flow

1. User creates a loan application and uploads documents via the React dashboard
2. Backend uploads each file to S3 and stores metadata in DynamoDB
3. Per-document analysis: Claude (Bedrock) reads PDFs natively, extracts income, employer, tax year, and flags anomalies
4. Combined analysis: Claude cross-references all documents in the application for income consistency, employment history, and generates an underwriting recommendation
5. Frontend displays per-document breakdowns and the final application-level recommendation

### Key Design Decisions

- **Claude reads PDFs directly** — Textract's `SubscriptionRequiredException` was hit during development; Claude's native vision skips OCR entirely and produces richer structured output
- **DynamoDB uses Decimal not float** — `_to_decimal()` helper in `dynamo.py` handles this at the service layer
- **Bedrock model ID requires `us.` prefix** — `us.anthropic.claude-sonnet-4-6` (cross-region inference)
- **Python 3.10 required** — pydantic-core breaks on Python 3.14+

---

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Health check |
| `/documents/upload` | POST | Upload a document to S3 |
| `/documents/{id}/analyze` | POST | Run per-document Claude analysis |
| `/documents/{id}/status` | GET | Check document analysis status |
| `/applications` | GET | List all loan applications |
| `/applications` | POST | Create a new application |
| `/applications/{id}` | GET | Get application details |
| `/applications/{id}` | DELETE | Delete an application |
| `/applications/{id}/upload` | POST | Upload a document into an application |
| `/applications/{id}/analyze` | POST | Run combined multi-document analysis |

All endpoints require `X-API-Key` header.

---

## Getting Started

### Prerequisites

- Python 3.10
- Node.js 18+
- AWS credentials with access to S3, DynamoDB, and Bedrock (Claude Sonnet 4.6)

### Setup

```bash
# Backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env   # fill in your AWS credentials and API key
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

UI: http://localhost:5173  
API docs: http://localhost:8000/docs

---

## AWS Cost Estimate

Expected monthly costs (light usage):

| Service | Estimated Cost |
|---|---|
| S3 | $0–1 |
| DynamoDB | $0–2 |
| Bedrock (Claude) | $5–20 (usage-based) |
| **Total** | **~$5–23/month** |

---

## Next Steps

- [ ] Deploy to AWS Lambda + API Gateway + S3/CloudFront
- [ ] Per-document analysis shown inline in UI after combined run
- [ ] Replace static API key with real auth (Cognito or JWT)
- [ ] Support for 1003 loan application forms
