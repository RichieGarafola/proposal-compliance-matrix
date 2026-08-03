"""Load and validate RFP requirements and proposal section data."""

import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"

REQUIRED_RFP_COLS    = ["req_id", "volume", "section", "requirement_type", "requirement_text"]
REQUIRED_PROPOSAL_COLS = ["section_id", "volume", "section_title", "content_summary"]


def load_rfp_requirements(path: str | Path | None = None) -> pd.DataFrame:
    path = path or DATA_DIR / "sample_rfp_requirements.csv"
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip().str.lower()
    _check_columns(df, REQUIRED_RFP_COLS, "RFP requirements")
    if df.empty:
        raise ValueError("RFP file contains no requirement rows.")
    df["requirement_text"] = df["requirement_text"].fillna("").str.strip()
    df["requirement_type"] = df["requirement_type"].fillna("Mandatory").str.strip()
    return df


def load_proposal_sections(path: str | Path | None = None) -> pd.DataFrame:
    path = path or DATA_DIR / "sample_proposal_sections.csv"
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip().str.lower()
    _check_columns(df, REQUIRED_PROPOSAL_COLS, "proposal sections")
    if df.empty:
        raise ValueError("Proposal file contains no section rows.")
    df["content_summary"] = df["content_summary"].fillna("").str.strip()
    return df


def _check_columns(df: pd.DataFrame, required: list[str], name: str) -> None:
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"{name} file is missing required columns: {missing}")
