import os

import httpx
from openai import OpenAI


SYSTEM_PROMPT = """You answer questions using only the supplied document excerpts.
If the excerpts do not contain enough information, say what is missing.
Be concise, cite filenames inline, and synthesize across documents when useful."""


def answer_question(question: str, contexts: list[dict]) -> tuple[str, str]:
    if not contexts:
        return (
            "I do not have any uploaded document content to search yet. Upload a document first, then ask again.",
            "none",
        )

    if os.getenv("OPENAI_API_KEY"):
        return _answer_openai(question, contexts), "openai"

    if os.getenv("OLLAMA_BASE_URL"):
        try:
            return _answer_ollama(question, contexts), "ollama"
        except Exception:
            pass

    return _answer_extractive(question, contexts), "extractive-fallback"


def _context_block(contexts: list[dict]) -> str:
    return "\n\n".join(
        f"[{idx}] Source: {item['filename']} (score {item['score']})\n{item['text']}"
        for idx, item in enumerate(contexts, start=1)
    )


def _answer_openai(question: str, contexts: list[dict]) -> str:
    client = OpenAI()
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Question: {question}\n\nDocument excerpts:\n{_context_block(contexts)}",
            },
        ],
        temperature=0.2,
    )
    return response.choices[0].message.content or ""


def _answer_ollama(question: str, contexts: list[dict]) -> str:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    model = os.getenv("OLLAMA_MODEL", "llama3.1")
    response = httpx.post(
        f"{base_url.rstrip('/')}/api/chat",
        json={
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nDocument excerpts:\n{_context_block(contexts)}",
                },
            ],
        },
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


def _answer_extractive(question: str, contexts: list[dict]) -> str:
    filenames = []
    lines = []
    for item in contexts[:4]:
        if item["filename"] not in filenames:
            filenames.append(item["filename"])
        excerpt = item["text"][:420].strip()
        lines.append(f"- {excerpt} ({item['filename']})")

    source_text = ", ".join(filenames)
    return (
        f"Based on the most relevant uploaded excerpts from {source_text}, here is the document-grounded answer:\n"
        + "\n".join(lines)
        + "\n\nSet OPENAI_API_KEY or OLLAMA_BASE_URL to enable full LLM synthesis; this fallback keeps the MVP testable offline."
    )
