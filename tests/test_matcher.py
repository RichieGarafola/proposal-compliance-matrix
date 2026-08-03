"""Tests for the TF-IDF matcher."""

import pytest
import pandas as pd
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.matcher import (
    build_tfidf_matrix,
    match_requirement,
    classify_compliance,
    run_full_match,
    COMPLIANCE_THRESHOLDS,
)
from src.data_loader import load_rfp_requirements, load_proposal_sections


def make_proposal_df(texts: list[str]) -> pd.DataFrame:
    return pd.DataFrame({
        "section_id":    [f"P-{i:03d}" for i in range(len(texts))],
        "section_title": [f"Section {i}" for i in range(len(texts))],
        "content_summary": texts,
    })


class TestBuildTfidfMatrix:
    def test_returns_three_values(self):
        df = make_proposal_df(["cloud migration federal agency", "data governance metadata"])
        result = build_tfidf_matrix(df)
        assert len(result) == 3

    def test_matrix_row_count_matches_sections(self):
        texts = ["first section", "second section", "third section"]
        df = make_proposal_df(texts)
        _, matrix, ids = build_tfidf_matrix(df)
        assert matrix.shape[0] == len(texts)
        assert len(ids) == len(texts)


class TestClassifyCompliance:
    def test_high_score_is_compliant(self):
        assert classify_compliance(0.30) == "COMPLIANT"

    def test_mid_score_is_partial(self):
        assert classify_compliance(0.15) == "PARTIAL"

    def test_low_score_is_non_compliant(self):
        assert classify_compliance(0.06) == "NON-COMPLIANT"

    def test_zero_score_is_missing(self):
        assert classify_compliance(0.0) == "MISSING"

    def test_boundary_compliant(self):
        assert classify_compliance(COMPLIANCE_THRESHOLDS["COMPLIANT"]) == "COMPLIANT"

    def test_boundary_partial(self):
        threshold = COMPLIANCE_THRESHOLDS["PARTIAL"]
        assert classify_compliance(threshold) == "PARTIAL"
        assert classify_compliance(threshold - 0.001) == "NON-COMPLIANT"


class TestMatchRequirement:
    def _setup(self):
        texts = [
            "cloud migration AWS GovCloud federal agency legacy system modernization",
            "data governance metadata catalog lineage tracking enterprise",
            "program management PMO staffing plan organizational structure",
        ]
        df = make_proposal_df(texts)
        vectorizer, matrix, ids = build_tfidf_matrix(df)
        return vectorizer, matrix, ids, df

    def test_returns_required_keys(self):
        vec, mat, ids, df = self._setup()
        result = match_requirement("cloud migration federal", vec, mat, ids, df)
        for key in ["similarity_score", "matched_section_id", "compliance_status", "top_alternatives"]:
            assert key in result

    def test_strong_match_scores_higher(self):
        vec, mat, ids, df = self._setup()
        r1 = match_requirement("cloud migration AWS GovCloud", vec, mat, ids, df)
        r2 = match_requirement("irrelevant bicycle repair shop", vec, mat, ids, df)
        assert r1["similarity_score"] >= r2["similarity_score"]

    def test_top_alternatives_has_three_entries(self):
        vec, mat, ids, df = self._setup()
        result = match_requirement("data catalog", vec, mat, ids, df)
        assert len(result["top_alternatives"]) == 3


class TestRunFullMatch:
    def test_output_has_same_rows_as_rfp(self):
        rfp  = load_rfp_requirements()
        prop = load_proposal_sections()
        result = run_full_match(rfp, prop)
        assert len(result) == len(rfp)

    def test_all_rows_have_compliance_status(self):
        rfp  = load_rfp_requirements()
        prop = load_proposal_sections()
        result = run_full_match(rfp, prop)
        assert result["compliance_status"].notna().all()

    def test_compliance_status_values_are_valid(self):
        rfp  = load_rfp_requirements()
        prop = load_proposal_sections()
        result = run_full_match(rfp, prop)
        valid = {"COMPLIANT", "PARTIAL", "NON-COMPLIANT", "MISSING"}
        assert set(result["compliance_status"].unique()).issubset(valid)

    def test_similarity_scores_between_0_and_1(self):
        rfp  = load_rfp_requirements()
        prop = load_proposal_sections()
        result = run_full_match(rfp, prop)
        assert (result["similarity_score"] >= 0).all()
        assert (result["similarity_score"] <= 1).all()
