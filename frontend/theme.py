import streamlit as st


def apply_theme():

    st.markdown("""
    <style>

    /* Main application */

    .stApp {
        background-color: #F4F7FC;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1600px;
    }

    h1, h2, h3 {
        color: #14213D !important;
        font-weight: 700 !important;
    }

    /* Sidebar */

    [data-testid="stSidebar"] {
        background: linear-gradient(
            180deg,
            #101C3D 0%,
            #172B57 100%
        );
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span {
        color: #E2E8F0 !important;
    }

    [data-testid="stSidebar"] div[role="radiogroup"] {
        gap: 8px;
    }

    [data-testid="stSidebar"] div[role="radiogroup"] label {
        padding: 10px;
        border-radius: 8px;
    }

    [data-testid="stSidebar"] div[role="radiogroup"] label:hover {
        background-color: #294577;
    }

    /* Buttons */

    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        min-height: 42px;
    }

    .stButton > button[kind="primary"] {
        background: linear-gradient(
            90deg,
            #2563EB,
            #4338CA
        );
        color: white;
        border: none;
    }

    .stDownloadButton > button {
        border-radius: 8px;
        font-weight: 600;
    }

    /* Metric cards */

    [data-testid="stMetric"] {
        background-color: white;
        padding: 20px;
        border-radius: 14px;
        border: 1px solid #E2E8F0;
        box-shadow: 0 3px 10px
            rgba(15,23,42,0.05);
    }

    [data-testid="stMetricValue"] {
        color: #14213D;
        font-weight: 700;
    }

    /* Expandable cards */

    [data-testid="stExpander"] {
        background-color: white;
        border-radius: 10px;
    }

    /* Tables */

    [data-testid="stDataFrame"] {
        background-color: white;
        border-radius: 10px;
    }

    /* Dashboard custom cards */

    .kpi-card {
        background: white;
        padding: 20px;
        border-radius: 14px;
        border: 1px solid #E2E8F0;
        box-shadow: 0 3px 12px
            rgba(15,23,42,0.06);
        min-height: 135px;
    }

    .kpi-icon {
        font-size: 24px;
    }

    .kpi-label {
        font-size: 14px;
        color: #64748B;
        margin-top: 6px;
    }

    .kpi-value {
        font-size: 34px;
        font-weight: 700;
        color: #14213D;
    }

    .kpi-description {
        font-size: 12px;
        color: #64748B;
    }

    .ai-banner {
        background: linear-gradient(
            120deg,
            #172B57,
            #4338CA
        );
        padding: 24px;
        border-radius: 14px;
        color: white;
        margin-bottom: 20px;
    }

    .ai-banner h3 {
        color: white !important;
        margin: 0;
    }

    .ai-banner p {
        color: #E0E7FF;
        margin-bottom: 0;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] {
        background-color: #1E315A !important;
    }

    [data-testid="stSidebar"] summary {
        background-color: #1E315A !important;
        border-radius: 8px;
        color: white !important;
    }

    [data-testid="stSidebar"] summary:hover {
        background-color: #294577 !important;
    }

    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #E2E8F0 !important;
    }

    [data-testid="stSidebar"] input {
        color: #14213D !important;
    }
    </style>
    """, unsafe_allow_html=True)