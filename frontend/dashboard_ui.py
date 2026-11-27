import streamlit as st
import pandas as pd
import plotly.express as px

from app.database import load_findings
from agents.remediation_agent import (
    generate_remediation_plans
)


COLORS = {
    "Compliant": "#16A34A",
    "Non-compliant": "#DC2626",
    "Partially compliant": "#F59E0B",
    "Insufficient evidence": "#94A3B8",
    "Approved": "#16A34A",
    "Edited": "#2563EB",
    "Rejected": "#DC2626",
    "Pending": "#F59E0B"
}

def metric_card(label, value, icon, color, description):

    html = f"""
        <div class="kpi-card" style="border-top:4px solid {color}">
        <div class="kpi-icon">{icon}</div>
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-description">{description}</div>
        </div>
        """

    st.markdown(html, unsafe_allow_html=True)

def render_dashboard():

    documents = st.session_state.get(
        "documents", []
    )

    obligations = st.session_state.get(
        "obligations", []
    )

    findings = load_findings()

    active_findings = [
        f for f in findings
        if f.get("review_status") != "Rejected"
    ]

    gaps = [
        f for f in active_findings
        if f.get("status") in [
            "Non-compliant",
            "Partially compliant"
        ]
    ]

    pending = [
        f for f in findings
        if f.get("review_status") in [
            "Pending", "Edited"
        ]
    ]

    approved = [
        f for f in findings
        if f.get("review_status") == "Approved"
    ]

    plans = generate_remediation_plans(
        findings
    )

    overdue = [
        p for p in plans
        if p.get("action_status") == "Overdue"
    ]

    # Header

    st.markdown("""
    <div class="ai-banner">
    <h3>Executive Compliance Overview</h3>
    <p>Intelligent regulatory change management powered by Gemini and LangGraph.</p>
    </div>
    """, unsafe_allow_html=True)

    # KPI cards

    c1, c2, c3, c4 = st.columns(4)

    with c1:

        metric_card(
            "Total Circulars",
            len(documents),
            "📄",
            "#2563EB",
            "Processed regulatory documents"
        )

    with c2:

        metric_card(
            "Obligations Extracted",
            len(obligations),
            "📚",
            "#7C3AED",
            "Saved regulatory requirements"
        )

    with c3:

        metric_card(
            "Compliance Gaps",
            len(gaps),
            "⚠️",
            "#DC2626",
            "Identified control gaps"
        )

    with c4:

        metric_card(
            "Pending Reviews",
            len(pending),
            "👤",
            "#F59E0B",
            "Awaiting officer approval"
        )

    st.write("")

    # Empty state

    if not findings:

        st.info(
            "Run a compliance assessment "
            "to populate the dashboard."
        )

        return

    df = pd.DataFrame(findings)

    # Charts

    left, right, actions = st.columns(
        [1.2, 1.2, 1]
    )

    with left:

        with st.container(border=True):

            st.subheader("Compliance Status")

            chart_df = pd.DataFrame(
                active_findings
            )

            if not chart_df.empty:

                status_df = (
                    chart_df["status"]
                    .value_counts()
                    .rename_axis("Status")
                    .reset_index(name="Count")
                )

                fig = px.pie(
                    status_df,
                    names="Status",
                    values="Count",
                    hole=0.65,
                    color="Status",
                    color_discrete_map=COLORS
                )

                fig.update_traces(
                    textinfo="percent"
                )

                fig.update_layout(
                    height=280,
                    margin=dict(
                        l=10, r=10,
                        t=10, b=10
                    ),
                    paper_bgcolor="rgba(0,0,0,0)",
                    showlegend=True,
                    legend=dict(
                        orientation="h",
                        y=-0.15
                    )
                )

                st.plotly_chart(
                    fig,
                    width="stretch"
                )

            else:

                st.info(
                    "No active findings"
                )

    with right:

        with st.container(border=True):

            st.subheader("Officer Review Status")

            review_df = (
                df["review_status"]
                .value_counts()
                .rename_axis("Status")
                .reset_index(name="Count")
            )

            fig = px.bar(
                review_df,
                x="Status",
                y="Count",
                color="Status",
                color_discrete_map=COLORS,
                text="Count"
            )

            fig.update_layout(
                height=280,
                showlegend=False,
                margin=dict(
                    l=10, r=10,
                    t=10, b=10
                ),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis_title=None,
                yaxis_title=None,
                yaxis=dict(dtick=1)
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

    with actions:

        with st.container(border=True):

            st.subheader("Next Actions")

            st.warning(
                f"{len(pending)} findings "
                "require officer review"
            )

            st.error(
                f"{len(gaps)} compliance gaps "
                "identified"
            )

            st.info(
                f"{len(plans)} remediation "
                "plans available"
            )

            if overdue:

                st.error(
                    f"{len(overdue)} actions overdue"
                )

            else:

                st.success(
                    "No approved actions overdue"
                )

    # Findings table

    st.subheader(
        "Recent Compliance Findings"
    )

    columns = [
        "finding_id",
        "requirement",
        "status",
        "severity",
        "owner",
        "review_status"
    ]

    display_df = df.reindex(
        columns=columns
    ).copy()

    display_df.columns = [
        "Finding ID",
        "Requirement",
        "Compliance Status",
        "Severity",
        "Owner",
        "Review Status"
    ]

    def highlight_status(value):

        colors = {
            "Compliant": "#DCFCE7",
            "Non-compliant": "#FEE2E2",
            "Partially compliant": "#FEF3C7",
            "Insufficient evidence": "#E2E8F0",
            "Approved": "#DCFCE7",
            "Pending": "#FEF3C7",
            "Rejected": "#FEE2E2",
            "Edited": "#DBEAFE",
            "High": "#FEE2E2",
            "Medium": "#FEF3C7",
            "Low": "#DCFCE7"
        }

        color = colors.get(
            value, "#FFFFFF"
        )

        return (
            f"background-color: {color};"
            "color: #14213D;"
            "font-weight: 600;"
        )

    styled_df = display_df.style.map(
        highlight_status,
        subset=[
            "Compliance Status",
            "Severity",
            "Review Status"
        ]
    )

    st.dataframe(
        styled_df,
        width="stretch",
        hide_index=True
    )

    # Department overview

    st.subheader(
        "Department Risk Overview"
    )

    if gaps:

        gap_df = pd.DataFrame(gaps)

        owner_df = (
            gap_df["owner"]
            .value_counts()
            .rename_axis("Department")
            .reset_index(name="Gaps")
        )

        fig = px.bar(
            owner_df,
            x="Gaps",
            y="Department",
            orientation="h",
            text="Gaps",
            color_discrete_sequence=[
                "#2563EB"
            ]
        )

        fig.update_layout(
            height=260,
            margin=dict(
                l=10, r=10,
                t=10, b=10
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            yaxis_title=None,
            xaxis=dict(dtick=1)
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    else:

        st.success(
            "No active compliance gaps"
        )

    # Workflow summary

    st.subheader("Governance Summary")

    a, b, c = st.columns(3)

    a.metric(
        "Approved Findings",
        len(approved)
    )

    b.metric(
        "Remediation Plans",
        len(plans)
    )

    c.metric(
        "Overdue Actions",
        len(overdue)
    )

    st.markdown("""
    <div class="ai-banner">
    <h3>Agentic AI Workflow</h3>
    <p>Regulatory ingestion → Obligation extraction → Policy retrieval → Gap analysis → Remediation → Human review</p>
    <p>Powered by LangGraph, Gemini, RAG and SQLite.</p>
    </div>
    """, unsafe_allow_html=True)

    st.caption(
        "AI-generated assessments require human "
        "validation before regulatory decisions."
    )