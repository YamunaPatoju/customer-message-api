
import json
from datetime import datetime, timezone
from typing import Protocol, Optional

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field, field_validator


app = FastAPI(title="Customer Message API")


# -----------------------------
# Request and response models
# -----------------------------

class MessageCreate(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr
    message: str = Field(min_length=10, max_length=1000)

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value):
        if isinstance(value, str):
            value = value.strip()
        return value


class MessageResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    message: str
    category: str
    priority: str
    summary: str
    created_at: datetime


# -----------------------------
# Classifier Protocol
# -----------------------------

class Classifier(Protocol):

    def classify(self, message: str) -> dict:
        ...


# -----------------------------
# Local Classifier
# -----------------------------

class LocalClassifier:

    def classify(self, message: str) -> dict:
        text = message.lower()

        high_priority_words = [
            "urgent", "asap", "down", "crash", "twice"
        ]

        if any(word in text for word in high_priority_words):
            priority = "HIGH"
        else:
            priority = "NORMAL"

        billing_words = [
            "invoice", "payment", "refund", "billing",
            "charged", "gst", "receipt"
        ]

        sales_words = [
            "quote", "price", "pricing", "hire",
            "budget", "portfolio", "purchase"
        ]

        if any(word in text for word in billing_words):
            category = "BILLING"

        elif any(word in text for word in sales_words):
            category = "SALES"

        else:
            category = "SUPPORT"

        return {
            "category": category,
            "priority": priority,
            "summary": message[:80]
        }


# -----------------------------
# LLM Prompt Builder
# -----------------------------

def build_prompt(message: str) -> str:
    return f"""
Classify the customer message.

Choose category: SALES, SUPPORT, BILLING.
Choose priority: HIGH or NORMAL.

Return only valid JSON with:
category, priority and summary.

Customer message: {message}

Expected JSON:
{{
    "category": "SUPPORT",
    "priority": "NORMAL",
    "summary": "Short summary"
}}
"""


# -----------------------------
# LLM Response Parser
# -----------------------------

def parse_llm_response(text: str) -> dict:

    data = json.loads(text)

    if not isinstance(data, dict):
        raise ValueError("Response must be a JSON object")

    category = data.get("category")
    priority = data.get("priority")
    summary = data.get("summary")

    if category not in ["SALES", "SUPPORT", "BILLING"]:
        raise ValueError("Invalid category")

    if priority not in ["HIGH", "NORMAL"]:
        raise ValueError("Invalid priority")

    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("Invalid summary")

    return {
        "category": category,
        "priority": priority,
        "summary": summary[:80]
    }


# -----------------------------
# Simulated LLM Classifier
# -----------------------------

class LlmClassifier:

    def __init__(
        self,
        simulate_timeout=False,
        response_text=None
    ):
        self.simulate_timeout = simulate_timeout
        self.response_text = response_text

    def classify(self, message: str) -> dict:

        prompt = build_prompt(message)

        if self.simulate_timeout:
            raise TimeoutError("LLM request timed out")

        # Simulated LLM JSON response
        if self.response_text is not None:
            response = self.response_text
        else:
            local_result = LocalClassifier().classify(message)
            response = json.dumps(local_result)

        return parse_llm_response(response)


# -----------------------------
# Classifier Service
# -----------------------------

class ClassifierService:

    def __init__(self, llm, local):
        self.llm = llm
        self.local = local

    def classify(self, message: str) -> dict:

        try:
            return self.llm.classify(message)

        except Exception:
            print("LLM failed. Using LocalClassifier.")
            return self.local.classify(message)


# -----------------------------
# Initialize Classifiers
# -----------------------------

local_classifier = LocalClassifier()

llm_classifier = LlmClassifier(
    simulate_timeout=False
)

classifier_service = ClassifierService(
    llm_classifier,
    local_classifier
)


# -----------------------------
# Temporary Storage
# -----------------------------

messages = []
next_id = 1


# -----------------------------
# POST Endpoint
# -----------------------------

@app.post(
    "/messages",
    response_model=MessageResponse,
    status_code=201
)
def create_message(data: MessageCreate):

    global next_id

    result = classifier_service.classify(data.message)

    new_message = {
        "id": next_id,
        "name": data.name,
        "email": data.email,
        "message": data.message,
        "category": result["category"],
        "priority": result["priority"],
        "summary": result["summary"],
        "created_at": datetime.now(timezone.utc)
    }

    messages.append(new_message)
    next_id += 1

    return new_message


# -----------------------------
# GET All Messages
# -----------------------------

@app.get("/messages", response_model=list[MessageResponse])
def get_messages(
    category: Optional[str] = Query(
        None,
        pattern=r"(?i)^(SALES|SUPPORT|BILLING)$"
    ),
    priority: Optional[str] = Query(
        None,
        pattern=r"(?i)^(HIGH|NORMAL)$"
    ),
    limit: int = Query(10, ge=1),
    offset: int = Query(0, ge=0)
):

    result = messages

    if category:
        result = [
            m for m in result
            if m["category"] == category.upper()
        ]

    if priority:
        result = [
            m for m in result
            if m["priority"] == priority.upper()
        ]

    return result[offset:offset + limit]


# -----------------------------
# GET Message By ID
# -----------------------------

@app.get("/messages/{message_id}", response_model=MessageResponse)
def get_message(message_id: int):

    for message in messages:
        if message["id"] == message_id:
            return message

    raise HTTPException(
        status_code=404,
        detail="Message not found"
    )
