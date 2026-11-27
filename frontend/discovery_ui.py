import streamlit as st
import pandas as pd
import plotly.express as px

import tempfile

from pathlib import Path

from agents.data_discovery_agent import (
    scan_dataframe,
    scan_sqlite
)


BASE = Path(__file__).resolve().parents[1]

SAMPLE_DB = BASE / "data/sample_bank.db"


def render_discovery():

    st.markdown("""
<div class="ai-banner">
<h3>Personal Data Discovery</h3>
<p>Identify personal information and potential privacy risks across enterprise data.</p>
</div>
""", unsafe_allow_html=True)

    st.caption(
        "Local privacy assessment | "
        "No data sent to Gemini"
    )

    st.info(
        "Use synthetic or authorized datasets only. "
        "The report contains field classifications, "
        "not raw personal information."
    )

    source = st.radio(
        "Select Data Source",
        [
            "Sample Banking Database",
            "Upload SQLite / CSV / Excel"
        ],
        horizontal=True
    )

    uploaded = None

    if source == "Sample Banking Database":

        st.success(
            "Sample banking database selected"
        )

    else:

        uploaded = st.file_uploader(
            "Upload dataset",
            type=["db", "sqlite", "csv", "xlsx"]
        )

    if st.button(
        "Run Privacy Discovery Scan",
        type="primary"
    ):

        try:

            with st.spinner(
                "Analyzing data fields..."
            ):

                results = []

                if source == "Sample Banking Database":

                    if not SAMPLE_DB.exists():

                        raise ValueError(
                            "Run generate_sample_database.py first"
                        )

                    results = scan_sqlite(
                        SAMPLE_DB
                    )

                elif uploaded is None:

                    raise ValueError(
                        "Please upload a dataset"
                    )

                elif uploaded.name.lower().endswith(".csv"):

                    df = pd.read_csv(
                        uploaded,
                        nrows=20
                    )

                    results = scan_dataframe(
                        df,
                        uploaded.name
                    )

                elif uploaded.name.lower().endswith(".xlsx"):

                    sheets = pd.read_excel(
                        uploaded,
                        sheet_name=None,
                        nrows=20
                    )

                    for name, df in sheets.items():

                        results.extend(
                            scan_dataframe(
                                df, name
                            )
                        )

                else:

                    with tempfile.TemporaryDirectory() as folder:

                        path = (
                            Path(folder)
                            / "uploaded.db"
                        )

                        path.write_bytes(
                            uploaded.getvalue()
                        )

                        results = scan_sqlite(
                            path
                        )

                st.session_state.discovery_results = (
                    results
                )

            st.success(
                "Privacy discovery scan completed"
            )

        except Exception as error:

            st.error(str(error))

    results = st.session_state.get(
        "discovery_results", []
    )

    if not results:

        return

    df = pd.DataFrame(results)

    personal = df[
        df["personal_data"] == True
    ]

    high_risk = df[
        df["risk"] == "High"
    ]

    st.divider()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Tables Scanned",
        df["table"].nunique()
    )

    c2.metric(
        "Columns Analyzed",
        len(df)
    )

    c3.metric(
        "Potential Personal Fields",
        len(personal)
    )

    c4.metric(
        "High-Risk Fields",
        len(high_risk)
    )

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.subheader("Privacy Risk Distribution")

            risk_df = (
                df["risk"]
                .value_counts()
                .rename_axis("Risk")
                .reset_index(name="Fields")
            )

            fig = px.pie(
                risk_df,
                names="Risk",
                values="Fields",
                hole=0.6,
                color="Risk",
                color_discrete_map={
                    "High": "#DC2626",
                    "Medium": "#F59E0B",
                    "Low": "#16A34A"
                }
            )

            fig.update_layout(
                height=300,
                margin=dict(
                    l=10, r=10,
                    t=10, b=10
                )
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

    with right:

        with st.container(border=True):

            st.subheader("Personal Data Categories")

            if not personal.empty:

                category_df = (
                    personal["classification"]
                    .value_counts()
                    .rename_axis("Category")
                    .reset_index(name="Fields")
                )

                fig = px.bar(
                    category_df,
                    x="Fields",
                    y="Category",
                    orientation="h",
                    color_discrete_sequence=[
                        "#2563EB"
                    ]
                )

                fig.update_layout(
                    height=300,
                    margin=dict(
                        l=10, r=10,
                        t=10, b=10
                    )
                )

                st.plotly_chart(
                    fig,
                    width="stretch"
                )

            else:

                st.info(
                    "No potential personal data identified"
                )

    st.subheader(
        "Discovered Data Fields"
    )

    filter_option = st.selectbox(
        "Filter by Risk",
        ["All", "High", "Medium", "Low"]
    )

    filtered = df.copy()

    if filter_option != "All":

        filtered = filtered[
            filtered["risk"] == filter_option
        ]

    def highlight_risk(value):

        colors = {
            "High": "#FEE2E2",
            "Medium": "#FEF3C7",
            "Low": "#DCFCE7"
        }

        return (
            f"background-color: "
            f"{colors.get(value, '#FFFFFF')};"
            "color: #14213D;"
        )

    display = filtered[[
        "table",
        "column",
        "classification",
        "risk",
        "detection_method",
        "recommendation"
    ]]

    styled = display.style.map(
        highlight_risk,
        subset=["risk"]
    )

    st.dataframe(
        styled,
        width="stretch",
        hide_index=True
    )

    st.subheader(
        "Recommended Privacy Controls"
    )

    if not personal.empty:

        for action in sorted(
            personal["recommendation"].unique()
        ):

            st.markdown(f"- {action}")

    st.warning(
        "Discovery results are heuristic indicators "
        "for privacy officer review. They do not "
        "constitute a DPDP compliance determination."
    )

    st.download_button(
        "Download Privacy Discovery Report",
        data=df.to_csv(index=False),
        file_name="privacy_discovery_report.csv",
        mime="text/csv"
    )