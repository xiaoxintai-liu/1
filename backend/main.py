"""Backward compatibility shim - allows `uvicorn main:app` to work."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.main import app  # noqa: F401
