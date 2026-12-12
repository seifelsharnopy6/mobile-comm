"""
styles.py
Custom CSS and small HTML helpers that give the app a card-based look.
"""

import streamlit as st

CSS = """
<style>
.block-container {padding-top: 2rem; max-width: 1200px;}

.hero {
    background: linear-gradient(120deg, #1E3A8A 0%, #2563EB 60%, #38BDF8 100%);
    color: white; padding: 1.6rem 2rem; border-radius: 16px; margin-bottom: 1.2rem;
}
.hero h1 {color: white; margin: 0; font-size: 1.9rem;}
.hero p  {color: #DBEAFE; margin: .4rem 0 0 0; font-size: .95rem;}

.card {
    background: white; border: 1px solid #E5E7EB; border-radius: 14px;
    padding: 1rem 1.2rem; box-shadow: 0 1px 3px rgba(0,0,0,.06); height: 100%;
}
.card .label {color: #6B7280; font-size: .8rem; text-transform: uppercase; letter-spacing: .04em;}
.card .value {color: #111827; font-size: 1.7rem; font-weight: 700; margin-top: .2rem;}
.card .sub   {color: #6B7280; font-size: .78rem; margin-top: .15rem;}
.card.green  {border-left: 6px solid #16A34A;}
.card.amber  {border-left: 6px solid #F59E0B;}
.card.red    {border-left: 6px solid #DC2626;}
.card.blue   {border-left: 6px solid #2563EB;}

.section-title {font-size: 1.25rem; font-weight: 700; margin: 1.6rem 0 .6rem 0; color: #1E3A8A;}
.note {color: #4B5563; font-size: .9rem;}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title, subtitle):
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def section(title):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)


def card(label, value, sub="", color="blue"):
    """Render one metric card. color: blue, green, amber or red."""
    st.markdown(
        f'<div class="card {color}"><div class="label">{label}</div>'
        f'<div class="value">{value}</div><div class="sub">{sub}</div></div>',
        unsafe_allow_html=True,
    )
