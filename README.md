# ClaimSure – Insurance Claims Processing & Management API

A portfolio-grade, industry-oriented REST API backend built with **FastAPI**, **Pydantic v2**, **SQLAlchemy 2.x**, **Alembic**, **PostgreSQL**, **Pandas**, and **Pytest** that simulates a realistic insurance company's claims processing workflow—from customer registration and policy enrollment to claim submission, configurable eligibility checks, document uploads, reviewer assignment, multi-step approval/rejection workflows, audit logging, notifications, and CSV analytics.

> **Disclaimer:** ClaimSure is an educational and portfolio simulation—not a legal, regulatory, or real-world insurance underwriting engine. All eligibility checks are configurable demonstration rules.

---

## Problem Statement

Insurance claims operations involve strict coordination across customers, claims reviewers, and administrators. Manual or poorly structured systems suffer from:
- Missing ownership and eligibility checks before claims enter review.
- Uncontrolled status transitions (e.g., customers approving their own claims or skipping required rejection reasons).
- Insecure document handling (trusting raw filenames/MIME types or storing binary files directly in database columns).
- Lack of auditability, notification tracking, and operational analytics.

ClaimSure solves these with a layered backend architecture, strict Role-Based Access Control (RBAC), transactional database operations, structured correlation-ID logging, and automated Pytest coverage.

---

## Key Features

- **JWT Authentication & RBAC**: Secure bcrypt password hashing, JWT Bearer tokens (`CUSTOMER`, `REVIEWER`, `ADMIN` roles), and OAuth2 Swagger UI integration.
- **Insurance Policy Management**: Create/update policy products, configure coverage limits, deductibles, allowed claim types, and eligibility rules; issue customer policies with validity dates.
- **Claim Submission & Eligibility Engine**: Submit claims (or save drafts), enforce policy ownership/validity/coverage checks, prevent duplicate submissions, and evaluate configurable demonstration rules without auto-approving.
- **Claim Lifecycle State Machine**: Enforces `DRAFT -> SUBMITTED -> UNDER_REVIEW -> APPROVED / REJECTED`, plus `ADDITIONAL_INFO_REQUIRED`, `RESUBMITTED`, `CANCELLED`, and an explicit admin `reconsider` workflow for rejected claims.
- **Secure Document Management**: Validates file extensions, file sizes, and magic bytes/UTF-8 content; stores files locally with UUID filenames and SHA-256 checksums while keeping metadata in PostgreSQL.
- **Reviewer Assignments**: Admin assignment/reassignment with full assignment history and reviewer queues.
- **History, Audit Logs & Notifications**: Immutable `claim_history`, security/action `audit_logs`, and internal `notifications` (with background task support).
- **Analytics & Reporting**: SQL aggregations for claim summaries, date-range metrics, reviewer workload, and Pandas-powered CSV export.
- **Observability & Security**: Request/correlation IDs, execution-time headers, sliding-window rate limiting, centralized exception handling, and sensitive-field log redaction.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.10+ / 3.12+ | Backend language |
| FastAPI | REST API framework & OpenAPI/Swagger UI |
| Pydantic v2 & pydantic-settings | Request/response validation & environment config |
| PostgreSQL 16 | Primary relational database |
| SQLAlchemy 2.x | Typed ORM & aggregations |
| Alembic | Versioned database schema migrations |
| python-jose & bcrypt | JWT tokens & password hashing |
| Python logging | Console & rotating file logs with Request IDs |
| Pandas | Analytics formatting & CSV report export |
| Pytest & HTTPX TestClient | Automated unit & integration tests |

---

## System Architecture

```mermaid
flowchart LR
    Client["Swagger UI / HTTP Client"] --> Middleware["Request ID, Rate Limit & Timing Middleware"]
    Middleware --> Routes["FastAPI v1 Routers (/api/v1)"]
    Routes --> Deps["Auth & RBAC Dependencies"]
    Routes --> Services["Service Layer (Claims, Eligibility, Docs, Reports)"]
    Services --> Repos["Repository Layer"]
    Repos --> DB["PostgreSQL (SQLAlchemy 2.x)"]
    Services --> Storage["Local Disk Storage (uploads/)"]
    Middleware --> Logs["Structured Logs (logs/)"]
```

---

## Database Schema (9 Tables)

```mermaid
erDiagram
    users ||--o{ customer_policies : holds
    policies ||--o{ customer_policies : defines
    users ||--o{ claims : submits
    users ||--o{ claims : reviews
    customer_policies ||--o{ claims : covers
    claims ||--o{ claim_documents : attaches
    claims ||--o{ claim_assignments : tracks
    claims ||--o{ claim_history : records
    users ||--o{ notifications : receives
    users ||--o{ audit_logs : performs
```

- `users`: Accounts, hashed passwords, roles (`CUSTOMER`, `REVIEWER`, `ADMIN`), active state.
- `policies`: Master insurance products, `Numeric(12,2)` coverage/deductible/premium, JSON `allowed_claim_types`, JSON `eligibility_rules`.
- `customer_policies`: Customer policy enrollments with `start_date`, `expiry_date`, and `status`.
- `claims`: Claim details, `Decimal` monetary amounts, status, and eligibility evaluation summary.
- `claim_documents`: Document metadata, UUID stored filename, SHA-256 checksum, size, and MIME type.
- `claim_assignments`: Active and historical reviewer assignments per claim.
- `claim_history`: Immutable status transition log for every claim event.
- `notifications`: User workflow notifications (`CLAIM_SUBMITTED`, `REVIEWER_ASSIGNED`, `CLAIM_APPROVED`, etc.).
- `audit_logs`: Security and operational audit trail with `request_id` and `ip_address`.

---

## Project Folder Structure

```text
ClaimSure/
├── app/
│   ├── main.py
│   ├── api/v1/
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── policies.py
│   │   ├── customer_policies.py
│   │   ├── claims.py
│   │   ├── documents.py
│   │   ├── assignments.py
│   │   ├── notifications.py
│   │   ├── reports.py
│   │   └── router.py
│   ├── core/
│   │   ├── config.py
│   │   ├── dependencies.py
│   │   ├── exceptions.py
│   │   ├── logging.py
│   │   └── security.py
│   ├── db/
│   │   ├── base.py
│   │   ├── session.py
│   │   └── init_db.py
│   ├── models/
│   ├── schemas/
│   ├── repositories/
│   ├── services/
│   └── utils/
├── alembic/
│   ├── env.py
│   └── versions/0001_initial_schema.py
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_users.py
│   ├── test_policies.py
│   ├── test_claims.py
│   ├── test_documents.py
│   ├── test_assignments.py
│   └── test_reports_and_audit.py
├── uploads/
├── logs/
├── .env.example
├── .gitignore
├── alembic.ini
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## Windows Setup (VS Code Command Prompt / PowerShell)

### 1. Create & Activate Virtual Environment and Install Dependencies

In **VS Code Command Prompt (`cmd.exe`)** inside `ClaimSure`:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

Or in **PowerShell**:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and update your PostgreSQL password and `SECRET_KEY`:

```cmd
copy .env.example .env
```

Generate a strong secret key:

```cmd
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 3. Database Setup (SQLite Default — No Docker or PostgreSQL Required)

ClaimSure uses SQLite (`DATABASE_URL=sqlite:///./claimsure.db`) with foreign-key enforcement (`PRAGMA foreign_keys=ON`) out of the box.

### 4. Run Alembic Migrations & Seed Demo Data

```cmd
alembic upgrade head
python -m app.db.init_db
```

This creates `claimsure.db`, applies all migrations, and seeds 1 Admin, 1 Reviewer, 2 Sample Customers, 2 Policies, and 2 Sample Claims safely (idempotent).

### 5. Run the FastAPI Server

```cmd
uvicorn app.main:app --reload
```

- **Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc
- **Health Check:** http://127.0.0.1:8000/health

---

## Running Automated Tests

**Backend (Pytest):**
```cmd
.venv\Scripts\python.exe -m pytest
```

**Frontend (Vitest + TypeScript + Production Build):**
```cmd
cd /d c:\Users\vidya\OneDrive\Desktop\ClaimSure\frontend
npm test
npm run build
```

---

## API Endpoint Summary (`/api/v1`)

| Module | Method & Path | Access | Description |
|---|---|---|---|
| Health | `GET /health`, `GET /api/v1/health` | Public | Service health status |
| Auth | `POST /api/v1/auth/register` | Public | Register customer account |
| Auth | `POST /api/v1/auth/login`, `/token` | Public | Obtain JWT Bearer token |
| Auth | `GET /api/v1/auth/me` | Authenticated | Current user profile |
| Users | `GET/POST/PATCH /api/v1/users` | ADMIN | Manage users & roles |
| Policies | `GET /api/v1/policies` | Authenticated | List & inspect policies |
| Policies | `POST/PUT/PATCH /api/v1/policies` | ADMIN | Create/update/toggle policies |
| Enrollments | `POST/GET/PATCH /api/v1/customer-policies` | ADMIN / Owner | Issue & view customer policies |
| Claims | `POST /api/v1/claims` | CUSTOMER | Submit claim or create draft |
| Claims | `GET /api/v1/claims` | Role-scoped | Filter, sort, search, paginate claims |
| Claims | `POST /api/v1/claims/{id}/submit` | CUSTOMER | Submit draft claim |
| Claims | `POST /api/v1/claims/{id}/decision` | REVIEWER / ADMIN | Under review, info request, approve, reject |
| Claims | `POST /api/v1/claims/{id}/resubmit` | CUSTOMER | Resubmit after info request |
| Claims | `POST /api/v1/claims/{id}/reconsider` | ADMIN | Reopen rejected claim |
| Claims | `GET /api/v1/claims/{id}/history` | Authorized | Status transition history |
| Documents | `POST/GET/DELETE /api/v1/documents/...` | Authorized | Upload, list, download, delete files |
| Assignments | `POST /api/v1/assignments` | ADMIN | Assign or reassign reviewer |
| Assignments | `GET /api/v1/assignments/my-claims` | REVIEWER / ADMIN | Reviewer queue |
| Notifications | `GET/PATCH/POST /api/v1/notifications/...` | Authenticated | View & mark read |
| Reports | `GET /api/v1/reports/summary` | ADMIN | Claim totals & amounts |
| Reports | `GET /api/v1/reports/by-date-range` | ADMIN | Daily claim breakdown |
| Reports | `GET /api/v1/reports/reviewer-workload` | ADMIN | Reviewer assignment counts |
| Reports | `GET /api/v1/reports/export/csv` | ADMIN | Pandas CSV report download |
| Reports | `GET /api/v1/reports/audit-logs` | ADMIN | Query audit trail |

---

## Sample API Requests & Responses

### Register Customer (`POST /api/v1/auth/register`)

Request:
```json
{
  "email": "jordan.taylor@example.com",
  "full_name": "Jordan Taylor",
  "phone": "+1-555-0102",
  "password": "StrongPassword123"

}
```

Response (`201 Created`):
```json
{
  "id": 1,
  "email": "jordan.taylor@example.com",
  "full_name": "Jordan Taylor",
  "phone": "+1-555-0102",
  "role": "CUSTOMER",
  "is_active": true,
  "created_at": "2026-12-10T14:30:00Z",
  "updated_at": "2026-12-10T14:30:00Z"
}
```

### Submit Claim (`POST /api/v1/claims`)

Request:
```json
{
  "customer_policy_id": 1,
  "claim_type": "MEDICAL",
  "claimed_amount": "1250.00",
  "incident_date": "2026-12-08",
  "description": "Emergency clinic consultation and diagnostic X-ray.",
  "submit_immediately": true
}
```

---

## Logging & Security Practices

- **Logs:** Written to stdout, `logs/claimsure_app.log`, and `logs/claimsure_error.log` with `request_id` correlation and request latency (`X-Process-Time-Ms`).
- **Redaction:** Passwords, JWTs, secrets, and raw file contents are never logged or returned in API errors.
- **Financial Precision:** All monetary columns and schemas use `Decimal` / `Numeric(12, 2)` rather than floating-point numbers.
- **File Safety:** Uploads require allowed extensions, size limits, and valid magic bytes/UTF-8 text; files are saved under UUID filenames.

---

## Frontend Application (React + TypeScript + Vite)

ClaimSure includes a responsive enterprise web frontend in `frontend/` built with **React 18**, **TypeScript**, **Vite**, **Bootstrap 5**, **React Router**, **Axios**, **React Hook Form**, **Zod**, **Recharts**, **Lucide React**, and **React Toastify**—without Docker.

### Frontend Pages by Role

- **Authentication:** `/login`, `/register` (JWT Bearer token stored in `sessionStorage` + in-memory Axios interceptor; cleared on logout or HTTP `401`).
- **Customer Portal (`/customer/...`):**
  - `Dashboard`: Summary cards, status chart, recent claims.
  - `My Policies`: View assigned policies, coverage limits, validity dates, and modal details.
  - `Submit Claim`: RHF + Zod validation, policy selector, multi-file upload with extension/size checks and progress bar.
  - `My Claims`: Search, status filtering, sorting, pagination.
  - `Claim Details`: Policy info, document upload/download/delete, live claim timeline, draft submission, resubmission on `ADDITIONAL_INFO_REQUIRED`, and cancellation.
  - `Notifications`: Unread filter, mark single/all read.
- **Reviewer Portal (`/reviewer/...`):**
  - `Dashboard` & `Assigned Claims`: Reviewer queue filtered by status.
  - `Claim Review Details`: Eligibility rule breakdown, document download, claim history timeline, and confirmation-guarded decision form (`APPROVED`, `REJECTED` with mandatory reason, `ADDITIONAL_INFO_REQUIRED` with mandatory notes, `UNDER_REVIEW`).
- **Admin Console (`/admin/...`):**
  - `Dashboard`: Platform KPIs + Recharts (Claims by Status, Claim Type, Over Time, Approval vs Rejection).
  - `Users`: Search, role filter, create user, activate/deactivate.
  - `Policies`: Create/activate/deactivate policy products and issue policies to customers.
  - `Claims` & `Reviewers`: Search/filter all claims, assign/reassign reviewers, view reviewer workload.
  - `Reports` & `Audit Logs`: Date-range metrics, Pandas CSV export download, and audit log viewer.

### Running the Frontend (VS Code Command Prompt)

```cmd
cd /d c:\Users\vidya\OneDrive\Desktop\ClaimSure\frontend
copy .env.example .env
npm install
npm run dev
```

- **Frontend URL:** http://localhost:5173
- **Backend API URL:** http://127.0.0.1:8000/api/v1 (ensure `BACKEND_CORS_ORIGINS` in the root `.env` includes `http://localhost:5173,http://127.0.0.1:5173`).

### Building Frontend for Production

```cmd
cd /d c:\Users\vidya\OneDrive\Desktop\ClaimSure\frontend
npm run build
```

Deploy the generated `frontend/dist/` folder to Vercel, Netlify, or Cloudflare Pages with `VITE_API_BASE_URL` pointing to your deployed FastAPI `/api/v1` URL, and add your deployed frontend domain to `BACKEND_CORS_ORIGINS` on the backend.

---

## Production Deployment (Without Docker)

1. Provision a managed PostgreSQL database (e.g., Render PostgreSQL, Railway, Supabase, or Neon).
2. Set production environment variables on your host (`ENVIRONMENT=production`, `DEBUG=False`, a strong `SECRET_KEY`, production `DATABASE_URL`, and allowed `BACKEND_CORS_ORIGINS`).
3. Run migrations during release/build:
   ```bash
   alembic upgrade head
   ```
4. Start the FastAPI server with Uvicorn workers:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 2
   ```
5. Verify `/health` returns `{"status": "healthy"}`.
