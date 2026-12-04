# Robo Garage Lab Assistant

**Ask the lab. Get the source.** A small Flask app that answers questions about lab equipment and safety from the lab's own documents, and shows exactly which sections each answer comes from.

Built for the Metropolia AI project coding assignment by Maria Rohnonen.

**Live demo: https://robo-garage-lab-assistant.onrender.com** (a free server, so the first load after a pause is slow while it wakes up)

![Answer with its source and a safety notice](screenshots/01_answer_with_sources.png)

> The lab documents in `lab_docs/` are **examples I wrote for this demo**. They are not official Metropolia, manufacturer or safety instructions.

## The problem

Metropolia's Robo Garage at the Myyrmäki campus is shared by students, staff and company partners. In a robotics lab like this, the instructions for industrial robots, cobots, mobile robots, cameras and electronics are spread across manuals and lab rules. People end up asking the lab staff the same questions again and again, or they guess.

A general chatbot is not a good answer here. It can sound sure and still be wrong, and in a robot lab a wrong answer can hurt someone.

## What the app does

- **Answers from the lab's own documents only.** Each answer cites the section it is based on, with the document version and the date it was last updated.
- **Says "not found" instead of guessing** when the documents don't cover a question, and sends the user to the lab staff.
- **Shows how strong the evidence is**: a strong match, or a partial match that the user should check.
- **Puts safety first.** Questions on safety-critical topics (entering the robot cell, batteries, lasers and so on) get a reminder to follow the whole instruction and confirm with the staff. Questions about bypassing or disabling safety devices are refused, and the app shows the rule instead.
- **Collects feedback.** A "Was this answer correct and useful?" vote is saved, so the lab staff can see which questions the documents answer badly.
- **Works with or without a language model.** With an API key, a language model writes a short answer from the retrieved sections and cites them like `[1]`. Without a key, the app quotes the matching section directly.

These rules come from my doctoral research on how professionals check AI output and decide how far to trust it: people trust AI appropriately when they can see where an answer comes from, how certain it is, and when it doesn't know.

## Design

The look follows Metropolia's public visual guidelines and the pastel style of metropolia.fi: pastel orange, yellow and pink backgrounds with dark text, and Metropolia Orange (#FF5000) as an accent for the menu and the marks. Headlines use Space Grotesk in capitals and body text uses Inter, the free Google fonts that the guidelines name as substitutes for the brand fonts. The font files are in `static/fonts` under the SIL Open Font License. The Metropolia logo is not used: the guidelines allow only the original logo files, and this is not an official Metropolia service.

## How it works

```mermaid
flowchart LR
    Q[Question] --> S{Asks to defeat a<br/>safety device?}
    S -- yes --> R[Refuse and show the rule]
    S -- no --> T[Search the lab documents<br/>TF-IDF on words + letters]
    T --> M{Good enough<br/>match?}
    M -- no --> N[Not found: ask the lab staff]
    M -- yes --> L{API key set?}
    L -- yes --> G[Language model writes an answer<br/>from the sections, with citations]
    L -- no --> O[Quote the best section in full]
    G --> A[Answer + sources + safety notice + feedback]
    O --> A
```

- `assistant/documents.py` splits each Markdown document into sections at the `##` headings.
- `assistant/retrieval.py` scores every section against the question. It combines two TF-IDF models: stemmed words and word pairs (so "leave" matches "leaving"), and 3–5 letter pieces (for other word forms and typos).
- `assistant/safety.py` holds the safety rules: plain keyword rules that are easy to read and test.
- `assistant/answer.py` decides between "answered", "not found" and "refused", and builds the answer.
- `assistant/llm.py` calls any OpenAI-compatible chat API, if a key is set.
- `app.py` is the Flask web service: the pages, a JSON API and the feedback store.
- `static/app.js` is the browser side. It inserts all server text with `textContent`, never `innerHTML`, so nothing in a question or document can run as code.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app app run --debug
```

Then open http://127.0.0.1:5000.

**Optional: answers written by a language model.** Set an API key before you start the app:

```bash
export OPENAI_API_KEY=your-key
export LLM_MODEL=gpt-4o-mini                      # any chat model your provider offers
export OPENAI_BASE_URL=http://localhost:11434/v1  # optional: another OpenAI-compatible server, e.g. Ollama
flask --app app run
```

If the model can't be reached, the app falls back to quoting the documents and says so.

**The API** can also be used without the web page:

```bash
curl -X POST http://127.0.0.1:5000/api/ask \
     -H "Content-Type: application/json" \
     -d '{"question": "Where can I charge the lithium batteries?"}'
```

The response has the status, the answer text, the evidence level, the safety notice and the sources with their versions and match scores.

## Put it online

The repository is ready for [Render](https://render.com)'s free web service. On render.com, sign in with GitHub, choose **New → Blueprint** and pick this repository: `render.yaml` installs the requirements and starts the app with the production server Gunicorn (`gunicorn app:app`). A free service sleeps after 15 minutes without visitors, so the first page load after a pause is slow while it wakes up.

Set `OPENAI_API_KEY` in the service's environment settings only if you accept that every visitor's question uses your key; never commit a key to the repository.

## Evaluation

`eval/questions.csv` has 36 test questions: 30 that the documents answer, each with the section that should answer it, and 6 that they don't cover. `python evaluate.py --scan` gives:

| Measure | Result |
| --- | --- |
| Right section ranked first | 27 / 30 (90 %) |
| Right section in the top 3 | 30 / 30 (100 %) |
| Covered questions answered | 30 / 30 (100 %) |
| Not-covered questions answered "not found" | 5 / 6 (83 %) |

The threshold for "not found" (`MIN_SCORE`) trades these two goals against each other:

| MIN_SCORE | Covered questions answered | Not-covered questions refused |
| --- | --- | --- |
| 0.10 | 30 / 30 | 4 / 6 |
| 0.12 | 30 / 30 | 4 / 6 |
| **0.14 (used)** | **30 / 30** | **5 / 6** |
| 0.16 | 28 / 30 | 5 / 6 |
| 0.18 | 25 / 30 | 5 / 6 |
| 0.20 | 23 / 30 | 6 / 6 |

The one miss shows the limit of word matching: "When is the deadline for registering my thesis topic?" matches "ros2 topic list" in the mobile robot instructions. The app marks it as only a partial match, so the user can see that the source doesn't fit.

This is a small set that I wrote myself, and the threshold was chosen on it, so the numbers are optimistic. The next step would be real questions from students, collected with the feedback button, and answers checked by the lab staff.

## Tests

```bash
pytest
```

17 tests cover splitting the documents, finding the right section, "not found", the safety refusal and notice, the language-model path (with a fake model, so no network is needed), the API's input checks and the feedback store.

## Screenshots

| | |
| --- | --- |
| ![Answer with source](screenshots/01_answer_with_sources.png) | ![Camera calibration](screenshots/02_camera_calibration.png) |
| Safety-critical answer, quoted in full with its source | Strong match with the document version and date |
| ![Not in the documents](screenshots/03_not_in_the_documents.png) | ![Safety rule](screenshots/04_safety_rule.png) |
| No guessing when the documents don't cover the question | A request to bypass a safety device is refused |

![Lab documents page](screenshots/05_lab_documents.png)

The screenshots show offline mode. To retake them: `python tools/take_screenshots.py` (needs Playwright).

## Limitations and next steps

- **Example documents only.** A real version needs the lab's actual instructions, kept up to date by the lab staff, and a review of every safety section.
- **Word-based search.** TF-IDF misses synonyms ("teammates" and "people"). Embedding-based search would find meaning, and the evaluation set would show whether it really helps.
- **English only.** Many users would also ask in Finnish.
- **No login.** Feedback is anonymous, and a real service would need Metropolia sign-in and access rules.
- **Possible extensions:** link answers to the booking calendar and to induction records, so the assistant knows whether the user has been introduced to a device.

## How I built it

I built this app with an AI coding assistant, as the assignment allows. The design choices (show the sources, say "not found", refuse to help defeat safety devices, measure the results) come from my research on human–AI collaboration and trust.

## Project structure

```
app.py                  Flask app: pages, JSON API, feedback
assistant/
  documents.py          load the Markdown documents and split them into sections
  retrieval.py          TF-IDF search (words + letters)
  safety.py             safety rules
  answer.py             build the answer: answered / not found / refused
  llm.py                optional OpenAI-compatible language model
lab_docs/               six example lab documents
templates/, static/     HTML, CSS and JavaScript
static/fonts/           Inter and Space Grotesk (SIL Open Font License)
tests/                  pytest tests
eval/questions.csv      evaluation questions
evaluate.py             evaluation and threshold scan
tools/                  screenshot script
render.yaml             settings for the free online demo on Render
screenshots/            screenshots for this README
```
