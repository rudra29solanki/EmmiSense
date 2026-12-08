"""Portable project paths for EmmiSense (Windows, Colab, and other hosts)."""
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
BENCHMARK_DIR = DATA_DIR / "benchmarks"
MODELS_DIR = PROJECT_ROOT / "models"
PLOTS_DIR = PROJECT_ROOT / "plots"
REPORTS_DIR = PROJECT_ROOT / "reports"
DATABASE_DIR = PROJECT_ROOT / "database"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"  # compatibility with the original notebook

REQUIRED_DIRECTORIES = (
    RAW_DATA_DIR, PROCESSED_DATA_DIR, BENCHMARK_DIR, MODELS_DIR,
    PLOTS_DIR, REPORTS_DIR, DATABASE_DIR, OUTPUTS_DIR,
)


def ensure_directories() -> None:
    """Create standard project directories without touching existing files."""
    for directory in REQUIRED_DIRECTORIES:
        directory.mkdir(parents=True, exist_ok=True)


ensure_directories()
