# infraforge/core/paths.py
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
TERRAFORM_DIR = BASE_DIR / "terraform"
