# -*- coding: utf-8 -*-
"""
TalentMatch - AI Resume Screening & Recruitment Agent (Streamlit front end)

Integrates with the existing project modules:
    resume_parser.parse_resume(file_path)
    job_analyzer.analyze_job(text)
    matching_engine.rank_candidates(candidates, job_text, job_profile)
    ai_helpers.generate_interview_questions(candidate, job_text)
    ai_helpers.draft_shortlist_email(candidate_ids, role)

Run with:  python -m streamlit run app.py
"""

import hashlib
import hmac
import html
import inspect
import json
import os
import re
import secrets
import sqlite3
import tempfile
from contextlib import contextmanager

import pandas as pd
import streamlit as st

from resume_parser import parse_resume
from job_analyzer import analyze_job
from matching_engine import rank_candidates
from ai_helpers import generate_interview_questions, draft_shortlist_email


# ============================================================
# PAGE CONFIGURATION (must be the first Streamlit call)
# ============================================================
st.set_page_config(
    page_title="TalentMatch | Hiring Workspace",
    page_icon="✳️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ============================================================
# STREAMLIT VERSION COMPATIBILITY
# Newer Streamlit releases replace use_container_width=True with
# width="stretch". This picks whichever the installed version supports.
# ============================================================
def stretch_kwargs(func):
    try:
        params = inspect.signature(func).parameters
        if "width" in params and isinstance(params["width"].default, str):
            return {"width": "stretch"}
    except (TypeError, ValueError):
        pass
    return {"use_container_width": True}


BTN_W = stretch_kwargs(st.button)
SUBMIT_W = stretch_kwargs(st.form_submit_button)
DF_W = stretch_kwargs(st.dataframe)
DL_W = stretch_kwargs(st.download_button)


# ============================================================
# GLOBAL STYLES
# Palette: deep navy #172B3A, secondary navy #274454, teal #087E78,
# dark teal #06645F, lime #D8F36A, ivory #F5F8F7, muted #6D7D87.
# ============================================================
GLOBAL_CSS = """
:root {
    --ink: #172B3A;
    --ink-2: #274454;
    --muted: #6D7D87;
    --line: #DFE7E8;
    --paper: #F5F8F7;
    --white: #FFFFFF;
    --teal: #087E78;
    --teal-dark: #06645F;
    --teal-soft: #E2F3F0;
    --lime: #D8F36A;
    --lime-soft: #F2FAD0;
    --amber: #8A6212;
    --amber-soft: #FFF4D6;
    --rose: #A63F31;
    --rose-soft: #FCEBE7;
    --shadow: 0 10px 30px rgba(23, 43, 58, .06);
    --shadow-hover: 0 18px 40px rgba(23, 43, 58, .12);
    --ease: cubic-bezier(.2, .7, .2, 1);
}

/* ---------- Keyframes ---------- */
@keyframes tm-rise { from { opacity: 0; transform: translateY(12px); } }
@keyframes tm-fade { from { opacity: 0; } }
@keyframes tm-grow { from { width: 0; } }
@keyframes tm-shimmer { 0% { transform: translateX(-100%); } 60%, 100% { transform: translateX(100%); } }
@keyframes tm-drift { 0% { background-position: 0% 50%; } 100% { background-position: 100% 50%; } }
@keyframes tm-pulse { 0%, 100% { box-shadow: 0 0 0 0 rgba(21, 155, 130, .45); } 50% { box-shadow: 0 0 0 5px rgba(21, 155, 130, 0); } }

/* ---------- Base ---------- */
html, body, [class*="css"] {
    font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
}
.stApp { background: var(--paper); color: var(--ink); overflow-x: hidden; }
[data-testid="stSidebar"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] { display: none !important; }
header[data-testid="stHeader"] { background: rgba(245, 248, 247, .88); backdrop-filter: blur(8px); }
#MainMenu, footer { visibility: hidden; }
.block-container, [data-testid="stMainBlockContainer"] { max-width: 1400px; padding: 1.1rem 2.4rem 3rem; }
h1, h2, h3, h4, p, label, span { text-wrap: pretty; }

/* New elements ease in when a page or section first appears. */
[data-testid="stMainBlockContainer"] .element-container,
[data-testid="stMainBlockContainer"] [data-testid="stElementContainer"] {
    animation: tm-rise .42s var(--ease) backwards;
}

/* ---------- Top bar ---------- */
.tm-topline {
    display: flex; align-items: center; justify-content: space-between; gap: 1rem;
    padding: 6px 0 14px; margin-bottom: .4rem;
}
.tm-logo { display: flex; align-items: center; gap: 11px; color: var(--ink); font-size: 1.2rem; font-weight: 850; letter-spacing: -.6px; }
.tm-logo-mark {
    display: inline-flex; align-items: center; justify-content: center; width: 36px; height: 36px;
    background: var(--ink); color: var(--lime); border-radius: 11px; font-size: 1.1rem;
}
.tm-logo small { display: block; color: var(--muted); font-size: .68rem; font-weight: 600; letter-spacing: .4px; margin-top: 1px; }
.tm-status {
    display: inline-flex; align-items: center; gap: 8px; color: var(--teal-dark); background: var(--teal-soft);
    border: 1px solid #C8E8E2; border-radius: 999px; padding: 6px 12px; font-size: .74rem; font-weight: 700; white-space: nowrap;
}
.tm-dot { width: 7px; height: 7px; background: #159B82; border-radius: 50%; display: inline-block; animation: tm-pulse 2.6s ease-in-out infinite; }
.tm-account { color: var(--muted); font-size: .82rem; padding-top: 9px; overflow-wrap: anywhere; }
.tm-account b { color: var(--ink); font-weight: 700; }

/* ---------- Navigation (st.radio styled as a top nav) ---------- */
div[data-testid="stRadio"] > div { gap: 6px; flex-wrap: wrap; }
div[data-testid="stRadio"] label {
    background: #FFFFFF !important; border: 1px solid #D5E0E2 !important; border-radius: 999px !important;
    padding: 8px 15px !important; margin: 0 !important; color: var(--ink-2) !important; font-size: .83rem !important;
    font-weight: 700 !important; opacity: 1 !important; cursor: pointer;
    transition: background .18s var(--ease), border-color .18s var(--ease), transform .18s var(--ease), box-shadow .18s var(--ease);
}
div[data-testid="stRadio"] label > div:first-child:not(:has([data-testid="stMarkdownContainer"])) { display: none !important; }
div[data-testid="stRadio"] label p, div[data-testid="stRadio"] label span, div[data-testid="stRadio"] label div { color: var(--ink-2) !important; opacity: 1 !important; }
div[data-testid="stRadio"] label:hover { border-color: var(--teal) !important; transform: translateY(-1px); box-shadow: 0 6px 16px rgba(8, 126, 120, .12); }
div[data-testid="stRadio"] label:has(input:checked) {
    background: var(--ink) !important; border-color: var(--ink) !important; box-shadow: inset 0 -3px 0 var(--lime);
}
div[data-testid="stRadio"] label:has(input:checked) p,
div[data-testid="stRadio"] label:has(input:checked) span,
div[data-testid="stRadio"] label:has(input:checked) div { color: #FFFFFF !important; }
div[data-testid="stRadio"] label:has(input:focus-visible) { outline: 2px solid var(--teal); outline-offset: 2px; }

/* ---------- Hero ---------- */
.tm-hero {
    position: relative; overflow: hidden; color: #fff; border-radius: 22px; padding: 28px 32px; margin: .9rem 0 1.3rem;
    background: linear-gradient(120deg, #172B3A 0%, #274454 55%, #1B3C48 100%); background-size: 180% 180%;
    animation: tm-drift 16s ease-in-out infinite alternate; box-shadow: var(--shadow);
}
.tm-hero:after {
    content: ""; position: absolute; width: 240px; height: 240px; right: 4%; top: -125px; border-radius: 50%;
    border: 1px solid rgba(216, 243, 106, .35); box-shadow: 0 0 0 28px rgba(216, 243, 106, .04), 0 0 0 58px rgba(216, 243, 106, .03);
    pointer-events: none;
}
.tm-hero h2 { color: #fff; font-size: 1.65rem; line-height: 1.15; letter-spacing: -.8px; font-weight: 800; margin: 0 0 .5rem; position: relative; z-index: 1; padding: 0; }
.tm-hero p { color: #C7D5D9; margin: 0; font-size: .92rem; line-height: 1.6; max-width: 700px; position: relative; z-index: 1; }
.tm-hero-tag {
    display: inline-block; color: var(--ink); background: var(--lime); border-radius: 7px; font-size: .72rem; font-weight: 800;
    padding: 4px 9px; margin-bottom: 12px; position: relative; z-index: 1;
}

/* ---------- Section headings ---------- */
.tm-section-head { margin: 1.5rem 0 .75rem; }
.tm-section-head h3 { color: var(--ink); font-size: 1.12rem; font-weight: 800; margin: 0; letter-spacing: -.3px; padding: 0; }
.tm-section-head p { color: var(--muted); font-size: .82rem; margin: .22rem 0 0; }

/* ---------- Cards ---------- */
.tm-card {
    background: var(--white); border: 1px solid var(--line); border-radius: 16px; padding: 19px 21px;
    box-shadow: 0 4px 18px rgba(23, 43, 58, .035); margin-bottom: 13px;
    transition: transform .25s var(--ease), box-shadow .25s var(--ease), border-color .25s var(--ease);
}
.tm-card:hover { transform: translateY(-3px); box-shadow: var(--shadow-hover); border-color: #BFD9D6; }
.tm-card.tm-static:hover { transform: none; box-shadow: 0 4px 18px rgba(23, 43, 58, .035); border-color: var(--line); }
.tm-card h4 { margin: 0 0 .4rem; padding: 0; font-size: 1rem; font-weight: 800; color: var(--ink); letter-spacing: -.2px; }
.tm-card p { color: var(--muted); font-size: .85rem; line-height: 1.65; margin: 0 0 .5rem; }
.tm-card ul { margin: .2rem 0 .3rem 1.1rem; padding: 0; color: #46606C; font-size: .85rem; line-height: 1.7; }
.tm-label { color: var(--teal-dark); font-size: .78rem; font-weight: 750; letter-spacing: .1px; margin-bottom: .35rem; }

.tm-metric {
    background: var(--white); border: 1px solid var(--line); border-radius: 16px; padding: 18px 20px; margin-bottom: 13px;
    box-shadow: 0 4px 18px rgba(23, 43, 58, .035); animation: tm-rise .5s var(--ease) backwards;
    transition: transform .25s var(--ease), box-shadow .25s var(--ease), border-color .25s var(--ease);
}
.tm-metric:hover { transform: translateY(-3px); box-shadow: var(--shadow-hover); border-color: #BFD9D6; }
.tm-metric-icon { width: 34px; height: 34px; border-radius: 10px; background: var(--teal-soft); color: var(--teal-dark); display: flex; align-items: center; justify-content: center; font-size: 1rem; margin-bottom: 12px; }
.tm-metric-label { color: var(--muted); font-size: .78rem; font-weight: 650; }
.tm-metric-value { color: var(--ink); font-size: 1.85rem; line-height: 1.15; font-weight: 850; letter-spacing: -1px; margin-top: 5px; overflow-wrap: anywhere; }
.tm-metric-note { color: #8795A0; font-size: .74rem; margin-top: 5px; }

.tm-empty { color: var(--muted); font-size: .84rem; }
.tm-callout {
    border-left: 4px solid var(--teal); background: #EAF5F2; color: #2C5654; padding: 12px 16px; border-radius: 0 12px 12px 0;
    font-size: .84rem; line-height: 1.6; margin: .7rem 0;
}
.tm-callout.warn { border-left-color: #C28A16; background: var(--amber-soft); color: #594214; }
.tm-callout b { color: inherit; }

/* ---------- Chips and badges ---------- */
.tm-chip { display: inline-block; padding: 4px 10px; margin: 0 6px 6px 0; border-radius: 999px; font-size: .76rem; font-weight: 650; border: 1px solid transparent; }
.tm-chip-ok { background: var(--teal-soft); color: var(--teal-dark); border-color: #C3E4DE; }
.tm-chip-gap { background: var(--amber-soft); color: var(--amber); border-color: #EBD9A3; }
.tm-chip-pref { background: var(--lime-soft); color: #4C5D0C; border-color: #DDEB9C; }
.tm-chip-neutral { background: #EEF3F3; color: var(--ink-2); border-color: #DCE5E6; }
.tm-badge { display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: .74rem; font-weight: 750; background: #EEF3F3; color: var(--ink-2); }
.tm-badge-shortlisted, .tm-badge-interview { background: var(--teal-soft); color: var(--teal-dark); }
.tm-badge-selected, .tm-badge-hired { background: var(--lime); color: var(--ink); }
.tm-badge-rejected { background: var(--rose-soft); color: var(--rose); }

/* ---------- Progress bars (animated, with shimmer) ---------- */
.tm-bars { display: grid; gap: 12px; }
.tm-bar-row { display: grid; grid-template-columns: minmax(90px, 175px) 1fr auto; align-items: center; gap: 12px; font-size: .82rem; }
.tm-bar-label { color: var(--ink); font-weight: 650; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tm-bar-value { color: var(--ink-2); font-weight: 750; min-width: 48px; text-align: right; font-variant-numeric: tabular-nums; }
.tm-bar-track { height: 10px; background: #E6EEEE; border-radius: 999px; overflow: hidden; }
.tm-bar-fill {
    position: relative; overflow: hidden; height: 100%; width: var(--w); border-radius: 999px;
    background: linear-gradient(90deg, var(--teal), #19A398); animation: tm-grow .9s var(--ease) backwards; animation-delay: var(--d, 0ms);
}
.tm-bar-fill:after {
    content: ""; position: absolute; inset: 0; transform: translateX(-100%);
    background: linear-gradient(100deg, transparent 0, rgba(255, 255, 255, .4) 50%, transparent 100%);
    animation: tm-shimmer 3s ease-in-out infinite; animation-delay: var(--d, 0ms);
}
.tm-bar-fill.tone-navy { background: linear-gradient(90deg, var(--ink-2), #3E6475); }
.tm-bar-fill.tone-lime { background: linear-gradient(90deg, #B7D646, var(--lime)); }
.tm-bar-fill.tone-rose { background: linear-gradient(90deg, #C45B4B, #E08A7C); }
.tm-bar-fill.tone-amber { background: linear-gradient(90deg, #C28A16, #E4B84D); }

/* ---------- Score ring ---------- */
.tm-ring {
    position: relative; width: 88px; height: 88px; border-radius: 50%; display: grid; place-items: center; flex: 0 0 88px;
    background: conic-gradient(var(--teal) calc(var(--p) * 1%), #E3ECEC 0); animation: tm-fade .8s ease backwards;
}
.tm-ring:before { content: ""; position: absolute; inset: 9px; background: #fff; border-radius: 50%; }
.tm-ring span { position: relative; font-size: 1.15rem; font-weight: 850; color: var(--ink); letter-spacing: -.5px; }
.tm-profile-head { display: flex; align-items: center; gap: 20px; margin-bottom: 10px; flex-wrap: wrap; }
.tm-facts { display: flex; gap: 26px; flex-wrap: wrap; }
.tm-fact b { display: block; font-size: 1.15rem; color: var(--ink); font-weight: 800; letter-spacing: -.4px; }
.tm-fact span { font-size: .76rem; color: var(--muted); }

/* ---------- Workflow steps ---------- */
.tm-step-row { display: flex; gap: 14px; align-items: flex-start; padding: 10px 0; }
.tm-step-row + .tm-step-row { border-top: 1px solid var(--line); }
.tm-step-num { flex: 0 0 30px; height: 30px; border-radius: 9px; background: var(--teal-soft); color: var(--teal-dark); font-weight: 850; font-size: .8rem; display: flex; align-items: center; justify-content: center; }
.tm-step-row b { color: var(--ink); font-size: .92rem; }
.tm-step-row span { display: block; color: var(--muted); font-size: .82rem; margin-top: 2px; line-height: 1.5; }
.tm-track { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.tm-track-title { font-weight: 800; color: var(--ink); margin-top: 4px; }
.tm-track-state { font-size: .75rem; font-weight: 800; padding: 3px 9px; border-radius: 999px; background: #EEF3F3; color: #7C8B94; }
.tm-track-state.done { background: var(--lime); color: var(--ink); }

/* ---------- Interview question cards ---------- */
.tm-q { display: flex; gap: 16px; background: #fff; border: 1px solid var(--line); border-radius: 16px; padding: 18px 20px; margin-bottom: 12px; transition: transform .25s var(--ease), box-shadow .25s var(--ease), border-color .25s var(--ease); }
.tm-q:hover { transform: translateY(-2px); box-shadow: var(--shadow); border-color: #BFD9D6; }
.tm-q-num { flex: 0 0 38px; height: 38px; border-radius: 11px; background: var(--ink); color: var(--lime); font-weight: 850; font-size: .9rem; display: flex; align-items: center; justify-content: center; }
.tm-q-text { color: var(--ink); font-size: .95rem; line-height: 1.6; padding-top: 6px; }

.tm-footer { border-top: 1px solid var(--line); padding-top: 16px; margin-top: 2.2rem; color: var(--muted); font-size: .76rem; display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }

/* ---------- Streamlit widgets ---------- */
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p { color: var(--ink) !important; opacity: 1 !important; font-weight: 700 !important; }
div[data-testid="stButton"] button, div[data-testid="stDownloadButton"] button, div[data-testid="stFormSubmitButton"] button {
    min-height: 43px; border-radius: 11px; border: 1px solid var(--line); font-weight: 750; color: var(--ink); background: #fff;
    transition: background .18s var(--ease), border-color .18s var(--ease), transform .18s var(--ease), box-shadow .18s var(--ease), color .18s var(--ease);
}
div[data-testid="stButton"] button:hover, div[data-testid="stDownloadButton"] button:hover { border-color: var(--teal); color: var(--teal-dark); transform: translateY(-1px); box-shadow: 0 8px 18px rgba(8, 126, 120, .12); }
div[data-testid="stButton"] button:active { transform: translateY(0); }
div[data-testid="stButton"] button:focus-visible, div[data-testid="stDownloadButton"] button:focus-visible { outline: 2px solid var(--teal); outline-offset: 2px; }
div[data-testid="stButton"] button[kind="primary"], div[data-testid="stButton"] button[data-testid="stBaseButton-primary"],
div[data-testid="stFormSubmitButton"] button[kind="primary"] { background: var(--teal); color: #fff; border-color: var(--teal); }
div[data-testid="stButton"] button[kind="primary"]:hover, div[data-testid="stButton"] button[data-testid="stBaseButton-primary"]:hover {
    background: var(--teal-dark); border-color: var(--teal-dark); color: #fff; box-shadow: 0 10px 22px rgba(6, 100, 95, .22);
}
div[data-testid="stButton"] button[kind="primary"] p, div[data-testid="stButton"] button[data-testid="stBaseButton-primary"] p { color: #fff !important; }
div[data-testid="stButton"] button:disabled { opacity: .5; transform: none; box-shadow: none; }
.stTextArea textarea, .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div, .stMultiSelect div[data-baseweb="select"] > div {
    background: #FFFFFF !important; color: var(--ink) !important; border: 1px solid #C9D5D7 !important; border-radius: 10px !important; opacity: 1 !important;
    transition: border-color .18s ease, box-shadow .18s ease;
}
.stTextArea textarea:focus, .stTextInput input:focus { border-color: var(--teal) !important; box-shadow: 0 0 0 3px rgba(8, 126, 120, .12) !important; }
.stTextArea textarea::placeholder, .stTextInput input::placeholder { color: #7A8991 !important; opacity: 1 !important; }
[data-testid="stFileUploader"] { background: #fff; border: 1.5px dashed #83B9B1; border-radius: 15px; padding: 13px; transition: border-color .2s ease, background .2s ease; }
[data-testid="stFileUploader"]:hover { border-color: var(--teal); background: #FBFEFD; }
[data-testid="stFileUploader"] section, [data-testid="stFileUploader"] small, [data-testid="stFileUploader"] span { color: #405761 !important; opacity: 1 !important; }
[data-testid="stFileUploader"] button { background: #fff !important; color: var(--ink) !important; border: 1px solid #C9D5D7 !important; border-radius: 8px !important; }
[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }
div[data-testid="stMetric"] { background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 13px 16px; transition: transform .22s var(--ease), box-shadow .22s var(--ease); }
div[data-testid="stMetric"]:hover { transform: translateY(-2px); box-shadow: var(--shadow); }
div[data-testid="stMetric"] label, div[data-testid="stMetric"] label p { color: #5F737E !important; opacity: 1 !important; font-weight: 700 !important; }
div[data-testid="stMetric"] [data-testid="stMetricValue"], div[data-testid="stMetric"] [data-testid="stMetricValue"] div { color: var(--ink) !important; font-size: 1.7rem !important; font-weight: 850 !important; }
div[data-testid="stProgressBar"] > div > div { background: var(--teal) !important; }
[data-testid="stAlert"] { border-radius: 12px; }
[data-testid="stAlert"] p, [data-testid="stAlert"] div, [data-testid="stAlert"] span { color: #263D49 !important; opacity: 1 !important; }
[data-testid="stExpander"] { background: #fff; border: 1px solid var(--line) !important; border-radius: 14px !important; overflow: hidden; transition: box-shadow .25s var(--ease), border-color .25s var(--ease); }
[data-testid="stExpander"]:hover { border-color: #BFD9D6 !important; box-shadow: var(--shadow); }
[data-testid="stExpander"] summary { font-weight: 700; color: var(--ink); transition: background .18s ease; }
[data-testid="stExpander"] summary:hover { background: #F6FAF9; }
[data-testid="stExpander"] summary p { color: var(--ink) !important; font-weight: 700; }
[data-testid="stExpanderDetails"] { animation: tm-fade .35s ease backwards; }
[data-testid="stStatus"], [data-testid="stStatusWidget"] { border-radius: 14px; }
hr { border-color: var(--line); }

/* ---------- Responsive ---------- */
@media (max-width: 1100px) {
    .block-container, [data-testid="stMainBlockContainer"] { padding: 1rem 1.4rem 2.5rem; }
}
@media (max-width: 850px) {
    .block-container, [data-testid="stMainBlockContainer"] { padding: .9rem 1rem 2rem; }
    .tm-hero { padding: 22px 20px; border-radius: 18px; }
    .tm-hero h2 { font-size: 1.35rem; }
    .tm-status { font-size: .68rem; padding: 5px 9px; }
    div[data-testid="stRadio"] label { padding: 7px 11px !important; font-size: .78rem !important; }
    .tm-metric-value { font-size: 1.55rem; }
}
@media (max-width: 600px) {
    .tm-bar-row { grid-template-columns: 1fr auto; row-gap: 5px; }
    .tm-bar-track { grid-column: 1 / -1; order: 3; }
    .tm-profile-head { gap: 14px; }
    .tm-q { padding: 14px; gap: 12px; }
    .tm-footer { flex-direction: column; }
}

/* ---------- Accessibility: reduced motion ---------- */
@media (prefers-reduced-motion: reduce) {
    *, *:before, *:after { animation-duration: .001ms !important; animation-iteration-count: 1 !important; transition-duration: .001ms !important; scroll-behavior: auto !important; }
    .tm-bar-fill:after { display: none; }
}
"""

st.markdown("<style>" + GLOBAL_CSS + "</style>", unsafe_allow_html=True)


# ============================================================
# SMALL UI HELPERS
# ============================================================
def esc(value):
    """HTML-escape any value (also neutralises $ so it is never read as math)."""
    return html.escape(str(value if value is not None else ""), quote=True).replace("$", "&#36;")


def md_html(markup):
    """Render an HTML snippet. Newlines are collapsed so Markdown never treats
    indented lines as code blocks."""
    st.markdown(re.sub(r"\s*\n\s*", " ", markup.strip()), unsafe_allow_html=True)


def as_list(value):
    return value if isinstance(value, list) else []


def to_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def section(title, subtitle=None):
    sub = "<p>{}</p>".format(esc(subtitle)) if subtitle else ""
    md_html('<div class="tm-section-head"><h3>{}</h3>{}</div>'.format(esc(title), sub))


def hero(tag, title, text):
    md_html(
        '<div class="tm-hero"><span class="tm-hero-tag">{}</span><h2>{}</h2><p>{}</p></div>'.format(
            esc(tag), esc(title), esc(text)
        )
    )


def callout(text, warn=False):
    md_html('<div class="tm-callout{}">{}</div>'.format(" warn" if warn else "", text))


def metric_card(icon, label, value, note="", delay=0):
    md_html(
        '<div class="tm-metric" style="animation-delay:{d}ms"><div class="tm-metric-icon">{i}</div>'
        '<div class="tm-metric-label">{l}</div><div class="tm-metric-value">{v}</div>'
        '<div class="tm-metric-note">{n}</div></div>'.format(
            d=int(delay), i=esc(icon), l=esc(label), v=esc(value), n=esc(note)
        )
    )


def empty_state(title, text):
    md_html(
        '<div class="tm-card tm-static"><h4>{}</h4><p>{}</p></div>'.format(esc(title), esc(text))
    )


def chips_html(items, tone="neutral", empty="None detected"):
    items = [i for i in as_list(items) if str(i).strip()]
    if not items:
        return '<span class="tm-empty">{}</span>'.format(esc(empty))
    return "".join('<span class="tm-chip tm-chip-{}">{}</span>'.format(tone, esc(i)) for i in items)


def bars_html(rows, max_value=None, empty="No data yet."):
    """Animated horizontal bars. rows: list of dicts with label, value, text, tone."""
    if not rows:
        return '<span class="tm-empty">{}</span>'.format(esc(empty))
    peak = max_value if max_value else max([to_float(r.get("value")) for r in rows] + [1.0])
    out = []
    for i, row in enumerate(rows):
        pct = max(0.0, min(100.0, to_float(row.get("value")) / peak * 100.0)) if peak else 0.0
        out.append(
            '<div class="tm-bar-row"><div class="tm-bar-label" title="{lab}">{lab}</div>'
            '<div class="tm-bar-track"><div class="tm-bar-fill tone-{tone}" style="--w:{w:.1f}%;--d:{d}ms"></div></div>'
            '<div class="tm-bar-value">{txt}</div></div>'.format(
                lab=esc(row.get("label", "")),
                tone=esc(row.get("tone", "teal")),
                w=pct,
                d=min(i, 12) * 60,
                txt=esc(row.get("text", "")),
            )
        )
    return '<div class="tm-bars">' + "".join(out) + "</div>"


def panel(inner_html, title=None, static=True):
    head = "<h4>{}</h4>".format(esc(title)) if title else ""
    md_html('<div class="tm-card{}">{}{}</div>'.format(" tm-static" if static else "", head, inner_html))


def ring_html(score):
    pct = max(0.0, min(100.0, to_float(score)))
    return '<div class="tm-ring" style="--p:{:.1f}"><span>{:.0f}%</span></div>'.format(pct, pct)


def stage_badge(stage):
    slug = re.sub(r"[^a-z]", "", str(stage).lower())
    return '<span class="tm-badge tm-badge-{}">{}</span>'.format(slug, esc(stage))


def set_flash(kind, message):
    st.session_state["tm_flash"] = (kind, message)


def show_flash():
    item = st.session_state.pop("tm_flash", None)
    if item:
        kind, message = item
        if kind not in ("success", "info", "warning", "error"):
            kind = "info"
        getattr(st, kind)(message)


def goto(page_name):
    """Button callback: callbacks run before the rerun, so setting the radio's key is safe."""
    st.session_state["main_navigation"] = page_name


def nav_button(label, target, where, primary=False):
    st.button(
        label,
        key="goto_{}_{}".format(where, re.sub(r"\W+", "_", target)),
        type="primary" if primary else "secondary",
        on_click=goto,
        args=(target,),
        **BTN_W
    )


# ============================================================
# DATABASE + EMAIL AUTHENTICATION (SQLite + PBKDF2 password hashing)
# The schema is identical to the previous version, so existing
# accounts and saved pipeline records keep working.
# Keep talentmatch_users.db out of Git (add it to .gitignore).
# ============================================================
AUTH_DB_PATH = os.getenv(
    "TALENTMATCH_DB_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "talentmatch_users.db"),
)
PASSWORD_ITERATIONS = 310_000
PIPELINE_STAGES = ["Applied", "Screening", "Shortlisted", "Interview", "Selected", "Hired", "Rejected"]
SHORTLIST_PLUS = ("Shortlisted", "Interview", "Selected", "Hired")
INTERVIEW_PLUS = ("Interview", "Selected", "Hired")
STAGE_TONES = {
    "Applied": "navy", "Screening": "navy", "Shortlisted": "teal", "Interview": "teal",
    "Selected": "lime", "Hired": "lime", "Rejected": "rose",
}
MAX_UPLOAD_BYTES = 15 * 1024 * 1024


def get_auth_connection():
    conn = sqlite3.connect(AUTH_DB_PATH, timeout=15)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pipeline_candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_email TEXT NOT NULL,
            candidate_id TEXT NOT NULL,
            job_title TEXT NOT NULL DEFAULT 'Open Position',
            score REAL NOT NULL DEFAULT 0,
            experience_years REAL NOT NULL DEFAULT 0,
            skills_json TEXT NOT NULL DEFAULT '[]',
            matched_json TEXT NOT NULL DEFAULT '[]',
            missing_json TEXT NOT NULL DEFAULT '[]',
            explanation TEXT NOT NULL DEFAULT '',
            stage TEXT NOT NULL DEFAULT 'Applied',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(owner_email, candidate_id, job_title)
        )
    """)
    conn.commit()
    return conn


@contextmanager
def db_session():
    """Commit on success, roll back on error, and always close the connection."""
    conn = get_auth_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def valid_email(email):
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email or ""))


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), PASSWORD_ITERATIONS
    ).hex()
    return digest, salt


def create_user(email, password):
    password_hash, salt = hash_password(password)
    try:
        with db_session() as conn:
            conn.execute(
                "INSERT INTO users (email, password_hash, salt) VALUES (?, ?, ?)",
                (email, password_hash, salt),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def authenticate_user(email, password):
    with db_session() as conn:
        row = conn.execute(
            "SELECT password_hash, salt FROM users WHERE email = ?", (email,)
        ).fetchone()
    if not row:
        # Spend the same hashing time so response timing does not reveal which emails exist.
        hash_password(password, "00" * 16)
        return False
    expected_hash, salt = row
    actual_hash, _ = hash_password(password, salt)
    return hmac.compare_digest(actual_hash, expected_hash)


# ---------------- Pipeline persistence ----------------
def save_ranked_candidates(owner_email, ranked, job_title):
    """Persist the latest comparison while retaining any existing stage and recruiter notes."""
    with db_session() as conn:
        for item in ranked:
            candidate_id = str(item.get("candidate_id", "Unknown"))
            skills = item.get("skills", [])
            matched = item.get("matched_skills", [])
            missing = item.get("missing_skills", [])
            conn.execute("""
                INSERT INTO pipeline_candidates
                    (owner_email, candidate_id, job_title, score, experience_years,
                     skills_json, matched_json, missing_json, explanation)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(owner_email, candidate_id, job_title) DO UPDATE SET
                    score=excluded.score,
                    experience_years=excluded.experience_years,
                    skills_json=excluded.skills_json,
                    matched_json=excluded.matched_json,
                    missing_json=excluded.missing_json,
                    explanation=excluded.explanation,
                    updated_at=CURRENT_TIMESTAMP
            """, (
                owner_email, candidate_id, job_title,
                to_float(item.get("score", 0)),
                to_float(item.get("experience_years", 0)),
                json.dumps(skills if isinstance(skills, list) else []),
                json.dumps(matched if isinstance(matched, list) else []),
                json.dumps(missing if isinstance(missing, list) else []),
                str(item.get("explanation", "")),
            ))


def get_pipeline_records(owner_email):
    with db_session() as conn:
        rows = conn.execute("""
            SELECT id, candidate_id, job_title, score, experience_years,
                   skills_json, matched_json, missing_json, explanation,
                   stage, notes, created_at, updated_at
            FROM pipeline_candidates WHERE owner_email = ?
            ORDER BY updated_at DESC, candidate_id COLLATE NOCASE
        """, (owner_email,)).fetchall()
    columns = ["id", "candidate_id", "job_title", "score", "experience_years",
               "skills_json", "matched_json", "missing_json", "explanation",
               "stage", "notes", "created_at", "updated_at"]
    records = []
    for row in rows:
        item = dict(zip(columns, row))
        for field, source in [("skills", "skills_json"), ("matched_skills", "matched_json"), ("missing_skills", "missing_json")]:
            try:
                item[field] = json.loads(item[source] or "[]")
            except (TypeError, json.JSONDecodeError):
                item[field] = []
        records.append(item)
    return records


def update_pipeline_record(record_id, owner_email, stage, notes):
    """Account-level ownership check: the WHERE clause requires the signed-in owner."""
    if stage not in PIPELINE_STAGES:
        return False
    with db_session() as conn:
        cursor = conn.execute("""
            UPDATE pipeline_candidates
            SET stage = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND owner_email = ?
        """, (stage, notes, int(record_id), owner_email))
        return cursor.rowcount == 1


# ============================================================
# AUTHENTICATION PAGE
# ============================================================
AUTH_CSS = """
[data-testid="stAppViewContainer"] { background: #F5F8F7 !important; }
[data-testid="stMainBlockContainer"] { max-width: 1180px !important; padding-top: 2.2rem !important; }
.auth-brand-panel {
    min-height: 590px; box-sizing: border-box; position: relative; overflow: hidden; padding: 42px 38px; border-radius: 25px; color: #FFFFFF;
    background: linear-gradient(145deg, #172B3A 0%, #203F4B 58%, #087E78 130%); background-size: 160% 160%;
    animation: tm-drift 14s ease-in-out infinite alternate; box-shadow: 0 22px 55px rgba(23, 43, 58, .13);
}
.auth-brand-panel:before, .auth-brand-panel:after { content: ""; position: absolute; border: 1px solid rgba(216, 243, 106, .22); border-radius: 50%; pointer-events: none; }
.auth-brand-panel:before { width: 310px; height: 310px; right: -135px; top: -95px; box-shadow: 0 0 0 28px rgba(216, 243, 106, .035), 0 0 0 58px rgba(216, 243, 106, .025); }
.auth-brand-panel:after { width: 210px; height: 210px; right: -75px; bottom: -105px; }
.auth-logo { display: flex; align-items: center; gap: 11px; color: #FFFFFF; font-size: 1.48rem; font-weight: 850; letter-spacing: -.7px; position: relative; z-index: 1; }
.auth-logo-mark { display: flex; align-items: center; justify-content: center; width: 39px; height: 39px; border-radius: 12px; background: #D8F36A; color: #172B3A; font-size: 1.3rem; }
.auth-eyebrow { margin-top: 72px; color: #D8F36A; font-size: .82rem; font-weight: 700; position: relative; z-index: 1; }
.auth-headline { margin: 13px 0 14px; max-width: 440px; color: #FFFFFF !important; font-size: 2.6rem; line-height: 1.08; font-weight: 850; letter-spacing: -1.6px; position: relative; z-index: 1; }
.auth-copy { max-width: 410px; color: #D0DDE0 !important; font-size: .98rem; line-height: 1.7; position: relative; z-index: 1; }
.auth-feature-list { display: grid; gap: 13px; margin-top: 34px; position: relative; z-index: 1; }
.auth-feature { display: flex; align-items: center; gap: 12px; color: #F3F7F6; font-size: .86rem; font-weight: 650; }
.auth-feature-icon { display: flex; align-items: center; justify-content: center; flex: 0 0 30px; width: 30px; height: 30px; border-radius: 9px; background: rgba(216, 243, 106, .13); color: #D8F36A; font-size: .95rem; }
.auth-panel-note { position: absolute; bottom: 28px; left: 38px; color: #B8C9CD; font-size: .74rem; z-index: 1; }
.auth-form-heading { color: #172B3A !important; font-size: 1.85rem; line-height: 1.15; font-weight: 850; letter-spacing: -.9px; margin: 14px 0 5px; }
.auth-form-sub { color: #6D7D87 !important; font-size: .88rem; margin: 0 0 22px; }
[data-testid="stTabs"] [data-baseweb="tab-list"] { gap: 22px; border-bottom: 1px solid #DFE7E8; }
[data-testid="stTabs"] button { color: #60727C !important; font-weight: 750 !important; font-size: .86rem !important; padding: 12px 2px !important; }
[data-testid="stTabs"] button p, [data-testid="stTabs"] button span { color: inherit !important; opacity: 1 !important; }
[data-testid="stTabs"] button[aria-selected="true"], [data-testid="stTabs"] button[aria-selected="true"] p { color: #087E78 !important; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: #087E78 !important; height: 3px !important; }
[data-testid="stForm"] { background: transparent !important; border: 0 !important; padding: 19px 0 0 !important; box-shadow: none !important; }
[data-testid="stForm"] input { min-height: 47px; }
[data-testid="stForm"] button[kind="primary"], [data-testid="stForm"] button[data-testid="stBaseButton-primaryFormSubmit"] {
    min-height: 48px; margin-top: 8px; background: #087E78 !important; color: #FFFFFF !important; border: 1px solid #087E78 !important; border-radius: 11px !important; font-weight: 800 !important;
}
[data-testid="stForm"] button[kind="primary"]:hover, [data-testid="stForm"] button[data-testid="stBaseButton-primaryFormSubmit"]:hover { background: #06645F !important; border-color: #06645F !important; box-shadow: 0 7px 18px rgba(8, 126, 120, .18); transform: translateY(-1px); }
[data-testid="stForm"] button p { color: #FFFFFF !important; }
.auth-trust { color: #7B898F !important; font-size: .74rem; text-align: center; margin-top: 24px; }
.auth-bottom { color: #89969B !important; font-size: .72rem; text-align: center; margin-top: 26px; }
@media (max-width: 850px) {
    [data-testid="stMainBlockContainer"] { padding: 1rem 1rem 2rem !important; }
    .auth-brand-panel { min-height: 300px; padding: 28px 25px; }
    .auth-eyebrow { margin-top: 35px; }
    .auth-headline { font-size: 2rem; }
    .auth-panel-note { position: relative; bottom: auto; left: auto; margin-top: 25px; }
    .auth-form-heading { margin-top: 25px; }
}
"""


def render_auth_page():
    st.markdown("<style>" + AUTH_CSS + "</style>", unsafe_allow_html=True)
    left, right = st.columns([1.03, 0.97], gap="large", vertical_alignment="center")
    with left:
        md_html("""
            <div class="auth-brand-panel">
              <div class="auth-logo"><span class="auth-logo-mark">✳</span><span>TalentMatch</span></div>
              <div class="auth-eyebrow">The smarter way to hire</div>
              <div class="auth-headline">Find the people who move your team forward.</div>
              <div class="auth-copy">Bring your hiring workflow together with resume screening, candidate insights and evidence-based reviews.</div>
              <div class="auth-feature-list">
                <div class="auth-feature"><span class="auth-feature-icon">✓</span>AI-assisted resume screening</div>
                <div class="auth-feature"><span class="auth-feature-icon">⌁</span>Clear candidate comparisons</div>
                <div class="auth-feature"><span class="auth-feature-icon">◎</span>Transparent, human-led reviews</div>
              </div>
              <div class="auth-panel-note">A focused hiring workspace · TalentMatch</div>
            </div>
        """)
    with right:
        md_html('<div class="auth-form-heading">Welcome back</div><div class="auth-form-sub">Sign in to continue to your hiring workspace.</div>')
        tab_login, tab_signup = st.tabs(["Sign in", "Create account"])

        with tab_login:
            with st.form("tm_login_form"):
                email = st.text_input("Email address", placeholder="you@example.com").strip().lower()
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                submitted = st.form_submit_button("Sign in to TalentMatch", type="primary", **SUBMIT_W)
            if submitted:
                if not valid_email(email) or not password:
                    st.error("Enter a valid email address and password.")
                elif authenticate_user(email, password):
                    st.session_state.authenticated = True
                    st.session_state.user_email = email
                    st.rerun()
                else:
                    st.error("Email or password is incorrect.")

        with tab_signup:
            with st.form("tm_signup_form"):
                new_email = st.text_input("Email address", placeholder="you@example.com", key="tm_signup_email").strip().lower()
                new_password = st.text_input("Password", type="password", placeholder="At least 8 characters", key="tm_signup_password")
                confirm_password = st.text_input("Confirm password", type="password", placeholder="Re-enter your password", key="tm_signup_confirm")
                create_submitted = st.form_submit_button("Create your account", type="primary", **SUBMIT_W)
            if create_submitted:
                if not valid_email(new_email):
                    st.error("Enter a valid email address.")
                elif len(new_password) < 8:
                    st.error("Use a password with at least 8 characters.")
                elif new_password != confirm_password:
                    st.error("The passwords do not match.")
                elif create_user(new_email, new_password):
                    st.success("Account created. You can now sign in.")
                else:
                    st.error("An account with this email already exists.")

        md_html('<div class="auth-trust">🔒 Passwords are stored as salted PBKDF2 hashes, never as plain text.</div><div class="auth-bottom">© TalentMatch · Hiring workspace</div>')


if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "user_email" not in st.session_state:
    st.session_state.user_email = ""

if not st.session_state.authenticated:
    render_auth_page()
    st.stop()


# ============================================================
# SESSION STATE
# ============================================================
SESSION_DEFAULTS = {
    "candidates": [],        # parsed resumes (output of parse_resume)
    "candidate_files": {},   # candidate_id -> uploaded file name (this session only, never saved)
    "parse_errors": [],      # (file name, message) pairs from the last extraction
    "job_text": "",
    "job_title": "Open Position",
    "job_profile": None,     # output of analyze_job
    "ranked": [],            # output of rank_candidates
    "questions": [],
    "questions_for": "",
    "email_draft": "",
    "swap_result": None,
}
for _key, _value in SESSION_DEFAULTS.items():
    if _key not in st.session_state:
        st.session_state[_key] = _value


def logout():
    """Sign out and wipe everything held in this browser session (candidates, job text, drafts)."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.session_state.authenticated = False
    st.session_state.user_email = ""


# ============================================================
# DOMAIN HELPERS
# ============================================================
def parse_uploaded_resume(uploaded_file):
    """parse_resume() needs a file path, so write the upload to a temporary
    file with the same extension, parse it, and always delete the file."""
    suffix = os.path.splitext(uploaded_file.name)[1].lower()
    if suffix not in (".pdf", ".docx", ".txt"):
        raise ValueError("Unsupported file type. Upload PDF, DOCX or TXT.")
    data = uploaded_file.getvalue()
    if not data:
        raise ValueError("The file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("The file is larger than the 15 MB limit.")

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(data)
            temp_path = temp_file.name
        return parse_resume(temp_path)
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


def process_resume_batch(uploads):
    """Parse every upload with live progress. Returns (candidates, files_map, errors)."""
    parsed, errors, files_map, seen = [], [], {}, set()
    total = len(uploads)
    bar = st.progress(0.0, text="Preparing resume extraction...")
    for index, upload in enumerate(uploads, start=1):
        bar.progress((index - 1) / total, text="Reading resume {} of {}".format(index, total))
        try:
            candidate = parse_uploaded_resume(upload)
            cid = candidate.get("candidate_id")
            if cid in seen:
                errors.append((upload.name, "Duplicate of a resume already processed in this batch."))
                continue
            seen.add(cid)
            files_map[cid] = upload.name
            parsed.append(candidate)
        except Exception as error:  # surface any parser problem per file
            # Hide the temporary file path that parser errors can include.
            message = re.sub(r"'[^']*tmp[^']*'", "the uploaded file", str(error))
            errors.append((upload.name, message))
    bar.progress(1.0, text="Extraction complete")
    bar.empty()
    return parsed, files_map, errors


def fmt_years(value):
    return "{:g} yrs".format(to_float(value))


def candidate_review_df(candidates, files_map):
    return pd.DataFrame([
        {
            "Candidate": c.get("candidate_id", "Unknown"),
            "Source file": files_map.get(c.get("candidate_id"), "—"),
            "Skills": ", ".join(as_list(c.get("skills"))) or "—",
            "Experience": fmt_years(c.get("experience_years", 0)),
            "Experience source": str(c.get("experience_source", "—")).replace("_", " "),
            "Education": ", ".join(as_list(c.get("education"))) or "Not detected",
            "Extraction coverage": "{:.0f}%".format(to_float(c.get("extraction_coverage", 0)) * 100),
        }
        for c in candidates
    ])


def ranked_df(ranked):
    return pd.DataFrame([
        {
            "Rank": x.get("rank", "—"),
            "Candidate": x.get("candidate_id", "Unknown"),
            "Match": "{:.1f}%".format(to_float(x.get("score", 0))),
            "Experience": fmt_years(x.get("experience_years", 0)),
            "Skills matched": len(as_list(x.get("matched_skills"))),
            "Gaps": len(as_list(x.get("missing_skills"))),
        }
        for x in ranked
    ])


def score_rows(ranked, limit=10):
    """Rows for bars_html() from ranked results."""
    rows = []
    for item in ranked[:limit]:
        score = to_float(item.get("score", 0))
        tone = "teal" if score >= 60 else ("amber" if score >= 35 else "rose")
        rows.append({
            "label": "#{} {}".format(item.get("rank", "—"), item.get("candidate_id", "Unknown")),
            "value": score, "text": "{:.1f}%".format(score), "tone": tone,
        })
    return rows


def candidate_pool():
    """Candidates for Interview Studio and Shortlist Email.
    Uses the current screening run; otherwise falls back to saved pipeline records."""
    if st.session_state.ranked:
        pool = [{"label": str(x.get("candidate_id", "Unknown")), "data": x} for x in st.session_state.ranked]
        return "current screening run", pool
    pool = []
    for r in get_pipeline_records(st.session_state.user_email):
        pool.append({
            "label": "{}  ·  {}".format(r["candidate_id"], r["job_title"]),
            "data": {
                "candidate_id": r["candidate_id"], "score": r["score"],
                "experience_years": r["experience_years"], "skills": r["skills"],
                "matched_skills": r["matched_skills"], "missing_skills": r["missing_skills"],
                "explanation": r["explanation"], "job_title": r["job_title"],
            },
        })
    return "saved pipeline", pool


# ============================================================
# TOP BAR + TOP NAVIGATION (no sidebar)
# ============================================================
PAGES = [
    "Overview",
    "Smart Screening",
    "Candidates",
    "Candidate Pipeline",
    "Recruitment Analytics",
    "Interview Studio",
    "Shortlist Email",
    "Fairness Review",
]


def render_top_bar():
    md_html("""
        <div class="tm-topline">
            <div class="tm-logo"><span class="tm-logo-mark">✳</span><span>TalentMatch<small>Hiring intelligence</small></span></div>
            <div class="tm-status"><span class="tm-dot"></span>Workspace ready</div>
        </div>
    """)
    account_col, logout_col = st.columns([5, 1])
    with account_col:
        md_html('<div class="tm-account">Signed in as <b>{}</b></div>'.format(esc(st.session_state.user_email)))
    with logout_col:
        st.button("Log out", key="tm_logout", on_click=logout, **BTN_W)
    return st.radio(
        "Main navigation", PAGES, horizontal=True, label_visibility="collapsed", key="main_navigation",
    )


# ============================================================
# PAGE: OVERVIEW
# ============================================================
def page_overview():
    ranked = st.session_state.ranked
    candidates = st.session_state.candidates
    profile = st.session_state.job_profile

    hero(
        "Recruitment intelligence",
        "Good hiring starts with a clearer picture.",
        "Bring job requirements and candidate experience into one workspace. Review extracted information, "
        "compare job-related evidence and keep the final decision in human hands.",
    )

    section("Your screening at a glance", "Current activity in this session.")
    scores = [to_float(x.get("score", 0)) for x in ranked]
    avg = "{:.1f}%".format(sum(scores) / len(scores)) if scores else "—"
    if profile:
        job_value = "Ready"
        job_note = "{} required · {} preferred skills".format(
            len(as_list(profile.get("required_skills"))), len(as_list(profile.get("preferred_skills")))
        )
    else:
        job_value, job_note = "Not set", "Analyze a job description"
    cols = st.columns(4)
    cards = [
        ("▤", "Resumes processed", len(candidates), "Parsed in this session"),
        ("⌕", "Job profile", job_value, job_note),
        ("◎", "Candidates ranked", len(ranked), "Latest matching run"),
        ("↗", "Average match", avg, "Assistive score only"),
    ]
    for i, (col, card) in enumerate(zip(cols, cards)):
        with col:
            metric_card(card[0], card[1], card[2], card[3], delay=i * 70)

    left, right = st.columns([1.25, 1])
    with left:
        section("Candidate matching", "Top match scores from the latest ranking.")
        if ranked:
            panel(bars_html(score_rows(ranked, 8), max_value=100.0))
        else:
            empty_state("No screening results yet", "Analyze a job description and upload resumes to see match scores here.")
            nav_button("Start screening", "Smart Screening", "overview_empty", primary=True)
    with right:
        section("Three-step workflow", "From role brief to recruiter review.")
        md_html("""
            <div class="tm-card tm-static">
                <div class="tm-step-row"><div class="tm-step-num">1</div><div><b>Describe the role</b><span>Paste the job description and confirm the detected skills.</span></div></div>
                <div class="tm-step-row"><div class="tm-step-num">2</div><div><b>Read resumes</b><span>Upload PDF, DOCX or TXT files and check what was extracted.</span></div></div>
                <div class="tm-step-row"><div class="tm-step-num">3</div><div><b>Review the evidence</b><span>Compare matched skills and gaps, then verify with a human review.</span></div></div>
            </div>
        """)

    section("Recent candidate ranking")
    if ranked:
        st.dataframe(ranked_df(ranked[:8]), hide_index=True, **DF_W)
    else:
        records = get_pipeline_records(st.session_state.user_email)[:8]
        if records:
            st.caption("No run in this session. Showing your most recently updated saved pipeline records.")
            st.dataframe(
                pd.DataFrame([
                    {
                        "Candidate": r["candidate_id"], "Role": r["job_title"],
                        "Match": "{:.1f}%".format(to_float(r["score"])), "Stage": r["stage"],
                        "Updated": r["updated_at"],
                    }
                    for r in records
                ]),
                hide_index=True, **DF_W
            )
        else:
            st.caption("Ranked candidates will appear here after your first comparison.")

    section("Jump to", "Quick access to the main workspaces.")
    q1, q2, q3, q4 = st.columns(4)
    with q1:
        nav_button("Smart Screening", "Smart Screening", "overview", primary=True)
    with q2:
        nav_button("Candidates", "Candidates", "overview")
    with q3:
        nav_button("Candidate Pipeline", "Candidate Pipeline", "overview")
    with q4:
        nav_button("Recruitment Analytics", "Recruitment Analytics", "overview")


# ============================================================
# PAGE: SMART SCREENING
# ============================================================
def render_role_profile(profile):
    required = as_list(profile.get("required_skills"))
    preferred = as_list(profile.get("preferred_skills"))
    min_exp = to_float(profile.get("min_experience_years", 0))
    exp_text = "{:g} years".format(min_exp) if min_exp > 0 else "Not specified"
    summary = "{} required and {} preferred skills detected. Minimum experience: {}.".format(
        len(required), len(preferred), exp_text.lower() if min_exp <= 0 else exp_text
    )
    title = st.session_state.job_title
    md_html("""
        <div class="tm-card tm-static">
            <h4>Role profile · {title}</h4>
            <p>{summary}</p>
            <div class="tm-label">Required skills</div>{req}
            <div class="tm-label" style="margin-top:.7rem">Preferred skills</div>{pref}
            <div class="tm-label" style="margin-top:.7rem">Minimum experience</div>
            <span class="tm-chip tm-chip-neutral">{exp}</span>
        </div>
    """.format(
        title=esc(title), summary=esc(summary),
        req=chips_html(required, "ok", "No required skills detected."),
        pref=chips_html(preferred, "pref", "No preferred skills detected."),
        exp=esc(exp_text),
    ))
    if not required:
        st.warning("No required skills were detected, so match scores will rely mostly on experience and text similarity. "
                   "Check that the job description names its required skills.")
    notes = as_list(profile.get("analysis_warnings"))
    if notes:
        with st.expander("Analysis notes"):
            for note in notes:
                st.write("• " + str(note))


def page_screening():
    hero(
        "Smart screening",
        "Build a job-relevant candidate shortlist.",
        "Start with the job brief, upload resumes and inspect the extracted evidence before comparing candidates.",
    )

    # Progress tracker
    steps = [
        ("Step 1", "Role requirements", bool(st.session_state.job_text)),
        ("Step 2", "Resumes processed", bool(st.session_state.candidates)),
        ("Step 3", "Match analysis", bool(st.session_state.ranked)),
    ]
    for col, (num, label, done) in zip(st.columns(3), steps):
        with col:
            md_html(
                '<div class="tm-card tm-static" style="padding:14px 17px"><div class="tm-track"><span class="tm-label" style="margin:0">{}</span>'
                '<span class="tm-track-state{}">{}</span></div><div class="tm-track-title">{}</div></div>'.format(
                    esc(num), " done" if done else "", "Done" if done else "Next", esc(label)
                )
            )

    # ---------- Step 1 ----------
    section("Step 1 · Analyze the job description", "Clear requirements lead to more useful comparisons.")
    job_col, tip_col = st.columns([1.55, .85])
    with job_col:
        with st.container(border=True):
            job_input = st.text_area(
                "Job description",
                value=st.session_state.job_text,
                height=230,
                placeholder="Paste the job description here...\n\nInclude responsibilities, required skills, preferred skills and minimum experience.",
                key="tm_job_text_input",
            )
            title_input = st.text_input(
                "Role title",
                value=st.session_state.job_title if st.session_state.job_title != "Open Position" else "",
                placeholder="e.g. Full Stack Engineering Intern",
                help="The analyzer does not detect job titles, so enter one here. It labels your saved pipeline records.",
                key="tm_job_title_input",
            )
            if st.button("Analyze role requirements", type="primary", key="tm_analyze_btn", **BTN_W):
                if not job_input.strip():
                    st.error("Add a job description before analyzing.")
                else:
                    try:
                        with st.spinner("Reading job requirements..."):
                            profile = analyze_job(job_input)
                        st.session_state.job_text = job_input
                        st.session_state.job_title = (title_input.strip() or "Open Position")[:120]
                        st.session_state.job_profile = profile
                        st.session_state.ranked = []
                        st.session_state.swap_result = None
                        st.success("Role requirements analyzed.")
                    except Exception as error:
                        st.error("Job analysis failed: {}".format(error))
    with tip_col:
        md_html("""
            <div class="tm-card tm-static">
                <div class="tm-label">What the analyzer finds</div>
                <ul>
                    <li>Required and preferred skills, inferred from headings and wording</li>
                    <li>A minimum experience figure, when stated in years</li>
                </ul>
                <div class="tm-callout">Skill categories are inferred, so confirm them against the job description. Keep requirements tied to job performance.</div>
            </div>
        """)

    if st.session_state.job_text:
        profile = st.session_state.job_profile
        if profile is None:
            try:
                profile = analyze_job(st.session_state.job_text)
                st.session_state.job_profile = profile
            except Exception as error:
                st.warning("Could not reload job analysis: {}".format(error))
        if profile:
            render_role_profile(profile)

    # ---------- Step 2 ----------
    st.divider()
    section("Step 2 · Upload candidate resumes", "Add one or more PDF, DOCX or TXT files (up to 15 MB each).")
    up_col, guide_col = st.columns([1.55, .85])
    with up_col:
        with st.container(border=True):
            uploads = st.file_uploader(
                "Drop resumes here or browse your computer",
                type=["pdf", "docx", "txt"],
                accept_multiple_files=True,
                key="tm_resume_uploads",
            )
            if uploads:
                st.caption("{} file(s) selected".format(len(uploads)))
                st.dataframe(
                    pd.DataFrame([
                        {"File": f.name, "Format": f.name.rsplit(".", 1)[-1].upper(), "Size": "{:.1f} KB".format(f.size / 1024)}
                        for f in uploads
                    ]),
                    hide_index=True, **DF_W
                )
            parse_clicked = st.button(
                "Extract resume information",
                type="primary", key="tm_parse_btn", disabled=not bool(uploads), **BTN_W
            )
    with guide_col:
        md_html("""
            <div class="tm-card tm-static">
                <div class="tm-label">Supported files</div>
                <p><b style="color:#172B3A">PDF · DOCX · TXT</b></p>
                <p>Process several resumes in one batch. Scanned PDFs without selectable text cannot be read, as OCR is not supported.</p>
                <div class="tm-callout">Only upload resumes you are authorized to process.</div>
            </div>
        """)

    if parse_clicked and uploads:
        parsed, files_map, errors = process_resume_batch(uploads)
        st.session_state.parse_errors = errors
        if parsed:
            st.session_state.candidates = parsed
            st.session_state.candidate_files = files_map
            st.session_state.ranked = []
            st.session_state.swap_result = None
            st.success("{} resume(s) processed.".format(len(parsed)))
        else:
            st.error("No resumes were processed successfully. Your previous results were kept.")

    for name, message in st.session_state.parse_errors:
        st.warning("Could not process {}: {}".format(name, message))

    # ---------- Step 3 ----------
    candidates = st.session_state.candidates
    if candidates:
        st.divider()
        section("Step 3 · Review and compare candidates", "Check the parsed details, then run the matching engine.")
        total_skills = sum(len(as_list(c.get("skills"))) for c in candidates)
        m1, m2, m3 = st.columns(3)
        m1.metric("Resumes processed", len(candidates))
        m2.metric("Skills detected", total_skills)
        m3.metric("Job profile", "Ready" if st.session_state.job_text else "Missing")

        st.dataframe(candidate_review_df(candidates, st.session_state.candidate_files), hide_index=True, **DF_W)
        st.caption("Source file names are shown only here and are not saved. Candidate IDs are generated from file contents.")

        with st.expander("Inspect extracted details per candidate"):
            for c in candidates:
                md_html(
                    '<div class="tm-card tm-static"><h4>{cid}</h4>'
                    '<div class="tm-label">Skills</div>{skills}'
                    '<div class="tm-label" style="margin-top:.6rem">Education</div>{edu}'
                    '<div class="tm-label" style="margin-top:.6rem">Experience</div>'
                    '<span class="tm-chip tm-chip-neutral">{exp} · {src} · {conf} confidence</span>{warn}</div>'.format(
                        cid=esc(c.get("candidate_id", "Unknown")),
                        skills=chips_html(c.get("skills"), "ok", "No recognised skills."),
                        edu=chips_html(c.get("education"), "neutral", "Not detected"),
                        exp=esc(fmt_years(c.get("experience_years", 0))),
                        src=esc(str(c.get("experience_source", "unknown")).replace("_", " ")),
                        conf=esc(c.get("experience_confidence", "low")),
                        warn=(
                            '<div class="tm-label" style="margin-top:.6rem">Extraction warnings</div>'
                            + chips_html(c.get("extraction_warnings"), "gap")
                        ) if as_list(c.get("extraction_warnings")) else "",
                    )
                )

        run_col, hint_col = st.columns([1, 1.4])
        with run_col:
            run_match = st.button(
                "Compare candidates",
                type="primary", key="tm_match_btn", disabled=not bool(st.session_state.job_text), **BTN_W
            )
        with hint_col:
            if not st.session_state.job_text:
                st.caption("Analyze a job description in Step 1 to enable matching.")

        if run_match:
            run_matching()

    if st.session_state.ranked:
        st.divider()
        md_html("""
            <div class="tm-card tm-static">
                <div class="tm-label">Matching complete</div>
                <h4>Your candidate results are ready.</h4>
                <p>View ranked candidates, match scores, matched skills and skill gaps in the Candidates workspace.</p>
            </div>
        """)
        nav_button("View candidate results", "Candidates", "screening", primary=True)

    callout("<b>Responsible screening:</b> use match scores as prompts for human review, not as the sole basis for hiring or rejection.")


def run_matching():
    """Run rank_candidates and save the results to the SQLite pipeline."""
    try:
        with st.status("Comparing candidates with role requirements...", expanded=True) as status:
            profile = st.session_state.job_profile
            if profile is None:
                profile = analyze_job(st.session_state.job_text)
                st.session_state.job_profile = profile
            st.write("Scoring skills, experience and text similarity for {} candidate(s)...".format(len(st.session_state.candidates)))
            ranked = rank_candidates(st.session_state.candidates, st.session_state.job_text, profile)
            st.write("Saving ranked candidates to your pipeline...")
            title = (st.session_state.job_title or "Open Position")[:120]
            save_ranked_candidates(st.session_state.user_email, ranked, title)
            st.session_state.ranked = ranked
            st.session_state.swap_result = None
            status.update(label="Matching complete", state="complete", expanded=False)
        st.success("Candidate comparison is ready and saved to your pipeline.")
    except Exception as error:
        st.error("Matching failed: {}".format(error))


# ============================================================
# PAGE: CANDIDATES
# ============================================================
def render_candidate_profile(item, detail):
    score = to_float(item.get("score", 0))
    matched_req = as_list(item.get("matched_required_skills", item.get("matched_skills")))
    missing_req = as_list(item.get("missing_required_skills", item.get("missing_skills")))
    matched_pref = as_list(item.get("matched_preferred_skills"))
    missing_pref = as_list(item.get("missing_preferred_skills"))

    facts = [("{:.1f}%".format(score), "Match score"), (fmt_years(item.get("experience_years", 0)), "Experience")]
    if "semantic_similarity" in item:
        facts.append(("{:.2f}".format(to_float(item.get("semantic_similarity"))), "Semantic similarity"))
    if "meets_minimum_experience" in item:
        facts.append(("Yes" if item.get("meets_minimum_experience") else "No", "Meets minimum experience"))
    facts_html = "".join('<div class="tm-fact"><b>{}</b><span>{}</span></div>'.format(esc(v), esc(k)) for v, k in facts)
    md_html('<div class="tm-profile-head">{}<div class="tm-facts">{}</div></div>'.format(ring_html(score), facts_html))

    a, b = st.columns(2)
    with a:
        md_html('<div class="tm-label">Matched required skills</div>' + chips_html(matched_req, "ok", "No required skills matched."))
        if "matched_preferred_skills" in item:
            md_html('<div class="tm-label" style="margin-top:.5rem">Matched preferred skills</div>' + chips_html(matched_pref, "pref", "None matched."))
    with b:
        md_html('<div class="tm-label">Skills to review (required, not found)</div>' + chips_html(missing_req, "gap", "No missing required skills."))
        if "missing_preferred_skills" in item:
            md_html('<div class="tm-label" style="margin-top:.5rem">Preferred skills not found</div>' + chips_html(missing_pref, "neutral", "None."))

    breakdown = item.get("score_breakdown")
    if isinstance(breakdown, dict) and breakdown:
        labels = {
            "required_skills": "Required skills", "preferred_skills": "Preferred skills",
            "experience": "Experience", "semantic_similarity": "Semantic similarity",
        }
        rows = [
            {"label": labels.get(k, k.replace("_", " ").title()), "value": to_float(v), "text": "{:.0f}%".format(to_float(v)), "tone": "navy"}
            for k, v in breakdown.items()
        ]
        md_html('<div class="tm-label" style="margin-top:.8rem">Score breakdown (each component, before weighting)</div>' + bars_html(rows, max_value=100.0))

    md_html('<div class="tm-label" style="margin-top:.9rem">Matching explanation</div><div class="tm-empty" style="color:#46606C">{}</div>'.format(
        esc(item.get("explanation", "No explanation available."))
    ))

    if detail:
        edu = as_list(detail.get("education"))
        projects = [p.get("name") for p in as_list(detail.get("projects")) if isinstance(p, dict) and p.get("name")]
        warns = as_list(detail.get("extraction_warnings"))
        md_html(
            '<div class="tm-label" style="margin-top:.9rem">Resume extraction details</div>{}{}{}'.format(
                '<div class="tm-empty">Education: {}</div>'.format(esc(", ".join(edu) or "not detected")),
                '<div class="tm-empty">Projects found: {}</div>'.format(esc(", ".join(projects[:5]) or "none detected")),
                '<div style="margin-top:.4rem">{}</div>'.format(chips_html(warns, "gap")) if warns else "",
            )
        )
    st.caption("Match scores are assistive signals only. Review the original resume and apply human judgment.")


def page_candidates():
    hero(
        "Candidate workspace",
        "Candidate comparison and review.",
        "Explore the ranked results, compare job-related evidence and inspect each candidate's skills and experience.",
    )
    ranked = st.session_state.ranked
    if not ranked:
        empty_state("No candidate results yet", "Process resumes and click Compare candidates in Smart Screening.")
        nav_button("Go to Smart Screening", "Smart Screening", "candidates_empty", primary=True)
        return

    callout("<b>Scores are assistive signals, not hiring decisions.</b> They compare extracted skills, experience and text "
            "similarity with the job description. Verify every detail in the original resume.", warn=True)

    scores = [to_float(x.get("score", 0)) for x in ranked]
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        metric_card("◎", "Candidates ranked", len(ranked))
    with k2:
        metric_card("↗", "Average match", "{:.1f}%".format(sum(scores) / len(scores)))
    with k3:
        metric_card("▲", "Highest match", "{:.1f}%".format(max(scores)))
    with k4:
        if any("meets_minimum_experience" in x for x in ranked):
            meets = sum(1 for x in ranked if x.get("meets_minimum_experience"))
            metric_card("✓", "Meet minimum experience", "{} of {}".format(meets, len(ranked)))
        else:
            metric_card("✓", "Job profile", "Ready")

    # ---------- Filters ----------
    section("Ranked candidates", "Search and filter the latest comparison.")
    f1, f2, f3, f4 = st.columns([1.4, 1, 1, 1])
    with f1:
        search = st.text_input("Search", placeholder="Candidate ID or skill", key="cand_search")
    with f2:
        min_score = st.slider("Minimum match score", 0, 100, 0, key="cand_min_score")
    with f3:
        sort_by = st.selectbox("Sort by", ["Rank", "Match score", "Experience"], key="cand_sort")
    with f4:
        has_exp_flag = any("meets_minimum_experience" in x for x in ranked)
        exp_only = st.checkbox("Meets minimum experience", key="cand_exp_only", disabled=not has_exp_flag)

    query = search.strip().lower()
    filtered = []
    for x in ranked:
        haystack = " ".join([str(x.get("candidate_id", ""))] + [str(s) for s in as_list(x.get("skills"))]).lower()
        if query and query not in haystack:
            continue
        if to_float(x.get("score", 0)) < min_score:
            continue
        if exp_only and not x.get("meets_minimum_experience", True):
            continue
        filtered.append(x)
    if sort_by == "Match score":
        filtered.sort(key=lambda x: to_float(x.get("score", 0)), reverse=True)
    elif sort_by == "Experience":
        filtered.sort(key=lambda x: to_float(x.get("experience_years", 0)), reverse=True)
    else:
        filtered.sort(key=lambda x: x.get("rank", 10 ** 9))

    st.caption("Showing {} of {} candidates.".format(len(filtered), len(ranked)))
    if not filtered:
        st.info("No candidates match these filters.")
        return

    rows = []
    for x in filtered:
        row = {
            "Rank": x.get("rank", "—"),
            "Candidate": x.get("candidate_id", "Unknown"),
            "Match score (%)": to_float(x.get("score", 0)),
            "Experience (yrs)": to_float(x.get("experience_years", 0)),
            "Matched skills": ", ".join(as_list(x.get("matched_skills"))) or "—",
            "Missing skills": ", ".join(as_list(x.get("missing_skills"))) or "—",
        }
        if "semantic_similarity" in x:
            row["Semantic similarity"] = to_float(x.get("semantic_similarity"))
        bd = x.get("score_breakdown")
        if isinstance(bd, dict):
            row["Required %"] = to_float(bd.get("required_skills"))
            row["Preferred %"] = to_float(bd.get("preferred_skills"))
            row["Experience %"] = to_float(bd.get("experience"))
        rows.append(row)
    table = pd.DataFrame(rows)
    st.dataframe(
        table, hide_index=True,
        column_config={
            "Match score (%)": st.column_config.ProgressColumn("Match score (%)", min_value=0, max_value=100, format="%.1f"),
            "Semantic similarity": st.column_config.NumberColumn("Semantic similarity", format="%.3f"),
        },
        **DF_W
    )
    st.download_button(
        "Download ranking (CSV)", table.to_csv(index=False).encode("utf-8"),
        file_name="talentmatch_ranking.csv", mime="text/csv", key="cand_csv", **DL_W
    )

    chart_col, guide_col = st.columns([1.3, 1])
    with chart_col:
        section("Match scores", "Top candidates in the filtered view.")
        panel(bars_html(score_rows(filtered, 12), max_value=100.0))
    with guide_col:
        section("How to use these results")
        md_html("""
            <div class="tm-card tm-static">
                <h4>Review evidence, not just scores.</h4>
                <p>Open a profile below to see matched skills, gaps and the explanation behind its score.
                A missing skill means it was not found in the resume text, not that the candidate lacks it.</p>
            </div>
        """)

    # ---------- Profile cards ----------
    section("Candidate profiles", "Open a profile to inspect the details behind its match signal.")
    lookup = {c.get("candidate_id"): c for c in st.session_state.candidates}
    limit = 30
    for item in filtered[:limit]:
        label = "#{} · {} · {:.1f}% match".format(item.get("rank", "—"), item.get("candidate_id", "Unknown"), to_float(item.get("score", 0)))
        with st.expander(label):
            render_candidate_profile(item, lookup.get(item.get("candidate_id")))
    if len(filtered) > limit:
        st.caption("Showing profiles for the first {} candidates. Narrow the filters to see others.".format(limit))


# ============================================================
# PAGE: CANDIDATE PIPELINE
# ============================================================
def stage_counts_for(records):
    return {stage: sum(1 for r in records if r["stage"] == stage) for stage in PIPELINE_STAGES}


def stage_rows(counts):
    peak = max(list(counts.values()) + [1])
    return [
        {"label": stage, "value": count, "text": str(count), "tone": STAGE_TONES.get(stage, "teal")}
        for stage, count in counts.items()
    ], peak


def page_pipeline():
    hero(
        "Hiring workflow",
        "Move every candidate forward.",
        "Track candidates from application through hiring, update their stage and keep recruiter notes in one place.",
    )
    email = st.session_state.user_email
    records = get_pipeline_records(email)
    if not records:
        empty_state("Your pipeline is empty", "Run a candidate comparison in Smart Screening to add candidates here.")
        nav_button("Go to Smart Screening", "Smart Screening", "pipeline_empty", primary=True)
        return

    counts = stage_counts_for(records)
    cols = st.columns(4)
    with cols[0]:
        metric_card("▤", "Total candidates", len(records), "Saved to your account")
    with cols[1]:
        metric_card("✓", "Shortlisted", counts["Shortlisted"], "Current stage")
    with cols[2]:
        metric_card("◎", "In interview", counts["Interview"], "Current stage")
    with cols[3]:
        metric_card("★", "Hired", counts["Hired"], "Current stage")

    section("Pipeline overview", "Candidates by current hiring stage.")
    rows, peak = stage_rows(counts)
    panel(bars_html(rows, max_value=peak))

    # ---------- Filters ----------
    roles = sorted(set(r["job_title"] for r in records))
    f1, f2, f3 = st.columns([1, 1, 1.4])
    with f1:
        stage_filter = st.selectbox("Filter by stage", ["All stages"] + PIPELINE_STAGES, key="pl_stage")
    with f2:
        role_filter = st.selectbox("Filter by role", ["All roles"] + roles, key="pl_role")
    with f3:
        search = st.text_input("Find candidate", placeholder="Search by candidate ID or role", key="pl_search")

    query = search.strip().lower()
    filtered = [
        r for r in records
        if (stage_filter == "All stages" or r["stage"] == stage_filter)
        and (role_filter == "All roles" or r["job_title"] == role_filter)
        and (not query or query in "{} {}".format(r["candidate_id"], r["job_title"]).lower())
    ]

    section("Candidate records", "Showing {} of {} candidates.".format(len(filtered), len(records)))
    if not filtered:
        st.info("No records match these filters.")
        return

    p1, p2, p3 = st.columns([1, 1, 2])
    with p1:
        per_page = st.selectbox("Records per page", [10, 25, 50], key="pl_per_page")
    pages = max(1, -(-len(filtered) // per_page))
    with p2:
        page_no = st.selectbox("Page", list(range(1, pages + 1)), key="pl_page")
    with p3:
        export = pd.DataFrame([
            {"Candidate": r["candidate_id"], "Role": r["job_title"], "Match": r["score"],
             "Experience (yrs)": r["experience_years"], "Stage": r["stage"], "Updated": r["updated_at"]}
            for r in filtered
        ])
        st.download_button("Download filtered records (CSV)", export.to_csv(index=False).encode("utf-8"),
                           file_name="talentmatch_pipeline.csv", mime="text/csv", key="pl_csv", **DL_W)

    start = (page_no - 1) * per_page
    for record in filtered[start:start + per_page]:
        title = "{}  ·  {}  ·  {:.1f}% match  ·  {}".format(
            record["candidate_id"], record["job_title"], to_float(record["score"]), record["stage"]
        )
        with st.expander(title):
            md_html('<div class="tm-profile-head">{}<div class="tm-facts"><div class="tm-fact"><b>{}</b><span>Experience</span></div>'
                    '<div class="tm-fact"><b>{}</b><span>Matched skills</span></div></div>{}</div>'.format(
                        ring_html(record["score"]),
                        esc(fmt_years(record["experience_years"])),
                        len(record["matched_skills"]),
                        stage_badge(record["stage"]),
                    ))
            left, right = st.columns(2)
            with left:
                md_html('<div class="tm-label">Matched skills</div>' + chips_html(record["matched_skills"], "ok", "No matched skills recorded."))
                md_html('<div class="tm-label" style="margin-top:.5rem">Skills to review</div>' + chips_html(record["missing_skills"], "gap", "No gaps recorded."))
                if record["explanation"]:
                    md_html('<div class="tm-label" style="margin-top:.7rem">Matching explanation</div><div class="tm-empty">{}</div>'.format(esc(record["explanation"])))
            with right:
                new_stage = st.selectbox(
                    "Hiring stage", PIPELINE_STAGES,
                    index=PIPELINE_STAGES.index(record["stage"]) if record["stage"] in PIPELINE_STAGES else 0,
                    key="pipeline_stage_{}".format(record["id"]),
                )
                notes_value = st.text_area(
                    "Recruiter notes", value=record["notes"], key="pipeline_notes_{}".format(record["id"]), height=110,
                    placeholder="Add interview feedback, follow-up actions or context...",
                )
                if st.button("Save candidate update", key="pipeline_save_{}".format(record["id"]), type="primary"):
                    if update_pipeline_record(record["id"], email, new_stage, notes_value):
                        set_flash("success", "Updated {}.".format(record["candidate_id"]))
                        st.rerun()
                    else:
                        st.error("Could not update this record.")
            st.caption("Use match scores as supporting information only. Verify candidate evidence and make decisions with human review.")


# ============================================================
# PAGE: RECRUITMENT ANALYTICS
# ============================================================
def page_analytics():
    hero(
        "Workspace insights",
        "Understand your hiring activity.",
        "Review candidate volume, pipeline stages and match signals across the records saved to your account.",
    )
    records = get_pipeline_records(st.session_state.user_email)
    if not records:
        empty_state("No analytics yet", "Analytics appear after you compare candidates in Smart Screening and results are saved to your pipeline.")
        nav_button("Start screening", "Smart Screening", "analytics_empty", primary=True)
        return

    total = len(records)
    shortlisted = sum(1 for r in records if r["stage"] in SHORTLIST_PLUS)
    interviewed = sum(1 for r in records if r["stage"] in INTERVIEW_PLUS)
    hired = sum(1 for r in records if r["stage"] == "Hired")
    avg_score = sum(to_float(r["score"]) for r in records) / total
    avg_exp = sum(to_float(r["experience_years"]) for r in records) / total

    cards = [
        ("▤", "Candidates tracked", total, "Saved to your account"),
        ("✓", "Shortlisted", shortlisted, "{:.1f}% of tracked".format(shortlisted / total * 100)),
        ("◎", "Interviewed", interviewed, "Interview, Selected or Hired"),
        ("★", "Hired", hired, "{:.1f}% of tracked".format(hired / total * 100)),
        ("↗", "Average match", "{:.1f}%".format(avg_score), "Assistive score only"),
        ("⌛", "Average experience", "{:.1f} yrs".format(avg_exp), "From parsed resumes"),
    ]
    for row_start in (0, 3):
        for i, (col, card) in enumerate(zip(st.columns(3), cards[row_start:row_start + 3])):
            with col:
                metric_card(card[0], card[1], card[2], card[3], delay=i * 70)

    counts = stage_counts_for(records)
    chart_col, table_col = st.columns([1.35, 1])
    with chart_col:
        section("Hiring funnel", "Candidates by their current stage.")
        rows, peak = stage_rows(counts)
        panel(bars_html(rows, max_value=peak))
    with table_col:
        section("Stage breakdown")
        st.dataframe(
            pd.DataFrame([
                {"Stage": s, "Candidates": c, "Share": "{:.1f}%".format(c / total * 100)} for s, c in counts.items()
            ]),
            hide_index=True, **DF_W
        )

    section("Match score distribution", "Number of tracked candidates in each score range.")
    bins = [(0, 20), (20, 40), (40, 60), (60, 80), (80, 100.01)]
    dist = []
    for lo, hi in bins:
        n = sum(1 for r in records if lo <= to_float(r["score"]) < hi)
        dist.append({"label": "{}–{}%".format(lo, min(100, int(hi))), "value": n, "text": str(n), "tone": "navy"})
    panel(bars_html(dist, max_value=max([d["value"] for d in dist] + [1])))

    section("Role-wise statistics", "Candidate counts and average match signal by job title.")
    role_rows = []
    for role in sorted(set(r["job_title"] for r in records)):
        subset = [r for r in records if r["job_title"] == role]
        role_rows.append({
            "Job title": role,
            "Candidates": len(subset),
            "Average match": round(sum(to_float(x["score"]) for x in subset) / len(subset), 1),
            "Average experience (yrs)": round(sum(to_float(x["experience_years"]) for x in subset) / len(subset), 1),
            "Shortlisted": sum(1 for x in subset if x["stage"] in SHORTLIST_PLUS),
            "Hired": sum(1 for x in subset if x["stage"] == "Hired"),
        })
    st.dataframe(pd.DataFrame(role_rows), hide_index=True, **DF_W)
    st.caption("Counts use each candidate's current stage only; stage history is not stored, so rejected candidates are not counted as "
               "having been shortlisted or interviewed. These are descriptive summaries, not measures of candidate quality or fairness.")


# ============================================================
# PAGE: INTERVIEW STUDIO
# ============================================================
def page_interview():
    hero(
        "Interview studio",
        "Prepare structured, job-related questions.",
        "Generate questions for a human-led interview. Missing skills are topics to clarify, not proof a candidate lacks them.",
    )
    source, pool = candidate_pool()
    if not pool:
        empty_state("No candidates available", "Run a candidate comparison first so there are candidates to prepare for.")
        nav_button("Go to Smart Screening", "Smart Screening", "interview_empty", primary=True)
        return
    if source == "saved pipeline":
        st.info("No screening run in this session, so candidates are loaded from your saved pipeline.")

    job_text = st.session_state.job_text
    if not job_text.strip():
        job_text = st.text_area("Job description", height=160, key="tm_interview_job",
                                placeholder="Paste the job description the questions should relate to.")

    key_ai = "enabled" if os.getenv("GOOGLE_API_KEY") else "off"
    st.caption("AI generation (Gemini): {}. {}".format(
        key_ai,
        "Questions are generated by Gemini when it responds, with a built-in template fallback."
        if key_ai == "enabled" else "No GOOGLE_API_KEY found, so built-in template questions are used."
    ))

    labels = [p["label"] for p in pool]
    selected = st.selectbox("Choose a candidate", labels, key="tm_interview_candidate")
    candidate = next(p["data"] for p in pool if p["label"] == selected)

    if st.button("Generate interview questions", type="primary", key="tm_questions_btn", disabled=not job_text.strip()):
        try:
            with st.spinner("Preparing interview questions..."):
                st.session_state.questions = generate_interview_questions(candidate, job_text)
                st.session_state.questions_for = selected
            st.success("Interview questions generated.")
        except Exception as error:
            st.error("Question generation failed: {}".format(error))
    if not job_text.strip():
        st.caption("Add a job description to enable question generation.")

    if st.session_state.questions and st.session_state.questions_for == selected:
        section("Question set", "For {}".format(selected))
        for i, question in enumerate(st.session_state.questions, start=1):
            md_html('<div class="tm-q"><div class="tm-q-num">{:02d}</div><div class="tm-q-text">{}</div></div>'.format(i, esc(question)))
        text = "\n".join("{}. {}".format(i, q) for i, q in enumerate(st.session_state.questions, start=1))
        st.download_button("Download questions (.txt)", text.encode("utf-8"), file_name="interview_questions.txt",
                           mime="text/plain", key="tm_questions_dl")
        st.caption("Review every question before use, and keep the interview focused on job-related topics.")
    elif st.session_state.questions:
        st.caption("Generate questions for this candidate to see them here.")


# ============================================================
# PAGE: SHORTLIST EMAIL
# ============================================================
def page_email():
    hero(
        "Shortlist email",
        "Draft a recruiter email for review.",
        "Prepare a draft for your team. Nothing is sent automatically, and every draft needs human approval.",
    )
    callout("<b>This page never sends email.</b> Copy or download the draft and send it yourself after review.", warn=True)
    source, pool = candidate_pool()
    if not pool:
        empty_state("No candidates available", "Run a candidate comparison first so you can choose who to include.")
        nav_button("Go to Smart Screening", "Smart Screening", "email_empty", primary=True)
        return

    ids = []
    for p in pool:
        cid = str(p["data"].get("candidate_id", p["label"]))
        if cid not in ids:
            ids.append(cid)
    selected = st.multiselect("Candidates to include", ids, key="tm_email_candidates")
    default_role = st.session_state.job_title or "Open Position"
    role = st.text_input("Position title", value=default_role, key="tm_email_role")

    if st.button("Generate email draft", type="primary", key="tm_email_btn", disabled=not selected):
        try:
            with st.spinner("Drafting the email..."):
                draft = draft_shortlist_email(selected, role.strip() or default_role)
            st.session_state.email_draft = draft
            st.session_state["tm_email_editor"] = draft
            st.success("Draft created. Review and edit it below.")
        except Exception as error:
            st.error("Email generation failed: {}".format(error))
    if not selected:
        st.caption("Select at least one candidate to generate a draft.")

    if st.session_state.email_draft:
        section("Edit your draft")
        edited = st.text_area("Email content", value=st.session_state.email_draft, height=300, key="tm_email_editor")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Save draft", key="tm_email_save", **BTN_W):
                st.session_state.email_draft = edited
                st.success("Draft saved for this session. It has not been sent.")
        with c2:
            st.download_button("Download draft (.txt)", edited.encode("utf-8"), file_name="shortlist_email_draft.txt",
                               mime="text/plain", key="tm_email_dl", **DL_W)
        st.caption("Drafts are kept in this browser session only. Save a copy before you sign out.")


# ============================================================
# PAGE: FAIRNESS REVIEW
# ============================================================
def run_text_swap_test(find_text, replace_text):
    """Genuine counterfactual test: replace text in each resume and re-run the real
    matching engine. Skills and experience are not re-extracted, so only the
    text-similarity component of the score can change."""
    candidates = st.session_state.candidates
    job_text = st.session_state.job_text
    profile = st.session_state.job_profile or analyze_job(job_text)
    pattern = re.compile(re.escape(find_text), re.IGNORECASE)

    swapped, hits = [], {}
    for c in candidates:
        new_text, count = pattern.subn(lambda m: replace_text, str(c.get("raw_text", "") or ""))
        clone = dict(c)
        clone["raw_text"] = new_text
        swapped.append(clone)
        hits[c.get("candidate_id")] = count
    if not any(hits.values()):
        return None

    original = {x["candidate_id"]: x for x in rank_candidates(candidates, job_text, profile)}
    changed = {x["candidate_id"]: x for x in rank_candidates(swapped, job_text, profile)}
    rows = []
    for cid, base in original.items():
        new = changed.get(cid, base)
        rows.append({
            "Candidate": cid,
            "Replacements made": hits.get(cid, 0),
            "Original score": base["score"],
            "Score after swap": new["score"],
            "Difference": round(new["score"] - base["score"], 1),
            "Original rank": base.get("rank"),
            "Rank after swap": new.get("rank"),
            "Semantic (original)": base.get("semantic_similarity"),
            "Semantic (after swap)": new.get("semantic_similarity"),
        })
    return {"find": find_text, "replace": replace_text, "rows": rows}


def page_fairness():
    hero(
        "Responsible AI",
        "Fairness review and transparency.",
        "Understand what the match score measures, where automated screening can go wrong, and how to keep people in charge of decisions.",
    )
    callout("<b>Important:</b> TalentMatch does not claim to be unbiased. No test on this page proves fairness, "
            "and match scores must never be the sole basis for a hiring or rejection decision.", warn=True)

    c1, c2 = st.columns(2)
    with c1:
        md_html("""
            <div class="tm-card tm-static"><h4>How the score is built</h4>
            <p>The score uses only job-related signals, with the weights defined in the matching engine:</p>
            <ul>
                <li>Required skills: 60% (70% when the job lists no preferred skills)</li>
                <li>Preferred skills: 10% (0% when none are listed)</li>
                <li>Experience: 15%, as a ratio to the detected minimum</li>
                <li>Semantic similarity between resume and job text: 15%</li>
            </ul>
            <p>Candidates are referenced by an anonymous ID generated from file contents, not by name.</p></div>
        """)
    with c2:
        md_html("""
            <div class="tm-card tm-static"><h4>Potential bias risks</h4>
            <ul>
                <li>Text similarity models can pick up on wording, school names, locations or other proxies for protected traits.</li>
                <li>A fixed skill vocabulary favours candidates who describe skills with the same words as the job.</li>
                <li>Career breaks, non-linear careers and unusual resume layouts can lower extracted experience.</li>
                <li>A job description that over-specifies requirements can screen out capable candidates.</li>
            </ul></div>
        """)
    c3, c4 = st.columns(2)
    with c3:
        md_html("""
            <div class="tm-card tm-static"><h4>Limitations of automated screening</h4>
            <ul>
                <li>Parsing is heuristic. Skills, education and experience can be missed or misread.</li>
                <li>Scanned or image-based PDFs cannot be read, because OCR is not supported.</li>
                <li>Experience may be estimated from date ranges and is marked with low confidence.</li>
                <li>A missing skill means it was not found in the text, not that the candidate lacks it.</li>
            </ul></div>
        """)
    with c4:
        md_html("""
            <div class="tm-card tm-static"><h4>Human-review reminders</h4>
            <ul>
                <li>Read the original resume before acting on any score.</li>
                <li>Confirm the required and preferred skills with the hiring manager.</li>
                <li>Use the same job-related questions for every interviewed candidate.</li>
                <li>Record the reasons behind decisions, and review outcomes for patterns across groups.</li>
            </ul></div>
        """)

    section("Text-swap test", "Replace a word or name in every resume and re-run the real matching engine.")
    if not st.session_state.candidates or not st.session_state.ranked or not st.session_state.job_text:
        st.info("Run a candidate comparison in this session first. The test needs the processed resumes and the job description.")
        nav_button("Go to Smart Screening", "Smart Screening", "fairness_empty", primary=True)
        return

    callout("This is a small, genuine counterfactual check, not a bias audit. Skills and experience are not re-extracted, so only "
            "the text-similarity part of the score can change. Resumes that do not contain the text are unaffected.")
    with st.form("tm_swap_form"):
        a, b = st.columns(2)
        with a:
            find_text = st.text_input("Text to find", placeholder="e.g. a first name that appears in a resume")
        with b:
            replace_text = st.text_input("Replace with", placeholder="e.g. a different first name")
        run_swap = st.form_submit_button("Run text-swap test", type="primary", **SUBMIT_W)
    if run_swap:
        if not find_text.strip():
            st.error("Enter the text to find.")
        elif find_text.strip().lower() == replace_text.strip().lower():
            st.warning("The replacement is identical to the original text, so nothing would change.")
        else:
            try:
                with st.spinner("Re-running the matching engine on modified resumes..."):
                    result = run_text_swap_test(find_text.strip(), replace_text.strip())
                if result is None:
                    st.session_state.swap_result = None
                    st.info("None of the processed resumes contain that text, so there is nothing to test.")
                else:
                    st.session_state.swap_result = result
            except Exception as error:
                st.error("The test could not run: {}".format(error))

    result = st.session_state.swap_result
    if result:
        rows = result["rows"]
        affected = [r for r in rows if r["Replacements made"] > 0]
        changed = [r for r in affected if r["Difference"] != 0]
        rank_moves = [r for r in rows if r["Original rank"] != r["Rank after swap"]]
        max_diff = max([abs(r["Difference"]) for r in rows] + [0])
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Resumes containing the text", len(affected))
        k2.metric("Scores that changed", len(changed))
        k3.metric("Largest score change", "{:.1f}".format(max_diff))
        k4.metric("Rank changes", len(rank_moves))
        st.dataframe(pd.DataFrame(rows), hide_index=True, **DF_W)
        if changed or rank_moves:
            st.warning("Replacing “{}” with “{}” changed scores or ranks. Review which candidates moved and why.".format(
                result["find"], result["replace"]))
        else:
            st.success("Replacing “{}” with “{}” changed no scores or ranks in this run. This is one small test and does not show the system is fair.".format(
                result["find"], result["replace"]))


# ============================================================
# ROUTER + FOOTER
# ============================================================
PAGE_RENDERERS = {
    "Overview": page_overview,
    "Smart Screening": page_screening,
    "Candidates": page_candidates,
    "Candidate Pipeline": page_pipeline,
    "Recruitment Analytics": page_analytics,
    "Interview Studio": page_interview,
    "Shortlist Email": page_email,
    "Fairness Review": page_fairness,
}

current_page = render_top_bar()
show_flash()
PAGE_RENDERERS.get(current_page, page_overview)()

md_html("""
    <div class="tm-footer">
        <span><b>TalentMatch</b> · Hiring intelligence workspace</span>
        <span>Human review is required for every hiring decision.</span>
    </div>
""")
