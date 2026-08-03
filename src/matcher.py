"""
TF-IDF cosine similarity matcher.

For each RFP requirement, finds the most relevant proposal section
and returns a similarity score (0.0 – 1.0).

No paid API required — uses scikit-learn's TfidfVectorizer.
"""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


COMPLIANCE_THRESHOLDS = {
    "COMPLIANT":     0.25,   # cosine similarity >= 0.25  → fully addressed
    "PARTIAL":       0.12,   # 0.12 – 0.24               → partially addressed
    "NON-COMPLIANT": 0.04,   # 0.04 – 0.11               → minimal coverage
    # below 0.04             →                              MISSING
}


def build_tfidf_matrix(proposal_sections: pd.DataFrame) -> tuple:
    """
    Fit a TF-IDF vectorizer on proposal content and return
    (vectorizer, proposal_matrix, section_ids).
    """
    texts = proposal_sections["content_summary"].tolist()
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        stop_words="english",
        min_df=1,
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform(texts)
    return vectorizer, matrix, proposal_sections["section_id"].tolist()


def match_requirement(
    requirement_text: str,
    vectorizer: TfidfVectorizer,
    proposal_matrix,
    section_ids: list[str],
    proposal_df: pd.DataFrame,
) -> dict:
    """
    Find the best-matching proposal section for one requirement.
    Returns similarity score, matched section id, and compliance status.
    """
    req_vec = vectorizer.transform([requirement_text])
    scores  = cosine_similarity(req_vec, proposal_matrix).flatten()

    best_idx   = int(np.argmax(scores))
    best_score = float(scores[best_idx])
    best_sid   = section_ids[best_idx]

    # Retrieve the section title for display
    match = proposal_df[proposal_df["section_id"] == best_sid]
    best_title = match["section_title"].iloc[0] if not match.empty else best_sid

    # Top-3 alternatives (for detail view)
    top3_idx = np.argsort(scores)[::-1][:3]
    alternatives = [
        {"section_id": section_ids[i], "score": round(float(scores[i]), 4)}
        for i in top3_idx
    ]

    status = classify_compliance(best_score)

    return {
        "similarity_score":    round(best_score, 4),
        "matched_section_id":  best_sid,
        "matched_section_title": best_title,
        "compliance_status":   status,
        "top_alternatives":    alternatives,
    }


def classify_compliance(score: float) -> str:
    if score >= COMPLIANCE_THRESHOLDS["COMPLIANT"]:
        return "COMPLIANT"
    if score >= COMPLIANCE_THRESHOLDS["PARTIAL"]:
        return "PARTIAL"
    if score >= COMPLIANCE_THRESHOLDS["NON-COMPLIANT"]:
        return "NON-COMPLIANT"
    return "MISSING"


def run_full_match(
    rfp_df: pd.DataFrame,
    proposal_df: pd.DataFrame,
) -> pd.DataFrame:
    """Match every RFP requirement against the proposal. Returns enriched rfp_df."""
    vectorizer, matrix, section_ids = build_tfidf_matrix(proposal_df)

    results = []
    for _, row in rfp_df.iterrows():
        match = match_requirement(
            row["requirement_text"], vectorizer, matrix, section_ids, proposal_df
        )
        results.append(match)

    match_df = pd.DataFrame(results)
    return pd.concat([rfp_df.reset_index(drop=True), match_df], axis=1)
