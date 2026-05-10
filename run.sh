#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

MODE="${1:-offline}"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="${VENV_DIR:-.venv}"

usage() {
  cat <<'EOF'
Usage:
  ./run.sh [offline|openai|ollama|audio]

Modes:
  offline  Install core dependencies and run with extractive fallback. No API key needed.
  openai   Run with OpenAI. Requires OPENAI_API_KEY in your environment.
  ollama   Run with local Ollama. Starts Ollama service when possible and pulls llama3.2:1b if missing.
  audio    Install optional local audio transcription dependencies, then run offline mode.

Environment overrides:
  HOST=127.0.0.1
  PORT=8000
  PYTHON_BIN=python3
  OPENAI_MODEL=gpt-4o-mini
  OLLAMA_MODEL=llama3.2:1b
  WHISPER_MODEL=tiny
EOF
}

if [[ "$MODE" == "-h" || "$MODE" == "--help" ]]; then
  usage
  exit 0
fi

if [[ ! "$MODE" =~ ^(offline|openai|ollama|audio)$ ]]; then
  echo "Unknown mode: $MODE"
  usage
  exit 1
fi

if [[ ! -d "$VENV_DIR" ]]; then
  echo "Creating virtual environment..."
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "Installing Python dependencies..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

mkdir -p data/uploads

if [[ "$MODE" == "audio" ]]; then
  echo "Installing optional local audio transcription dependencies..."
  python -m pip install -r requirements-audio.txt
  export WHISPER_MODEL="${WHISPER_MODEL:-tiny}"
  MODE="offline"
fi

if [[ "$MODE" == "openai" ]]; then
  if [[ -z "${OPENAI_API_KEY:-}" ]]; then
    echo "OPENAI_API_KEY is required for openai mode."
    echo "Run: export OPENAI_API_KEY='your-key'"
    exit 1
  fi
  export OPENAI_MODEL="${OPENAI_MODEL:-gpt-4o-mini}"
  unset OLLAMA_BASE_URL || true
fi

if [[ "$MODE" == "ollama" ]]; then
  if ! command -v ollama >/dev/null 2>&1; then
    echo "Ollama is not installed."
    echo "Install it from https://ollama.com/download or run: brew install ollama"
    exit 1
  fi

  export OLLAMA_BASE_URL="${OLLAMA_BASE_URL:-http://localhost:11434}"
  export OLLAMA_MODEL="${OLLAMA_MODEL:-llama3.2:1b}"
  unset OPENAI_API_KEY || true

  if ! curl -fsS "$OLLAMA_BASE_URL/api/tags" >/dev/null 2>&1; then
    echo "Starting Ollama..."
    if command -v brew >/dev/null 2>&1; then
      brew services start ollama >/dev/null 2>&1 || true
    fi
    if ! curl -fsS "$OLLAMA_BASE_URL/api/tags" >/dev/null 2>&1; then
      ollama serve >/tmp/document-assistant-ollama.log 2>&1 &
      sleep 3
    fi
  fi

  if ! curl -fsS "$OLLAMA_BASE_URL/api/tags" | grep -q "\"name\":\"$OLLAMA_MODEL\""; then
    echo "Pulling Ollama model: $OLLAMA_MODEL"
    ollama pull "$OLLAMA_MODEL"
  fi
fi

if [[ "$MODE" == "offline" ]]; then
  unset OPENAI_API_KEY || true
  unset OLLAMA_BASE_URL || true
fi

echo
echo "Starting Document Assistant"
echo "Mode: $MODE"
echo "URL:  http://$HOST:$PORT"
echo

exec uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
