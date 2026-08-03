"""Tests for the data loader."""

import pytest
import pandas as pd
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_loader import (
    load_rfp_requirements, load_proposal_sections,
    REQUIRED_RFP_COLS, REQUIRED_PROPOSAL_COLS,
)


class TestLoadRfpRequirements:
    def test_loads_without_error(self):
        df = load_rfp_requirements()
        assert isinstance(df, pd.DataFrame)

    def test_has_required_columns(self):
        df = load_rfp_requirements()
        for col in REQUIRED_RFP_COLS:
            assert col in df.columns

    def test_not_empty(self):
        df = load_rfp_requirements()
        assert len(df) > 0

    def test_requirement_text_no_nulls(self):
        df = load_rfp_requirements()
        assert df["requirement_text"].notna().all()

    def test_missing_column_raises(self, tmp_path):
        bad = tmp_path / "bad.csv"
        bad.write_text("col_a,col_b\n1,2\n")
        with pytest.raises(ValueError, match="missing required columns"):
            load_rfp_requirements(bad)

    def test_empty_file_raises(self, tmp_path):
        empty = tmp_path / "empty.csv"
        empty.write_text(",".join(REQUIRED_RFP_COLS) + "\n")
        with pytest.raises(ValueError, match="no requirement rows"):
            load_rfp_requirements(empty)


class TestLoadProposalSections:
    def test_loads_without_error(self):
        df = load_proposal_sections()
        assert isinstance(df, pd.DataFrame)

    def test_has_required_columns(self):
        df = load_proposal_sections()
        for col in REQUIRED_PROPOSAL_COLS:
            assert col in df.columns

    def test_content_no_nulls(self):
        df = load_proposal_sections()
        assert df["content_summary"].notna().all()

    def test_missing_column_raises(self, tmp_path):
        bad = tmp_path / "bad.csv"
        bad.write_text("col_a,col_b\n1,2\n")
        with pytest.raises(ValueError, match="missing required columns"):
            load_proposal_sections(bad)
