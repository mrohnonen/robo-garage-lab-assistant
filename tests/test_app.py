from pathlib import Path


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Ask the lab" in response.data


def test_documents_page_lists_sections(client):
    response = client.get("/documents")
    assert response.status_code == 200
    assert b"Camera calibration" in response.data


def test_ask_api_returns_answer_with_sources(client):
    response = client.post("/api/ask", json={"question": "Where can I charge the lithium batteries?"})
    data = response.get_json()
    assert response.status_code == 200
    assert data["status"] == "answered"
    assert data["sources"][0]["id"] == "mobile-robots#batteries"


def test_empty_question_is_rejected(client):
    assert client.post("/api/ask", json={"question": "   "}).status_code == 400


def test_too_long_question_is_rejected(client):
    assert client.post("/api/ask", json={"question": "x" * 501}).status_code == 400


def test_feedback_is_saved_safely(client, app):
    response = client.post("/api/feedback", json={
        "question": "=HYPERLINK(\"http://example.com\")", "status": "answered", "mode": "offline", "rating": "helpful",
    })
    assert response.status_code == 200
    saved = (Path(app.instance_path) / "feedback.csv").read_text(encoding="utf-8")
    assert "'=HYPERLINK" in saved  # a spreadsheet would show it as text, not run it


def test_feedback_needs_a_valid_rating(client):
    assert client.post("/api/feedback", json={"rating": "maybe"}).status_code == 400
