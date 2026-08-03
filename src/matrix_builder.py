"""
Build the compliance matrix and compute summary statistics.

The matrix is the deliverable — a table where every row is an RFP requirement
and every column tells the reviewer: what did we say, and is it enough?
"""

import pandas as pd


STATUS_COLORS = {
    "COMPLIANT":     "#2ecc71",
    "PARTIAL":       "#f39c12",
    "NON-COMPLIANT": "#e67e22",
    "MISSING":       "#e74c3c",
}

STATUS_ICONS = {
    "COMPLIANT":     "✅",
    "PARTIAL":       "⚠️",
    "NON-COMPLIANT": "🔶",
    "MISSING":       "❌",
}

DISPLAY_ORDER = ["MISSING", "NON-COMPLIANT", "PARTIAL", "COMPLIANT"]


def build_matrix(matched_df: pd.DataFrame) -> pd.DataFrame:
    """
    Produce the compliance matrix with display-ready columns.
    Rows are sorted: MISSING first, then NON-COMPLIANT, PARTIAL, COMPLIANT.
    """
    df = matched_df.copy()
    df["status_icon"]  = df["compliance_status"].map(STATUS_ICONS)
    df["display_status"] = df["status_icon"] + " " + df["compliance_status"]

    status_order = {s: i for i, s in enumerate(DISPLAY_ORDER)}
    df["_sort"] = df["compliance_status"].map(status_order).fillna(99)
    df = df.sort_values("_sort").drop(columns=["_sort"]).reset_index(drop=True)
    return df


def compute_summary(matrix_df: pd.DataFrame) -> dict:
    total       = len(matrix_df)
    counts      = matrix_df["compliance_status"].value_counts().to_dict()
    mandatory   = matrix_df[matrix_df["requirement_type"] == "Mandatory"]
    gaps        = matrix_df[matrix_df["compliance_status"].isin(["MISSING", "NON-COMPLIANT"])]
    mandatory_gaps = mandatory[mandatory["compliance_status"].isin(["MISSING", "NON-COMPLIANT"])]

    compliance_score = (
        counts.get("COMPLIANT", 0) * 1.0 +
        counts.get("PARTIAL", 0)   * 0.5
    ) / total * 100 if total > 0 else 0

    return {
        "total_requirements":   total,
        "compliant":            counts.get("COMPLIANT", 0),
        "partial":              counts.get("PARTIAL", 0),
        "non_compliant":        counts.get("NON-COMPLIANT", 0),
        "missing":              counts.get("MISSING", 0),
        "total_gaps":           len(gaps),
        "mandatory_gaps":       len(mandatory_gaps),
        "compliance_score":     round(compliance_score, 1),
    }


def volume_summary(matrix_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregated compliance counts per RFP volume."""
    grp = matrix_df.groupby(["volume", "compliance_status"]).size().unstack(fill_value=0)
    for col in ["COMPLIANT", "PARTIAL", "NON-COMPLIANT", "MISSING"]:
        if col not in grp.columns:
            grp[col] = 0
    grp = grp[["COMPLIANT", "PARTIAL", "NON-COMPLIANT", "MISSING"]]
    grp["Total"] = grp.sum(axis=1)
    return grp.reset_index()


def get_gap_report(matrix_df: pd.DataFrame) -> pd.DataFrame:
    """Return only the gaps (MISSING + NON-COMPLIANT) for the gap analysis tab."""
    gaps = matrix_df[matrix_df["compliance_status"].isin(["MISSING", "NON-COMPLIANT"])].copy()
    return gaps[["req_id", "volume", "section", "requirement_type",
                 "requirement_text", "compliance_status", "matched_section_title",
                 "similarity_score"]].reset_index(drop=True)
