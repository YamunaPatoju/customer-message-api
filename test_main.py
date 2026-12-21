
import pytest
from fastapi.testclient import TestClient

from main import (
    app,
    parse_llm_response,
    LlmClassifier,
    LocalClassifier,
    ClassifierService
)

client = TestClient(app)


# 1. Test valid message
def test_valid_message():
    response = client.post("/messages", json={
        "name": "Test User",
        "email": "test@example.com",
        "message": "I need a quote for a website"
    })

    assert response.status_code == 201
    assert response.json()["category"] == "SALES"


# 2. Test invalid email
def test_invalid_email():
    response = client.post("/messages", json={
        "name": "Test User",
        "email": "wrong-email",
        "message": "I need help with my account"
    })

    assert response.status_code == 422


# 3. Test message not found
def test_message_not_found():
    response = client.get("/messages/99999")

    assert response.status_code == 404


# 4. Test LLM fallback
def test_llm_fallback():
    llm = LlmClassifier(simulate_timeout=True)
    local = LocalClassifier()
    service = ClassifierService(llm, local)

    result = service.classify("Urgent payment refund")

    assert result["category"] == "BILLING"
    assert result["priority"] == "HIGH"


# 5. Test broken LLM JSON
def test_broken_llm_json():
    with pytest.raises(Exception):
        parse_llm_response("This is not JSON")


# 6. Test invalid LLM category
def test_invalid_llm_category():
    with pytest.raises(ValueError):
        parse_llm_response(
            '{"category":"UNKNOWN","priority":"HIGH","summary":"Test"}'
        )


# 7. Test whitespace-only name
def test_whitespace_name():
    response = client.post("/messages", json={
        "name": "   ",
        "email": "test@example.com",
        "message": "I need help with my account"
    })

    assert response.status_code == 422


# 8. Test invalid category filter
def test_invalid_category_filter():
    response = client.get("/messages?category=UNKNOWN")

    assert response.status_code == 422


# 9. Test category, priority and pagination filters
def test_filter_messages():
    response = client.post("/messages", json={
        "name": "Billing User",
        "email": "billing@example.com",
        "message": "Urgent payment refund required"
    })

    assert response.status_code == 201

    message_id = response.json()["id"]

    filtered = client.get(
        "/messages?category=BILLING&priority=HIGH&limit=1&offset=0"
    )

    assert filtered.status_code == 200
    assert any(
        message["id"] == message_id
        for message in filtered.json()
    )
