"""Local-first production asset library."""
from pathlib import Path

__version__ = "1.8.10"
DEVELOPMENT_CHECKOUT = (Path(__file__).resolve().parents[1] / ".git").exists()

from ._build import BUILD, REVISION, COMMIT

if DEVELOPMENT_CHECKOUT and not COMMIT:
    import os
    COMMIT = os.environ.get("LANCOVE_PREVIEW_COMMIT", "")
