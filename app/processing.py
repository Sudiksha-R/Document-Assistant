from __future__ import annotations

import csv
import mimetypes
import os
import re
import shutil
from pathlib import Path

import pandas as pd
from docx import Document
from pypdf import PdfReader

from .config import CHUNK_OVERLAP, CHUNK_SIZE, UPLOAD_DIR

AUDIO_SUFFIXES = {
    ".mp3",
    ".mp4",
    ".mpeg",
    ".mpga",
    ".m4a",
    ".wav",
    ".webm",
    ".ogg",
    ".flac",
    ".aac",
    ".aif",
    ".aiff",
}


def save_upload(filename: str, fileobj) -> Path:
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", filename).strip("._") or "upload"
    target = UPLOAD_DIR / safe_name
    stem = target.stem
    suffix = target.suffix
    counter = 1
    while target.exists():
        target = UPLOAD_DIR / f"{stem}_{counter}{suffix}"
        counter += 1
    with target.open("wb") as out:
        shutil.copyfileobj(fileobj, out)
    return target


def extract_text(path: Path, content_type: str | None = None) -> str:
    suffix = path.suffix.lower()
    guessed_type = content_type or mimetypes.guess_type(path.name)[0] or ""

    if suffix in {".txt", ".md", ".rtf", ".log", ".json", ".xml", ".html", ".srt", ".vtt"}:
        return _read_text(path)
    if suffix == ".csv":
        return _extract_csv(path)
    if suffix in {".xlsx", ".xls"}:
        return _extract_excel(path)
    if suffix == ".docx":
        return _extract_docx(path)
    if suffix == ".pdf":
        return _extract_pdf(path)
    if guessed_type.startswith("image/"):
        return _extract_image(path)
    if guessed_type.startswith("audio/") or suffix in AUDIO_SUFFIXES:
        return _extract_audio(path)
    return _read_text(path)


def chunk_text(text: str) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + CHUNK_SIZE, len(cleaned))
        window = cleaned[start:end]
        if end < len(cleaned):
            sentence_break = max(window.rfind(". "), window.rfind("? "), window.rfind("! "))
            if sentence_break > CHUNK_SIZE * 0.55:
                end = start + sentence_break + 1
                window = cleaned[start:end]
        chunks.append(window.strip())
        if end >= len(cleaned):
            break
        start = max(0, end - CHUNK_OVERLAP)
    return chunks


def _read_text(path: Path) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_bytes().decode("utf-8", errors="ignore")


def _extract_csv(path: Path) -> str:
    with path.open(newline="", encoding="utf-8", errors="ignore") as f:
        sample = f.read(2048)
        f.seek(0)
        dialect = csv.Sniffer().sniff(sample) if sample else csv.excel
        rows = csv.reader(f, dialect)
        return "\n".join(" | ".join(cell.strip() for cell in row) for row in rows)


def _extract_excel(path: Path) -> str:
    workbook = pd.read_excel(path, sheet_name=None, dtype=str).items()
    sections = []
    for sheet, frame in workbook:
        frame = frame.fillna("")
        rows = frame.to_csv(index=False)
        sections.append(f"Sheet: {sheet}\n{rows}")
    return "\n\n".join(sections)


def _extract_docx(path: Path) -> str:
    doc = Document(path)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    table_rows = []
    for table in doc.tables:
        for row in table.rows:
            table_rows.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(paragraphs + table_rows)


def _extract_pdf(path: Path) -> str:
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _extract_image(path: Path) -> str:
    try:
        from PIL import Image
        import pytesseract

        return pytesseract.image_to_string(Image.open(path))
    except Exception as exc:
        raise ValueError(
            "Image OCR requires Tesseract installed locally. Install Tesseract, then upload PNG/JPG images with readable text."
        ) from exc


def _extract_audio(path: Path) -> str:
    transcript = _transcribe_with_faster_whisper(path)
    if transcript:
        return transcript

    transcript = _transcribe_with_openai(path)
    if transcript:
        return transcript

    raise ValueError(
        "Audio transcription requires either faster-whisper installed locally or OPENAI_API_KEY configured."
    )


def _transcribe_with_faster_whisper(path: Path) -> str | None:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None

    model_name = os.getenv("WHISPER_MODEL", "tiny")
    device = os.getenv("WHISPER_DEVICE", "auto")
    compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
    model = WhisperModel(model_name, device=device, compute_type=compute_type)
    segments, _ = model.transcribe(str(path), vad_filter=True)
    text = " ".join(segment.text.strip() for segment in segments if segment.text.strip())
    return text.strip() or None


def _transcribe_with_openai(path: Path) -> str | None:
    if not os.getenv("OPENAI_API_KEY"):
        return None

    from openai import OpenAI

    client = OpenAI()
    model = os.getenv("OPENAI_TRANSCRIPTION_MODEL", "whisper-1")
    with path.open("rb") as audio_file:
        transcript = client.audio.transcriptions.create(model=model, file=audio_file)
    return (getattr(transcript, "text", None) or "").strip() or None
