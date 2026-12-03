import sqlite3
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import io
import re
import uuid
from html import escape
from datetime import datetime
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)

from ai_engine import (
    generate_insights,
    ask_business_assistant,
    generate_restock_advice,
    interpret_sale_message,
    generate_business_report,
)
from analytics import (
    get_product_performance,
    get_low_stock,
    get_business_summary,
    get_sales_trend,
    get_stock_forecast,
)
from database import create_tables, connect, seed_demo_data
from subscription_ui import render_subscription_page


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Tengesa AI",
    page_icon="assets/tengesa_favicon.png",
    layout="wide"
)
create_tables()
seed_demo_data()
st.warning(
    "Public demo: use sample information only. All visitors share this demo data. "
    "EcoCash payments and subscriptions are simulated; no real transactions occur."
)


# ============================================================
# GLOBAL DESIGN SYSTEM
# ============================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

    :root {
        --tengesa-ink: #142638;
        --tengesa-muted: #526779;
        --tengesa-accent: #087F5B;
        --tengesa-border: #E2EAF0;
        --tengesa-surface: #FFFFFF;
        --tengesa-shadow: 0 10px 28px rgba(20, 38, 56, 0.06);
    }

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background:
            radial-gradient(circle at 92% 0%, rgba(16, 185, 129, 0.055), transparent 30rem),
            #F3F6FA;
        color: #172B3A;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        max-width: 1520px;
        padding-top: 1.45rem;
        padding-bottom: 3.25rem;
    }

    h1, h2, h3 {
        color: #142638 !important;
        font-weight: 800 !important;
        letter-spacing: -0.6px;
    }

    p, label, .stCaption {
        color: #526779;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #FFFFFF 0%, #FBFDFC 100%);
        border: 1px solid var(--tengesa-border);
        border-radius: 18px;
        padding: 19px 21px;
        box-shadow: var(--tengesa-shadow);
        min-height: 115px;
    }

    [data-testid="stMetricLabel"] {
        color: #647887 !important;
        font-size: 11px !important;
        font-weight: 750 !important;
        letter-spacing: 0.035em;
    }

    [data-testid="stMetricValue"] {
        color: var(--tengesa-ink) !important;
        font-size: 28px !important;
        font-weight: 800 !important;
        letter-spacing: -0.025em;
    }

    [data-testid="stMetricDelta"] {
        font-size: 11px !important;
    }

    .stButton > button,
    .stFormSubmitButton > button {
        background: linear-gradient(135deg, #087F5B, #0AA67F);
        color: #FFFFFF;
        border: 1px solid rgba(8, 127, 91, 0.16);
        border-radius: 12px;
        min-height: 44px;
        padding: 9px 17px;
        font-weight: 700;
        box-shadow: 0 5px 14px rgba(8, 127, 91, 0.14);
    }

    .stButton > button:hover,
    .stFormSubmitButton > button:hover {
        background: linear-gradient(135deg, #066849, #078C6B);
        color: #FFFFFF;
        border-color: rgba(8, 127, 91, 0.28);
        transform: translateY(-1px);
        box-shadow: 0 8px 20px rgba(8, 127, 91, 0.2);
    }

    .stTextInput input,
    .stNumberInput input,
    .stTextArea textarea,
    [data-baseweb="select"] > div {
        background: #FFFFFF;
        border-radius: 11px;
        border-color: #DCE5EC;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid var(--tengesa-border);
        border-radius: 15px;
        overflow: hidden;
        background: var(--tengesa-surface);
        box-shadow: 0 7px 20px rgba(20, 38, 56, 0.045);
    }

    [data-testid="stPlotlyChart"] {
        background: var(--tengesa-surface);
        border: 1px solid var(--tengesa-border);
        border-radius: 18px;
        padding: 10px 12px 7px;
        box-shadow: 0 9px 24px rgba(20, 38, 56, 0.055);
    }

    [data-testid="stAlert"] {
        border-radius: 13px;
    }

    [data-testid="stExpander"] {
        border: 1px solid var(--tengesa-border);
        border-radius: 14px;
        background: #FFFFFF;
    }

    hr {
        border-color: var(--tengesa-border);
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0B1724 0%, #10283A 100%);
        border-right: 1px solid #294556;
        color: #EAF2F7;
    }

    [data-testid="stSidebar"] [data-testid="stSidebarHeader"] {
        padding: 0.35rem 0.75rem;
        min-height: 3.5rem;
    }

    [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        padding-top: 0.35rem;
    }

    /* Keep Streamlit's native collapse and expand controls prominent. */
    button[aria-label="Collapse sidebar"],
    button[aria-label="Expand sidebar"] {
        width: 44px !important;
        height: 44px !important;
        min-width: 44px !important;
        min-height: 44px !important;
        padding: 0 !important;
        color: #F8FAFC !important;
        background: #173143 !important;
        border: 1px solid #527286 !important;
        border-radius: 12px !important;
        box-shadow: 0 4px 14px rgba(2, 8, 15, 0.25);
        transition: background-color 0.18s ease, border-color 0.18s ease,
                    box-shadow 0.18s ease, transform 0.18s ease;
    }

    button[aria-label="Collapse sidebar"]:hover,
    button[aria-label="Expand sidebar"]:hover {
        color: #FFFFFF !important;
        background: #21485B !important;
        border-color: #6EE7B7 !important;
        box-shadow: 0 0 0 3px rgba(52, 211, 153, 0.16);
    }

    button[aria-label="Collapse sidebar"]:focus-visible,
    button[aria-label="Expand sidebar"]:focus-visible {
        outline: 3px solid #6EE7B7 !important;
        outline-offset: 2px !important;
        box-shadow: 0 0 0 5px rgba(52, 211, 153, 0.2) !important;
    }

    .brand-panel {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 10px 8px 19px 8px;
    }

    .brand-icon {
        width: 44px;
        height: 44px;
        flex: 0 0 44px;
        border-radius: 14px;
        background: linear-gradient(135deg, #10B981, #047857);
        color: #FFFFFF;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 22px;
        font-weight: 900;
        box-shadow: 0 6px 18px rgba(16, 185, 129, 0.25);
    }

    .brand-name {
        color: #FFFFFF;
        font-size: 20px;
        font-weight: 850;
        letter-spacing: 0.3px;
        line-height: 1.15;
    }

    .brand-name span {
        color: #34D399;
    }

    .brand-caption {
        color: #A8BBC8;
        font-size: 9px;
        font-weight: 750;
        letter-spacing: 1.25px;
        margin-top: 4px;
    }

    .sidebar-divider {
        height: 1px;
        background: rgba(148, 174, 190, 0.22);
        margin: 5px 0 20px 0;
    }

    .nav-heading {
        color: #91A8B8;
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 1.8px;
        padding: 0 10px 11px 10px;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] > div {
        gap: 5px;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        min-height: 42px;
        display: flex;
        align-items: center;
        background: transparent;
        border: 1px solid transparent;
        border-radius: 11px;
        padding: 8px 11px;
        transition: background-color 0.18s ease, border-color 0.18s ease,
                    box-shadow 0.18s ease;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label p {
        color: #C1CFD8 !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        line-height: 1.35 !important;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
        background: rgba(120, 158, 177, 0.12);
        border-color: rgba(120, 158, 177, 0.24);
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label:focus-within {
        outline: 2px solid #6EE7B7;
        outline-offset: 2px;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
        background: linear-gradient(100deg, rgba(7, 94, 73, 0.92), rgba(16, 75, 67, 0.84));
        border-color: rgba(52, 211, 153, 0.48);
        box-shadow: inset 3px 0 #34D399, 0 5px 16px rgba(2, 8, 15, 0.12);
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {
        color: #FFFFFF !important;
        font-weight: 750 !important;
    }

    .sidebar-bottom {
        display: flex;
        align-items: center;
        gap: 9px;
        background: rgba(255, 255, 255, 0.055);
        border: 1px solid rgba(148, 174, 190, 0.22);
        border-radius: 13px;
        padding: 12px 10px;
        margin-top: 26px;
    }

    .status-indicator {
        width: 8px;
        height: 8px;
        flex: 0 0 8px;
        border-radius: 50%;
        background: #34D399;
        box-shadow: 0 0 9px #34D399;
    }

    .status-title {
        color: #E5F3F5;
        font-size: 9px;
        font-weight: 850;
    }

    .status-subtitle {
        color: #A8BBC8;
        font-size: 9px;
        margin-top: 3px;
    }

    .status-online {
        margin-left: auto;
        color: #6EE7B7;
        font-size: 8px;
        font-weight: 850;
    }

    /* Page components */
    .page-eyebrow {
        color: #087F5B;
        font-size: 10px;
        font-weight: 850;
        letter-spacing: 2px;
        text-transform: uppercase;
        margin-bottom: 7px;
    }

    .page-subtitle {
        color: #718096;
        font-size: 13px;
        margin-top: -7px;
        margin-bottom: 22px;
    }

    .hero-panel {
        background: linear-gradient(115deg, #0B1724 0%, #075E49 100%);
        border: 1px solid rgba(110, 231, 183, 0.2);
        border-radius: 20px;
        padding: 28px 31px;
        margin-bottom: 24px;
        box-shadow: 0 15px 34px rgba(11, 23, 36, 0.12);
    }

    .hero-kicker {
        color: #A7F3D0;
        font-size: 10px;
        font-weight: 850;
        letter-spacing: 2px;
        margin-bottom: 9px;
    }

    .hero-heading {
        color: #FFFFFF;
        font-size: 29px;
        line-height: 1.2;
        font-weight: 850;
        margin-bottom: 8px;
    }

    .hero-copy {
        color: #D2E7DF;
        font-size: 13px;
        line-height: 1.6;
    }

    .section-label {
        color: #1B3447;
        font-size: 17px;
        font-weight: 800;
        margin: 12px 0 12px 0;
    }

    .mini-note {
        color: #8493A1;
        font-size: 11px;
    }

    .welcome-hero {
        background: linear-gradient(120deg, #0B1724, #075E49);
        padding: 58px 48px;
        border-radius: 24px;
        color: white;
        margin-bottom: 28px;
        border: 1px solid #1B6654;
    }

    .welcome-tag {
        color: #6EE7B7;
        font-size: 11px;
        font-weight: 850;
        letter-spacing: 3px;
        margin-bottom: 20px;
    }

    .welcome-title {
        color: #FFFFFF;
        font-size: 46px;
        line-height: 1.13;
        font-weight: 900;
        margin-bottom: 18px;
    }

    .welcome-description {
        color: #D2E7DF;
        font-size: 16px;
        line-height: 1.8;
        max-width: 720px;
    }

    .welcome-section-title {
        color: #142638;
        font-size: 25px;
        font-weight: 850;
        margin: 30px 0 7px 0;
    }

    .welcome-section-subtitle {
        color: #718096;
        font-size: 13px;
        margin-bottom: 18px;
    }

    .feature-card {
        background: linear-gradient(160deg, #FFFFFF 0%, #FBFDFC 100%);
        border: 1px solid #E3EBF0;
        border-radius: 17px;
        padding: 22px;
        min-height: 165px;
        margin-bottom: 12px;
        box-shadow: 0 7px 20px rgba(15, 35, 50, 0.045);
    }

    .feature-icon {
        font-size: 25px;
        margin-bottom: 11px;
    }

    .feature-title {
        color: #142638;
        font-size: 15px;
        font-weight: 850;
        margin-bottom: 7px;
    }

    .feature-description {
        color: #718096;
        font-size: 12px;
        line-height: 1.65;
    }

    .why-panel {
        background: #EAF5F1;
        border: 1px solid #D3EAE0;
        border-radius: 17px;
        padding: 25px;
        margin-top: 18px;
    }

    .why-item {
        color: #21483C;
        font-size: 13px;
        padding: 6px 0;
    }

    .welcome-footer {
        text-align: center;
        color: #8192A1;
        font-size: 11px;
        padding: 22px 0 4px 0;
    }

/* RESPONSIVE DESIGN AND FINAL UI POLISH */

@media (max-width: 900px) {
    .block-container {
        padding-left: 1.2rem;
        padding-right: 1.2rem;
    }

    .welcome-hero {
        padding: 35px 25px;
    }

    .welcome-title {
        font-size: 34px;
    }

    .hero-panel {
        padding: 22px;
    }

    .hero-heading {
        font-size: 24px;
    }
}

@media (max-width: 600px) {
    .block-container {
        padding-top: 1rem;
        padding-left: 0.8rem;
        padding-right: 0.8rem;
    }

    .welcome-title {
        font-size: 29px;
    }

    .welcome-description {
        font-size: 13px;
    }

    [data-testid="stMetric"] {
        padding: 12px;
        min-height: 95px;
    }

    [data-testid="stMetricValue"] {
        font-size: 21px !important;
    }

    .hero-heading {
        font-size: 21px;
    }
}

/* Consistent interaction states */
.stTextInput input:focus,
.stNumberInput input:focus,
.stTextArea textarea:focus {
    border-color: #087F5B;
    box-shadow: 0 0 0 2px rgba(8, 127, 91, 0.12);
}

.stButton > button:focus-visible,
.stFormSubmitButton > button:focus-visible {
    outline: 3px solid rgba(16, 185, 129, 0.4);
    outline-offset: 3px;
}

/* Cleaner section spacing */
[data-testid="stVerticalBlock"] > [data-testid="stHorizontalBlock"] {
    gap: 1rem;
}

/* Better table readability */
[data-testid="stDataFrame"] {
    font-size: 13px;
}

/* TENGESA AI — MOTION SYSTEM */
@keyframes contentEnter {
    from {
        opacity: 0;
        transform: translateY(12px) scale(0.99);
    }
    to {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

@keyframes sidebarEnter {
    from { opacity: 0; transform: translateX(-10px); }
    to { opacity: 1; transform: translateX(0); }
}

@keyframes brandFloat {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-3px); }
}

@keyframes brandGlow {
    0%, 100% { box-shadow: 0 0 12px rgba(16, 185, 129, 0.16); }
    50% { box-shadow: 0 0 22px rgba(16, 185, 129, 0.3); }
}

@keyframes statusPulse {
    0% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.48); }
    70% { box-shadow: 0 0 0 7px rgba(52, 211, 153, 0); }
    100% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0); }
}

@keyframes gradientDrift {
    0%, 100% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
}

@keyframes chartEnter {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
}

.main .block-container {
    animation: contentEnter 0.5s cubic-bezier(0.2, 0.7, 0.2, 1) both;
}

section[data-testid="stSidebar"] {
    animation: sidebarEnter 0.45s ease-out both;
}

.hero-panel,
.feature-card,
[data-testid="stMetric"],
[data-testid="stDataFrame"] {
    animation: contentEnter 0.55s cubic-bezier(0.2, 0.7, 0.2, 1) both;
}

.brand-icon {
    animation: brandFloat 4.5s ease-in-out infinite,
               brandGlow 4.5s ease-in-out infinite;
}

.brand-dot,
.status-indicator {
    animation: statusPulse 2.4s ease-out infinite;
}

.welcome-hero {
    background-size: 230% 230%;
    animation: gradientDrift 16s ease-in-out infinite;
}

[data-testid="stPlotlyChart"] {
    animation: chartEnter 0.6s cubic-bezier(0.2, 0.7, 0.2, 1) both;
}

.feature-card,
[data-testid="stMetric"],
.stButton > button,
.stFormSubmitButton > button,
.stTextInput input,
.stNumberInput input,
.stTextArea textarea,
.stSelectbox [data-baseweb="select"] {
    transition: transform 0.2s ease, box-shadow 0.2s ease,
                border-color 0.2s ease, background-color 0.2s ease;
}

.feature-card:hover,
[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 14px 30px rgba(8, 72, 58, 0.1);
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    transform: translateY(-2px);
}

.stButton > button:active,
.stFormSubmitButton > button:active {
    transform: translateY(0) scale(0.98);
}

.stButton > button:focus-visible,
.stFormSubmitButton > button:focus-visible,
.stTextInput input:focus-visible,
.stNumberInput input:focus-visible,
.stTextArea textarea:focus-visible {
    outline: 3px solid rgba(16, 185, 129, 0.45);
    outline-offset: 2px;
}

.stTextInput input:focus,
.stNumberInput input:focus,
.stTextArea textarea:focus,
.stSelectbox [data-baseweb="select"]:focus-within {
    border-color: #0A9A70;
    box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.13);
}

section[data-testid="stSidebar"] [role="radiogroup"] label {
    transition: background-color 0.18s ease, border-color 0.18s ease,
                box-shadow 0.18s ease;
}

section[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    transform: none;
}

button,
input,
textarea {
    -webkit-tap-highlight-color: transparent;
}

@media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
    }
}

/* FLOATING CAIMEX AI BUTTON */
.st-key-floating_ai_button {
    position: fixed;
    right: 28px;
    bottom: 25px;
    z-index: 999999;
    width: auto;
}

.st-key-floating_ai_button button {
    background: linear-gradient(135deg, #075E49, #10B981);
    color: white;
    border: 1px solid rgba(255,255,255,0.25);
    border-radius: 50px;
    padding: 13px 22px;
    min-height: 52px;
    box-shadow: 0 8px 28px rgba(7, 94, 73, 0.35);
    font-size: 14px;
    font-weight: 800;
    animation: floatingAI 3s ease-in-out infinite;
}

.st-key-floating_ai_button button:hover {
    background: linear-gradient(135deg, #064E3B, #059669);
    transform: translateY(-4px) scale(1.03);
    box-shadow: 0 12px 32px rgba(7, 94, 73, 0.45);
}

@keyframes floatingAI {
    0%, 100% {
        box-shadow: 0 8px 28px rgba(7, 94, 73, 0.30);
    }
    50% {
        box-shadow: 0 8px 34px rgba(16, 185, 129, 0.55);
    }
}

/* FLOATING CHAT PANEL */
.st-key-floating_ai_panel {
    position: fixed;
    right: 28px;
    bottom: 92px;
    width: 370px;
    max-width: calc(100vw - 35px);
    z-index: 999998;
    background: white;
    border: 1px solid #DCE8E2;
    border-radius: 18px;
    padding: 15px;
    box-shadow: 0 15px 50px rgba(11, 23, 36, 0.20);
}

@media (max-width: 600px) {
    .st-key-floating_ai_button {
        right: 14px;
        bottom: 14px;
    }

    .st-key-floating_ai_panel {
        right: 10px;
        bottom: 78px;
        width: calc(100vw - 20px);
    }
}
/* ==================================================
   FLOATING AI CHAT — TEXT VISIBILITY FIX
   ================================================== */

/* Chat panel background */
.st-key-floating_ai_panel {
    background: #FFFFFF !important;
    color: #172B24 !important;
}

/* Chat panel headings and labels */
.st-key-floating_ai_panel h1,
.st-key-floating_ai_panel h2,
.st-key-floating_ai_panel h3,
.st-key-floating_ai_panel p,
.st-key-floating_ai_panel label,
.st-key-floating_ai_panel span {
    color: #172B24 !important;
}

/* Text typed into the question box */
.st-key-floating_ai_panel input,
.st-key-floating_ai_panel textarea {
    background: #FFFFFF !important;
    color: #172B24 !important;
    -webkit-text-fill-color: #172B24 !important;
    border: 1px solid #B8C9C0 !important;
}

/* Placeholder text */
.st-key-floating_ai_panel input::placeholder,
.st-key-floating_ai_panel textarea::placeholder {
    color: #718078 !important;
    -webkit-text-fill-color: #718078 !important;
    opacity: 1 !important;
}

/* AI responses and chat messages */
.st-key-floating_ai_panel [data-testid="stChatMessage"],
.st-key-floating_ai_panel [data-testid="stMarkdownContainer"],
.st-key-floating_ai_panel [data-testid="stMarkdownContainer"] p,
.st-key-floating_ai_panel [data-testid="stMarkdownContainer"] li {
    color: #172B24 !important;
}

/* Ensure code and bold text remain readable */
.st-key-floating_ai_panel strong,
.st-key-floating_ai_panel code {
    color: #075E49 !important;
}

/* Chat buttons */
.st-key-floating_ai_panel button {
    color: #FFFFFF !important;
}
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# DATA ACCESS AND SHARED HELPERS
# ============================================================

def get_business_data():
    conn = connect()
    try:
        products_df = pd.read_sql_query("SELECT * FROM products", conn)
        sales_df = pd.read_sql_query("SELECT * FROM sales", conn)
        expenses_df = pd.read_sql_query("SELECT * FROM expenses", conn)
    finally:
        conn.close()
    return products_df, sales_df, expenses_df


def money(value):
    try:
        return f"${float(value or 0):,.2f}"
    except (TypeError, ValueError):
        return "$0.00"


def prepare_sales_frame(raw_sales, raw_products):
    """Attach readable product names and normalized date values to sales."""
    if raw_sales.empty:
        return raw_sales.copy()

    frame = raw_sales.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")

    if not raw_products.empty and "id" in raw_products.columns:
        product_names = raw_products.set_index("id")["name"].to_dict()
        frame["product_name"] = frame["product_id"].map(product_names)
    else:
        frame["product_name"] = None

    frame["product_name"] = frame["product_name"].fillna(
        "Product #" + frame["product_id"].astype(str)
    )
    frame["total"] = pd.to_numeric(frame["total"], errors="coerce").fillna(0)
    frame["quantity"] = pd.to_numeric(
        frame["quantity"], errors="coerce"
    ).fillna(0)
    frame["unit_price"] = pd.to_numeric(
        frame["unit_price"], errors="coerce"
    ).fillna(0)

    if "buying_price_at_sale" in frame.columns:
        frame["buying_price_at_sale"] = pd.to_numeric(
            frame["buying_price_at_sale"], errors="coerce"
        )
    else:
        frame["buying_price_at_sale"] = None

    return frame


def sales_gross_profit(frame, raw_products):
    if frame.empty:
        return 0.0

    working = frame.copy()

    if "buying_price_at_sale" in working.columns:
        costs = working["buying_price_at_sale"].copy()
    else:
        costs = pd.Series(index=working.index, dtype="float64")

    # Use current product cost only where a historical cost was not saved.
    if costs.isna().any() and not raw_products.empty:
        cost_lookup = raw_products.set_index("id")["buying_price"].to_dict()
        fallback = working["product_id"].map(cost_lookup)
        costs = costs.fillna(fallback)

    costs = pd.to_numeric(costs, errors="coerce").fillna(0)
    return float((working["total"] - working["quantity"] * costs).sum())


def style_plotly(fig, height=340):
    """Apply Tengesa's shared chart palette, spacing, and motion settings."""
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=16, r=22, t=18, b=16),
        paper_bgcolor="rgba(0, 0, 0, 0)",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#526779", size=12),
        title_font=dict(family="Inter, Segoe UI, sans-serif", color="#142638", size=15),
        colorway=["#087F5B", "#20A889", "#F0AE45", "#5D79D6", "#8C6AD1"],
        hoverlabel=dict(
            bgcolor="#10283A",
            bordercolor="#10283A",
            font=dict(color="#FFFFFF", family="Inter, Segoe UI, sans-serif", size=12),
            namelength=-1,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(0, 0, 0, 0)",
            borderwidth=0,
            font=dict(size=11, color="#526779"),
        ),
        transition=dict(duration=420, easing="cubic-in-out"),
    )

    horizontal_bars = any(
        getattr(trace, "orientation", None) == "h" for trace in fig.data
    )
    axis_font = dict(color="#647887", size=11)
    grid_color = "rgba(120, 139, 152, 0.16)"
    fig.update_xaxes(
        showgrid=horizontal_bars,
        gridcolor=grid_color,
        showline=False,
        linecolor="#E2EAF0",
        zeroline=False,
        tickfont=axis_font,
        title_font=dict(color="#647887", size=11),
    )
    fig.update_yaxes(
        showgrid=not horizontal_bars,
        gridcolor=grid_color,
        showline=False,
        zeroline=False,
        tickfont=axis_font,
        title_font=dict(color="#647887", size=11),
    )
    return fig


def render_page_header(kicker, title, description):
    st.markdown(
        f"""
        <div class="hero-panel">
            <div class="hero-kicker">{kicker}</div>
            <div class="hero-heading">{title}</div>
            <div class="hero-copy">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def normalize_ecocash_number(value):
    """Normalize the Zimbabwe EcoCash formats accepted in the prototype."""
    digits = re.sub(r"\D", "", str(value or ""))
    if re.fullmatch(r"07\d{8}", digits):
        return "263" + digits[1:]
    if re.fullmatch(r"263\d{9}", digits):
        return digits
    return None


def make_prototype_checkout_url(base_url, shop_name, merchant_number):
    """Build a shareable, non-secret checkout URL for the prototype QR."""
    parsed = urlsplit(str(base_url or "").strip())
    if (
        parsed.scheme.lower() != "https"
        or not parsed.netloc
        or parsed.username
        or parsed.password
    ):
        return None

    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query.update(
        {
            "checkout": "prototype",
            "shop": str(shop_name or "Tengesa AI Demo Shop")[:80],
            "merchant": str(merchant_number),
        }
    )
    return urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path or "/", urlencode(query), "")
    )


def clear_prototype_payment_result():
    st.session_state.pop("prototype_last_payment", None)


def get_prototype_catalog(products_data):
    """Read the existing product catalogue, or return clearly marked samples."""
    sample_catalog = [
        {
            "id": "demo-oil",
            "name": "Cooking oil · sample item",
            "selling_price": 3.50,
            "quantity": 12,
        },
        {
            "id": "demo-sugar",
            "name": "Sugar · sample item",
            "selling_price": 1.25,
            "quantity": 10,
        },
        {
            "id": "demo-soap",
            "name": "Laundry soap · sample item",
            "selling_price": 2.00,
            "quantity": 8,
        },
    ]

    required = {"id", "name", "selling_price", "quantity"}
    if products_data is None or products_data.empty or not required.issubset(
        products_data.columns
    ):
        return sample_catalog, True

    catalog = []
    for _, row in products_data.iterrows():
        try:
            price = float(row["selling_price"])
            quantity = int(row["quantity"])
            product_id = str(int(row["id"]))
            name = str(row["name"])
        except (TypeError, ValueError, OverflowError):
            continue

        if price > 0 and quantity > 0 and name.strip():
            catalog.append(
                {
                    "id": product_id,
                    "name": name.strip(),
                    "selling_price": price,
                    "quantity": quantity,
                }
            )

    return catalog, False


def render_prototype_customer_checkout(
    products_data, shop_name, merchant_number
):
    """Render checkout without contacting EcoCash or changing the database."""
    st.subheader("Choose what you want to buy")
    catalog, is_sample_catalog = get_prototype_catalog(products_data)

    if is_sample_catalog:
        st.info(
            "Sample catalogue and prices are shown for this prototype. "
            "They are not saved to inventory."
        )
    elif not catalog:
        st.warning("There are no in-stock products available for this checkout.")
        return

    if merchant_number:
        st.write(f"**Receiving shop:** {shop_name}")
        st.write(f"**Shop EcoCash number:** {merchant_number}")
    else:
        st.warning(
            "The shop has not added an EcoCash receiving number to this demo."
        )

    st.markdown("**Payment method**")
    with st.container(border=True):
        st.markdown(":material/account_balance_wallet:  **EcoCash**")
        st.caption("Prototype option · no live EcoCash connection")

    catalog_by_id = {item["id"]: item for item in catalog}
    selected_ids = st.multiselect(
        "Choose products",
        options=list(catalog_by_id),
        format_func=lambda item_id: (
            f"{catalog_by_id[item_id]['name']} · "
            f"{money(catalog_by_id[item_id]['selling_price'])} each"
        ),
        key="prototype_selected_product_ids",
        on_change=clear_prototype_payment_result,
        help="Prices come from the shop catalogue shown in this app.",
    )

    cart = []
    for item_id in selected_ids:
        item = catalog_by_id.get(item_id)
        if item is None:
            continue

        quantity_key = f"prototype_quantity_{item_id}"
        st.session_state.setdefault(quantity_key, 1)
        quantity = st.number_input(
            f"Quantity · {item['name']} · {item['quantity']} in stock",
            min_value=1,
            max_value=item["quantity"],
            step=1,
            key=quantity_key,
            on_change=clear_prototype_payment_result,
        )
        cart.append(
            {
                "name": item["name"],
                "quantity": int(quantity),
                "unit_price": float(item["selling_price"]),
                "line_total": int(quantity) * float(item["selling_price"]),
            }
        )

    total = sum(item["line_total"] for item in cart)
    if cart:
        with st.container(border=True):
            st.markdown("#### Your basket")
            for item in cart:
                st.write(
                    f"{item['quantity']} × {item['name']} · "
                    f"{money(item['line_total'])}"
                )
            st.metric("Amount due", money(total))
    else:
        st.caption("Choose one or more products to calculate your total.")

    customer_number = st.text_input(
        "Your EcoCash number",
        placeholder="07XXXXXXXX or 263XXXXXXXXX",
        key="prototype_customer_ecocash_number",
        on_change=clear_prototype_payment_result,
        help="Enter the number for the customer wallet in this demo.",
    )

    if st.button(
        "Simulate EcoCash payment",
        type="primary",
        width="stretch",
        disabled=not cart or total <= 0,
        key="prototype_simulate_ecocash_payment",
    ):
        normalized_customer = normalize_ecocash_number(customer_number)
        if normalized_customer is None:
            st.error("Enter a valid Zimbabwe EcoCash number to continue.")
        elif not merchant_number:
            st.error("The shop EcoCash receiving number is missing.")
        else:
            st.session_state.prototype_last_payment = {
                "reference": "DEMO-" + uuid.uuid4().hex[:10].upper(),
                "amount": float(total),
                "customer_last_four": normalized_customer[-4:],
                "items": cart.copy(),
            }

    payment_result = st.session_state.get("prototype_last_payment")
    if payment_result:
        st.success(
            "Prototype payment approved. No EcoCash request was sent, "
            "no money moved, and no sale or stock was changed."
        )
        st.write(f"**Demo reference:** {payment_result['reference']}")
        st.write(
            f"**Simulated amount:** {money(payment_result['amount'])} · "
            f"customer ending {payment_result['customer_last_four']}"
        )


def render_payment_prototype(
    products_data, buyer_mode=False, query_shop="", query_merchant=""
):
    """Seller setup and buyer checkout for the EcoCash-only prototype."""
    st.markdown("TENGESA AI  /  ECOCASH CHECKOUT PROTOTYPE")
    st.title("Tengesa AI Secure Payments")
    st.warning(
        "Prototype only: payments are simulated. This screen does not connect "
        "to EcoCash or move money.",
        title="No live payments",
    )

    if buyer_mode:
        shop_name = query_shop or "Tengesa AI Demo Shop"
        merchant_number = normalize_ecocash_number(query_merchant)
        render_prototype_customer_checkout(
            products_data, shop_name, merchant_number
        )
        return

    st.subheader("Create your shop checkout QR")
    st.caption(
        "For this prototype, shop details stay in this browser session. "
        "The receiving number is included in the QR link so the demo checkout "
        "can display it."
    )

    st.session_state.setdefault("prototype_shop_name", "Tengesa AI Demo Shop")
    st.session_state.setdefault("prototype_merchant_number", "")
    st.session_state.setdefault("prototype_public_app_url", "")

    with st.container(border=True):
        shop_name = st.text_input(
            "Shop name",
            key="prototype_shop_name",
            max_chars=80,
        )
        merchant_input = st.text_input(
            "Shop EcoCash receiving number",
            key="prototype_merchant_number",
            placeholder="07XXXXXXXX or 263XXXXXXXXX",
            help="Use the shop's own EcoCash number for this demonstration.",
        )
        public_app_url = st.text_input(
            "Public app URL",
            key="prototype_public_app_url",
            placeholder="https://your-tengesa-app.example",
            help="The URL must be reachable from the customer's phone.",
        )

    normalized_merchant = normalize_ecocash_number(merchant_input)
    if merchant_input and normalized_merchant is None:
        st.error("Enter a valid Zimbabwe EcoCash merchant number.")

    checkout_url = None
    if normalized_merchant:
        checkout_url = make_prototype_checkout_url(
            public_app_url, shop_name, normalized_merchant
        )

    if public_app_url and not checkout_url:
        st.info("Enter the deployed app's public HTTPS URL to make a scannable link.")

    if checkout_url:
        try:
            import qrcode

            qr = qrcode.QRCode(box_size=8, border=4)
            qr.add_data(checkout_url)
            qr.make(fit=True)
            qr_image = qr.make_image(fill_color="#123D30", back_color="white")
            qr_buffer = io.BytesIO()
            qr_image.save(qr_buffer, format="PNG")

            qr_col, details_col = st.columns([1, 1.5], vertical_alignment="center")
            with qr_col:
                st.image(
                    qr_buffer.getvalue(),
                    caption="Prototype shop checkout QR",
                    alt="QR code that opens this shop's Tengesa AI checkout prototype",
                    width=230,
                )
            with details_col:
                st.markdown("#### Ready to scan")
                st.write(f"**Shop:** {shop_name or 'Tengesa AI Demo Shop'}")
                st.write(f"**EcoCash receiving number:** {normalized_merchant}")
                st.link_button(
                    "Open customer checkout preview",
                    checkout_url,
                    icon=":material/open_in_new:",
                    width="stretch",
                )
        except ImportError:
            st.info(
                "Install the QR package listed in the prototype requirements "
                "file to display the checkout code."
            )

    st.divider()
    st.subheader("Customer checkout preview")
    render_prototype_customer_checkout(
        products_data,
        shop_name or "Tengesa AI Demo Shop",
        normalized_merchant,
    )


products, sales, expenses = get_business_data()
sales_all = prepare_sales_frame(sales, products)

total_revenue = float(sales["total"].sum()) if not sales.empty else 0.0
total_expenses = (
    float(expenses["amount"].sum()) if not expenses.empty else 0.0
)
units_sold = float(sales["quantity"].sum()) if not sales.empty else 0.0
gross_profit = sales_gross_profit(sales_all, products)
net_profit = gross_profit - total_expenses
low_stock_count = (
    int((products["quantity"] <= 5).sum()) if not products.empty else 0
)

prototype_checkout_route = st.query_params.get("checkout") == "prototype"


# ============================================================
# FIRST-VISIT WELCOME PAGE
# ============================================================

if "app_entered" not in st.session_state:
    st.session_state.app_entered = False

if prototype_checkout_route:
    st.session_state.app_entered = True

if not st.session_state.app_entered:
    st.markdown(
        """
        <div class="welcome-hero">
            <div class="welcome-tag">THE SMARTER WAY TO RUN YOUR BUSINESS</div>
            <div class="welcome-title">
                Your Business.<br>
                Your Intelligence.<br>
                Your Growth.
            </div>
            <div class="welcome-description">
                Meet Tengesa AI — your intelligent business management
                platform. Track sales, control inventory, understand
                your profits and make smarter decisions with the power
                of artificial intelligence.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="welcome-section-title">
            Everything your business needs. In one place.
        </div>
        <div class="welcome-section-subtitle">
            Powerful tools designed to help you take control of your business.
        </div>
        """,
        unsafe_allow_html=True,
    )

    features = [
        ("📊", "Business Dashboard",
         "See revenue, profits and business performance at a glance."),
        ("📦", "Smart Inventory",
         "Monitor stock levels and identify products that need restocking."),
        ("💰", "Sales & Expenses",
         "Record transactions and understand where your money goes."),
        ("🤖", "AI Business Assistant",
         "Ask questions and receive AI-powered business guidance."),
        ("📈", "Predictive Insights",
         "Discover sales patterns and anticipate inventory needs."),
        ("📑", "Intelligent Reports",
         "Generate reports to understand your business performance."),
    ]

    feature_columns = st.columns(3)
    for index, feature in enumerate(features):
        with feature_columns[index % 3]:
            st.markdown(
                f"""
                <div class="feature-card">
                    <div class="feature-icon">{feature[0]}</div>
                    <div class="feature-title">{feature[1]}</div>
                    <div class="feature-description">{feature[2]}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        """
        <div class="why-panel">
            <div style="font-size:22px;font-weight:850;color:#123D30;">
                Why choose Tengesa AI?
            </div>
            <div class="why-item">✓ Make decisions using your actual business data.</div>
            <div class="why-item">✓ Reduce guesswork with AI-powered insights.</div>
            <div class="why-item">✓ Manage sales, stock and expenses from one platform.</div>
            <div class="why-item">✓ Identify opportunities to improve business performance.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    _, center, _ = st.columns([1, 2, 1])
    with center:
        st.markdown(
            """
            <div style="text-align:center;color:#526779;
                        font-size:14px;margin-bottom:10px;">
                Your next level of business management starts here.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button(
            "🚀  TRANSFORM MY BUSINESS",
            width="stretch",
            type="primary",
        ):
            st.session_state.app_entered = True
            st.rerun()

    st.markdown(
        """
        <div class="welcome-footer">
            TENGESA AI • Intelligent Business Management<br>
            Empowering smarter business decisions.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

with st.sidebar:
    st.markdown(
        """
        <div class="brand-panel">
            <div class="brand-icon">T</div>
            <div>
                <div class="brand-name">TENGESA<span> AI</span></div>
                <div class="brand-caption">BUSINESS INTELLIGENCE</div>
            </div>
        </div>
        <div class="sidebar-divider"></div>
        <div class="nav-heading">WORKSPACE</div>
        """,
        unsafe_allow_html=True,
    )

    navigation = [
        "Dashboard",
        "Sales",
        "Inventory",
        "Reports",
        "AI Insights",
        "AI Assistant",
        "Stock Forecast",
        "Quick Sale",
        "Business Report",
        "Subscription",
        "Payments (Prototype)",
    ]

    nav_icons = {
        "Dashboard": "▦  Overview",
        "Sales": "↗  Sales Analytics",
        "Inventory": "▤  Inventory",
        "Reports": "▥  Financial Reports",
        "AI Insights": "✧  AI Insights",
        "AI Assistant": "◉  AI Assistant",
        "Stock Forecast": "◷  Stock Forecast",
        "Quick Sale": "⚡  Quick Sale",
        "Business Report": "◈  Intelligence Report",
        "Subscription": "▣  Subscription plans",
        "Payments (Prototype)": "◎  EcoCash Checkout (Prototype)",
    }

    if prototype_checkout_route:
        page = "Payments (Prototype)"
    else:
        page = st.radio(
            "Navigation",
            navigation,
            format_func=lambda item: nav_icons[item],
            label_visibility="collapsed",
        )

    st.markdown(
        """
        <div class="sidebar-bottom">
            <div class="status-indicator"></div>
            <div>
                <div class="status-title">CAIMEX AI ENGINE</div>
                <div class="status-subtitle">Intelligence workspace</div>
            </div>
            <div class="status-online">READY</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# DASHBOARD
# ============================================================

if page == "Dashboard":
    summary = get_business_summary()
    performance = get_product_performance()
    low_stock_data = get_low_stock()

    render_page_header(
        "TENGESA AI  /  BUSINESS INTELLIGENCE",
        "Business Overview",
        "Your business performance, insights and opportunities in one intelligent workspace.",
    )

    st.markdown("### Performance at a glance")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Revenue", money(summary["revenue"]))
    c2.metric("Gross Profit", money(summary["gross_profit"]))
    c3.metric("Net Profit", money(summary["net_profit"]))
    c4.metric("Units Sold", f"{units_sold:,.0f}")

    left, right = st.columns([1.8, 1])
    with left:
        st.markdown("### Revenue performance")
        if not sales_all.empty and sales_all["date"].notna().any():
            daily = (
                sales_all.dropna(subset=["date"])
                .groupby(sales_all.dropna(subset=["date"])["date"].dt.date)["total"]
                .sum()
                .reset_index()
            )
            daily.columns = ["Date", "Revenue"]
            fig = px.area(
                daily,
                x="Date",
                y="Revenue",
                markers=True,
                color_discrete_sequence=["#087F5B"],
            )
            fig.update_traces(
                line=dict(width=3),
                fillcolor="rgba(8,127,91,.12)",
            )
            fig = style_plotly(fig, 350)
            fig.update_layout(showlegend=False, hovermode="x unified")
            st.plotly_chart(
                fig,
                width="stretch",
                alt="Daily revenue totals by date.",
            )
        else:
            st.info("Revenue analytics will appear after you record sales.")

    with right:
        st.markdown("### Inventory overview")
        st.metric("Products registered", len(products))
        st.metric("Low-stock products", low_stock_count)
        st.metric(
            "Units currently in stock",
            int(products["quantity"].sum()) if not products.empty else 0,
        )
        if low_stock_count:
            st.warning(f"{low_stock_count} products need attention.")
        else:
            st.success("No low-stock alerts currently.")

    st.divider()
    st.markdown("### Product intelligence")
    if not performance.empty:
        product_ranking = performance.head(10).sort_values("revenue", ascending=True)
        product_chart = px.bar(
            product_ranking,
            x="revenue",
            y="name",
            orientation="h",
            color_discrete_sequence=["#087F5B"],
            text_auto=".2s",
        )
        product_chart.update_traces(textposition="outside", cliponaxis=False)
        product_chart = style_plotly(product_chart, 330)
        product_chart.update_layout(
            showlegend=False,
            xaxis_title="Revenue (USD)",
            yaxis_title="",
        )
        st.plotly_chart(
            product_chart,
            width="stretch",
            alt="Revenue generated by the ten leading products.",
        )
        st.dataframe(performance, width="stretch", hide_index=True)
    else:
        st.info("Product performance will appear when you record sales.")

    st.divider()
    st.markdown("### Recent business activity")
    if not sales_all.empty:
        recent = sales_all.sort_values("date", ascending=False).head(8)
        columns = [
            col for col in
            ["date", "product_name", "quantity", "unit_price", "total"]
            if col in recent.columns
        ]
        st.dataframe(
            recent[columns].rename(
                columns={
                    "date": "Date",
                    "product_name": "Product",
                    "quantity": "Units",
                    "unit_price": "Unit price",
                    "total": "Sale total",
                }
            ),
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No transactions recorded yet.")


# ============================================================
# SALES ANALYTICS — REDESIGNED
# ============================================================

elif page == "Sales":
    render_page_header(
        "REVENUE OPERATIONS  /  SALES INTELLIGENCE",
        "Sales Analytics",
        "Monitor revenue, understand sales patterns and identify your strongest products.",
    )

    # Sales period filter
    filter_col, info_col = st.columns([1, 2])
    with filter_col:
        period = st.selectbox(
            "Reporting period",
            ["All time", "Last 7 days", "Last 30 days", "This month"],
            index=2,
        )
    with info_col:
        st.markdown(
            '<div class="mini-note" style="padding-top:31px;">'
            'Figures below are calculated from recorded transactions.</div>',
            unsafe_allow_html=True,
        )

    filtered_sales = sales_all.copy()
    if not filtered_sales.empty:
        filtered_sales = filtered_sales.dropna(subset=["date"])
        today = pd.Timestamp(date.today())

        if period == "Last 7 days":
            start_date = today - pd.Timedelta(days=6)
            filtered_sales = filtered_sales[
                filtered_sales["date"].dt.date >= start_date.date()
            ]
        elif period == "Last 30 days":
            start_date = today - pd.Timedelta(days=29)
            filtered_sales = filtered_sales[
                filtered_sales["date"].dt.date >= start_date.date()
            ]
        elif period == "This month":
            filtered_sales = filtered_sales[
                (filtered_sales["date"].dt.year == today.year)
                & (filtered_sales["date"].dt.month == today.month)
            ]

    sales_revenue = (
        float(filtered_sales["total"].sum())
        if not filtered_sales.empty else 0.0
    )
    sales_units = (
        float(filtered_sales["quantity"].sum())
        if not filtered_sales.empty else 0.0
    )
    transaction_count = len(filtered_sales)
    average_transaction = (
        sales_revenue / transaction_count if transaction_count else 0.0
    )
    period_gross_profit = sales_gross_profit(filtered_sales, products)

    st.markdown("### Sales performance")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Revenue", money(sales_revenue))
    m2.metric("Transactions", f"{transaction_count:,}")
    m3.metric("Units sold", f"{sales_units:,.0f}")
    m4.metric("Average sale", money(average_transaction))

    m5, m6 = st.columns([1, 1])
    m5.metric("Gross profit", money(period_gross_profit))
    margin = (
        (period_gross_profit / sales_revenue * 100)
        if sales_revenue else 0
    )
    m6.metric("Gross margin", f"{margin:.1f}%")

    st.divider()

    # Trend chart and daily totals
    chart_col, insight_col = st.columns([1.8, 1])
    with chart_col:
        st.markdown("### Revenue trend")
        if not filtered_sales.empty:
            daily_sales = (
                filtered_sales.assign(
                    sale_day=filtered_sales["date"].dt.date
                )
                .groupby("sale_day", as_index=False)
                .agg(revenue=("total", "sum"), transactions=("total", "count"))
            )
            daily_sales = daily_sales.sort_values("sale_day")

            trend_fig = px.area(
                daily_sales,
                x="sale_day",
                y="revenue",
                markers=True,
                color_discrete_sequence=["#087F5B"],
                custom_data=["transactions"],
            )
            trend_fig.update_traces(
                line=dict(width=3),
                fillcolor="rgba(8,127,91,.12)",
                hovertemplate=(
                    "<b>%{x}</b><br>Revenue: $%{y:,.2f}"
                    "<br>Transactions: %{customdata[0]}<extra></extra>"
                ),
            )
            trend_fig = style_plotly(trend_fig, 365)
            trend_fig.update_layout(
                showlegend=False,
                xaxis_title="",
                yaxis_title="Revenue (USD)",
                hovermode="x",
            )
            st.plotly_chart(
                trend_fig,
                width="stretch",
                alt="Daily revenue totals for the selected period.",
            )
        else:
            st.info("No sales in this reporting period yet.")

    with insight_col:
        st.markdown("### Sales snapshot")
        if not filtered_sales.empty:
            best_day = (
                filtered_sales.assign(
                    sale_day=filtered_sales["date"].dt.date
                )
                .groupby("sale_day")["total"]
                .sum()
                .sort_values(ascending=False)
            )
            top_day = best_day.index[0]
            st.metric("Best sales day", str(top_day))
            st.metric("Best day revenue", money(best_day.iloc[0]))
            st.metric(
                "Average units / transaction",
                f"{sales_units / transaction_count:.1f}"
                if transaction_count else "0",
            )
        else:
            st.metric("Best sales day", "—")
            st.metric("Best day revenue", "$0.00")
            st.metric("Average units / transaction", "0")

    st.divider()

    # Product performance
    st.markdown("### Product performance")
    if not filtered_sales.empty:
        product_sales = (
            filtered_sales.groupby("product_name", as_index=False)
            .agg(
                revenue=("total", "sum"),
                units_sold=("quantity", "sum"),
                transactions=("total", "count"),
            )
            .sort_values("revenue", ascending=False)
        )

        product_col, ranking_col = st.columns([1.5, 1])
        with product_col:
            product_fig = px.bar(
                product_sales.head(8).sort_values("revenue"),
                x="revenue",
                y="product_name",
                orientation="h",
                text="revenue",
                color_discrete_sequence=["#0D8B68"],
            )
            product_fig.update_traces(
                texttemplate="$%{x:,.2f}",
                textposition="outside",
                cliponaxis=False,
            )
            product_fig = style_plotly(product_fig, 360)
            product_fig.update_layout(
                showlegend=False,
                xaxis_title="Revenue (USD)",
                yaxis_title="",
            )
            st.plotly_chart(
                product_fig,
                width="stretch",
                alt="The highest-revenue products in the selected period.",
            )

        with ranking_col:
            st.markdown("#### Top products")
            display_products = product_sales.head(7).copy()
            display_products["revenue"] = display_products["revenue"].map(money)
            display_products = display_products.rename(
                columns={
                    "product_name": "Product",
                    "revenue": "Revenue",
                    "units_sold": "Units",
                    "transactions": "Sales",
                }
            )
            st.dataframe(
                display_products,
                width="stretch",
                hide_index=True,
            )
    else:
        st.info("Product rankings will appear when sales are recorded.")

    st.divider()

    # Transaction history with search
    st.markdown("### Transaction history")
    if not filtered_sales.empty:
        search_text = st.text_input(
            "Search transactions",
            placeholder="Search by product name...",
            key="sales_search",
        )
        history = filtered_sales.copy()
        if search_text.strip():
            history = history[
                history["product_name"].str.contains(
                    search_text.strip(), case=False, na=False
                )
            ]

        history = history.sort_values("date", ascending=False)
        history_display = history[
            ["date", "product_name", "quantity", "unit_price", "total"]
        ].rename(
            columns={
                "date": "Date",
                "product_name": "Product",
                "quantity": "Quantity",
                "unit_price": "Unit price",
                "total": "Total",
            }
        )
        st.dataframe(
            history_display,
            width="stretch",
            hide_index=True,
        )
        st.caption(f"Showing {len(history_display)} transaction(s).")
    else:
        st.info("There are no transactions to display for this period.")

    st.divider()

    # Record a sale
    with st.expander("＋  Record a new sale", expanded=False):
        if products.empty:
            st.warning("Add products to inventory before recording sales.")
        else:
            product_rows = products.to_dict("records")
            product_ids = [int(row["id"]) for row in product_rows]
            product_lookup = {
                int(row["id"]): row for row in product_rows
            }

            with st.form("sales_record_form", clear_on_submit=True):
                selected_id = st.selectbox(
                    "Select product",
                    product_ids,
                    format_func=lambda pid: (
                        f"{product_lookup[pid]['name']} "
                        f"— {int(product_lookup[pid]['quantity'])} in stock"
                    ),
                )
                selected_product = product_lookup[selected_id]
                available = int(selected_product["quantity"])

                form_col1, form_col2 = st.columns(2)
                with form_col1:
                    sale_quantity = st.number_input(
                        "Quantity sold",
                        min_value=1,
                        max_value=max(1, available),
                        value=1,
                        step=1,
                    )
                with form_col2:
                    sale_price = st.number_input(
                        "Selling price per unit ($)",
                        min_value=0.01,
                        value=max(0.01, float(selected_product["selling_price"])),
                        step=0.10,
                    )

                st.caption(
                    f"Available stock: {available} units · "
                    f"Estimated sale total: {money(sale_quantity * sale_price)}"
                )
                submit_sale = st.form_submit_button(
                    "Record sale",
                    width="stretch",
                )

                if submit_sale:
                    if available < 1:
                        st.error("This product is out of stock.")
                    elif sale_quantity > available:
                        st.error("There is not enough stock for this sale.")
                    else:
                        sale_total = float(sale_quantity * sale_price)
                        conn = connect()
                        try:
                            cursor = conn.cursor()
                            cursor.execute(
                                """
                                INSERT INTO sales
                                (product_id, quantity, unit_price, total,
                                 buying_price_at_sale)
                                VALUES (?, ?, ?, ?, ?)
                                """,
                                (
                                    selected_id,
                                    int(sale_quantity),
                                    float(sale_price),
                                    sale_total,
                                    float(selected_product["buying_price"]),
                                ),
                            )
                            cursor.execute(
                                """
                                UPDATE products
                                SET quantity = quantity - ?
                                WHERE id = ? AND quantity >= ?
                                """,
                                (int(sale_quantity), selected_id, int(sale_quantity)),
                            )
                            if cursor.rowcount != 1:
                                raise ValueError(
                                    "Stock changed before the sale was saved. "
                                    "Refresh and try again."
                                )
                            conn.commit()
                            st.success(
                                f"Sale recorded. Revenue: {money(sale_total)}"
                            )
                            st.rerun()
                        except Exception as error:
                            conn.rollback()
                            st.error(f"Could not record sale: {error}")
                        finally:
                            conn.close()


# ============================================================
# INVENTORY
# ============================================================

elif page == "Inventory":
    render_page_header(
        "STOCK CONTROL  /  OPERATIONS",
        "Inventory Management",
        "Manage products, pricing and stock availability from one workspace.",
    )

    if not products.empty:
        inv1, inv2, inv3 = st.columns(3)
        inv1.metric("Products", len(products))
        inv2.metric(
            "Total units",
            f"{int(products['quantity'].sum()):,}",
        )
        inv3.metric(
            "Low-stock items",
            int((products["quantity"] <= 5).sum()),
        )

    with st.expander("＋  Add a new product", expanded=products.empty):
        with st.form("product_form"):
            name = st.text_input("Product name")
            col1, col2 = st.columns(2)
            with col1:
                buying_price = st.number_input(
                    "Buying price ($)", min_value=0.01, step=0.10
                )
            with col2:
                selling_price = st.number_input(
                    "Selling price ($)", min_value=0.01, step=0.10
                )
            quantity = st.number_input(
                "Initial stock", min_value=0, step=1
            )
            submitted = st.form_submit_button(
                "Add product", width="stretch"
            )

            if submitted:
                if not name.strip():
                    st.error("Enter a product name.")
                elif selling_price < buying_price:
                    st.error(
                        "Selling price cannot be lower than buying price."
                    )
                else:
                    conn = connect()
                    try:
                        cursor = conn.cursor()
                        cursor.execute(
                            """
                            INSERT INTO products
                            (name, buying_price, selling_price, quantity)
                            VALUES (?, ?, ?, ?)
                            """,
                            (
                                name.strip(),
                                buying_price,
                                selling_price,
                                quantity,
                            ),
                        )
                        conn.commit()
                        st.success("Product added successfully.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Could not add product. Check whether it already exists.")
                    finally:
                        conn.close()

    st.markdown("### Current inventory")
    if not products.empty:
        inventory_display = products.copy()
        inventory_display = inventory_display.rename(
            columns={
                "name": "Product",
                "buying_price": "Buying price",
                "selling_price": "Selling price",
                "quantity": "Stock",
            }
        )
        st.dataframe(
            inventory_display,
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("No products registered yet.")


# ============================================================
# FINANCIAL REPORTS
# ============================================================

elif page == "Reports":
    render_page_header(
        "FINANCIAL CONTROL  /  REPORTING",
        "Business Reports",
        "Understand revenue, cost, profit and operating expenses.",
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Revenue", money(total_revenue))
    c2.metric("Cost of goods sold", money(total_revenue - gross_profit))
    c3.metric("Gross profit", money(gross_profit))
    c4.metric("Expenses", money(total_expenses))

    st.markdown("### Profit and expense comparison")
    report_data = pd.DataFrame(
        {
            "Category": ["Gross profit", "Operating expenses", "Net profit"],
            "Amount": [gross_profit, total_expenses, net_profit],
        }
    )
    report_fig = px.bar(
        report_data,
        x="Category",
        y="Amount",
        color="Category",
        color_discrete_sequence=["#087F5B", "#F59E0B", "#2563EB"],
        text_auto=".2s",
    )
    report_fig = style_plotly(report_fig, 340)
    report_fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="USD")
    st.plotly_chart(
        report_fig,
        width="stretch",
        alt="Gross profit, operating expenses, and net profit comparison.",
    )

    st.divider()
    st.markdown("### Record a business expense")
    with st.form("expense_form"):
        description = st.text_input("Expense description")
        amount = st.number_input(
            "Expense amount ($)", min_value=0.01, step=0.50
        )
        submitted = st.form_submit_button(
            "Save expense", width="stretch"
        )
        if submitted:
            if not description.strip():
                st.error("Enter an expense description.")
            else:
                conn = connect()
                try:
                    cursor = conn.cursor()
                    cursor.execute(
                        """
                        INSERT INTO expenses (description, amount)
                        VALUES (?, ?)
                        """,
                        (description.strip(), amount),
                    )
                    conn.commit()
                    st.success("Expense saved successfully.")
                    st.rerun()
                finally:
                    conn.close()

    if not expenses.empty:
        st.markdown("### Expense history")
        st.dataframe(
            expenses.rename(
                columns={
                    "description": "Description",
                    "amount": "Amount",
                    "date": "Date",
                }
            ),
            width="stretch",
            hide_index=True,
        )


# ============================================================
# AI INSIGHTS
# ============================================================

elif page == "AI Insights":
    render_page_header(
        "CAIMEX INTELLIGENCE  /  DECISION SUPPORT",
        "Tengesa Intelligence",
        "AI-powered recommendations based on your recorded business activity.",
    )

    summary = get_business_summary()
    performance = get_product_performance()
    low_stock_data = get_low_stock()

    c1, c2, c3 = st.columns(3)
    c1.metric("Revenue", money(summary["revenue"]))
    c2.metric("Gross profit", money(summary["gross_profit"]))
    c3.metric("Net profit", money(summary["net_profit"]))

    st.divider()
    st.markdown("### Business recommendations")
    try:
        insights = generate_insights(
            summary,
            performance,
            low_stock_data,
        )
        if insights:
            for insight in insights:
                st.info("💡 " + str(insight))
        else:
            st.info("No new recommendations are available yet.")
    except Exception as error:
        st.error(f"Could not generate insights: {error}")

    st.divider()
    st.markdown("### Product performance")
    if not performance.empty:
        st.dataframe(performance, width="stretch", hide_index=True)
        if "name" in performance.columns and "units_sold" in performance.columns:
            units_ranking = performance.sort_values("units_sold", ascending=True)
            fig = px.bar(
                units_ranking,
                x="units_sold",
                y="name",
                orientation="h",
                color_discrete_sequence=["#087F5B"],
                text_auto=True,
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            chart_height = max(330, min(620, 30 * len(units_ranking) + 100))
            fig = style_plotly(fig, chart_height)
            fig.update_layout(showlegend=False, xaxis_title="Units sold", yaxis_title="")
            st.plotly_chart(
                fig,
                width="stretch",
                alt="Units sold across the product range.",
            )
    else:
        st.info("Add products and record sales to see performance.")

    st.markdown("### Inventory alerts")
    if not low_stock_data.empty:
        st.dataframe(
            low_stock_data,
            width="stretch",
            hide_index=True,
        )
    else:
        st.success("No low-stock alerts currently.")


# ============================================================
# AI ASSISTANT
# ============================================================

elif page == "AI Assistant":
    render_page_header(
        "CAIMEX AI  /  CONVERSATIONAL INTELLIGENCE",
        "AI Business Assistant",
        "Ask questions about your business and receive data-informed guidance.",
    )

    summary = get_business_summary()
    performance = get_product_performance()
    low_stock_data = get_low_stock()

    if "tengesa_chat_history" not in st.session_state:
        st.session_state.tengesa_chat_history = []

    for message in st.session_state.tengesa_chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Ask Tengesa AI about your business...")
    if question:
        st.session_state.tengesa_chat_history.append(
            {"role": "user", "content": question}
        )
        with st.chat_message("user"):
            st.markdown(question)

        try:
            with st.spinner("Tengesa AI is analysing your business..."):
                answer = ask_business_assistant(
                    question,
                    summary,
                    performance,
                    low_stock_data,
                    st.session_state.tengesa_chat_history[:-1],
                )
            st.session_state.tengesa_chat_history.append(
                {"role": "assistant", "content": answer}
            )
            with st.chat_message("assistant"):
                st.markdown(answer)
        except Exception as error:
            st.error(f"AI Assistant error: {error}")

    if st.button("Clear conversation"):
        st.session_state.tengesa_chat_history = []
        st.rerun()


# ============================================================
# STOCK FORECAST
# ============================================================

elif page == "Stock Forecast":
    render_page_header(
        "PREDICTIVE ANALYTICS  /  INVENTORY PLANNING",
        "Stock Forecast",
        "Use recent sales patterns to estimate stock cover and identify products to replenish.",
    )

    forecast = get_stock_forecast()
    if forecast.empty:
        st.info("Add products and record sales to generate forecasts.")
    else:
        urgent = forecast[forecast["stock_status"] == "URGENT"]
        restock = forecast[forecast["recommended_order"] > 0]

        c1, c2, c3 = st.columns(3)
        c1.metric("Products analysed", len(forecast))
        c2.metric("Urgent products", len(urgent))
        c3.metric("Products to restock", len(restock))

        st.markdown("### Stock forecast")
        forecast_columns = [
            "name",
            "current_stock",
            "units_sold_30_days",
            "average_daily_sales",
            "estimated_days_remaining",
            "recommended_order",
            "stock_status",
        ]
        st.dataframe(
            forecast[[c for c in forecast_columns if c in forecast.columns]],
            width="stretch",
            hide_index=True,
        )

        st.markdown("### Restocking recommendations")
        if not restock.empty:
            for _, item in restock.iterrows():
                days = item["estimated_days_remaining"]
                days_text = "Unknown" if pd.isna(days) else f"{days:.1f} days"
                st.warning(
                    f"**{item['name']}** — {item['current_stock']} units remaining. "
                    f"Estimated stock cover: {days_text}. "
                    f"Recommended order: {int(item['recommended_order'])} units."
                )
        else:
            st.success("No additional stock orders are currently recommended.")

        st.caption(
            "Forecast assumptions: 30-day sales history and a 14-day target "
            "stock cover. Actual demand may change."
        )

        st.divider()
        st.markdown("### CAIMEX AI restocking advisor")
        if st.button("Generate AI restocking advice", type="primary"):
            try:
                with st.spinner("CAIMEX is analysing your inventory..."):
                    st.session_state.restock_advice = generate_restock_advice(
                        forecast
                    )
            except Exception as error:
                st.error(f"Could not generate advice: {error}")

        if "restock_advice" in st.session_state:
            st.markdown(st.session_state.restock_advice)


# ============================================================
# QUICK SALE
# ============================================================

elif page == "Quick Sale":
    render_page_header(
        "FAST CHECKOUT  /  AI-ASSISTED SALES",
        "Quick Sale",
        "Describe a transaction in everyday language and review it before saving.",
    )

    sale_message = st.text_area(
        "Describe what you sold",
        placeholder="Example: I sold 5 loaves of bread at $1 each.",
    )

    if st.button("Analyse sale", type="primary"):
        if not sale_message.strip():
            st.warning("Please describe the sale first.")
        else:
            try:
                with st.spinner("Tengesa AI is interpreting your sale..."):
                    st.session_state.pending_sale = interpret_sale_message(
                        sale_message,
                        products,
                    )
            except Exception as error:
                st.error(f"Could not interpret sale: {error}")

    if st.session_state.get("pending_sale"):
        pending = st.session_state.pending_sale
        conn = connect()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, name, buying_price, selling_price, quantity
                FROM products WHERE id = ?
                """,
                (pending["product_id"],),
            )
            current_product = cursor.fetchone()
        finally:
            conn.close()

        if current_product is None:
            st.error("This product no longer exists.")
            st.session_state.pending_sale = None
        else:
            product_id, product_name, buying_price, catalog_price, stock = current_product
            buying_price = float(buying_price)
            catalog_price = float(catalog_price)
            stock = int(stock)
            quantity = int(pending["quantity"])
            unit_price = (
                float(pending["unit_price"])
                if pending["unit_price"] is not None
                else catalog_price
            )
            total = quantity * unit_price

            st.markdown("### Review transaction")
            p1, p2, p3, p4 = st.columns(4)
            p1.metric("Product", product_name)
            p2.metric("Quantity", quantity)
            p3.metric("Unit price", money(unit_price))
            p4.metric("Sale total", money(total))

            st.caption(f"Available stock: {stock} units")
            if unit_price != catalog_price:
                st.warning(
                    f"Entered price differs from catalogue price "
                    f"({money(catalog_price)})."
                )

            if quantity > stock:
                st.error("Insufficient stock. This sale cannot be recorded.")
            else:
                st.info(f"Stock after sale: {stock - quantity} units.")
                if st.button("Confirm and record sale", type="primary"):
                    conn = connect()
                    try:
                        cursor = conn.cursor()
                        cursor.execute(
                            """
                            INSERT INTO sales
                            (product_id, quantity, unit_price, total,
                             buying_price_at_sale)
                            VALUES (?, ?, ?, ?, ?)
                            """,
                            (product_id, quantity, unit_price, total, buying_price),
                        )
                        cursor.execute(
                            """
                            UPDATE products
                            SET quantity = quantity - ?
                            WHERE id = ? AND quantity >= ?
                            """,
                            (quantity, product_id, quantity),
                        )
                        if cursor.rowcount != 1:
                            raise ValueError(
                                "Stock changed. Please analyse the sale again."
                            )
                        conn.commit()
                        st.session_state.pending_sale = None
                        st.success(f"Sale recorded. Revenue: {money(total)}")
                        st.rerun()
                    except Exception as error:
                        conn.rollback()
                        st.error(f"Sale could not be recorded: {error}")
                    finally:
                        conn.close()

                if st.button("Cancel sale"):
                    st.session_state.pending_sale = None
                    st.rerun()


# ============================================================
# FULL BUSINESS REPORT
# ============================================================


elif page == "Business Report":

    def create_business_report_pdf(report_text, summary):
        buffer = io.BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=20 * mm,
            leftMargin=20 * mm,
            topMargin=20 * mm,
            bottomMargin=20 * mm,
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "TengesaTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=23,
            textColor=colors.HexColor("#075E49"),
            alignment=TA_CENTER,
            spaceAfter=6,
        )

        subtitle_style = ParagraphStyle(
            "TengesaSubtitle",
            parent=styles["Normal"],
            fontSize=9,
            textColor=colors.HexColor("#64748B"),
            alignment=TA_CENTER,
            spaceAfter=15,
        )

        heading_style = ParagraphStyle(
            "ReportHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=colors.HexColor("#075E49"),
            spaceBefore=12,
            spaceAfter=7,
        )

        body_style = ParagraphStyle(
            "ReportBody",
            parent=styles["BodyText"],
            fontSize=9,
            leading=14,
            textColor=colors.HexColor("#263445"),
            spaceAfter=7,
        )

        bullet_style = ParagraphStyle(
            "ReportBullet",
            parent=body_style,
            leftIndent=14,
            firstLineIndent=-8,
        )

        story = []

        # Report branding
        story.append(Paragraph("TENGESA AI", title_style))
        story.append(
            Paragraph("BUSINESS INTELLIGENCE REPORT", subtitle_style)
        )

        story.append(
            Paragraph(
                f"Generated on {datetime.now().strftime('%d %B %Y at %H:%M')}",
                subtitle_style,
            )
        )

        story.append(
            HRFlowable(
                width="100%",
                thickness=1.5,
                color=colors.HexColor("#10B981"),
                spaceAfter=15,
            )
        )

        # Financial summary
        story.append(
            Paragraph("FINANCIAL OVERVIEW", heading_style)
        )

        financial_data = [
            ["Revenue", "Gross Profit", "Net Profit"],
            [
                f"${float(summary.get('revenue', 0) or 0):,.2f}",
                f"${float(summary.get('gross_profit', 0) or 0):,.2f}",
                f"${float(summary.get('net_profit', 0) or 0):,.2f}",
            ],
        ]

        financial_table = Table(
            financial_data,
            colWidths=[55 * mm, 55 * mm, 55 * mm],
        )

        financial_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#075E49")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("TEXTCOLOR", (0, 1), (-1, 1),
                 colors.HexColor("#075E49")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.5,
                 colors.HexColor("#DCE5E1")),
            ])
        )

        story.append(financial_table)
        story.append(Spacer(1, 18))

        # AI-generated report content
        story.append(
            Paragraph("AI BUSINESS ANALYSIS", heading_style)
        )

        for line in report_text.splitlines():

            line = line.strip()

            if not line:
                story.append(Spacer(1, 4))
                continue

            # Remove common Markdown formatting
            line = re.sub(r"^#{1,6}\s*", "", line)
            line = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
            line = re.sub(r"\*(.*?)\*", r"\1", line)
            line = line.replace("`", "")

            safe_line = escape(line)

            if line.startswith(("-", "*", "•")):
                story.append(
                    Paragraph(
                        "&#8226; " + safe_line[1:].strip(),
                        bullet_style,
                    )
                )

            elif re.match(r"^\d+[\.)]\s+", line):
                story.append(
                    Paragraph(safe_line, body_style)
                )

            elif len(line) < 100 and line.isupper():
                story.append(
                    Paragraph(safe_line, heading_style)
                )

            else:
                story.append(
                    Paragraph(safe_line, body_style)
                )

        # Footer
        story.append(Spacer(1, 20))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.7,
                color=colors.HexColor("#DCE5E1"),
            )
        )

        story.append(
            Paragraph(
                "Generated by Tengesa AI Business Intelligence. "
                "Financial figures and recommendations are based on "
                "the business information available at report generation.",
                subtitle_style,
            )
        )

        document.build(story)

        pdf_bytes = buffer.getvalue()
        buffer.close()

        return pdf_bytes


    render_page_header(
        "EXECUTIVE INTELLIGENCE / CAIMEX AI",
        "Business Intelligence Report",
        "Generate, review and download your AI-assisted business performance report.",
    )

    summary = get_business_summary()
    performance = get_product_performance()
    low_stock_data = get_low_stock()
    trend = get_sales_trend()

    c1, c2, c3 = st.columns(3)

    c1.metric("Revenue", money(summary["revenue"]))
    c2.metric("Gross profit", money(summary["gross_profit"]))
    c3.metric("Net profit", money(summary["net_profit"]))

    st.divider()

    if st.button(
        "Generate full AI business report",
        type="primary",
        width="stretch",
    ):

        try:
            with st.spinner("CAIMEX is analysing your business..."):

                st.session_state.business_report = (
                    generate_business_report(
                        summary,
                        performance,
                        low_stock_data,
                        trend,
                    )
                )

        except Exception as error:
            st.error(f"Could not generate report: {error}")

    if "business_report" in st.session_state:

        st.markdown("### Your business intelligence report")

        st.markdown(st.session_state.business_report)

        st.divider()

        try:
            pdf_file = create_business_report_pdf(
                st.session_state.business_report,
                summary,
            )

            st.download_button(
                label="Download PDF Business Report",
                data=pdf_file,
                file_name=(
                    f"Tengesa_AI_Business_Report_"
                    f"{datetime.now().strftime('%Y%m%d')}.pdf"
                ),
                mime="application/pdf",
                type="primary",
                width="stretch",
            )

            st.caption(
                "Your report is ready to download, save or share."
            )

        except Exception as error:
            st.error(f"Could not create PDF: {error}")


elif page == "Subscription":
    render_subscription_page()


elif page == "Payments (Prototype)":
    render_payment_prototype(
        products,
        buyer_mode=prototype_checkout_route,
        query_shop=st.query_params.get("shop", ""),
        query_merchant=st.query_params.get("merchant", ""),
    )


# ============================================================
# FLOATING CAIMEX AI ASSISTANT
# ============================================================

if "floating_ai_open" not in st.session_state:
    st.session_state.floating_ai_open = False

if "floating_ai_history" not in st.session_state:
    st.session_state.floating_ai_history = []


# Floating button
with st.container(key="floating_ai_button"):
    if st.button(
        "✦  Ask Tengesa AI",
        key="toggle_floating_ai",
        width="stretch",
    ):
        st.session_state.floating_ai_open = (
            not st.session_state.floating_ai_open
        )
        st.rerun()


# Floating chat window
if st.session_state.floating_ai_open:

    with st.container(key="floating_ai_panel"):

        header_col, close_col = st.columns([5, 1])

        with header_col:
            st.markdown("### ✦ CAIMEX AI")
            st.caption("Your intelligent business assistant")

        with close_col:
            if st.button("✕", key="close_floating_ai"):
                st.session_state.floating_ai_open = False
                st.rerun()

        st.divider()

        # Display conversation
        for message in st.session_state.floating_ai_history[-6:]:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # Ask a question
        with st.form("floating_ai_form", clear_on_submit=True):

            floating_question = st.text_input(
                "Your question",
                placeholder="Ask about sales, profit or stock...",
            )

            send_question = st.form_submit_button(
                "Send message",
                width="stretch",
            )

        if send_question:

            if not floating_question.strip():
                st.warning("Please enter a question.")

            else:
                st.session_state.floating_ai_history.append(
                    {
                        "role": "user",
                        "content": floating_question,
                    }
                )

                try:
                    with st.spinner("CAIMEX is thinking..."):

                        ai_summary = get_business_summary()
                        ai_performance = get_product_performance()
                        ai_low_stock = get_low_stock()

                        answer = ask_business_assistant(
                            floating_question,
                            ai_summary,
                            ai_performance,
                            ai_low_stock,
                            st.session_state.floating_ai_history[:-1],
                        )

                    st.session_state.floating_ai_history.append(
                        {
                            "role": "assistant",
                            "content": str(answer),
                        }
                    )

                except Exception as error:
                    st.error(f"CAIMEX AI error: {error}")

                st.rerun()

        if st.button(
            "Clear chat",
            key="clear_floating_ai",
        ):
            st.session_state.floating_ai_history = []
            st.rerun()


# ============================================================
# FOOTER
# ============================================================

st.divider()
st.caption(
    "Tengesa AI  |  Intelligent business management for Zimbabwean SMEs"
)
