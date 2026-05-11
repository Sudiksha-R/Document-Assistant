from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "assistant.sqlite3"

CHUNK_SIZE = 900
CHUNK_OVERLAP = 160
TOP_K = 6
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
