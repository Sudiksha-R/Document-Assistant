# Intelligent Document Assistant MVP

A local, single-user document assistant that lets users upload files, persist the processed content, and ask document-grounded questions across everything they have uploaded.

The core flow is:

```text
upload file -> extract text -> chunk text -> create embeddings -> store in SQLite
ask question -> embed question -> retrieve relevant chunks -> generate answer with sources
```

## Features

- Upload TXT, CSV, XLSX, DOCX, PDF, transcript/text files, OCR-readable images, and transcribable audio.
- Persist uploaded documents, chunks, and embeddings in SQLite.
- Search semantically across all previously uploaded documents.
- Ask independent questions in a simple chat-style UI.
- Generate answers with OpenAI, Ollama, or an offline extractive fallback.
- View retrieved source documents for each answer.

## Tech Stack

- **Backend:** FastAPI
- **Frontend:** static HTML, CSS, and JavaScript served by FastAPI
- **Database:** SQLite
- **Embeddings:** SentenceTransformers `all-MiniLM-L6-v2`
- **LLM options:** OpenAI, Ollama, or offline extractive fallback
- **File processing:** pandas, openpyxl, python-docx, pypdf, pytesseract, faster-whisper

## Quick Start: One Command

These steps run the app without any API key. In this mode, the app still uploads documents, persists them, performs semantic search, and returns a basic document-grounded fallback answer.

Prerequisites:

- Python 3.9+
- Bash-compatible shell, such as macOS Terminal, Linux shell, or WSL on Windows

```bash
git clone <your-repo-url>
cd <your-repo-folder>
./run.sh
```

Open:

```text
http://127.0.0.1:8000
```

The script creates `.venv`, installs dependencies, creates local data folders, and starts FastAPI.

## Run Modes

```bash
./run.sh offline   # default, no API key needed
./run.sh openai    # requires OPENAI_API_KEY
./run.sh ollama    # uses local Ollama and pulls llama3.2:1b if needed
./run.sh audio     # installs optional faster-whisper audio dependencies, then runs offline mode
```

Examples:

```bash
OPENAI_API_KEY="your-key" ./run.sh openai
./run.sh ollama
PORT=8001 ./run.sh offline
```

## Manual Setup

If you prefer to run the setup manually:

```bash
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

The first upload may take a minute because the embedding model downloads locally.

## Test The Demo

Sample files are included in `sample_docs/`.

1. Start the app.
2. Upload `sample_docs/therapy_tips.txt`.
3. Upload `sample_docs/school_guide.csv`.
4. Ask: `What's a good therapy for anxiety?`
5. Ask: `What accommodations can we request?`
6. Upload `sample_docs/combined_plan.txt`.
7. Ask: `Should therapy come before accommodations?`

The final question should retrieve evidence across multiple uploaded documents, which demonstrates persistence and cross-document semantic search.

## Answer Modes

The retrieval pipeline is always the same: the app embeds the question, searches stored chunk embeddings, and retrieves the top matching chunks. The answer-generation step changes depending on configuration.

### Option 1: Offline Fallback

No extra setup required.

```bash
unset OPENAI_API_KEY
unset OLLAMA_BASE_URL
uvicorn app.main:app --reload
```

This is the easiest mode for reviewers. It does not use a generative LLM; it formats the best retrieved excerpts into a basic answer.

### Option 2: OpenAI

Use this for the most polished answer synthesis.

```bash
export OPENAI_API_KEY="your-key"
export OPENAI_MODEL="gpt-4o-mini"
uvicorn app.main:app --reload
```

### Option 3: Ollama

Use this for local LLM answers without an OpenAI key.

Install Ollama:

```bash
brew install ollama
```

Or download it from `https://ollama.com/download`.

Start Ollama and pull a small model:

```bash
ollama serve
ollama pull llama3.2:1b
```

In another terminal:

```bash
export OLLAMA_BASE_URL="http://localhost:11434"
export OLLAMA_MODEL="llama3.2:1b"
uvicorn app.main:app --reload
```

The answer header in the UI shows which provider generated the answer.

## Image And Audio Support

Text-based formats work with the main requirements file. Image OCR and audio transcription need optional local tools.

### Images

Images are converted to text with Tesseract OCR.

macOS:

```bash
brew install tesseract
```

Ubuntu/Debian:

```bash
sudo apt-get install tesseract-ocr
```

### Audio

Audio is transcribed into text before indexing.

For local/offline transcription:

```bash
brew install ffmpeg
pip install -r requirements-audio.txt
export WHISPER_MODEL="tiny"
```

Ubuntu/Debian:

```bash
sudo apt-get install ffmpeg
pip install -r requirements-audio.txt
export WHISPER_MODEL="tiny"
```

You can use `WHISPER_MODEL=base` for better quality. The first audio upload downloads the selected Whisper model.

If `OPENAI_API_KEY` is set, the app can also use OpenAI transcription as a fallback.

Supported happy-path audio formats include MP3, WAV, M4A, MP4, WEBM, OGG, FLAC, AAC, and AIFF.

## Environment Variables

Copy `.env.example` if you want a place to track optional settings:

```bash
cp .env.example .env
```

This project does not automatically load `.env` files. Either export variables in your terminal or use your preferred environment loader.

Common variables:

- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL`
- `OPENAI_TRANSCRIPTION_MODEL`
- `WHISPER_MODEL`
- `WHISPER_DEVICE`
- `WHISPER_COMPUTE_TYPE`

## Project Structure

```text
app/
  main.py          FastAPI routes and static file serving
  processing.py    File extraction, OCR, transcription, chunking
  embeddings.py    SentenceTransformers embeddings and cosine helpers
  retrieval.py     Semantic search over stored chunks
  db.py            SQLite schema and persistence helpers
  llm.py           OpenAI, Ollama, and offline fallback answer generation
static/
  index.html       Frontend markup
  styles.css       UI styling and themes
  app.js           Upload, ask, document list, source rendering
sample_docs/       Files for demo testing
ARCHITECTURE.md    Architecture diagram and design notes
```

## API Endpoints

- `GET /api/health` checks that the backend is running.
- `GET /api/documents` lists indexed documents.
- `POST /api/upload` uploads and indexes one or more files under the `files` field, with a 10 MB per-file limit for the local MVP.
- `POST /api/ask` accepts `{ "question": "..." }` and returns `{ answer, provider, sources }`.

## Reset Local Data

Stop the server, then remove:

```bash
rm -rf data/assistant.sqlite3 data/uploads
```

The next upload will recreate the database and upload directory.

## Notes For Reviewers

- This is a single-user MVP. There is no login, tenancy, or chat history.
- Uploaded document data persists. Previous questions and answers do not.
- Every question is independent: embed question, search all stored chunks, generate answer.
- SQLite is used for simplicity and local persistence.
- For production, I would move processing to background jobs and use Postgres plus `pgvector` or a managed vector database.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the data-flow diagram, component choices, MVP trade-offs, and production scaling path.
