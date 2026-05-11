from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import BASE_DIR, MAX_UPLOAD_BYTES
from .db import create_document, init_db, insert_chunks, list_documents
from .embeddings import embed_texts
from .llm import answer_question
from .processing import chunk_text, extract_text, save_upload
from .retrieval import search

app = FastAPI(title="Document Assistant MVP")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str


def _upload_size(upload_file: UploadFile) -> int:
    size = getattr(upload_file, "size", None)
    if size is not None:
        return int(size)

    upload_file.file.seek(0, 2)
    size = upload_file.file.tell()
    upload_file.file.seek(0)
    return size


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/documents")
def documents():
    return {"documents": list_documents()}


@app.post("/api/upload")
async def upload(files: list[UploadFile] = File(...)):
    processed = []
    for upload_file in files:
        size = _upload_size(upload_file)
        if size > MAX_UPLOAD_BYTES:
            limit_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
            raise HTTPException(
                status_code=413,
                detail=f"{upload_file.filename}: file is too large. Maximum upload size is {limit_mb} MB.",
            )

        path = save_upload(upload_file.filename, upload_file.file)
        try:
            text = extract_text(path, upload_file.content_type)
            chunks = chunk_text(text)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"{upload_file.filename}: {exc}") from exc

        if not chunks:
            raise HTTPException(status_code=400, detail=f"{upload_file.filename}: no extractable text found")

        vectors = embed_texts(chunks)
        document_id = create_document(upload_file.filename, upload_file.content_type, path, text)
        insert_chunks(document_id, [(idx, chunk, vectors[idx]) for idx, chunk in enumerate(chunks)])
        processed.append(
            {
                "id": document_id,
                "filename": upload_file.filename,
                "chunks": len(chunks),
                "characters": len(text),
            }
        )
    return {"processed": processed, "documents": list_documents()}


@app.post("/api/ask")
def ask(payload: AskRequest):
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question is required")

    contexts = search(question)
    answer, provider = answer_question(question, contexts)
    return {"answer": answer, "provider": provider, "sources": contexts}
