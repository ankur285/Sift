"""Ask: answer questions about the feedback, grounded in retrieved units. No citation, no answer."""

import re

import anthropic
import numpy as np

from sift.llm import call_json

NO_ANSWER = "I couldn't find enough evidence in the reviews to answer that."

SYSTEM_PROMPT = """You answer a product team's questions using ONLY the customer feedback excerpts provided.

Rules:
- Every claim must cite the excerpts that support it, inline, like [3] or [3][7].
- Only cite excerpt numbers that appear in the list.
- If the excerpts don't answer the question, set answerable to false and leave the answer empty.
- Be concise: 2-5 sentences or a short bullet list. Mention rough proportions when useful ("most", "a few").
- Don't speculate beyond what customers said."""

SCHEMA = {
    "type": "object",
    "properties": {
        "answerable": {"type": "boolean"},
        "answer": {"type": "string"},
    },
    "required": ["answerable", "answer"],
    "additionalProperties": False,
}

CITATION_PATTERN = re.compile(r"\[(\d+)\]")


def retrieve(query_vector: np.ndarray, embeddings: np.ndarray, units: list[dict], top_k: int) -> list[dict]:
    """Cosine similarity (vectors are pre-normalized, so a dot product is enough)."""
    scores = embeddings @ query_vector
    top = np.argsort(-scores)[:top_k]
    return [units[i] for i in top]


def format_excerpts(excerpts: list[dict]) -> str:
    return "\n".join(
        f"[{n}] ({u['date']}, {u['rating']}/5, {u['type']}) \"{u['quote']}\""
        for n, u in enumerate(excerpts, start=1)
    )


def resolve_citations(payload: dict, excerpts: list[dict]) -> dict:
    """Enforce the citation rule in code, not just in the prompt.

    Keeps only citation numbers that point at a real excerpt. If nothing valid is cited,
    the answer is replaced with NO_ANSWER.
    """
    if not payload.get("answerable") or not payload.get("answer", "").strip():
        return {"answer": NO_ANSWER, "citations": []}

    cited = sorted({int(n) for n in CITATION_PATTERN.findall(payload["answer"])})
    valid = [n for n in cited if 1 <= n <= len(excerpts)]
    if not valid:
        return {"answer": NO_ANSWER, "citations": []}
    return {"answer": payload["answer"].strip(), "citations": [(n, excerpts[n - 1]) for n in valid]}


def answer_question(client: anthropic.Anthropic, question: str, excerpts: list[dict], *, model: str) -> dict:
    payload = call_json(
        client,
        model=model,
        system=SYSTEM_PROMPT,
        user=f"<excerpts>\n{format_excerpts(excerpts)}\n</excerpts>\n\nQuestion: {question}",
        schema=SCHEMA,
        effort="medium",
        max_tokens=8000,
    )
    return resolve_citations(payload, excerpts)


def questions_left(asked: int, limit: int) -> int | None:
    """Questions this session may still ask. None means no cap (limit <= 0)."""
    if limit <= 0:
        return None
    return max(limit - asked, 0)


def needs_new_answer(question: str, last_question: str | None, left: int | None) -> bool:
    """Call Claude only for a new, non-empty question while quota remains.

    Streamlit reruns the script on every interaction and the text box keeps its value,
    so without the last-question check a filter change would re-ask (and re-bill) the same question.
    """
    return bool(question) and question != last_question and left != 0
