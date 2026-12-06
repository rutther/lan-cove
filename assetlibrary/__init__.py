"""Local-first production asset library."""
from pathlib import Path

__version__ = "1.8.2"
DEVELOPMENT_CHECKOUT = (Path(__file__).resolve().parents[1] / ".git").exists()
