"""Central configuration for the Agente Nacho multi-agent system."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # Must load before reading env vars at import time

# ── Paths ──
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

# ── LLM ──
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "deepseek-v4-pro[1m]")
ANTHROPIC_BASE_URL = os.environ.get("ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
LLM_MAX_RETRIES = int(os.environ.get("LLM_MAX_RETRIES", "3"))
LLM_REQUEST_TIMEOUT = int(os.environ.get("LLM_REQUEST_TIMEOUT", "120"))

# ── Agent temperatures ──
TEMPERATURE_RESEARCHER = 0.1
TEMPERATURE_NEWS_FETCHER = 0.1
TEMPERATURE_IMAGE_FINDER = 0.1
TEMPERATURE_WRITER = 0.3
TEMPERATURE_EDITOR = 0.1

# ── Iteration limits ──
MAX_TOOL_ITERATIONS = 3
MAX_EDIT_WRITE_ITERATIONS = 5

# ── Content ──
MAX_FETCH_CHARS = 8000
FETCH_TIMEOUT = 15.0
SEARCH_TIMEOUT = 10.0
MAX_SEARCH_RESULTS = 5
MAX_IMAGE_RESULTS = 5
MAX_NEWS_RESULTS = 5

# ── Categories ──
CATEGORIES = ["Política", "Economía", "Tecnología", "Deportes", "Internacional", "General"]

# ── Server ──
SERVER_HOST = os.environ.get("SERVER_HOST", "0.0.0.0")
SERVER_PORT = int(os.environ.get("SERVER_PORT", "8000"))
CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
