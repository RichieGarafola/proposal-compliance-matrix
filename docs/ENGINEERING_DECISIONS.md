# Engineering Decisions — Proposal Compliance Matrix

---

## ED-1: TF-IDF cosine similarity for compliance matching

**Decision:** The matching engine uses scikit-learn's `TfidfVectorizer` with cosine similarity to score how well each RFP requirement maps to proposal sections. All processing is local — no external API, no LLM.

**Alternative considered:** Exact keyword matching (checking whether specific words from the requirement appear in proposal text) or embedding-based semantic similarity via an external API.

**Why TF-IDF was chosen:** Exact keyword matching fails on paraphrasing — a proposal section about "risk mitigation approach" may address "contractor performance management" without sharing those exact words. TF-IDF captures topical overlap via term weighting: terms that appear frequently in a specific requirement but rarely across all proposal sections receive higher weight, making them reliable discriminators. This provides better recall than keyword matching without the cost and connectivity requirements of an LLM embedding API. For a tool intended for proposal environments where NDA restrictions may limit internet access, offline operation is not optional — it is a hard constraint.

---

## ED-2: Four-status compliance taxonomy with calibrated thresholds

**Decision:** Each requirement is classified into one of four statuses — COMPLIANT (≥0.25), PARTIAL (≥0.12), NON-COMPLIANT (≥0.04), MISSING (<0.04) — based on the cosine similarity score of the best-matching proposal section.

**Alternative considered:** A binary COVERED/NOT-COVERED classification, or a continuous score with no category labels.

**Why four statuses were chosen:** Binary classification discards information that proposal teams need. A requirement with a 0.22 similarity score means something different from one at 0.03 — the first needs strengthening, the second needs a section written from scratch. The PARTIAL status is specifically designed for the common scenario where a proposal section mentions the relevant topic but at insufficient depth. The remediation actions for PARTIAL and MISSING are different: PARTIAL requires revision; MISSING requires new content. The thresholds were calibrated against the 25-requirement sample dataset to produce meaningful separations on the score distribution produced by TF-IDF on proposal-quality text.

---

## ED-3: `COMPLIANCE_THRESHOLDS` as a top-level constant

**Decision:** The four threshold values are defined as a named dict at module level in `src/matcher.py`, not embedded in `classify_compliance()` as if-else literals.

**Alternative considered:** Hardcoded literals inside the classification function.

**Why the constant was chosen:** Thresholds on TF-IDF similarity scores are not mathematical constants — they are calibration choices that depend on the vocabulary and length characteristics of the proposal text. A team recalibrating for a different contract type should be able to adjust the thresholds in one location without reading the classification logic. Placing the dict at module level also means it appears in the module reference table and is documented in the architecture doc, making the calibration choices explicit and auditable.

---

## ED-4: Hub-and-spoke module architecture

**Decision:** None of the three `src` modules import from each other. `app/main.py` is the hub; it imports from all three. The data flow is: `data_loader → matcher → matrix_builder → Streamlit`.

**Alternative considered:** A single large `compliance.py` module, or chained imports where `matrix_builder.py` imports from `matcher.py`.

**Why hub-and-spoke was chosen:** Inter-module imports create test setup complexity — to test `matrix_builder.py` you must also set up whatever `matcher.py` needs. With hub-and-spoke, each module can be tested with simple in-memory DataFrames that the test creates directly. The 35-test suite uses this structure: `test_matcher.py`, `test_matrix_builder.py`, and `test_data_loader.py` each create their own fixtures without importing each other's logic. Adding a new check type or changing the scoring model in `scorer.py` does not require touching `data_loader.py` or `matcher.py`.

---

## ED-5: Compliance score gives PARTIAL requirements half credit

**Decision:** The compliance score formula is `(COMPLIANT × 1.0 + PARTIAL × 0.5) / total_requirements × 100`. PARTIAL requirements count as 50% rather than 0%.

**Alternative considered:** PARTIAL counts as COMPLIANT (full credit) or as non-compliant (zero credit).

**Why half credit was chosen:** A requirement where the proposal has some topical overlap but insufficient coverage is not the same as a missing requirement. Government evaluators typically give partial credit on compliance matrices — a section that addresses the topic but lacks required detail is scored differently from a section with no relevant content at all. Setting PARTIAL to 0.5 reflects this distinction. It also creates a more meaningful score gradient: a proposal with 20 COMPLIANT, 5 PARTIAL, and 0 MISSING scores 91.7%, while one with 10 COMPLIANT, 15 PARTIAL, and 0 MISSING scores 87.5% — both credible but distinct.

---

## ED-6: Extra input columns passed through, not dropped

**Decision:** `data_loader.py` validates required columns but does not call `df[required_cols]` — extra columns in the input CSVs (e.g., `page_ref`, `priority`, `shall_shall_not`) pass through into the enriched DataFrame. The display table in `app/main.py` is controlled by `MATRIX_COLS`, which selects which columns to show.

**Alternative considered:** Drop all columns not in the required schema immediately after validation.

**Why pass-through was chosen:** Real RFP tracking documents contain more fields than the minimum schema. A team that adds a `page_ref` column to track which pages of the RFP each requirement appears on should not lose that information after upload. The pass-through design means the tool preserves all source data, and the `MATRIX_COLS` display filter can be adjusted to expose additional fields without changing the data loading logic.

---

*This document is a repository artifact and may be committed to the published repository.*
