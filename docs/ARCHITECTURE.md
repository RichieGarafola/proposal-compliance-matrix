# Architecture — Proposal Compliance Matrix

---

## System Diagram

`app/main.py` is the hub. It imports from all three `src` modules. The three `src` modules have no dependencies on each other.

```
     data/sample_rfp_requirements.csv
     data/sample_proposal_sections.csv
              (or user uploads)
                     │
                     ▼
          src/data_loader.py
          load_rfp_requirements()       → rfp_df  (5 required cols; extra cols passed through)
          load_proposal_sections()      → proposal_df  (4 required cols; extra cols passed through)
                     │
           ──────────┴──────────
           │                   │
           ▼                   ▼
      rfp_df             proposal_df
           │                   │
           └────────┬──────────┘
                    ▼
         src/matcher.py
         build_tfidf_matrix(proposal_df)   → (vectorizer, matrix, section_ids)
         match_requirement() × 25          → per-requirement result dicts
         run_full_match(rfp_df, prop_df)   → matched_df (12 columns)
                    │
                    ▼
         src/matrix_builder.py
         build_matrix(matched_df)          → matrix_df (14 columns, MISSING-first sort)
         compute_summary(matrix_df)        → summary dict (8 keys)
         volume_summary(matrix_df)         → cross-tab DataFrame
         get_gap_report(matrix_df)         → gap_df (MISSING + NON-COMPLIANT rows)
                    │
                    ▼
         app/main.py  (Streamlit dashboard)
         7 UI sections + sidebar filters + CSV export
```

---

## Module Reference

| Module | Role | Public Functions | External Dependencies |
|---|---|---|---|
| `src/data_loader.py` | CSV ingestion and schema validation | `load_rfp_requirements()`, `load_proposal_sections()` | pandas, pathlib |
| `src/matcher.py` | TF-IDF vectorizer and cosine similarity matching | `build_tfidf_matrix()`, `match_requirement()`, `classify_compliance()`, `run_full_match()` | numpy, pandas, sklearn |
| `src/matrix_builder.py` | Matrix construction, compliance statistics, gap report | `build_matrix()`, `compute_summary()`, `volume_summary()`, `get_gap_report()` | pandas |
| `app/main.py` | Streamlit dashboard — orchestrates the full pipeline | (Streamlit entry point; not importable as a module) | streamlit, pandas, plotly, all three src modules |

---

## TF-IDF Matching Pipeline

The matching pipeline runs in `src/matcher.py` and is orchestrated by `run_full_match()`.

**Step 1 — Vectorizer fit** (`build_tfidf_matrix`):
```
TfidfVectorizer(
    ngram_range=(1, 2),   # unigrams and bigrams
    stop_words="english",
    min_df=1,
    sublinear_tf=True,    # log(1 + tf) instead of raw tf
)
```
Fits on all `content_summary` values from the proposal DataFrame. Returns `(vectorizer, matrix, section_ids)` where `matrix` has shape `(n_sections, n_features)`.

**Step 2 — Per-requirement transform and score** (`match_requirement`):
For each RFP requirement:
1. Transform `requirement_text` into the vectorizer's feature space → `req_vec` (shape `1 × n_features`)
2. Compute `cosine_similarity(req_vec, proposal_matrix)` → score array of length `n_sections`
3. Select `best_idx = argmax(scores)` → highest-scoring proposal section
4. Collect top-3 alternatives (`argsort(scores)[::-1][:3]`)
5. Call `classify_compliance(best_score)` → status string

**Step 3 — Result assembly** (`run_full_match`):
Iterates all RFP requirements, collects per-requirement result dicts, assembles into `match_df`, concatenates with `rfp_df.reset_index(drop=True)`. Returns enriched DataFrame (12 columns on sample data).

---

## Compliance Status Reference

Thresholds are defined as `COMPLIANCE_THRESHOLDS` in `src/matcher.py` and can be adjusted without changing function code.

| Status | Threshold | Display Color | Icon | Meaning |
|---|---|---|---|---|
| `COMPLIANT` | similarity >= 0.25 | `#2ecc71` (green) | ✅ | Requirement is clearly addressed in the matched section |
| `PARTIAL` | 0.12 <= similarity < 0.25 | `#f39c12` (amber) | ⚠️ | Some topical overlap; likely insufficient coverage |
| `NON-COMPLIANT` | 0.04 <= similarity < 0.12 | `#e67e22` (orange) | 🔶 | Minimal or tangential match — response needs to be written |
| `MISSING` | similarity < 0.04 | `#e74c3c` (red) | ❌ | No meaningful overlap found in any proposal section |

**Compliance score formula** (`compute_summary`):
```
compliance_score = (COMPLIANT × 1.0 + PARTIAL × 0.5) / total_requirements × 100
```
PARTIAL requirements receive half credit. The score is rounded to one decimal place.

**Sample data result:** 17 COMPLIANT + 7 PARTIAL + 1 NON-COMPLIANT = 82.0% on the bundled sample files.

---

## UI Section Inventory

The Streamlit app (`app/main.py`) has seven UI sections rendered in order:

| # | Section | Primary Widget(s) | Input | Output |
|---|---|---|---|---|
| 1 | Compliance score banner | `st.markdown` (inline HTML) | `summary["compliance_score"]` | Gradient card: score %, color-coded verdict (Strong / Needs Work / Critical Gaps) |
| 2 | KPI strip | 6 × `st.metric()` | `summary` dict | Total Requirements, Compliant, Partial, Non-Compliant, Missing, Mandatory Gaps |
| 3 | Charts row | `px.pie`, `px.bar` | `matrix_df` | Donut (overall status distribution) + Stacked bar (compliance by RFP volume) |
| 4 | Compliance matrix table | `st.dataframe` with `.style` | `filtered` DataFrame | 8-column styled table; MISSING rows sorted first; similarity scores color-coded |
| 5 | Gap analysis panel | `st.expander` per gap | `mandatory_gaps` DataFrame | Expandable cards: requirement text, best match, remediation guidance |
| 6 | Requirement detail view | `st.selectbox` | `matrix_df["req_id"]` | Requirement text, matched proposal content, top-3 alternatives, status card |
| 7 | Export row | 2 × `st.download_button` | `filtered`, `gaps` DataFrames | `compliance_matrix.csv` (8 cols), `gap_report.csv` (8 cols) |

**Sidebar controls:**
- Data source radio (`Sample RFP + Proposal` / `Upload files`) — drives `run_sample_analysis()` vs direct `run_full_match(rfp_df, proposal_df)` path
- Volume multiselect — filters `filtered` DataFrame
- Requirement type multiselect (`Mandatory` / `Desirable`) — filters `filtered` DataFrame
- Status multiselect — filters `filtered` DataFrame

Filters apply to the compliance matrix table, gap analysis panel, and export outputs. `compute_summary()` always runs on the full `matrix_df` (unfiltered), so the KPI strip reflects full-matrix statistics regardless of filter state.

---

## Data Path

`data_loader.py` resolves data files relative to the src directory:
```python
DATA_DIR = Path(__file__).parent.parent / "data"
```

Sample files are at `data/sample_rfp_requirements.csv` and `data/sample_proposal_sections.csv` in the repository root. This path is intentional — migrating to `data/sample/` would require modifying the frozen library.

---

## Design Decisions

**1. COMPLIANCE_THRESHOLDS as a top-level constant**

The four threshold values are defined as a named dict at module level in `src/matcher.py`, not as magic numbers inside `classify_compliance()`. This allows threshold adjustment (e.g., for calibration against labeled training data) without modifying function logic.

**2. No external API**

The matching engine uses scikit-learn's `TfidfVectorizer` and `cosine_similarity`. No paid API, no LLM, no external service. The tool runs fully offline from two CSV files — appropriate for proposal environments where NDA restrictions may limit internet access or external data transmission.

**3. Hub-and-spoke module architecture**

None of the three `src` modules import from each other. `app/main.py` is the hub that imports from all three and orchestrates the data flow. This means each module can be imported and tested in isolation without pulling in the full stack.

**4. Extra input columns are passed through, not dropped**

`data_loader.py` validates that required columns are present but does not drop extra columns (e.g., `page_ref`, `shall_shall_not`). These pass through to the enriched DataFrame. The `MATRIX_COLS` list in `app/main.py` controls which columns are shown in the display table.
