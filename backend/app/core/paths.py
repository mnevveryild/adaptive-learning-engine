from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

CONFIG_DIR = REPO_ROOT / "config"
DATABASE_PATH = REPO_ROOT / "data" / "app.db"
ENV_FILE = REPO_ROOT / ".env"
SOURCES_DIR = REPO_ROOT / "data" / "sources"
GRAMMAR_BOOK_PATH = SOURCES_DIR / "grammer-in-use.pdf"
