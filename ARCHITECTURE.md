# Architecture

```mermaid
flowchart LR
    A["User uploads files"] --> B["FastAPI upload endpoint"]
    B --> C["File processors\nTXT, CSV, XLSX, DOCX, PDF, OCR images, transcribed audio"]
    C --> D["Chunker\n900 chars with overlap"]
    D --> E["SentenceTransformer embeddings\nall-MiniLM-L6-v2"]
    E --> F["SQLite\nDocuments + chunk vectors"]
    G["User asks question"] --> H["Embed question"]
    H --> I["Cosine similarity search\nacross all persisted chunks"]
    F --> I
    I --> J["Context builder\nTop relevant excerpts"]
    J --> K["Answer generator\nOpenAI or Ollama, fallback offline answer"]
    K --> L["Chat UI answer + source excerpts"]
```

## Key Components

- **FastAPI** serves the upload API, Q&A API, and static chat UI from one process for easy local setup.
- **SQLite** persists document metadata, upload paths, chunks, and embeddings. This is enough for a single-user MVP and easy to inspect.
- **SentenceTransformers `all-MiniLM-L6-v2`** provides cheap local semantic embeddings. No external vector database is required for the happy path.
- **Cosine similarity search** runs in process over the persisted vectors. This keeps the MVP simple while still searching across all previously uploaded documents.
- **Image OCR and audio transcription** convert non-text inputs into plain text before chunking. Images use local Tesseract. Audio uses local `faster-whisper` when installed, or OpenAI transcription when `OPENAI_API_KEY` is set.
- **Answer synthesis** uses OpenAI when `OPENAI_API_KEY` is set, Ollama when `OLLAMA_BASE_URL` is set, and otherwise returns an extractive document-grounded fallback so evaluators can test without paid services.

## MVP Trade-Offs

- Vectors are stored as JSON in SQLite instead of using pgvector, Chroma, Pinecone, or FAISS. This is transparent and adequate for small document sets.
- File extraction focuses on common happy-path formats. OCR and transcription depend on local tools or OpenAI rather than a production media pipeline.
- There is no authentication, deletion, multi-user isolation, or chat history because the prompt explicitly scopes those out.

## Production Scaling Path

- Move storage to Postgres plus `pgvector`, or a managed vector database, and add document/user tenancy.
- Process uploads asynchronously with a queue so large files do not block API requests.
- Store original files in object storage and add deletion/re-indexing workflows.
- Add stronger parsing pipelines for OCR, transcription, layout-aware PDFs, and metadata.
- Add evaluation datasets, observability, rate limits, and source citation quality checks.
