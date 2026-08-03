# Data Dictionary — Proposal Compliance Matrix

---

## Input Schema — RFP Requirements

**File:** `data/sample_rfp_requirements.csv`
**Loader:** `src/data_loader.load_rfp_requirements(path=None)`
**Default path:** `data/sample_rfp_requirements.csv` (relative to repository root)

| Column | Type | Required | Notes |
|---|---|---|---|
| `req_id` | string | Yes | Unique requirement identifier (e.g., `L-001`) |
| `volume` | string | Yes | RFP volume (e.g., `Volume I`, `Volume II`) |
| `section` | string | Yes | Section within the volume (e.g., `L.1 Technical Approach`) |
| `requirement_type` | string | Yes | `"Mandatory"` or `"Desirable"`; null values default to `"Mandatory"` |
| `requirement_text` | string | Yes | Full text of the requirement; null values filled with `""` |
| `page_ref` | string | No | Source page reference in the RFP — passed through to output; not used by the matcher |
| `shall_shall_not` | string | No | `SHALL` or `SHOULD` indicator — passed through to output; not used by the matcher |

**Validation:** `_check_columns()` raises `ValueError("missing required columns: [...]")` if any required column is absent. An empty file (header only) raises `ValueError("RFP file contains no requirement rows.")`.

**Column normalization:** `df.columns.str.strip().str.lower()` applied on load — column names are case-insensitive and tolerate leading/trailing whitespace.

---

## Input Schema — Proposal Sections

**File:** `data/sample_proposal_sections.csv`
**Loader:** `src/data_loader.load_proposal_sections(path=None)`
**Default path:** `data/sample_proposal_sections.csv` (relative to repository root)

| Column | Type | Required | Notes |
|---|---|---|---|
| `section_id` | string | Yes | Unique section identifier (e.g., `P-001`) |
| `volume` | string | Yes | Proposal volume corresponding to the RFP volume |
| `section_title` | string | Yes | Human-readable section title |
| `content_summary` | string | Yes | Text summary of the section's content; null values filled with `""` |
| `page_ref` | string | No | Source page reference in the proposal — passed through; not used by the matcher |

**Validation:** Same column check and error pattern as the RFP loader. An empty file raises `ValueError("Proposal file contains no section rows.")`.

**Matching quality note:** The TF-IDF matcher operates on `content_summary`. Short, generic summaries produce lower similarity scores even when a section substantively addresses a requirement. The quality of compliance classification scales with the specificity of the summary text.

---

## Matching Output Columns

Added by `src/matcher.run_full_match()` and concatenated onto the RFP DataFrame. These five columns appear in the enriched DataFrame alongside all RFP columns.

| Column | Type | Range / Format | Notes |
|---|---|---|---|
| `similarity_score` | float | 0.0000 – 1.0000 | Cosine similarity between requirement text and best-matching proposal section; rounded to 4 decimal places |
| `matched_section_id` | string | e.g., `P-001` | `section_id` of the highest-scoring proposal section |
| `matched_section_title` | string | e.g., `Cloud Migration Strategy` | `section_title` of the matched section |
| `compliance_status` | string | `COMPLIANT` / `PARTIAL` / `NON-COMPLIANT` / `MISSING` | Derived from `similarity_score` via `classify_compliance()` |
| `top_alternatives` | list[dict] | List of 3 dicts | Top-3 proposal section matches; each dict has keys `"section_id"` (string) and `"score"` (float, 4dp) |

**Enriched DataFrame total columns:** 12 on sample data (7 RFP columns + 5 matching output columns).

---

## Build Matrix Output

Added by `src/matrix_builder.build_matrix()`. Two columns are appended to the enriched DataFrame, and rows are re-sorted.

| Column | Type | Values | Notes |
|---|---|---|---|
| `status_icon` | string | `✅` / `⚠️` / `🔶` / `❌` | Unicode emoji mapped from `compliance_status` via `STATUS_ICONS` dict |
| `display_status` | string | e.g., `✅ COMPLIANT` | Concatenation of `status_icon` + `" "` + `compliance_status` |

**Sort order:** Rows are sorted `MISSING → NON-COMPLIANT → PARTIAL → COMPLIANT` (defined by `DISPLAY_ORDER` in `matrix_builder.py`). Within each status group, rows retain their original order from the RFP file.

**Matrix DataFrame total columns:** 14 on sample data (12 enriched + 2 display columns).

---

## Compliance Status Reference

| Status | Threshold | Credit Weight | Display Color |
|---|---|---|---|
| `COMPLIANT` | `similarity_score >= 0.25` | 1.0 (full credit) | `#2ecc71` |
| `PARTIAL` | `0.12 <= similarity_score < 0.25` | 0.5 (half credit) | `#f39c12` |
| `NON-COMPLIANT` | `0.04 <= similarity_score < 0.12` | 0.0 (no credit) | `#e67e22` |
| `MISSING` | `similarity_score < 0.04` | 0.0 (no credit) | `#e74c3c` |

Thresholds are defined in `COMPLIANCE_THRESHOLDS` dict in `src/matcher.py`.

**Compliance score formula:**
```
compliance_score = (n_COMPLIANT × 1.0 + n_PARTIAL × 0.5) / n_total × 100
```
Returned by `compute_summary()` as `"compliance_score"` (float, rounded to 1 decimal place).

---

## compute_summary() Return Keys

`src/matrix_builder.compute_summary(matrix_df)` returns a dict with 8 keys:

| Key | Type | Notes |
|---|---|---|
| `total_requirements` | int | Total row count in the matrix |
| `compliant` | int | Count of `COMPLIANT` rows |
| `partial` | int | Count of `PARTIAL` rows |
| `non_compliant` | int | Count of `NON-COMPLIANT` rows |
| `missing` | int | Count of `MISSING` rows |
| `total_gaps` | int | Count of `MISSING` + `NON-COMPLIANT` rows |
| `mandatory_gaps` | int | Count of `MISSING` + `NON-COMPLIANT` rows where `requirement_type == "Mandatory"` |
| `compliance_score` | float | Weighted compliance percentage (see formula above) |

---

## Export Schema

### `compliance_matrix.csv`

Downloaded via the "Download Full Compliance Matrix (CSV)" button. Contains the filtered view (respects sidebar filter selections).

| Column | Notes |
|---|---|
| `req_id` | Requirement identifier |
| `volume` | RFP volume |
| `section` | RFP section |
| `requirement_type` | `Mandatory` or `Desirable` |
| `requirement_text` | Full requirement text |
| `compliance_status` | `COMPLIANT` / `PARTIAL` / `NON-COMPLIANT` / `MISSING` |
| `matched_section_title` | Title of best-matching proposal section |
| `similarity_score` | Cosine similarity score (0.0–1.0) |

### `gap_report.csv`

Downloaded via the "Download Gap Report (CSV)" button. Contains only `MISSING` and `NON-COMPLIANT` rows from the full (unfiltered) matrix.

| Column | Notes |
|---|---|
| `req_id` | Requirement identifier |
| `volume` | RFP volume |
| `section` | RFP section |
| `requirement_type` | `Mandatory` or `Desirable` |
| `requirement_text` | Full requirement text |
| `compliance_status` | `MISSING` or `NON-COMPLIANT` only |
| `matched_section_title` | Best-match title (even for MISSING requirements, the closest section is shown) |
| `similarity_score` | Cosine similarity score |

---

## Sample Dataset Properties

### `sample_rfp_requirements.csv`

- 25 requirements (L-001 to L-025)
- 5 volumes: Volume I (10 reqs), Volume II (6 reqs), Volume III (4 reqs), Volume IV (3 reqs), Volume V (2 reqs)
- 21 Mandatory, 4 Desirable (L-005, L-010, L-015, L-020)
- Content: realistic federal IT modernization solicitation — cloud migration, zero-trust, FedRAMP, data governance, program management, past performance, pricing, personnel security

### `sample_proposal_sections.csv`

- 20 sections (P-001 to P-024; P-010, P-015, P-020, P-023 absent)
- The gaps are intentional — they simulate a realistic scenario where a proposal does not have dedicated sections for every RFP requirement
- Summaries average 100–200 words per section — sufficient for meaningful TF-IDF similarity scoring

### Expected results on sample data

| Metric | Value |
|---|---|
| Total requirements | 25 |
| Compliant | 17 |
| Partial | 7 |
| Non-compliant | 1 |
| Missing | 0 |
| Mandatory gaps | 0 |
| Compliance score | 82.0% |
| Verdict | Needs Work |
