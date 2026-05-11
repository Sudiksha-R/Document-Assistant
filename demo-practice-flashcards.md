# Document Assistant Demo Practice Deck

Use these as flashcards. Try answering out loud first, then compare against the suggested answer.

## Core Upload Flow

### 1. What happens when a file is uploaded?
The frontend sends the file to `POST /api/upload`. The FastAPI backend saves the original file, extracts text, chunks it, embeds each chunk with SentenceTransformers, stores metadata/chunks/embeddings in SQLite, and returns the refreshed document list.

### 2. What happens after clicking "Upload and index"?
The frontend submits selected files as multipart form data. The backend processes each file into searchable chunks, stores them, and the UI updates the Indexed Documents list with chunk and character counts.

### 3. Where do indexed documents in the sidebar come from?
They come from `GET /api/documents`, which reads persisted document records from SQLite.

### 4. How do you know uploads persisted?
The database is stored at `data/assistant.sqlite3`, and original files are saved under `data/uploads`. A browser refresh or backend restart can still reload the indexed document list.

### 5. If the app restarts, do uploaded documents remain?
Yes. Restarting the FastAPI server does not clear SQLite, so uploaded documents remain indexed and searchable.

## Demo Questions

### 6. How do you test cross-document search?
Upload the therapy, school accommodations, and combined plan sample files. Ask: "Should therapy come before accommodations?"

### 7. Why were those sample documents included?
They make it easy to test both single-document questions and cross-document synthesis.

### 8. What proves the app searched multiple documents?
The answer should cite or draw from multiple retrieved source chips, such as the combined plan plus therapy and accommodations documents.

### 9. What does Retrieved Sources show?
It shows the most relevant chunks retrieved by semantic similarity and surfaces them as source chips.

### 10. Why show source chips?
They make the answer transparent by showing which uploaded files influenced the response.

## File Processing

### 11. What file types are supported?
TXT, CSV, XLSX, DOCX, PDF, image OCR through Tesseract, and audio transcription through faster-whisper or OpenAI transcription.

### 12. How are CSV files converted to text?
The backend reads rows and joins cell values into a plain-text table-like representation.

### 13. How are XLSX files converted to text?
The backend reads sheets with pandas, includes sheet names, fills missing values, and converts sheet data into CSV-like text.

### 14. How are DOCX files converted to text?
It uses `python-docx` to extract paragraphs and table rows into plain text.

### 15. How are PDFs converted to text?
It uses `pypdf` to extract selectable text from pages. Scanned image-only PDFs would need OCR as a future improvement.

### 16. How do image uploads work?
Images are sent through Tesseract OCR. The extracted text then follows the same chunking, embedding, and storage pipeline.

### 17. What does Tesseract do?
Tesseract is an OCR engine that converts visible text in images into machine-readable text.

### 18. How do audio uploads work?
Audio is transcribed into text using local faster-whisper or OpenAI transcription. The transcript is then chunked, embedded, and stored.

### 19. What does faster-whisper do?
It runs a local Whisper speech-to-text model to convert audio into transcripts.

### 20. What if OCR or transcription dependencies are missing?
The upload fails with a clear error explaining which dependency is required.

### 21. What happens if no text can be extracted?
The backend rejects the file so empty documents are not embedded or stored.

### 22. Are original uploaded files stored?
Yes. They are saved under `data/uploads`, while processed metadata and chunks are stored in SQLite.

## Chunking

### 23. Why split documents into chunks?
Chunks make retrieval more precise. Instead of embedding one broad document vector, the app embeds focused passages.

### 24. What is a chunk?
A chunk is a small section of extracted document text linked back to the original document.

### 25. Does the app embed whole documents or chunks?
It embeds individual chunks for more accurate semantic search.

### 26. Why use chunk overlap?
Overlap helps preserve context near chunk boundaries.

### 27. What happens with a short document?
It may produce only one chunk, which is still embedded and stored.

### 28. Can one document create multiple chunks?
Yes. Longer documents are split into multiple indexed chunks.

### 29. How is chunk count displayed?
The backend counts stored chunks per document, and the UI displays values like `2 chunks · 1,010 chars`.

## Embeddings And Search

### 30. What embedding model is used?
SentenceTransformers with `all-MiniLM-L6-v2`.

### 31. What does `all-MiniLM-L6-v2` do?
It converts text into vectors so questions and document chunks can be compared by meaning.

### 32. When are embeddings created?
Chunk embeddings are created during upload. The question embedding is created when the user asks a question.

### 33. Is the question embedded too?
Yes. It is embedded with the same model as the chunks.

### 34. How are relevant chunks selected?
The app compares the question embedding against stored chunk embeddings using cosine similarity.

### 35. What is cosine similarity?
It measures whether two vectors point in a similar direction. Similar direction usually means similar semantic meaning.

### 36. Is this keyword search or semantic search?
Semantic search. It compares embeddings, not exact keyword matches.

### 37. Can it find answers with different wording?
Yes. Embeddings can match related meanings even when exact terms differ.

### 38. Does search run across every uploaded document?
Yes. It searches all chunks stored in SQLite.

### 39. How many chunks are retrieved?
The backend retrieves the configured top-k most similar chunks.

### 40. Where are embeddings stored?
They are stored in SQLite with the chunk records.

## SQLite And Persistence

### 41. What is stored in SQLite?
Document metadata, extracted full text, chunks, and embedding vectors.

### 42. Does SQLite store chat history?
No. Chat history and previous questions are intentionally not stored.

### 43. Why no previous questions?
The MVP treats each question independently because conversation memory was out of scope.

### 44. What tables matter most?
The main tables are `documents` and `chunks`.

### 45. What is in the `documents` table?
Filename, content type, upload path, extracted text, character count, and creation timestamp.

### 46. What is in the `chunks` table?
Document ID, chunk index, chunk text, and embedding vector.

### 47. How do you reset demo data?
Stop the server and delete `data/assistant.sqlite3` and `data/uploads`.

## Answer Generation

### 48. What happens when a user asks a question?
The frontend calls `POST /api/ask`. The backend embeds the question, retrieves relevant chunks, and sends those chunks to the answer generation layer.

### 49. What information is sent to the LLM?
The system instruction, the user question, and retrieved document excerpts. It does not send the whole database.

### 50. Does the LLM see all documents?
No. It only sees retrieved chunks.

### 51. Why not send entire documents?
Retrieval keeps prompts focused, faster, cheaper, and less likely to exceed context limits.

### 52. How does OpenAI mode work?
If `OPENAI_API_KEY` is set, the backend sends the question and retrieved chunks to OpenAI for answer generation.

### 53. How does Ollama mode work?
If `OLLAMA_BASE_URL` is set, the backend sends the same context to Ollama's local chat endpoint.

### 54. How does offline fallback mode work?
If no model provider is configured, the app formats the top retrieved excerpts into a basic extractive answer.

### 55. How can you tell which mode answered?
The API returns a provider value, and the UI displays labels like `openai`, `ollama`, or `extractive-fallback`.

### 56. What if Ollama fails?
The app falls back to the offline extractive answer instead of breaking the demo.

### 57. Why include fallback mode?
It lets upload, persistence, embeddings, and retrieval be tested without an API key or local LLM.

### 58. Is the answer based only on uploaded documents?
The prompt instructs the model to answer from retrieved excerpts, and the UI shows source chips for verification.

## Chat Behavior

### 59. Does the app have conversation memory?
No. Each question is independent.

### 60. Will vague follow-ups work?
No. A question like "what about that?" is treated as standalone and likely will not work well.

### 61. What happens to answers after refresh?
They disappear from the UI because answers are not stored.

### 62. Does the app save chat messages?
No. It only saves uploaded document data and chunks.

## UI

### 63. What does the sidebar show?
The app title, upload controls, supported formats, and indexed documents.

### 64. What appears before a question is asked?
An empty state with suggested prompts.

### 65. What do prompt buttons do?
They insert and submit predefined demo questions.

### 66. Why include suggested prompts?
They help evaluators quickly test the app and understand supported question types.

### 67. What does the theme toggle do?
It switches between light and dark mode.

### 68. What does the document count badge show?
The number of currently indexed documents.

### 69. What does `1 chunk · 708 chars` mean?
The document produced one searchable chunk and has 708 extracted characters.

### 70. What does upload status show?
It reports extraction/indexing progress, success, or errors.

## Setup

### 71. How do you run the demo locally?
Create a virtual environment, install requirements, start FastAPI with Uvicorn, and open `http://127.0.0.1:8000`.

### 72. What command starts the app?
`uvicorn app.main:app --reload`

### 73. What are the main dependencies?
FastAPI, Uvicorn, SentenceTransformers, OpenAI SDK, pandas, openpyxl, python-docx, pypdf, pillow, and pytesseract.

### 74. What is needed for image OCR?
The local Tesseract system tool plus the `pytesseract` Python package.

### 75. What is needed for audio transcription?
For local transcription: ffmpeg and faster-whisper. Alternatively, OpenAI transcription can be used with an API key.

### 76. How do you run with OpenAI?
Set `OPENAI_API_KEY`, optionally set `OPENAI_MODEL`, and start the app.

### 77. How do you run with Ollama?
Start Ollama, pull a model such as `llama3.2:1b`, set `OLLAMA_BASE_URL` and `OLLAMA_MODEL`, then start the app.

### 78. How do you run without an API key?
Leave OpenAI and Ollama unset. The app still uploads, embeds, retrieves, and uses extractive fallback.

### 79. What happens the first time the embedding model runs?
SentenceTransformers may download `all-MiniLM-L6-v2`, so the first upload can be slower.

### 80. What happens the first time Whisper runs?
faster-whisper may download the selected model, so the first audio upload can be slower.

## Edge Cases

### 81. What happens if the same filename is uploaded twice?
The save logic avoids overwriting by adding a suffix, and each upload can be stored as a separate document record.

### 82. What happens with multiple files?
The backend processes them one by one.

### 83. What if one file in a multi-file upload fails?
The MVP may return an upload error. A production version would handle partial success more gracefully.

### 84. What if the user asks a question before uploading?
The backend says there is no uploaded document content to search yet.

### 85. What if retrieved chunks are not relevant?
The model should say the information is missing. Fallback mode still shows the closest excerpts.

### 86. What if a PDF is scanned image-only?
`pypdf` may not extract useful text. OCR-based PDF handling would be a future improvement.

### 87. What if OCR reads text incorrectly?
The stored text contains those mistakes, which can hurt retrieval and answer quality.

### 88. What if audio transcription is inaccurate?
The transcript becomes the searchable source, so transcription errors can affect answers.

### 89. What if the LLM gives an unsupported answer?
The source chips help verify the answer, but stronger guarantees would require stricter citation checks and evaluation.

### 90. How do you verify an answer came from uploaded documents?
Compare the answer to the retrieved source chips and the underlying uploaded files.

## Rapid Drill

Answer these in one sentence each:

1. What endpoint handles uploads?
2. What endpoint returns indexed documents?
3. What endpoint handles questions?
4. Where is SQLite stored?
5. Where are original uploads stored?
6. What model creates embeddings?
7. What similarity metric is used?
8. Does the app store chat history?
9. What happens with no OpenAI or Ollama?
10. What is the best cross-document demo question?

## Rapid Drill Answers

1. `POST /api/upload`
2. `GET /api/documents`
3. `POST /api/ask`
4. `data/assistant.sqlite3`
5. `data/uploads`
6. SentenceTransformers `all-MiniLM-L6-v2`
7. Cosine similarity
8. No
9. It uses extractive fallback
10. "Should therapy come before accommodations?"

