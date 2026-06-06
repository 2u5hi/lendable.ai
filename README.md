# Lendable — AI-Powered Mortgage Document Analyzer

> Upload loan documents. Get instant income verification and underwriting recommendations. Powered by Claude AI.

**Live app:** https://lendable.fly.dev

---

## What it does

Lendable helps loan officers cut through document review time by automatically extracting income data and generating underwriting recommendations from W2s, pay stubs, bank statements, and tax returns.

- Upload mortgage documents (PDF, JPG, PNG)
- Claude reads them natively — no OCR preprocessing
- Cross-document consistency checks across the full application
- Clear recommendation: **Approve for Review**, **Request Additional Docs**, or **Decline**
- Per-application pipeline with persistent state

---

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS v4 |
| Backend | FastAPI (Python 3.12), Uvicorn |
| AI | Amazon Bedrock (Claude Sonnet 4.6) |
| Auth | Clerk |
| Database | AWS DynamoDB |
| Storage | AWS S3 |
| Deployment | Fly.io (Docker) |
| CI/CD | GitHub Actions (push-to-deploy) |

---

## Repository Structure

```
lendable/
├── frontend/               # React + Vite SPA
│   └── src/
│       ├── App.jsx         # All views and components
│       └── main.jsx        # Clerk provider + entry point
│
├── app/                    # FastAPI backend
│   ├── main.py             # App entry, CORS, SPA serving
│   ├── config.py           # Pydantic settings
│   ├── routes/             # API route handlers
│   ├── services/           # Bedrock, S3, DynamoDB
│   └── middleware/         # Clerk JWT auth
│
├── Dockerfile              # Multi-stage build (Node → Python)
├── .github/workflows/      # GitHub Actions deploy pipeline
├── requirements.txt
└── .env.example
```

---

## Local Development

### Prerequisites
- Python 3.12
- Node.js 20+
- Docker Desktop
- AWS credentials with access to S3, DynamoDB, and Bedrock

### Run locally (without Docker)

```bash
# Backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env   # fill in your credentials
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

UI: http://localhost:5173  
API docs: http://localhost:8000/docs

### Run locally with Docker

```bash
docker build --build-arg VITE_CLERK_PUBLISHABLE_KEY=your_key -t lendable .
docker run -p 8080:8080 --env-file .env lendable
```

UI: http://localhost:8080

---

## Deployment

Pushes to `master` automatically deploy to Fly.io via GitHub Actions.

To deploy manually:
```bash
fly deploy --build-arg VITE_CLERK_PUBLISHABLE_KEY=your_key
```

Required GitHub secrets: `FLY_API_TOKEN`, `VITE_CLERK_PUBLISHABLE_KEY`

---

## Environment Variables

See `.env.example` for all required variables. Key ones:

| Variable | Description |
|---|---|
| `AWS_ACCESS_KEY_ID` | AWS credentials |
| `AWS_SECRET_ACCESS_KEY` | AWS credentials |
| `S3_BUCKET_NAME` | Bucket for document storage |
| `BEDROCK_MODEL_ID` | Claude model (`us.anthropic.claude-sonnet-4-6`) |
| `CLERK_JWKS_URL` | Clerk JWKS endpoint for JWT verification |
| `CORS_ORIGINS` | Allowed origins (set to your production URL) |
