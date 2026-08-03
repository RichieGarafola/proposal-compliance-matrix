# Changelog

All notable changes to this project are documented in this file.

---

## [1.0.0] — 2026-06-19

### Added

- TF-IDF cosine similarity matching engine (`src/matcher.py`) — fits a bigram TF-IDF vectorizer on proposal section summaries and scores each RFP requirement against all sections
- Four-tier compliance classification (`COMPLIANT / PARTIAL / NON-COMPLIANT / MISSING`) with configurable thresholds (`COMPLIANCE_THRESHOLDS`)
- CSV ingestion and schema validation for both input files (`src/data_loader.py`) — validates required columns, fills nulls, raises descriptive errors
- Compliance matrix builder (`src/matrix_builder.py`) — sorts MISSING requirements first, computes compliance score, generates gap report
- Streamlit dashboard (`app/main.py`) with compliance score banner, 6-KPI strip, donut chart, stacked bar chart, styled matrix table, gap analysis cards, requirement detail view, and CSV export
- Sidebar filters by RFP volume, requirement type, and compliance status
- Upload mode — accepts user-provided RFP requirements and proposal sections CSVs
- Sample data — 25 RFP requirements across 5 volumes and 20 proposal sections representing a realistic federal IT modernization solicitation
- 35 unit and integration tests across 3 test files and 9 test classes
- CI workflow (`.github/workflows/tests.yml`) — Python 3.11, pytest on push and pull request
- Public API (`src/__init__.py`) — exports all public functions and constants
- Documentation (`docs/`) — ARCHITECTURE.md, TESTING.md, DATA_DICTIONARY.md
