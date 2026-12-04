"""Robo Garage Lab Assistant: a Flask demo for Metropolia's AI project.

Students ask questions about lab equipment and safety. The app answers from the
lab's own documents and shows the exact sections it used, so people can check
the answer before they act.

Run it:
    flask --app app run --debug
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from assistant.answer import Assistant
from assistant.documents import load_documents
from assistant.llm import client_from_env
from assistant.retrieval import Retriever

MAX_QUESTION_LENGTH = 500
EXAMPLE_QUESTIONS = [
    "How do I enter the robot cell to fix the gripper?",
    "How do I calibrate the camera?",
    "Where can I charge the lithium batteries?",
    "Can I connect a 5 V sensor to the ESP32?",
]


def _safe_cell(value: object) -> str:
    """Stop spreadsheet programs from running text that starts like a formula."""
    text = str(value)[:MAX_QUESTION_LENGTH]
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


def create_app(llm: object = "env", instance_path: str | None = None) -> Flask:
    """Build the app. llm="env" reads OPENAI_API_KEY; llm=None forces offline mode (used in tests)."""
    app = Flask(__name__, instance_path=instance_path)
    documents = load_documents(Path(app.root_path) / "lab_docs")
    sections = [section for doc in documents for section in doc.sections]
    assistant = Assistant(Retriever(sections), llm=client_from_env() if llm == "env" else llm)

    @app.context_processor
    def mode_info():
        return {"mode": assistant.mode, "model": getattr(assistant.llm, "model", "")}

    @app.get("/")
    def index():
        return render_template("index.html", examples=EXAMPLE_QUESTIONS)

    @app.get("/documents")
    def documents_page():
        return render_template("documents.html", documents=documents)

    @app.post("/api/ask")
    def ask():
        data = request.get_json(silent=True) or {}
        question = str(data.get("question", "")).strip()
        if not question:
            return jsonify(error="Please type a question."), 400
        if len(question) > MAX_QUESTION_LENGTH:
            return jsonify(error=f"Please keep the question under {MAX_QUESTION_LENGTH} characters."), 400
        return jsonify(assistant.ask(question).to_dict())

    @app.post("/api/feedback")
    def feedback():
        """Save 'was this answer useful?' votes so lab staff can find gaps in the documents."""
        data = request.get_json(silent=True) or {}
        if data.get("rating") not in ("helpful", "not_helpful"):
            return jsonify(error="Rating must be 'helpful' or 'not_helpful'."), 400
        folder = Path(app.instance_path)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "feedback.csv"
        is_new = not path.exists()
        with path.open("a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            if is_new:
                writer.writerow(["time_utc", "question", "status", "mode", "rating"])
            writer.writerow([
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                _safe_cell(data.get("question", "")),
                _safe_cell(data.get("status", "")),
                _safe_cell(data.get("mode", "")),
                data["rating"],
            ])
        return jsonify(ok=True)

    @app.get("/health")
    def health():
        return jsonify(status="ok", sections=len(sections), mode=assistant.mode)

    return app


app = create_app()
