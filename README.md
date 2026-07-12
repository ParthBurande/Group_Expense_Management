# Splitwise Streamlit

A Python + Streamlit rebuild of the original React/Vite + Node/Express Splitwise OCR app. It keeps the original PostgreSQL schema and cents-based money logic while moving the interface and service layer into Python modules.

## Features

- Google OAuth login with user records stored in the existing `users` table.
- Group creation, member lookup by email, group member authorization, and group details.
- Manual equal-split expense creation.
- Gemini Vision receipt OCR with editable receipt review before saving.
- Item-level receipt splitting by assigning each item to one or more members.
- Balance calculation using the original `paid - owed` model.
- Debt simplification with creditor/debtor matching.
- Pending settlement recommendations and settlement recording.
- Transaction history, detail view, receipt item allocations, settlement snapshots, and delete support.
- Pytest coverage for money splitting, validation, receipt parsing, and debt simplification.

## Technology Stack

- Python 3.11+
- Streamlit
- PostgreSQL
- SQLAlchemy with `psycopg`
- Google OAuth via Authlib
- Gemini API via `google-genai`
- Pandas for tabular displays
- Pytest

## Folder Structure

```text
splitwise-streamlit/
|-- app.py
|-- pages/
|-- services/
|-- database/
|-- utils/
|-- tests/
|-- requirements.txt
|-- .env.example
|-- .gitignore
`-- README.md
```

## Setup

Create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows activation:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in real values. Do not commit `.env`.

If you already have the original Node backend configured, you can copy `../backend/.env` into this folder and add:

```env
GOOGLE_REDIRECT_URI=http://localhost:4000/auth/google/callback
STREAMLIT_FRONTEND_URL=http://localhost:5173
OAUTH_CALLBACK_PORT=4000
APP_SECRET_KEY=replace-with-a-random-local-secret
ALLOW_DEV_LOGIN=true
```

## PostgreSQL

This app is designed to reuse the original database safely. It uses the same tables: `users`, `groups`, `group_members`, `expenses`, `expense_splits`, `expense_items`, `expense_item_participants`, `receipts`, and `receipt_items`.

Set:

```env
DATABASE_URL=postgresql+psycopg://postgres:password@localhost:5432/splitwise
```

On startup, `database.initialization.initialize_database()` creates missing compatible tables/extensions only. It does not drop existing data.

## Google OAuth

Create OAuth credentials in Google Cloud Console and add the redirect URI used by Streamlit. This matches the original backend callback URL:

```env
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
GOOGLE_REDIRECT_URI=http://localhost:4000/auth/google/callback
```

The OAuth callback is handled in `app.py` from Streamlit query parameters, then `services/auth_service.py` upserts the user into PostgreSQL using the same `google_id`, `email`, `name`, and `avatar_url` behavior as the original app.

Because Google already trusts the original backend-style URL, `oauth_callback_server.py` listens at `http://localhost:4000/auth/google/callback` and redirects the browser back to Streamlit at `http://localhost:5173` with the OAuth query parameters intact. This avoids loading Streamlit from a nested callback path.

For local demos only, you may set `ALLOW_DEV_LOGIN=true` to enable a clearly labeled local login expander.

## Gemini OCR

Set:

```env
GEMINI_API_KEY=...
GEMINI_MODEL=gemini-2.5-flash
```

The receipt scanner accepts JPEG, PNG, and WebP images, sends them to Gemini, parses JSON, normalizes rupee values to cents, and lets the user edit every item before saving. OCR output is not saved automatically.

## Run

Terminal 1, start the OAuth callback bridge:

```bash
python oauth_callback_server.py
```

Terminal 2, start the Streamlit app:

```bash
streamlit run app.py
```

On Windows, if `streamlit` is not on your `PATH`, use:

```bash
python -m streamlit run app.py
```

The included `.streamlit/config.toml` runs Streamlit on `http://localhost:5173`, matching the original frontend port. The callback bridge runs on `http://localhost:4000`, matching the original backend OAuth callback port.

## Test

```bash
pytest
```

## Architecture Decisions

- The app is intentionally modular. Streamlit pages own UI only; services own business logic and database behavior.
- Money is stored and calculated as integer cents to avoid floating-point errors.
- The original debt simplification algorithm was translated directly: sort debtors and creditors by amount, then greedily match payments.
- The original receipt flow is preserved conceptually: OCR extracts structured items, users review the result, then item participant assignments generate expense splits.
- Authorization is checked in service functions with `require_group_member`, not only in the UI.
- Database initialization is non-destructive, unlike the original full schema script that drops tables.

## Differences From The Original Version

- React, Vite, Node.js, Express, Passport, and browser cookies are replaced by Streamlit, Python services, Authlib, and `st.session_state`.
- Streamlit reruns are handled with forms, session state, and explicit save buttons to avoid duplicate inserts.
- Settlement history is represented as settlement payment transactions using the existing expense tables, because the original schema does not have a dedicated settlements table.
- The original backend had a local EasyOCR fallback. This Streamlit version focuses on Gemini Vision; failed OCR is shown as a recoverable UI error.
