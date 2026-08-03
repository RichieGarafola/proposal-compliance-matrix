# Proposal Compliance Matrix Generator

![Tests](https://github.com/RichieGarafola/proposal-compliance-matrix/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A Streamlit application that cross-references RFP requirements against proposal sections using TF-IDF cosine similarity, producing a compliance matrix that flags gaps before submission.

---

## Overview

The tool takes two inputs — a list of RFP requirements and a summary of proposal sections — and runs text similarity matching to determine how well the proposal addresses each requirement. Results are displayed as a compliance matrix sorted by gap severity, with a gap analysis panel that lists every mandatory requirement without strong coverage and tells the writer what to do about it.

---

## Business Problem

Federal proposal reviews follow a consistent pattern: the compliance reviewer reads every SHALL statement in the RFP and checks whether the proposal explicitly addresses it. On a large solicitation with 50–200 requirements across multiple volumes, doing this manually under deadline pressure produces inconsistent results and misses things.

Gaps caught during the compliance check cost a few hours of writing. The same gaps caught after submission cost the bid.

This tool runs the initial compliance check automatically, produces a prioritized list of gaps, and lets proposal managers assign remediation before the final review cycle.

---

## How It Works

**Matcher** (`src/matcher.py`) fits a TF-IDF vectorizer with bigrams on all proposal section summaries, then transforms each RFP requirement into the same vector space and computes cosine similarity against every proposal section. The highest-scoring section is identified as the best match.

Each requirement is assigned a compliance status based on its best-match similarity score:

| Status | Similarity Score | Meaning |
|---|---|---|
| COMPLIANT | >= 0.25 | Requirement is clearly addressed in the matched section |
| PARTIAL | 0.12 – 0.24 | Some topical overlap but likely insufficient coverage |
| NON-COMPLIANT | 0.04 – 0.11 | Minimal or tangential match — response needs to be written |
| MISSING | < 0.04 | No meaningful overlap found in any proposal section |

The thresholds are defined in `src/matcher.py` as `COMPLIANCE_THRESHOLDS` and can be adjusted.

**Matrix builder** (`src/matrix_builder.py`) sorts the results so MISSING requirements appear first, computes a summary compliance score (full credit for COMPLIANT, half credit for PARTIAL), and separates gaps by requirement type (Mandatory vs. Desirable).

---

## Key Features

- TF-IDF cosine similarity matching using scikit-learn — no external API or language model required
- Compliance score banner: overall percentage with color-coded verdict (Strong / Needs Work / Critical Gaps)
- KPI strip: total requirements, compliant count, partial count, non-compliant count, missing count, mandatory gap count
- Compliance matrix table sorted by gap severity (MISSING first)
- Gap analysis panel: expandable cards for each mandatory gap with the matched proposal section, similarity score, and remediation guidance
- Stacked bar chart showing compliance distribution per RFP volume
- Donut chart showing overall status distribution
- Requirement detail view: requirement text, best-match proposal content, top-3 alternative matches, and similarity score
- Filters: by RFP volume, requirement type (Mandatory/Desirable), and compliance status
- Export: full compliance matrix CSV and gap report CSV

---

## Skills Demonstrated

| Skill | Implementation |
|---|---|
| TF-IDF text similarity | `TfidfVectorizer(ngram_range=(1,2), sublinear_tf=True)` + `cosine_similarity()` in `src/matcher.py` |
| Compliance classification | `classify_compliance()` — threshold-based four-tier status with adjustable `COMPLIANCE_THRESHOLDS` constant |
| Data validation pipeline | `_check_columns()` in `src/data_loader.py` — schema validation with descriptive errors; null handling for both input files |
| Composable pipeline design | data_loader → matcher → matrix_builder — each module independently testable; no inter-module dependencies |
| Threshold externalization | `COMPLIANCE_THRESHOLDS` defined as a top-level dict constant — adjustable without modifying function code |
| Streamlit multi-section dashboard | 7 UI sections: score banner, KPI strip, charts, styled matrix table, gap analysis cards, detail view, CSV export |
| Plotly charting | Donut chart (overall status distribution) + stacked bar chart (compliance by RFP volume) |
| Styled DataFrames | Column-level color coding for compliance status and similarity score via `.style.map()` |
| CI / automated testing | `.github/workflows/tests.yml` — Python 3.11, pytest on push and pull request |
| Hub-and-spoke architecture | `app/main.py` imports from all three src modules; none of the three import from each other |
| Public API design | `src/__init__.py` exposes full public interface with `__all__` |

---

## Tech Stack

- Python 3.11+
- scikit-learn — TF-IDF vectorizer (`TfidfVectorizer` with bigrams, `sublinear_tf=True`) and cosine similarity
- pandas — data loading, validation, and matrix construction
- Streamlit — dashboard UI with result caching
- Plotly — donut chart and stacked bar chart
- pytest — unit test suite

---

## Project Structure

```
proposal-compliance-matrix/
├── app/
│   └── main.py                          # Streamlit dashboard entry point
├── src/
│   ├── __init__.py                      # Public API exports
│   ├── matcher.py                       # TF-IDF matching engine
│   ├── matrix_builder.py                # Compliance matrix, summary stats, gap report
│   └── data_loader.py                   # CSV ingestion and schema validation
├── data/
│   ├── sample_rfp_requirements.csv      # 25 sample RFP requirements across 5 volumes
│   └── sample_proposal_sections.csv     # 20 sample proposal section summaries
├── tests/
│   ├── __init__.py
│   ├── test_matcher.py                  # 15 tests: TF-IDF, classification, matching
│   ├── test_matrix_builder.py           # 10 tests: matrix sort, summary stats, gap report
│   └── test_data_loader.py              # 10 tests: loading, validation, error cases
├── docs/
│   ├── ARCHITECTURE.md                  # System diagram, pipeline, UI sections, design decisions
│   ├── TESTING.md                       # Test structure, per-class breakdown, known gaps
│   ├── DATA_DICTIONARY.md               # Input schemas, output columns, export schema
│   └── ENGINEERING_DECISIONS.md         # Six engineering decisions with alternatives and rationale
├── screenshots/
│   ├── 01_overview.png                  # Compliance score banner and KPI strip
│   ├── 02_core_feature.png              # Compliance matrix table with status breakdown
│   └── 03_results.png                   # Gap analysis and requirement detail
├── .github/
│   └── workflows/
│       └── tests.yml                    # CI — Python 3.11, pytest on push/PR
├── .streamlit/
│   └── config.toml                      # Theme: primaryColor #1B3A6B
├── CHANGELOG.md
├── LICENSE
└── requirements.txt
```

---

## Installation

```bash
git clone https://github.com/RichieGarafola/proposal-compliance-matrix.git
cd proposal-compliance-matrix
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

---

## Usage

**Run the dashboard:**

```bash
streamlit run app/main.py
```

The app opens at `http://localhost:8501`. Select "Sample RFP + Proposal" in the sidebar to load immediately, or switch to "Upload files" to provide your own CSVs.

**Run matching in a script:**

```python
from src.data_loader import load_rfp_requirements, load_proposal_sections
from src.matcher import run_full_match
from src.matrix_builder import build_matrix, compute_summary, get_gap_report

rfp = load_rfp_requirements("data/sample_rfp_requirements.csv")
proposal = load_proposal_sections("data/sample_proposal_sections.csv")

matched = run_full_match(rfp, proposal)
matrix = build_matrix(matched)
summary = compute_summary(matrix)
gaps = get_gap_report(matrix)

print(f"Compliance score: {summary['compliance_score']}%")
print(f"Mandatory gaps: {summary['mandatory_gaps']}")
print(gaps[["req_id", "requirement_text", "compliance_status"]].head())
```

---

## Sample Data

Two CSV files are required:

**`sample_rfp_requirements.csv`** — one row per RFP requirement:

| Column | Type | Notes |
|---|---|---|
| `req_id` | string | Unique requirement identifier (e.g., `L-1.1`) |
| `volume` | string | RFP volume (e.g., `Volume I - Technical`) |
| `section` | string | Section name within the volume |
| `requirement_type` | string | `Mandatory` or `Desirable` |
| `requirement_text` | string | Full requirement text |

**`sample_proposal_sections.csv`** — one row per proposal section:

| Column | Type | Notes |
|---|---|---|
| `section_id` | string | Unique identifier (e.g., `P-001`) |
| `volume` | string | Proposal volume |
| `section_title` | string | Section title |
| `content_summary` | string | Text summary of the section's content |

The tool compares `requirement_text` against `content_summary`. The quality of the summary text directly affects matching accuracy — terse or generic summaries produce lower similarity scores for otherwise compliant sections.

---

## Testing

```bash
pytest tests/ -v
```

35 tests across 3 files:

| File | Tests | Coverage |
|---|---|---|
| `tests/test_data_loader.py` | 10 | CSV loading, schema validation, null handling, error cases |
| `tests/test_matcher.py` | 15 | TF-IDF matrix construction, compliance classification (all four tiers + boundary values), match result structure, full-match integration |
| `tests/test_matrix_builder.py` | 10 | Matrix sort order, status icon assignment, summary stat correctness, gap report filtering, integration with real data |

See [docs/TESTING.md](docs/TESTING.md) for the full per-class breakdown and test philosophy.

---

## Screenshots

| Overview | Core Feature | Results |
|---|---|---|
| ![Overview](screenshots/01_overview.png) | ![Core Feature](screenshots/02_core_feature.png) | ![Results](screenshots/03_results.png) |
| Compliance score banner and KPI strip | Compliance matrix table with per-requirement status | Gap analysis and requirement detail |

---

## Documentation

| Document | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System diagram, module reference, TF-IDF pipeline steps, compliance status reference, UI section inventory, data path design decision, design decisions |
| [docs/TESTING.md](docs/TESTING.md) | How to run tests, test summary table, per-class breakdown, test philosophy, known gaps |
| [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) | Input schemas for both CSV files, matching output columns, build_matrix additions, compliance status reference, export schema, sample dataset properties |
| [docs/ENGINEERING_DECISIONS.md](docs/ENGINEERING_DECISIONS.md) | Six engineering decisions with alternatives considered and rationale |

---

## Limitations

- **Matching quality depends on summary text.** TF-IDF matches vocabulary, not intent. A proposal section that addresses a requirement using different terminology — synonyms, acronyms, or paraphrasing — may score low even if the content is substantive. The tool surfaces candidates for review, not final compliance verdicts.
- **Thresholds are not calibrated.** The default thresholds (0.25, 0.12, 0.04) were set manually. A real deployment should calibrate them against a set of human-reviewed compliance matrices to reduce false positives and false negatives.
- **No document parsing.** Both inputs are CSVs. The tool does not read PDF or Word files. Converting a raw RFP and proposal into the required CSV format is a manual step (or requires a separate extraction pipeline).
- **Section summaries are required.** The proposal input is a summary per section, not raw proposal text. Long-form text works, but very large sections may introduce noise that lowers similarity scores for specific sub-requirements.
- **One best-match per requirement.** Each requirement is matched to the single highest-scoring proposal section. If a requirement is addressed across multiple sections, only the top match is shown. The top-3 alternatives are available in the detail view.

---

## Future Enhancements

- PDF/Word ingestion: auto-extract requirements from RFP and section summaries from proposal drafts
- Threshold calibration workflow using labeled training examples
- Page reference cross-linking so reviewers can navigate directly to the source section
- Formatted Word or PDF compliance matrix export for submission packages
- Side-by-side diff view between requirement language and matched proposal text

---

## License

MIT — see [LICENSE](LICENSE)
