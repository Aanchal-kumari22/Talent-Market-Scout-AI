"""Static CSS only; never interpolate user or API strings into HTML."""
import streamlit as st


def apply_theme():
    st.markdown('''<style>
    .block-container {max-width: 1330px; padding-top: 2.4rem; padding-bottom: 3rem;}
    [data-testid="stSidebar"] {border-right: 1px solid #DDE5EC;}
    [data-testid="stMetric"] {background:#FFFFFF;border:1px solid #DFE7EE;
      padding:16px 18px;border-radius:14px;min-height:115px;}
    [data-testid="stMetricLabel"] {color:#52677A;}
    [data-testid="stMetricValue"] {font-size:1.75rem;letter-spacing:-.04em;}
    .scout-hero {background:linear-gradient(115deg,#102A40,#174B53);color:#FFFFFF;
      padding:28px 30px;border-radius:18px;margin-bottom:1.2rem;}
    .scout-kicker {font-size:.75rem;letter-spacing:.15em;color:#A5E9D8;font-weight:700;}
    .scout-title {font-size:2.05rem;font-weight:700;line-height:1.2;margin:.55rem 0;}
    .scout-sub {color:#D5E6EC;font-size:.98rem;max-width:720px;line-height:1.55;}
    div[data-testid="stVerticalBlockBorderWrapper"] {border-radius:14px;}
    button[data-baseweb="tab"] {font-weight:600;}
    </style>''', unsafe_allow_html=True)


def hero():
    st.markdown('''<div class="scout-hero"><div class="scout-kicker">TALENT INTELLIGENCE / RESEARCH WORKSPACE</div>
    <div class="scout-title">Scout the market. Hire with evidence.</div>
    <div class="scout-sub">Turn a hiring request into a traceable market brief — from role clarification and real job advertisements to compensation and skill intelligence.</div></div>''', unsafe_allow_html=True)
