// Robo Garage Lab Assistant: browser side.
// Sends questions to the Flask API (/api/ask) and shows the answer with its sources.
// Text from the server is always inserted with textContent, never innerHTML,
// so nothing in a question or a document can run as code in the page.

const form = document.getElementById("ask-form");
const input = document.getElementById("question");
const button = document.getElementById("ask-button");
const result = document.getElementById("result");

const STATUS_LABELS = {
  strong: "Answer from the lab documents · strong match",
  partial: "Answer from the lab documents · partial match, so check the sources",
  not_found: "Not covered by the lab documents",
  refused: "Safety rule",
};

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function statusLabel(data) {
  if (data.status === "answered") return STATUS_LABELS[data.evidence];
  return STATUS_LABELS[data.status];
}

function sourceCard(source) {
  const card = el("li", source.cited ? "source" : "source not-cited");
  const head = el("div", "source-head");
  head.append(el("span", "source-number", `[${source.number}]`), el("span", "source-label", source.label));
  card.append(head);
  card.append(el("div", "source-meta",
    `Version ${source.version} · updated ${source.updated} · match ${source.score.toFixed(2)}`));
  if (!source.quotes.length) {
    card.append(el("p", "source-hint", "The whole section is quoted in the answer above."));
    return card;
  }
  for (const quote of source.quotes) card.append(el("blockquote", "", quote));
  const details = el("details");
  details.append(el("summary", "", "Show the whole section"), el("p", "section-text", source.text));
  card.append(details);
  return card;
}

function feedbackBox(data) {
  const box = el("div", "feedback");
  box.append(el("span", "", "Was this answer correct and useful?"));
  for (const [rating, label] of [["helpful", "Yes"], ["not_helpful", "No"]]) {
    const vote = el("button", "chip", label);
    vote.type = "button";
    vote.addEventListener("click", async () => {
      await fetch("/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: data.question, status: data.status, mode: data.mode, rating }),
      });
      box.replaceChildren(el("span", "thanks", "Thank you. Your vote is saved for the lab staff to review."));
    });
    box.append(vote);
  }
  return box;
}

function render(data) {
  result.replaceChildren();
  result.append(el("div", `status status-${data.status} evidence-${data.evidence}`, statusLabel(data)));
  if (data.safety_notice) result.append(el("div", "safety", data.safety_notice));
  result.append(el("div", "answer", data.text));
  if (data.note) result.append(el("p", "note", data.note));
  if (data.sources.length) {
    result.append(el("h2", "sources-title", data.status === "refused" ? "The rule" : "Sources"));
    const list = el("ol", "sources");
    data.sources.forEach((source) => list.append(sourceCard(source)));
    result.append(list);
  }
  result.append(feedbackBox(data));
  result.hidden = false;
}

async function ask(question) {
  button.disabled = true;
  button.textContent = "Searching…";
  // Clear the old answer first, so every click visibly starts a new search,
  // even when the question (and so the answer) is the same as before.
  result.replaceChildren(el("p", "searching", `Searching the lab documents for: “${question}”`));
  result.hidden = false;
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Something went wrong.");
    render(data);
    result.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    result.replaceChildren(el("div", "status status-error", error.message));
    result.hidden = false;
  } finally {
    button.disabled = false;
    button.textContent = "Ask";
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (question) ask(question);
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

document.querySelectorAll(".chip[data-question]").forEach((chip) => {
  chip.addEventListener("click", () => {
    input.value = chip.dataset.question;
    ask(chip.dataset.question);
  });
});
