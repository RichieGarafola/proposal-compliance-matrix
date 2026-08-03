"""
Proposal Compliance Matrix Generator — Streamlit Application

Helps GovCon proposal teams verify that every RFP requirement has
a corresponding response in the proposal, flagging gaps before submission.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.data_loader import load_rfp_requirements, load_proposal_sections
from src.matcher import run_full_match
from src.matrix_builder import (
    build_matrix, compute_summary, volume_summary,
    get_gap_report, STATUS_COLORS, STATUS_ICONS,
)

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Proposal Compliance Matrix",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    div[data-testid="stMetricValue"] { font-size: 2rem; }
    .gap-highlight { background-color: rgba(231,76,60,0.1); border-left: 4px solid #e74c3c; padding: 8px; border-radius: 4px; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📋 Compliance Matrix")
    st.markdown("---")

    st.subheader("Data Source")
    use_sample = st.radio("Load data from:", ["Sample RFP + Proposal", "Upload files"], index=0)

    rfp_df = proposal_df = None

    if use_sample == "Sample RFP + Proposal":
        try:
            rfp_df      = load_rfp_requirements()
            proposal_df = load_proposal_sections()
        except Exception as e:
            st.error(str(e))
    else:
        rfp_file = st.file_uploader("Upload RFP Requirements CSV", type="csv", key="rfp")
        prop_file = st.file_uploader("Upload Proposal Sections CSV", type="csv", key="prop")
        if rfp_file and prop_file:
            try:
                from io import StringIO
                rfp_df      = load_rfp_requirements(StringIO(rfp_file.read().decode("utf-8")))
                proposal_df = load_proposal_sections(StringIO(prop_file.read().decode("utf-8")))
            except Exception as e:
                st.error(str(e))

    st.markdown("---")
    st.subheader("Filters")
    filter_volume = st.multiselect(
        "Volume",
        options=rfp_df["volume"].unique().tolist() if rfp_df is not None else [],
        default=rfp_df["volume"].unique().tolist() if rfp_df is not None else [],
    )
    filter_type = st.multiselect(
        "Requirement Type",
        options=["Mandatory", "Desirable"],
        default=["Mandatory", "Desirable"],
    )
    filter_status = st.multiselect(
        "Show Status",
        options=["COMPLIANT", "PARTIAL", "NON-COMPLIANT", "MISSING"],
        default=["COMPLIANT", "PARTIAL", "NON-COMPLIANT", "MISSING"],
    )

# ── Main ───────────────────────────────────────────────────────────────────────
st.title("Proposal Compliance Matrix Generator")
st.markdown("Automatically map every RFP requirement to the best-matching proposal section "
            "using TF-IDF similarity scoring — then surface gaps before submission.")

if rfp_df is None or proposal_df is None:
    st.info("Select **Sample RFP + Proposal** in the sidebar or upload your own CSV files.")
    st.stop()

# ── Run matcher ────────────────────────────────────────────────────────────────
@st.cache_data
def run_sample_analysis():
    rfp_d   = load_rfp_requirements()
    prop_d  = load_proposal_sections()
    matched = run_full_match(rfp_d, prop_d)
    return build_matrix(matched), prop_d


if use_sample == "Sample RFP + Proposal":
    matrix_df, proposal_loaded = run_sample_analysis()
else:
    matched = run_full_match(rfp_df, proposal_df)
    matrix_df = build_matrix(matched)
    proposal_loaded = proposal_df

# Apply filters
filtered = matrix_df.copy()
if filter_volume:
    filtered = filtered[filtered["volume"].isin(filter_volume)]
if filter_type:
    filtered = filtered[filtered["requirement_type"].isin(filter_type)]
if filter_status:
    filtered = filtered[filtered["compliance_status"].isin(filter_status)]

summary = compute_summary(matrix_df)  # always compute on full matrix

# ── Compliance score banner ────────────────────────────────────────────────────
score      = summary["compliance_score"]
score_color = "#2ecc71" if score >= 80 else "#f39c12" if score >= 60 else "#e74c3c"
verdict     = "Strong" if score >= 80 else "Needs Work" if score >= 60 else "Critical Gaps"

st.markdown(f"""
<div style="background:linear-gradient(135deg,#1e2a3a,#2c3e50);
            border-radius:10px; padding:20px; margin-bottom:20px;
            border-left:6px solid {score_color};">
    <div style="font-size:1rem; color:#aaa;">Overall Compliance Score</div>
    <div style="font-size:3rem; font-weight:700; color:{score_color};">{score:.1f}%</div>
    <div style="color:#ccc;">{verdict} — {summary['mandatory_gaps']} mandatory gap(s) require immediate attention</div>
</div>
""", unsafe_allow_html=True)

# ── KPI strip ──────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Total Requirements", summary["total_requirements"])
k2.metric("✅ Compliant",        summary["compliant"])
k3.metric("⚠️ Partial",          summary["partial"])
k4.metric("🔶 Non-Compliant",    summary["non_compliant"])
k5.metric("❌ Missing",           summary["missing"])
k6.metric("🔴 Mandatory Gaps",   summary["mandatory_gaps"])

st.markdown("---")

# ── Charts ─────────────────────────────────────────────────────────────────────
ch1, ch2 = st.columns(2)

with ch1:
    status_counts = matrix_df["compliance_status"].value_counts().reset_index()
    status_counts.columns = ["status", "count"]
    fig_donut = px.pie(
        status_counts, values="count", names="status",
        color="status", color_discrete_map=STATUS_COLORS,
        hole=0.5,
        title="Compliance Status Distribution",
    )
    fig_donut.update_layout(height=320, legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(fig_donut, use_container_width=True)

with ch2:
    vol_df = volume_summary(matrix_df)
    fig_vol = px.bar(
        vol_df,
        x="volume",
        y=["COMPLIANT", "PARTIAL", "NON-COMPLIANT", "MISSING"],
        color_discrete_map=STATUS_COLORS,
        title="Compliance by RFP Volume",
        labels={"value": "Requirements", "variable": "Status", "volume": ""},
        barmode="stack",
    )
    fig_vol.update_layout(height=320, legend=dict(orientation="h", y=-0.25))
    st.plotly_chart(fig_vol, use_container_width=True)

# ── Main compliance matrix table ───────────────────────────────────────────────
st.markdown("---")
st.subheader("Compliance Matrix")

MATRIX_COLS = [
    "req_id", "volume", "section", "requirement_type",
    "requirement_text", "display_status", "matched_section_title", "similarity_score",
]
display_cols = [c for c in MATRIX_COLS if c in filtered.columns]

def style_status(val):
    for status, color in STATUS_COLORS.items():
        if status in str(val):
            return f"color: {color}; font-weight: bold"
    return ""

def style_score(val):
    if not isinstance(val, (int, float)):
        return ""
    if val >= 0.25:
        return "color: #2ecc71"
    if val >= 0.12:
        return "color: #f39c12"
    return "color: #e74c3c"

styled = (
    filtered[display_cols]
    .style
    .map(style_status, subset=["display_status"])
    .map(style_score, subset=["similarity_score"])
    .format({"similarity_score": "{:.3f}"})
)
st.dataframe(styled, use_container_width=True, height=450)

# ── Gap analysis tab ───────────────────────────────────────────────────────────
st.markdown("---")
st.subheader("Gap Analysis — Action Items")

gaps = get_gap_report(matrix_df)
mandatory_gaps = gaps[gaps["requirement_type"] == "Mandatory"]

if mandatory_gaps.empty:
    st.success("No mandatory gaps detected. All SHALL requirements have at least partial coverage.")
else:
    st.error(f"{len(mandatory_gaps)} mandatory requirement(s) are MISSING or NON-COMPLIANT. "
             "These must be addressed before submission.")

    for _, gap in mandatory_gaps.iterrows():
        icon  = STATUS_ICONS.get(gap["compliance_status"], "❓")
        color = STATUS_COLORS.get(gap["compliance_status"], "#999")
        with st.expander(f"{icon} {gap['req_id']} — {gap['section']}"):
            st.markdown(f"**Status:** <span style='color:{color};font-weight:bold'>"
                        f"{gap['compliance_status']}</span>", unsafe_allow_html=True)
            st.markdown(f"**Requirement:** {gap['requirement_text']}")
            st.markdown(f"**Best proposal match:** {gap['matched_section_title']} "
                        f"(score: {gap['similarity_score']:.3f})")
            st.markdown("**Action required:** Write a new proposal section or strengthen "
                        f"existing content in **{gap['matched_section_title']}** to directly "
                        "address this requirement using the RFP's exact language.")

if not gaps[gaps["requirement_type"] == "Desirable"].empty:
    st.markdown("**Desirable (SHOULD) gaps:**")
    des_gaps = gaps[gaps["requirement_type"] == "Desirable"]
    for _, gap in des_gaps.iterrows():
        st.markdown(f"- {gap['req_id']}: {gap['requirement_text'][:100]}… "
                    f"({gap['compliance_status']})")

# ── Requirement detail ─────────────────────────────────────────────────────────
st.markdown("---")
st.subheader("Requirement Detail View")

req_options = matrix_df["req_id"].tolist()
sel_req = st.selectbox("Select requirement:", req_options)
req_row = matrix_df[matrix_df["req_id"] == sel_req].iloc[0]

d1, d2 = st.columns([3, 1])
with d1:
    status_color = STATUS_COLORS.get(req_row["compliance_status"], "#999")
    st.markdown(f"**{req_row['req_id']} — {req_row['section']}**")
    st.markdown(f"Type: `{req_row['requirement_type']}` | Volume: `{req_row['volume']}`")
    st.markdown(f"**Requirement:** {req_row['requirement_text']}")
    st.markdown(f"**Best match:** {req_row['matched_section_title']} "
                f"(similarity: {req_row['similarity_score']:.3f})")

    # Show the matched proposal section content
    matched = proposal_loaded[proposal_loaded["section_id"] == req_row["matched_section_id"]]
    if not matched.empty:
        st.markdown("**Proposal response:**")
        st.info(matched["content_summary"].iloc[0])

with d2:
    status = req_row["compliance_status"]
    icon   = STATUS_ICONS.get(status, "")
    st.markdown(f"""
    <div style="border:2px solid {status_color}; border-radius:8px;
                padding:16px; text-align:center; margin-top:10px;">
        <div style="font-size:2rem;">{icon}</div>
        <div style="font-size:1.1rem; font-weight:700; color:{status_color};">{status}</div>
        <div style="font-size:0.85rem; color:#aaa; margin-top:6px;">
            Score: {req_row['similarity_score']:.3f}
        </div>
    </div>
    """, unsafe_allow_html=True)

# ── Export ─────────────────────────────────────────────────────────────────────
st.markdown("---")
export_cols = [
    "req_id", "volume", "section", "requirement_type", "requirement_text",
    "compliance_status", "matched_section_title", "similarity_score",
]
ec = [c for c in export_cols if c in filtered.columns]

col_e1, col_e2 = st.columns(2)
with col_e1:
    st.download_button(
        "Download Full Compliance Matrix (CSV)",
        data=filtered[ec].to_csv(index=False),
        file_name="compliance_matrix.csv",
        mime="text/csv",
    )
with col_e2:
    st.download_button(
        "Download Gap Report (CSV)",
        data=gaps.to_csv(index=False),
        file_name="gap_report.csv",
        mime="text/csv",
    )
