
import streamlit as st


def apply_theme():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

        :root {
            --bg: #08090b;
            --panel: #111317;
            --panel2: #191c21;
            --border: #292d34;
            --white: #ffffff;
            --muted: #a1a6af;
            --soft: #d8dbe0;
        }

        html, body, [class*="css"], [data-testid="stApp"] {
            font-family: 'DM Sans', sans-serif !important;
        }

        .stApp {
            background: var(--bg);
            color: var(--white);
        }

        [data-testid="stHeader"] {
            background: rgba(8,9,11,0.96);
        }

        [data-testid="stSidebar"] {
            background: #0e1013;
            border-right: 1px solid var(--border);
        }

        [data-testid="stSidebar"] > div:first-child {
            padding-top: 1.5rem;
        }

        h1 {
            font-size: 2.5rem !important;
            font-weight: 800 !important;
            letter-spacing: -1.2px;
            color: #fff !important;
        }

        h2 {
            font-size: 1.8rem !important;
            font-weight: 700 !important;
            color: #fff !important;
        }

        h3 {
            font-size: 1.2rem !important;
            font-weight: 700 !important;
            color: #fff !important;
        }

        p, label, li, .stMarkdown {
            color: #e2e4e8;
        }

        [data-testid="stMetric"] {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 15px;
            padding: 20px;
        }

        [data-testid="stMetricLabel"] {
            color: var(--muted) !important;
            font-size: 0.9rem !important;
        }

        [data-testid="stMetricValue"] {
            color: white !important;
            font-size: 2rem !important;
            font-weight: 800 !important;
        }

        .stButton > button,
        .stDownloadButton > button {
            background: #fff;
            color: #090a0c;
            border: 1px solid #fff;
            border-radius: 10px;
            min-height: 43px;
            font-weight: 700;
            transition: 0.2s ease;
        }

        .stButton > button:hover,
        .stDownloadButton > button:hover {
            background: #d9dce1;
            color: #000;
            border-color: #d9dce1;
        }

        .stButton > button:disabled {
            background: #353940;
            color: #8b9098;
            border-color: #353940;
        }

        .stTextInput input,
        .stTextArea textarea,
        .stSelectbox div[data-baseweb="select"],
        .stNumberInput input {
            background: #171a1f !important;
            color: white !important;
            border-color: #343941 !important;
            border-radius: 9px !important;
        }

        [data-baseweb="popover"],
        [data-baseweb="menu"] {
            background: #171a1f !important;
        }

        [data-testid="stExpander"] {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 12px;
        }

        [data-testid="stDataFrame"] {
            border: 1px solid var(--border);
            border-radius: 12px;
        }

        [data-testid="stProgressBar"] > div > div {
            background: #fff;
        }

        [data-testid="stAlert"] {
            border-radius: 10px;
        }

        hr {
            border-color: var(--border);
        }

        .cx-brand {
            font-size: 1.25rem;
            font-weight: 800;
            letter-spacing: 1px;
            color: white;
        }

        .cx-eyebrow {
            color: #a1a6af;
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 2px;
            text-transform: uppercase;
        }

        .cx-muted {
            color: #a1a6af;
            font-size: 0.9rem;
        }

        .cx-panel {
            background: #111317;
            border: 1px solid #292d34;
            padding: 22px;
            border-radius: 15px;
        }

        .cx-hero {
            background: linear-gradient(135deg, #171a1f, #0d0f12);
            border: 1px solid #30343b;
            border-radius: 20px;
            padding: 32px;
            margin-bottom: 20px;
        }

        .cx-hero h1 {
            margin-bottom: 8px;
        }

        .cx-login {
            max-width: 500px;
            margin: 4rem auto;
            padding: 35px;
            background: #111317;
            border: 1px solid #292d34;
            border-radius: 20px;
        }

        .cx-footer {
            color: #777e88;
            text-align: center;
            font-size: 0.78rem;
            padding: 20px 0;
        }

        .cx-nav-label {
            color: #8f96a0;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 1.5px;
            margin-top: 15px;
        }

        [data-testid="stSidebar"] .stButton > button {
            background: transparent;
            color: #e6e8eb;
            border: 1px solid transparent;
            text-align: left;
            justify-content: flex-start;
        }

        [data-testid="stSidebar"] .stButton > button:hover {
            background: #202329;
            border-color: #343941;
            color: white;
        }

        [data-testid="stImage"] img {
            border-radius: 14px;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )


def section_heading(number, title, subtitle=""):
    st.markdown(
        f"""
        <div class="cx-eyebrow">WORKSPACE / {number}</div>
        <h1>{title}</h1>
        <p class="cx-muted">{subtitle}</p>
        """,
        unsafe_allow_html=True,
    )


def sidebar_navigation():
    st.sidebar.markdown(
        '<div class="cx-brand">⚙ CHANGEOVERX</div>',
        unsafe_allow_html=True,
    )
    st.sidebar.caption("Industrial productivity platform")
