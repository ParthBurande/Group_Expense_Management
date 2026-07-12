# Group Expense Management

A Streamlit-based group expense management application for tracking shared expenses, scanning receipts, splitting bills at item level, calculating balances, and simplifying settlements between group members.

## Features

- Google OAuth login
- Group creation and member management
- Manual expense entry with equal splitting
- Receipt image upload and OCR using Gemini Vision
- Editable receipt review before saving expenses
- Item-level bill splitting with participant assignment
- Group-wise balance calculation
- Debt simplification and settlement recommendations
- Settlement recording
- Transaction history with expense details, participants, shares, and receipt item allocations
- PostgreSQL-backed persistent storage
- Modular Python architecture with separate UI pages, services, database code, and utilities

## Tech Stack

- Python 3.11+
- Streamlit
- PostgreSQL
- Google OAuth
- Gemini API / Gemini Vision

## Folder Structure

```text
splitwise-streamlit/
|-- app.py
|-- oauth_callback_server.py
|-- pages/
|   |-- dashboard.py
|   |-- groups.py
|   |-- group_details.py
|   |-- add_expense.py
|   |-- receipt_scanner.py
|   |-- settlements.py
|   `-- transaction_history.py
|-- services/
|   |-- auth_service.py
|   |-- group_service.py
|   |-- expense_service.py
|   |-- receipt_service.py
|   |-- settlement_service.py
|   `-- debt_simplification_service.py
|-- database/
|   |-- connection.py
|   |-- models.py
|   `-- initialization.py
|-- utils/
|-- tests/
|-- requirements.txt
|-- .env.example
|-- .gitignore
`-- README.md
```

## Setup

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file from the example file:

```powershell
copy .env.example .env
```

Fill in the required values:

```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/splitwise
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
GOOGLE_REDIRECT_URI=http://localhost:4000/auth/google/callback
STREAMLIT_FRONTEND_URL=http://localhost:5173
OAUTH_CALLBACK_PORT=4000
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash
APP_SECRET_KEY=replace-with-a-random-secret
```

Do not commit `.env` to GitHub.

## Database

The application uses PostgreSQL for persistent storage.

Main entities include:

- Users
- Groups
- Group members
- Expenses
- Expense splits
- Receipt items
- Item participant allocations
- Settlement snapshots

On startup, the app checks and creates required database tables if they are missing. Existing data is not deleted.

## Google OAuth Setup

In Google Cloud Console, add this authorized redirect URI:

```text
http://localhost:4000/auth/google/callback
```

The app uses a small local OAuth callback bridge:

```text
oauth_callback_server.py
```

It receives the Google callback on port `4000` and redirects the browser back to the Streamlit app on port `5173`.

## Running The App

Open two terminals in the project folder.

Terminal 1:

```bash
python oauth_callback_server.py
```

Terminal 2:

```bash
python -m streamlit run app.py
```

Then open:

```text
http://localhost:5173
```

## Running Tests

```bash
python -m pytest
```

## Core Logic

### Expense Splitting

Expenses are stored in integer cents to avoid floating-point precision errors. For equal splits, any remainder cents are distributed predictably across participants.

### Item-Level Splitting

Receipt items can be assigned to one or more participants. Each item is split among the selected participants, and all item-level shares are combined to produce each person's final share in the expense.

### Balance Calculation

For each group member:

```text
net balance = total amount paid - total amount owed
```

Positive balance means the user should receive money. Negative balance means the user owes money.

### Debt Simplification

The app separates users into debtors and creditors, then generates a reduced list of settlement payments while preserving the final net balances.

## Security Notes

- Secrets are loaded from environment variables.
- Google OAuth credentials are not stored in source code.
- Gemini API keys are not stored in source code.
- Database credentials are not stored in source code.
- Group access is checked in the service layer.
- Database operations use parameterized queries.

## GitHub Upload Notes

Upload these files and folders:

```text
app.py
oauth_callback_server.py
requirements.txt
README.md
.env.example
.gitignore
.streamlit/
database/
pages/
services/
tests/
utils/
```

Do not upload:

```text
.env
.oauth_states.json
__pycache__/
.pytest_cache/
*.log
```
