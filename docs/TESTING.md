# Testing — Proposal Compliance Matrix

---

## How to Run

```bash
pytest tests/ -v
```

Expected output:
```
============================= 35 passed in ~8s ==============================
```

No extra configuration required. The tests use the bundled sample data files in `data/`.

---

## Test Summary

| File | Classes | Tests | Coverage Area |
|---|---|---|---|
| `tests/test_data_loader.py` | 2 | 10 | CSV loading, schema validation, null handling, error cases |
| `tests/test_matcher.py` | 4 | 15 | TF-IDF matrix construction, compliance classification (all four tiers + boundary values), match result structure, full-match integration |
| `tests/test_matrix_builder.py` | 3 | 10 | Matrix sort order, status icon assignment, summary stat correctness, gap report filtering, integration with real data |
| **Total** | **9** | **35** | |

---

## Per-Class Breakdown

### `tests/test_data_loader.py`

**`TestLoadRfpRequirements`** (6 tests)
- `test_loads_without_error` — default call (no path arg) returns a DataFrame
- `test_has_required_columns` — all five required columns present in result
- `test_not_empty` — result has at least one row
- `test_requirement_text_no_nulls` — `requirement_text` column has no NaN values after loading
- `test_missing_column_raises` — passing a CSV that lacks required columns raises `ValueError("missing required columns")`
- `test_empty_file_raises` — passing a header-only CSV raises `ValueError("no requirement rows")`

**`TestLoadProposalSections`** (4 tests)
- `test_loads_without_error` — default call returns a DataFrame
- `test_has_required_columns` — all four required columns present
- `test_content_no_nulls` — `content_summary` column has no NaN values
- `test_missing_column_raises` — missing required column raises `ValueError("missing required columns")`

---

### `tests/test_matcher.py`

**`TestBuildTfidfMatrix`** (2 tests)
- `test_returns_three_values` — return value is a 3-tuple `(vectorizer, matrix, section_ids)`
- `test_matrix_row_count_matches_sections` — matrix row count equals number of input proposal sections; section_ids list length matches

**`TestClassifyCompliance`** (6 tests)
- `test_high_score_is_compliant` — score 0.30 → `"COMPLIANT"`
- `test_mid_score_is_partial` — score 0.15 → `"PARTIAL"`
- `test_low_score_is_non_compliant` — score 0.06 → `"NON-COMPLIANT"`
- `test_zero_score_is_missing` — score 0.0 → `"MISSING"`
- `test_boundary_compliant` — score exactly at `COMPLIANCE_THRESHOLDS["COMPLIANT"]` (0.25) → `"COMPLIANT"`
- `test_boundary_partial` — score exactly at `COMPLIANCE_THRESHOLDS["PARTIAL"]` (0.12) → `"PARTIAL"`; one step below (0.119) → `"NON-COMPLIANT"`

**`TestMatchRequirement`** (3 tests)
- `test_returns_required_keys` — result dict contains `similarity_score`, `matched_section_id`, `compliance_status`, `top_alternatives`
- `test_strong_match_scores_higher` — a requirement matching a section's vocabulary scores higher than an irrelevant requirement
- `test_top_alternatives_has_three_entries` — `top_alternatives` list always has exactly 3 entries

**`TestRunFullMatch`** (4 tests)
- `test_output_has_same_rows_as_rfp` — enriched DataFrame row count equals RFP row count (25 on sample data)
- `test_all_rows_have_compliance_status` — `compliance_status` column has no NaN values
- `test_compliance_status_values_are_valid` — all status values are in `{"COMPLIANT", "PARTIAL", "NON-COMPLIANT", "MISSING"}`
- `test_similarity_scores_between_0_and_1` — all `similarity_score` values are in `[0.0, 1.0]`

---

### `tests/test_matrix_builder.py`

**`TestBuildMatrix`** (3 tests)
- `test_adds_status_icon_column` — result DataFrame contains `status_icon` column
- `test_missing_sorted_first` — when MISSING rows exist, first row's `compliance_status` is `"MISSING"`
- `test_same_row_count` — output row count equals input row count

**`TestComputeSummary`** (4 tests)
- `test_counts_all_statuses` — per-status counts in summary dict match actual counts in input DataFrame
- `test_compliance_score_perfect` — all-COMPLIANT input → `compliance_score == 100.0`
- `test_compliance_score_zero` — all-MISSING input → `compliance_score == 0.0`
- `test_mandatory_gaps_only_counts_mandatory` — `mandatory_gaps` count excludes Desirable requirements even if they are MISSING

**`TestGetGapReport`** (3 tests)
- `test_only_returns_gaps` — result contains only `"MISSING"` and `"NON-COMPLIANT"` statuses
- `test_no_gaps_returns_empty_df` — all-COMPLIANT / all-PARTIAL input → empty DataFrame returned
- `test_integration_with_real_data` — full pipeline (load → match → build → gap report) on sample CSVs returns a DataFrame without error

---

## Test Philosophy

**Fixture-based isolation:** `TestMatchRequirement` and `TestBuildMatrix` / `TestComputeSummary` / `TestGetGapReport` use the `make_proposal_df()` and `make_matched_df()` helpers to create minimal, controlled inputs rather than relying on sample files. This makes each test's intent explicit and removes file I/O from most unit tests.

**Boundary values:** `TestClassifyCompliance` tests both sides of the PARTIAL threshold (exactly at 0.12, and 0.001 below). This catches off-by-one errors in the `>=` vs `>` comparisons in `classify_compliance()`.

**Integration coverage:** `TestRunFullMatch` and `TestGetGapReport::test_integration_with_real_data` exercise the full src library pipeline on the real sample CSVs, providing end-to-end confidence that the modules compose correctly.

**Error case coverage:** `TestLoadRfpRequirements` tests both error paths in `data_loader.py`: missing columns and empty rows. Both paths are exercised with `tmp_path` fixtures to avoid filesystem side effects.

---

## Known Gaps

- `volume_summary()` in `src/matrix_builder.py` has no dedicated test. The function is exercised indirectly via the Streamlit app but not in the test suite.
- No tests for `app/main.py` (the Streamlit layer). The `st.*` widget calls and `@st.cache_data` decorator are not testable in standard pytest without a Streamlit test runner.
- The upload workflow path (`run_full_match(rfp_df, proposal_df)` called directly, bypassing `run_sample_analysis()`) is not independently tested. It is covered by `TestRunFullMatch::test_output_has_same_rows_as_rfp` at the src level, but the Streamlit conditional is not.
