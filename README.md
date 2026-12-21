# Customer Message API

A Python FastAPI application that receives customer messages, classifies them into categories, assigns priority, and stores them in memory.

## Features

- Create customer messages
- Validate name, email and message length
- Classify messages into SALES, SUPPORT and BILLING
- Assign HIGH or NORMAL priority
- Generate an 80-character summary
- Filter messages by category and priority
- Retrieve messages by ID
- LLM classifier simulation with local fallback
- Validate LLM responses and handle invalid JSON
- Automated tests using pytest

## Technologies

- Python
- FastAPI
- Pydantic
- Uvicorn
- Pytest
- HTTPX
- Email-validator

## Installation

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install fastapi uvicorn pytest httpx email-validator
```

## Run the Application

```bash
python -m uvicorn main:app --reload
```

Open Swagger documentation:

http://127.0.0.1:8000/docs

## Run Tests

```bash
python -m pytest -v
```

**Test Result:** 9 tests passed successfully.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/messages` | Create and classify a customer message |
| GET | `/messages` | List messages with optional filters and pagination |
| GET | `/messages/{id}` | Retrieve a message by ID |

### Supported Filters

- `category`: SALES, SUPPORT or BILLING
- `priority`: HIGH or NORMAL
- `limit`: Maximum number of results (default: 10)
- `offset`: Number of results to skip (default: 0)

## Classification Results – Assessment Test Messages

The following are the results produced by the keyword-based classifier for the six assessment messages.

| No. | Customer Message | Category | Priority |
|---|---|---|---|
| 1 | Can you tell me how much a landing page would cost? | SALES | NORMAL |
| 2 | The login page gives error 500 since yesterday | SUPPORT | NORMAL |
| 3 | Invoice 1042 has the wrong amount, please correct it | BILLING | NORMAL |
| 4 | We need a new website for our clinic, what is your timeline and price? | SALES | NORMAL |
| 5 | Our site is very slow and the pages keep timing out | SUPPORT | NORMAL |
| 6 | I paid yesterday but my account still shows an overdue payment | BILLING | NORMAL |

### Classification Rules

**Category:**
- SALES: Identifies pricing, quotes, budgets, hiring and purchase-related messages.
- SUPPORT: Identifies technical problems, errors and website issues.
- BILLING: Identifies invoices, payments, refunds and billing-related issues.

**Priority:**
A message is classified as HIGH if it contains any of these keywords:

`urgent`, `asap`, `down`, `crash`, `twice`

The matching is case-insensitive. All other messages receive NORMAL priority.

## Architecture

The application uses a Python Classifier Protocol to keep the classification logic independent of the API.

- **Classifier Protocol:** Defines the common classifier interface.
- **LocalClassifier:** Performs keyword-based classification.
- **build_prompt():** Creates the prompt format for a future LLM integration.
- **parse_llm_response():** Validates JSON responses and checks allowed category and priority values.
- **LlmClassifier:** Simulates an LLM service timeout without calling a real model.
- **ClassifierService:** Tries LLM classification first and falls back to LocalClassifier if the LLM fails.

This design allows a real LLM service to be integrated later without