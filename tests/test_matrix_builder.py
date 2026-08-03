"""Tests for the matrix builder and summary functions."""

import pytest
import pandas as pd
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.matrix_builder import build_matrix, compute_summary, volume_summary, get_gap_report
from src.matcher import run_full_match
from src.data_loader import load_rfp_requirements, load_proposal_sections


def make_matched_df(statuses: list[str], req_types: list[str] | None = None) -> pd.DataFrame:
    if req_types is None:
        req_types = ["Mandatory"] * len(statuses)
    return pd.DataFrame({
        "req_id":            [f"L-{i:03d}" for i in range(len(statuses))],
        "volume":            ["Volume I"] * len(statuses),
        "section":           ["Section A"] * len(statuses),
        "requirement_type":  req_types,
        "requirement_text":  ["some requirement"] * len(statuses),
        "compliance_status": statuses,
        "matched_section_id":   ["P-001"] * len(statuses),
        "matched_section_title":["Section One"] * len(statuses),
        "similarity_score":     [0.3] * len(statuses),
    })


class TestBuildMatrix:
    def test_adds_status_icon_column(self):
        df = make_matched_df(["COMPLIANT", "MISSING"])
        result = build_matrix(df)
        assert "status_icon" in result.columns

    def test_missing_sorted_first(self):
        df = make_matched_df(["COMPLIANT", "PARTIAL", "MISSING", "NON-COMPLIANT"])
        result = build_matrix(df)
        assert result["compliance_status"].iloc[0] == "MISSING"

    def test_same_row_count(self):
        df = make_matched_df(["COMPLIANT", "PARTIAL", "MISSING"])
        result = build_matrix(df)
        assert len(result) == 3


class TestComputeSummary:
    def test_counts_all_statuses(self):
        df = make_matched_df(["COMPLIANT", "PARTIAL", "MISSING", "NON-COMPLIANT"])
        s = compute_summary(df)
        assert s["compliant"]    == 1
        assert s["partial"]      == 1
        assert s["missing"]      == 1
        assert s["non_compliant"]== 1

    def test_compliance_score_perfect(self):
        df = make_matched_df(["COMPLIANT", "COMPLIANT", "COMPLIANT"])
        s = compute_summary(df)
        assert s["compliance_score"] == 100.0

    def test_compliance_score_zero(self):
        df = make_matched_df(["MISSING", "MISSING"])
        s = compute_summary(df)
        assert s["compliance_score"] == 0.0

    def test_mandatory_gaps_only_counts_mandatory(self):
        df = make_matched_df(
            ["MISSING", "MISSING"],
            req_types=["Mandatory", "Desirable"],
        )
        s = compute_summary(df)
        assert s["mandatory_gaps"] == 1


class TestGetGapReport:
    def test_only_returns_gaps(self):
        df = make_matched_df(["COMPLIANT", "MISSING", "NON-COMPLIANT", "PARTIAL"])
        gaps = get_gap_report(df)
        assert set(gaps["compliance_status"].unique()).issubset({"MISSING", "NON-COMPLIANT"})

    def test_no_gaps_returns_empty_df(self):
        df = make_matched_df(["COMPLIANT", "PARTIAL"])
        gaps = get_gap_report(df)
        assert len(gaps) == 0

    def test_integration_with_real_data(self):
        rfp  = load_rfp_requirements()
        prop = load_proposal_sections()
        matched = run_full_match(rfp, prop)
        matrix  = build_matrix(matched)
        gaps    = get_gap_report(matrix)
        assert isinstance(gaps, pd.DataFrame)
