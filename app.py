import sys
import os
import importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st

# ══════════════════════════════════════════════════════════════════════════════
#  DESIGN SYSTEM — inlined (no external theme.py needed)
# ══════════════════════════════════════════════════════════════════════════════
_DASHBOARD_CSS = """<style>
/* ── SIDEBAR: force visible — highest possible specificity ── */
html body section[data-testid="stSidebar"],
html body div[data-testid="stSidebar"],
html body [data-testid="stSidebar"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    transform: none !important;
    margin-left: 0 !important;
    left: 0 !important;
}
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

/* ── Reset & Base ──────────────────────────────────────────────────────── */
/* ── Global Styles Overrides ── */
a, a:hover, a * {
    text-decoration: none !important;
}
input, textarea {
    caret-color: #2563EB !important;
}
.block-container {
    padding: 0 2rem 2.5rem 2rem !important;
}

*, *::before, *::after { box-sizing: border-box; margin: 0; }
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    font-size: 14px;
    -webkit-font-smoothing: antialiased;
    color: #24292F;
}
a {
    text-decoration: none !important;
}

/* ── Hide Streamlit chrome ─────────────────────────────────────────────── */
#MainMenu, footer, header               { visibility: hidden !important; }
[data-testid="stToolbar"]               { display: none !important; }
[data-testid="stDecoration"]            { display: none !important; }
/* collapsedControl kept visible — needed for sidebar to work */

/* ── Page background ───────────────────────────────────────────────────── */
[data-testid="stHeader"]                { display: none !important; }
.stApp, [data-testid="stAppViewContainer"],
[data-testid="stMain"], html, body      { background: #F6F8FA !important; }
[data-testid="stAppViewBlockContainer"] {
    padding-top: 0rem !important;
    padding-bottom: 2rem !important;
}
.block-container {
    background: transparent !important;
    padding: 0 2rem 5rem 2rem !important;
    max-width: 100% !important;
}

/* ── Sidebar ───────────────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: #0D1117 !important;
    border-right: 1px solid #21262D !important;
    min-width: 64px !important;
    max-width: 64px !important;
    box-shadow: 2px 0 16px rgba(0,0,0,.25) !important;
}
[data-testid="stSidebar"] > div:first-child {
    padding: 0 !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
}
[data-testid="stSidebar"] section { padding: 0 !important; }
[data-testid="stSidebar"] .stButton > button {
    background: transparent !important; border: none !important;
    border-radius: 10px !important; color: #8C959F !important;
    -webkit-text-fill-color: #8C959F !important; font-size: 20px !important;
    width: 44px !important; height: 44px !important; padding: 0 !important;
    min-height: unset !important; line-height: 1 !important;
    margin: 2px auto !important; box-shadow: none !important;
    transform: none !important; transition: all 0.15s !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: #161B22 !important; color: #fff !important;
    -webkit-text-fill-color: #fff !important; transform: none !important;
    box-shadow: none !important;
}
[data-testid="stSidebar"] .stButton > button:focus { outline: none !important; box-shadow: none !important; }
[data-testid="stSidebar"] .stButton > button p { font-size: 20px !important; margin: 0 !important; }

/* ── Top navbar ────────────────────────────────────────────────────────── */
.rp-topnav {
    position: sticky; top: 0; z-index: 999;
    display: flex; align-items: center;
    height: 60px; padding: 0 28px;
    background: #ffffff;
    border-bottom: 1px solid #E1E4E8;
    box-shadow: 0 1px 4px rgba(13,17,23,.08);
    margin: 0 -2rem 0 -2rem; gap: 18px;
}
.rp-topnav-logo { display: flex; align-items: center; gap: 10px; flex-shrink: 0; }
.rp-topnav-logo-icon {
    width: 32px; height: 32px; background: #2563EB; border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800;
    font-size: 13px; color: #fff; flex-shrink: 0; letter-spacing: -.5px;
}
.rp-topnav-logo-name {
    font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800;
    font-size: 18px; color: #0D1117; letter-spacing: -.03em; white-space: nowrap;
}
.rp-topnav-logo-name em { font-style: normal; color: #2563EB; }
.rp-topnav-logo-tag {
    font-size: 9px; font-weight: 600; letter-spacing: .14em;
    text-transform: uppercase; color: #8C959F; margin-top: 1px;
}
.rp-topnav-sep { width: 1px; height: 24px; background: #E1E4E8; flex-shrink: 0; }
/* topnav search removed */
.rp-topnav-right { display: flex; align-items: center; gap: 10px; margin-left: auto; flex-shrink: 0; }
.rp-live-chip {
    display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px;
    border-radius: 20px; font-size: 11px; font-weight: 600;
    background: #DAFBE1; border: 1px solid #ACEEBB; color: #1A7F37; white-space: nowrap;
}
.rp-live-dot { width: 6px; height: 6px; border-radius: 50%; background: #1A7F37; animation: rp-blink 2s infinite; }
@keyframes rp-blink { 0%,100%{opacity:1} 50%{opacity:.3} }
.rp-topnav-avatar {
    width: 32px; height: 32px; border-radius: 50%; background: #2563EB;
    display: flex; align-items: center; justify-content: center;
    font-size: 12px; font-weight: 700; color: #fff; cursor: pointer;
    border: 2px solid #EFF6FF;
}

/* ── Sub-nav tab row ───────────────────────────────────────────────────── */
.rp-subnav {
    background: #fff;
    border-bottom: 1px solid #E1E4E8;
    margin: 0 -2rem;
    padding: 0 2rem;
    display: flex;
    gap: 8px;
    overflow-x: auto;
}
.rp-subnav-link {
    background: transparent;
    color: #57606A;
    border: none;
    border-bottom: 2.5px solid transparent;
    border-radius: 0;
    font-size: 13px;
    font-weight: 500;
    padding: 12px 16px;
    text-decoration: none;
    transition: color .15s, border-color .15s;
    white-space: nowrap;
    cursor: pointer;
}
.rp-subnav-link:hover {
    color: #0D1117;
    border-bottom-color: #8C959F;
}
.rp-subnav-link.active {
    color: #2563EB;
    border-bottom-color: #2563EB;
    font-weight: 700;
}

/* ══════════════════════════════════════════════════════════════════
   BUTTONS — nuclear override: targets every possible Streamlit button
   ══════════════════════════════════════════════════════════════════ */

/* Every button in the app — wildcard catch */
button:not([data-testid="stSidebarNavButton"]):not(.rp-nav-btn) {
    background: #7C3AED !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    border: 1.5px solid #6D28D9 !important;
    border-radius: 8px !important;
    font-size: 13.5px !important;
    font-weight: 600 !important;
    padding: 10px 20px !important;
    box-shadow: 0 1px 4px rgba(124,58,237,0.18) !important;
    transition: background .15s ease, box-shadow .15s ease, transform .1s ease !important;
    letter-spacing: .01em !important;
    cursor: pointer !important;
    outline: none !important;
    min-height: 42px !important;
}

/* Hover — light up, lift */
button:not([data-testid="stSidebarNavButton"]):not(.rp-nav-btn):hover {
    background: #6D28D9 !important;
    border-color: #5B21B6 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 16px rgba(124,58,237,0.35) !important;
}

/* Active / click */
button:not([data-testid="stSidebarNavButton"]):not(.rp-nav-btn):active {
    transform: translateY(0px) !important;
    background: #5B21B6 !important;
    box-shadow: 0 2px 6px rgba(124,58,237,0.2) !important;
}

/* Focus ring — accessibility */
button:not([data-testid="stSidebarNavButton"]):not(.rp-nav-btn):focus {
    outline: none !important;
    box-shadow: 0 0 0 3px rgba(124,58,237,0.3) !important;
}

/* Text / p inside button */
button p, button span, button div {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    background: transparent !important;
    margin: 0 !important;
}

/* Sidebar buttons — keep transparent/ghost style */
[data-testid="stSidebar"] button {
    background: transparent !important;
    border: none !important;
    color: #8C959F !important;
    -webkit-text-fill-color: #8C959F !important;
    box-shadow: none !important;
    transform: none !important;
    min-height: unset !important;
    padding: 0 !important;
}
[data-testid="stSidebar"] button:hover {
    background: #161B22 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    transform: none !important;
    box-shadow: none !important;
}
[data-testid="stSidebar"] button p {
    color: inherit !important;
    -webkit-text-fill-color: inherit !important;
}

/* Download button — green */
[data-testid="stDownloadButton"] button {
    background: #1A7F37 !important;
    border-color: #166229 !important;
    box-shadow: 0 1px 4px rgba(26,127,55,0.2) !important;
}
[data-testid="stDownloadButton"] button:hover {
    background: #166229 !important;
    border-color: #145224 !important;
    box-shadow: 0 6px 16px rgba(26,127,55,0.32) !important;
}

/* Black hover artifact fix — no background on inner elements */
button:hover * {
    background: transparent !important;
    -webkit-text-fill-color: inherit !important;
}

/* Tooltip div that appears when hovering st.button with help= param */
div[data-testid="stTooltipHoverTarget"]:hover + div,
div[data-baseweb="popover"],
div[data-baseweb="tooltip"] > div {
    display: none !important;
    visibility: hidden !important;
}

/* ── Remove ALL hover toolbar / floating action bar artifacts ───────────── */
/* Streamlit 1.32+ shows a floating dark bar when hovering widgets */
[data-testid="stElementToolbarButton"],
[data-testid="stElementToolbar"],
[data-testid="StyledFullScreenButton"],
.stElementToolbar,
.element-container:hover [data-testid="stElementToolbar"],
div[class*="Toolbar"],
div[class*="ToolbarActions"],
div[class*="toolbar"],
div[class*="floatingButton"],
/* The actual compiled class Streamlit uses (dark floating bar) */
div[style*="background: rgb(14, 17, 23)"],
div[style*="background: rgb(38, 39, 48)"],
div[style*="background-color: rgb(14, 17, 23)"],
div[style*="background-color: rgb(38, 39, 48)"] {
    display: none !important;
    visibility: hidden !important;
    opacity: 0 !important;
    pointer-events: none !important;
}

/* Specifically target the black box that appears near text inputs on hover */
.stTextInput:hover ~ div[data-testid="stElementToolbar"],
.stTextArea:hover ~ div[data-testid="stElementToolbar"],
div.stTextInput div[data-testid="stElementToolbar"],
div.stTextArea div[data-testid="stElementToolbar"] {
    display: none !important;
}

/* Hide Streamlit's tooltip popup boxes (dark background) */
div[role="tooltip"],
div[data-baseweb="tooltip"],
[data-testid="stTooltipHoverTarget"] > div:last-child {
    background: transparent !important;
    box-shadow: none !important;
}

/* ── Inputs ─────────────────────────────────────────────────────────────── */
.stTextInput input, .stTextArea textarea {
    background: #fff !important; color: #0D1117 !important;
    border: 1.5px solid #D0D7DE !important; border-radius: 8px !important;
    font-size: 13.5px !important; font-family: 'Inter', sans-serif !important;
    transition: all .2s !important; padding: 10px 13px !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #2563EB !important;
    box-shadow: 0 0 0 3px rgba(124,58,237,.12) !important; outline: none !important;
}
.stTextInput label, .stTextArea label, .stSelectbox label {
    color: #24292F !important; font-size: 12.5px !important;
    font-weight: 600 !important; letter-spacing: .02em !important; margin-bottom: 4px !important;
}
[data-baseweb="select"] > div {
    background: #fff !important; border: 1.5px solid #D0D7DE !important;
    border-radius: 8px !important; color: #0D1117 !important; font-size: 13.5px !important;
}
[data-baseweb="select"] > div:focus-within {
    border-color: #2563EB !important; box-shadow: 0 0 0 3px rgba(124,58,237,.12) !important;
}

/* ── Metrics ───────────────────────────────────────────────────────────── */
[data-testid="metric-container"] {
    background: #fff !important; border: 1px solid #E1E4E8 !important;
    border-radius: 12px !important; border-left: 4px solid #2563EB !important;
    padding: 20px !important; box-shadow: 0 1px 4px rgba(13,17,23,.06) !important;
    transition: all .2s !important;
}
[data-testid="metric-container"]:hover {
    box-shadow: 0 4px 16px rgba(13,17,23,.1) !important; transform: translateY(-2px) !important;
}
[data-testid="stMetricLabel"] > div {
    font-size: 11px !important; font-weight: 700 !important; color: #57606A !important;
    text-transform: uppercase !important; letter-spacing: .1em !important;
}
[data-testid="stMetricValue"] > div {
    font-size: 28px !important; font-weight: 800 !important; color: #2563EB !important;
    -webkit-text-fill-color: #2563EB !important; letter-spacing: -.03em !important;
    line-height: 1.2 !important; font-family: 'Plus Jakarta Sans', sans-serif !important;
}
[data-testid="stMetricDelta"] { font-size: 12px !important; font-weight: 600 !important; }

/* ── Tabs ──────────────────────────────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
    background: #F6F8FA !important; border: 1.5px solid #E1E4E8 !important;
    border-radius: 9px !important; padding: 3px !important; gap: 2px !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important; color: #57606A !important;
    border-radius: 7px !important; font-size: 13px !important;
    font-weight: 500 !important; border: none !important; transition: all .15s !important;
}
.stTabs [data-baseweb="tab"]:hover { background: #fff !important; color: #0D1117 !important; }
.stTabs [aria-selected="true"] {
    background: #2563EB !important; color: #fff !important;
    font-weight: 700 !important; box-shadow: 0 2px 6px rgba(124,58,237,.3) !important;
}

/* ── Alerts ────────────────────────────────────────────────────────────── */
.stSuccess > div { background: #DAFBE1 !important; border: 1px solid #ACEEBB !important; border-left: 4px solid #1A7F37 !important; color: #1A4731 !important; border-radius: 8px !important; }
.stError   > div { background: #FFEBE9 !important; border: 1px solid #FFCECB !important; border-left: 4px solid #CF222E !important; color: #82071E !important; border-radius: 8px !important; }
.stInfo    > div { background: #EFF6FF !important; border: 1px solid #BFDBFE !important; border-left: 4px solid #2563EB !important; color: #4C1D95 !important; border-radius: 8px !important; }
.stWarning > div { background: #FFF8C5 !important; border: 1px solid #FAE17D !important; border-left: 4px solid #9A6700 !important; color: #4B2900 !important; border-radius: 8px !important; }

/* ── DataFrames ────────────────────────────────────────────────────────── */
.stDataFrame {
    background: #fff !important; border: 1px solid #E1E4E8 !important;
    border-radius: 12px !important; overflow: hidden !important;
    box-shadow: 0 1px 4px rgba(13,17,23,.05) !important;
}

/* ── Expanders ─────────────────────────────────────────────────────────── */
.stExpander {
    background: #fff !important; border: 1px solid #E1E4E8 !important;
    border-radius: 12px !important; margin-bottom: 8px !important;
    box-shadow: 0 1px 3px rgba(13,17,23,.04) !important; transition: border-color .15s !important;
}
.stExpander:hover { border-color: #2563EB !important; }
.stExpander summary { color: #0D1117 !important; font-weight: 600 !important; }

/* ── Download button ───────────────────────────────────────────────────── */
.stDownloadButton > button {
    background: #F6F8FA !important; color: #0D1117 !important;
    -webkit-text-fill-color: #0D1117 !important; border: 1.5px solid #D0D7DE !important;
    border-radius: 8px !important; font-weight: 600 !important;
    font-size: 13px !important; box-shadow: none !important;
}
.stDownloadButton > button:hover {
    background: #EAEEF2 !important; border-color: #8C959F !important;
    transform: none !important; box-shadow: none !important;
}

/* ── Progress & Spinner ────────────────────────────────────────────────── */
.stProgress > div > div > div > div {
    background: linear-gradient(90deg, #2563EB, #A855F7) !important; border-radius: 99px !important;
}
.stSpinner > div { border-top-color: #2563EB !important; }
.stMultiSelect [data-baseweb="tag"] {
    background: #EFF6FF !important; color: #4C1D95 !important;
    border-radius: 5px !important; font-weight: 600 !important; font-size: 12px !important;
}

/* ── Scrollbar ─────────────────────────────────────────────────────────── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: #F6F8FA; }
::-webkit-scrollbar-thumb { background: #D0D7DE; border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: #2563EB; }

/* ── Typography ────────────────────────────────────────────────────────── */
h1 { color: #0D1117 !important; font-size: 26px !important; font-weight: 800 !important; letter-spacing: -.03em !important; font-family: 'Plus Jakarta Sans', sans-serif !important; line-height: 1.25 !important; }
h2 { color: #0D1117 !important; font-size: 20px !important; font-weight: 700 !important; letter-spacing: -.02em !important; font-family: 'Plus Jakarta Sans', sans-serif !important; }
h3 { color: #24292F !important; font-size: 16px !important; font-weight: 700 !important; font-family: 'Plus Jakarta Sans', sans-serif !important; }
p  { color: #24292F !important; font-size: 14px !important; line-height: 1.65 !important; }
li { color: #24292F !important; font-size: 14px !important; }
strong { color: #0D1117 !important; font-weight: 700 !important; }
small  { color: #57606A !important; font-size: 12px !important; }
code {
    background: #F6F8FA !important; color: #4C1D95 !important;
    border: 1px solid #E1E4E8 !important; border-radius: 5px !important;
    padding: 2px 6px !important; font-size: 12px !important; font-weight: 500 !important;
}

/* ── Shared page-module components ─────────────────────────────────────── */
.rp-page-title {
    margin-bottom: 24px;
    padding-bottom: 20px;
    border-bottom: 1px solid #E1E4E8;
}
.rp-page-title h1 {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 26px !important; font-weight: 800 !important;
    color: #0D1117 !important; letter-spacing: -.03em !important;
    line-height: 1.25 !important; margin: 0 0 6px 0 !important;
}
.rp-page-title p {
    color: #57606A !important; font-size: 14px !important;
    font-weight: 400 !important; margin: 0 !important; line-height: 1.5 !important;
}

.rp-card {
    background: #fff; border: 1.5px solid #E1E4E8;
    border-radius: 12px; padding: 20px;
    box-shadow: 0 1px 4px rgba(13,17,23,.05);
    transition: all .2s;
}
.rp-card:hover { box-shadow: 0 4px 16px rgba(13,17,23,.08); border-color: #BFDBFE; }
.rp-card-accent { border-left: 4px solid #2563EB !important; }

.rp-banner {
    border-radius: 0 12px 12px 0;
    padding: 14px 20px; margin-bottom: 24px;
    border-left-width: 4px; border-left-style: solid;
}
.rp-banner-info    { background: #EFF6FF; border-color: #2563EB; border: 1px solid #BFDBFE; border-left: 4px solid #2563EB; }
.rp-banner-success { background: #DAFBE1; border-color: #1A7F37; border: 1px solid #ACEEBB; border-left: 4px solid #1A7F37; }
.rp-banner-warn    { background: #FFF8C5; border-color: #9A6700; border: 1px solid #FAE17D; border-left: 4px solid #9A6700; }

.rp-label {
    font-size: 11px; font-weight: 700; color: #57606A;
    text-transform: uppercase; letter-spacing: .12em; margin-bottom: 14px;
}

/* ── Footer ────────────────────────────────────────────────────────────── */
.rp-footer {
    margin: 64px -2rem 0 -2rem;
    background: #0D1117; border-top: 1px solid #21262D;
    padding: 52px 56px 32px; box-sizing: border-box;
}
.rp-footer-grid {
    display: grid; grid-template-columns: 2fr 1fr 1fr 1fr;
    gap: 48px; margin-bottom: 40px;
}
.rp-footer-brand {
    font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 800;
    font-size: 22px; color: #F0F6FF; letter-spacing: -.03em; margin-bottom: 12px;
}
.rp-footer-brand em { font-style: normal; color: #93C5FD; }
.rp-footer-desc { font-size: 13.5px; color: #57606A; line-height: 1.75; margin-bottom: 20px; max-width: 280px; }
.rp-footer-tags { display: flex; flex-wrap: wrap; gap: 8px; }
.rp-footer-tag {
    font-size: 10.5px; font-weight: 700; letter-spacing: .07em; padding: 4px 10px;
    border-radius: 5px; text-transform: uppercase;
    background: rgba(124,58,237,.15); border: 1px solid rgba(124,58,237,.3); color: #93C5FD;
}
.rp-footer-col-title {
    font-size: 10.5px; font-weight: 700; letter-spacing: .14em;
    text-transform: uppercase; color: #484F58; margin-bottom: 18px;
}
.rp-footer-link {
    display: block; font-size: 13.5px; color: #57606A;
    margin-bottom: 11px; cursor: pointer; transition: color .15s; text-decoration: none;
}
.rp-footer-link:hover { color: #F0F6FF; }
.rp-footer-bottom {
    display: flex; align-items: center; justify-content: space-between;
    padding-top: 24px; border-top: 1px solid #21262D; gap: 16px; flex-wrap: wrap;
}
.rp-footer-copy { font-size: 12.5px; color: #484F58; }
.rp-footer-copy b { color: #93C5FD; font-weight: 600; }
.rp-footer-status { display: flex; align-items: center; gap: 7px; font-size: 12.5px; color: #484F58; }
.rp-footer-status-dot { width: 7px; height: 7px; border-radius: 50%; background: #1A7F37; box-shadow: 0 0 6px #1A7F37; }
.rp-footer-links-row { display: flex; gap: 24px; }
.rp-footer-bottom-link { font-size: 12.5px; color: #484F58; cursor: pointer; transition: color .15s; }
.rp-footer-bottom-link:hover { color: #F0F6FF; }
</style>"""

def inject_global_styles():
    st.markdown(_DASHBOARD_CSS, unsafe_allow_html=True)
    # Force sidebar visible via JS — overrides any CSS that hid it
    st.markdown("""<script>
(function() {
    function showSidebar() {
        var s = document.querySelector('[data-testid="stSidebar"]');
        var c = document.querySelector('[data-testid="collapsedControl"]');
        if (s) { s.style.setProperty('display', 'flex', 'important'); s.style.setProperty('visibility', 'visible', 'important'); }
        if (c) { c.style.setProperty('display', 'flex', 'important'); }
    }
    showSidebar();
    setTimeout(showSidebar, 100);
    setTimeout(showSidebar, 500);
})();
</script>""", unsafe_allow_html=True)

def page_header(icon: str, title: str, subtitle: str):
    st.markdown(f"""
<div class="rp-page-title">
    <h1>{icon} {title}</h1>
    <p>{subtitle}</p>
</div>
""", unsafe_allow_html=True)

def info_banner(text: str, kind: str = "info"):
    cls = f"rp-banner rp-banner-{kind}"
    st.markdown(f'<div class="{cls}"><div style="font-size:13px;color:#24292F;line-height:1.7;">{text}</div></div>',
                unsafe_allow_html=True)

def section_label(text: str):
    st.markdown(f'<div class="rp-label">{text}</div>', unsafe_allow_html=True)

def render_footer():
    st.markdown("""<div class="rp-footer">
  <div class="rp-footer-grid">
    <div>
      <div class="rp-footer-brand">Rank<em>Pilot</em></div>
      <div class="rp-footer-desc">A full-stack SEO intelligence platform for keyword research, site auditing, backlink analysis and competitor tracking. Final Year Project 2026.</div>
      <div class="rp-footer-tags">
        <span class="rp-footer-tag">Python</span>
        <span class="rp-footer-tag">Streamlit</span>
        <span class="rp-footer-tag">NLTK</span>
        <span class="rp-footer-tag">BeautifulSoup</span>
        <span class="rp-footer-tag">Plotly</span>
      </div>
    </div>
    <div>
      <div class="rp-footer-col-title">Tools</div>
      <a class="rp-footer-link" href="/?go=dashboard" target="_self">📊 Dashboard</a>
      <a class="rp-footer-link" href="/?go=keywords" target="_self">🔍 Keyword Research</a>
      <a class="rp-footer-link" href="/?go=content-gap" target="_self">📈 Content Gap</a>
      <a class="rp-footer-link" href="/?go=rank-tracker" target="_self">📍 Rank Tracker</a>
    </div>
    <div>
      <div class="rp-footer-col-title">Analysis</div>
      <a class="rp-footer-link" href="/?go=site-audit" target="_self">🕷️ Site Audit</a>
      <a class="rp-footer-link" href="/?go=backlinks" target="_self">🔗 Backlink Analysis</a>
      <a class="rp-footer-link" href="/?go=competitors" target="_self">🏆 Competitor Analysis</a>
      <a class="rp-footer-link" href="/?go=reports" target="_self">📄 PDF Report</a>
    </div>
    <div>
      <div class="rp-footer-col-title">Project</div>
      <span class="rp-footer-link" onclick="alert('🎓 Final Year Project — RankPilot 2026')">🎓 Final Year Project</span>
      <span class="rp-footer-link" onclick="alert('📘 Documentation is in development.')">📘 Documentation</span>
      <span class="rp-footer-link" onclick="alert('⚙️ GitHub repository is currently private.')">⚙️ GitHub Repo</span>
      <span class="rp-footer-link" onclick="alert('📬 Contact developer: developer@rankpilot.dev')">📬 Contact</span>
    </div>
  </div>
  <div class="rp-footer-bottom">
    <div class="rp-footer-copy">© 2026 <b>RankPilot</b> · Built with ❤️ using Python &amp; Streamlit</div>
    <div class="rp-footer-status">
      <div class="rp-footer-status-dot"></div>
      All systems operational
    </div>
    <div class="rp-footer-links-row">
      <span class="rp-footer-bottom-link" onclick="alert('Privacy Policy: All processing is local and secure.')">Privacy</span>
      <span class="rp-footer-bottom-link" onclick="alert('Terms: RankPilot is free for educational use.')">Terms</span>
      <span class="rp-footer-bottom-link" onclick="alert('Changelog: v1.0 released June 2026.')">Changelog</span>
    </div>
  </div>
</div>""", unsafe_allow_html=True)


st.set_page_config(
    page_title="RankPilot — SEO Intelligence",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Session defaults ──────────────────────────────────────────────────────────
if "page"         not in st.session_state: st.session_state.page = "Dashboard"
if "show_landing" not in st.session_state: st.session_state.show_landing = True

# ── Slug → page name map ──────────────────────────────────────────────────────
ROUTE_MAP = {
    "app": "Dashboard", "dashboard": "Dashboard",
    "keywords": "Keyword Research", "keyword-research": "Keyword Research",
    "content-gap": "Content Gap Analysis",
    "rank-tracker": "Rank Tracker",
    "site-audit": "Site Audit",
    "backlinks": "Backlink Analysis", "backlink-analysis": "Backlink Analysis",
    "competitors": "Competitor Analysis", "competitor-analysis": "Competitor Analysis",
    "reports": "PDF Report", "pdf-report": "PDF Report",
}

# ── File name map ─────────────────────────────────────────────────────────────
PAGE_MAP = {
    "Dashboard":            "Dashboard",
    "Keyword Research":     "Keywordresearch",
    "Content Gap Analysis": "Contentgap",
    "Site Audit":           "siteAudit",
    "Backlink Analysis":    "Backlink",
    "Rank Tracker":         "rankTracker",
    "Competitor Analysis":  "Competitor",
    "PDF Report":           "pdfReport",
}

SIDEBAR_ICONS = [
    ("📊", "Dashboard",           "Dashboard"),
    ("🔍", "Keyword Research",    "Keyword Research"),
    ("📈", "Content Gap",         "Content Gap Analysis"),
    ("📍", "Rank Tracker",        "Rank Tracker"),
    ("🕷️", "Site Audit",          "Site Audit"),
    ("🔗", "Backlink Analysis",   "Backlink Analysis"),
    ("🏆", "Competitor Analysis", "Competitor Analysis"),
    ("📄", "PDF Report",          "PDF Report"),
]

NAV_LINKS = [
    ("Dashboard",    "Dashboard"),
    ("Keywords",     "Keyword Research"),
    ("Content Gap",  "Content Gap Analysis"),
    ("Rank Tracker", "Rank Tracker"),
    ("Site Audit",   "Site Audit"),
    ("Backlinks",    "Backlink Analysis"),
    ("Competitors",  "Competitor Analysis"),
    ("Reports",      "PDF Report"),
]


def _go(page: str):
    st.session_state.page = page
    st.session_state.show_landing = False
    st.rerun()


def _handle_query():
    target = st.query_params.get("go")
    if isinstance(target, list):
        target = target[0] if target else None

    # Retrieve q parameter from landing page search
    q_val = st.query_params.get("q")
    if isinstance(q_val, list):
        q_val = q_val[0] if q_val else None

    if q_val:
        st.session_state.kw_url = q_val
        st.session_state.audit_url = q_val
        st.session_state.tracker_url = q_val
        st.session_state.comp_url = q_val
        st.session_state.backlink_url = q_val
        st.session_state.gap_url = q_val

    name = ROUTE_MAP.get(str(target or "").strip().lower())
    if name:
        st.session_state.page = name
        st.session_state.show_landing = False
        st.query_params.clear()


# ══════════════════════════════════════════════════════════════════════════════
#  LANDING PAGE  ─ one single CSS block, minimal st.markdown calls
# ══════════════════════════════════════════════════════════════════════════════
def render_landing():
    # ── Sidebar: hidden on landing page only ─────────────────────────────
    st.markdown("""<style>[data-testid="stSidebar"],[data-testid="collapsedControl"]{display:none!important}</style>""", unsafe_allow_html=True)
    _handle_query()

    # Part 1: Styling, Top Marquee, Navbar, Hero, Mockup, Trust Logos, Ratings
    _lp_html_p1 = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,300;0,400;0,500;0,600;0,700;0,800;0,900;1,400&family=Plus+Jakarta+Sans:wght@700;800;900&display=swap');
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
#MainMenu,footer,header{visibility:hidden!important}
[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none!important}
html,body,[class*="css"]{font-family:'Inter',-apple-system,sans-serif!important;-webkit-font-smoothing:antialiased}
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#ffffff!important}
.block-container{padding:0!important;max-width:100%!important;background:transparent!important}
::-webkit-scrollbar{width:5px}::-webkit-scrollbar-track{background:#f5f5f5}::-webkit-scrollbar-thumb{background:#ccc;border-radius:999px}

a, a:hover, a * {
    text-decoration: none !important;
}

/* MARQUEE */
.lp-marquee{position:fixed;top:0;left:0;right:0;z-index:1002;height:32px;overflow:hidden;background:#0F172A;display:flex;align-items:center}
.lp-marquee-track{display:flex;align-items:center;white-space:nowrap;animation:lp-scroll 32s linear infinite}
.lp-marquee-track span{font-size:11.5px;font-weight:600;color:rgba(255,255,255,.65);letter-spacing:.04em;padding:0 32px;display:inline-flex;align-items:center;gap:10px}
.lp-marquee-track span::before{content:"";width:5px;height:5px;border-radius:50%;background:#2563EB;display:inline-block;flex-shrink:0}
@keyframes lp-scroll{0%{transform:translateX(0)}100%{transform:translateX(-50%)}}

/* NAVBAR */
#lp-nav{position:fixed;top:32px;left:0;right:0;z-index:9999;height:64px;background:rgba(255,255,255,.97);border-bottom:1px solid #E2E8F0;backdrop-filter:blur(16px);display:flex;align-items:center;justify-content:space-between;padding:0 56px;font-family:'Inter',sans-serif}
.lp-logo{display:flex;align-items:center;gap:10px;cursor:pointer;text-decoration:none;flex-shrink:0}
.lp-logo-mark{width:34px;height:34px;border-radius:8px;background:#2563EB;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:900;color:#fff}
.lp-logo-text{font-size:18px;font-weight:800;color:#0F172A;letter-spacing:-.04em}
.lp-logo-text em{font-style:normal;color:#2563EB}
.lp-nav-links{display:flex;align-items:center;gap:36px;position:absolute;left:50%;transform:translateX(-50%)}
.lp-nav-links a{font-size:14px;font-weight:500;color:#475569;text-decoration:none;cursor:pointer;transition:color .15s}
.lp-nav-links a:hover{color:#0F172A}
.lp-nav-cta{background:#2563EB;color:#fff!important;border:none;border-radius:999px;padding:9px 24px;font-size:14px;font-weight:700;cursor:pointer;transition:all .18s;text-decoration:none;display:inline-block}
.lp-nav-cta:hover{background:#1D4ED8;transform:translateY(-1px);box-shadow:0 6px 20px rgba(37,99,235,.25)}
#lp-nav-spacer{height:96px}

/* HERO */
.lp-hero{background:linear-gradient(160deg,#EFF6FF 0%,#F8FAFC 50%,#ECFDF5 100%);position:relative;overflow:hidden;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:48px 40px 32px;text-align:center}
.lp-hero-stripes{position:absolute;inset:0;z-index:0;background-image:repeating-linear-gradient(90deg,rgba(37,99,235,.03) 0px,rgba(37,99,235,.03) 1px,transparent 1px,transparent 10px);opacity:.8}
.lp-hero-inner{position:relative;z-index:2;max-width:900px}
.lp-hero-badge{display:inline-flex;align-items:center;gap:8px;background:rgba(37,99,235,.08);border:1px solid rgba(37,99,235,.2);border-radius:999px;padding:5px 16px 5px 8px;font-size:12px;font-weight:700;color:#1E40AF;letter-spacing:.06em;text-transform:uppercase;margin-bottom:24px}
.lp-hero-badge-dot{width:22px;height:22px;border-radius:50%;background:#2563EB;display:flex;align-items:center;justify-content:center;font-size:10px;color:#fff;flex-shrink:0}
.lp-h1{font-size:clamp(44px,6vw,68px)!important;font-weight:700!important;color:#0F172A!important;line-height:.97!important;letter-spacing:-.05em!important;margin-bottom:20px!important;font-family:'Inter',sans-serif!important}
.lp-h1 em{font-style:normal;color:#2563EB}
.lp-hero-sub{font-size:16px;color:#475569;line-height:1.6;max-width:px;margin:0 auto 32px;font-weight:400}

/* SEARCH INPUT */
.lp-input-row{display:flex;align-items:center;max-width:540px;margin:0 auto 28px;background:#fff;border-radius:999px;border:1.5px solid #CBD5E1;overflow:hidden;box-shadow:0 4px 20px rgba(15,23,42,0.06)}
.lp-input{flex:1;border:none;outline:none;padding:14px 22px;font-size:14.5px;color:#0F172A;font-family:'Inter',sans-serif;background:transparent;caret-color:#2563EB !important;cursor:text !important}
.lp-input::placeholder{color:#94A3B8}
.lp-input-btn{background:#FF7A00;color:#fff;border:none;padding:14px 28px;font-size:14px;font-weight:700;cursor:pointer;font-family:'Inter',sans-serif;border-radius:0 999px 999px 0;white-space:nowrap;transition:background .15s}
.lp-input-btn:hover{background:#EA580C}

.lp-trust{display:flex;align-items:center;justify-content:center;gap:24px;flex-wrap:wrap;margin-top:4px}
.lp-trust-item{font-size:12px;color:#475569;font-weight:500}
.lp-hero-btns{display:flex;align-items:center;justify-content:center;gap:16px;margin-top:4px}
.lp-btn-primary{display:inline-block;background:#2563EB;color:#fff!important;text-decoration:none;border-radius:999px;font-size:14px;font-weight:700;padding:12px 32px;box-shadow:0 4px 18px rgba(37,99,235,.3);font-family:'Inter',sans-serif;transition:all .2s}
.lp-btn-primary:hover{background:#1D4ED8;transform:translateY(-1px);box-shadow:0 6px 20px rgba(37,99,235,.4)}
.lp-btn-ghost{display:inline-block;background:transparent;color:#0F172A!important;border:2px solid #0F172A;border-radius:999px;font-size:14px;font-weight:700;padding:12px 28px;text-decoration:none;font-family:'Inter',sans-serif;transition:all .2s}
.lp-btn-ghost:hover{background:#0F172A;color:#fff!important}

/* SCREEN MOCKUP */
.lp-screen-wrap{max-width:900px;margin:32px auto 0;border-radius:16px 16px 0 0;overflow:hidden;border:1.5px solid #E2E8F0;box-shadow:0 20px 50px rgba(15,23,42,0.06)}
.lp-screen-bar{background:#F8FAFC;padding:10px 18px;display:flex;align-items:center;gap:8px;border-bottom:1px solid #E2E8F0}
.lp-screen-dot{width:11px;height:11px;border-radius:50%}
.lp-screen-url{flex:1;max-width:340px;margin-left:10px;background:#fff;border:1px solid #E2E8F0;border-radius:6px;padding:5px 14px;font-size:12px;color:#94A3B8;font-family:'Inter',monospace}
.lp-screen-header{background:#F8FAFC;border-bottom:1px solid #E2E8F0;padding:12px 22px;display:flex;align-items:center;gap:12px}
.lp-screen-title{font-size:14px;font-weight:800;color:#0F172A}
.lp-screen-chip{padding:3px 10px;border-radius:999px;background:rgba(37,99,235,.08);color:#1E40AF;font-size:10px;font-weight:700}
.lp-screen-stats{display:grid;grid-template-columns:repeat(4,1fr);border-bottom:1px solid #E2E8F0}
.lp-screen-stat{padding:14px 20px;border-right:1px solid #E2E8F0;text-align:left;background:#fff}
.lp-screen-stat:last-child{border-right:none}
.lp-stat-val{font-size:20px;font-weight:800;color:#0F172A;letter-spacing:-.04em;line-height:1}
.lp-stat-val .up{color:#10B981}
.lp-stat-lbl{font-size:10px;font-weight:600;color:#94A3B8;text-transform:uppercase;letter-spacing:.08em;margin-top:4px}
.lp-table-row{display:flex;align-items:center;padding:10px 20px;gap:14px;border-bottom:1px solid #F1F5F9;background:#fff;transition:background .15s}
.lp-table-row:hover{background:#FAFAFD}
.lp-table-row.head{background:#F8FAFC;font-size:10px;font-weight:700;color:#94A3B8;text-transform:uppercase;letter-spacing:.08em}
.lp-col-pos{width:32px;text-align:center;flex-shrink:0}
.lp-col-kw{flex:1;min-width:0}
.lp-col-vol{width:80px;text-align:right;flex-shrink:0}
.lp-col-diff{width:80px;text-align:right;flex-shrink:0}
.lp-col-trend{width:70px;text-align:right;flex-shrink:0}
.lp-rank-badge{display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:6px;font-size:12px;font-weight:800;color:#fff}
.lp-r1{background:#10B981}.lp-r2{background:#34D399;color:#064E3B}.lp-rn{background:#F1F5F9;color:#94A3B8}
.lp-kw-name{font-size:12.5px;font-weight:600;color:#0F172A}
.lp-kw-url{font-size:11px;color:#94A3B8;margin-top:2px}
.lp-diff{display:inline-block;padding:2px 8px;border-radius:5px;font-size:10.5px;font-weight:700}
.lp-easy{background:#D1FAE5;color:#065F46}.lp-med{background:#FEF3C7;color:#92400E}.lp-hard{background:#FEE2E2;color:#991B1B}
.lp-up{color:#10B981;font-size:11px;font-weight:700}.lp-fl{color:#94A3B8;font-size:11px}

/* LOGOS */
.lp-logos{background:#F8FAFC;border-top:1px solid #E2E8F0;border-bottom:1px solid #E2E8F0;padding:24px 60px;text-align:center}
.lp-logos-label{font-size:11px;font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:#94A3B8;margin-bottom:16px}
.lp-logos-row{display:flex;align-items:center;justify-content:center;gap:48px;flex-wrap:wrap}
.lp-logo-item{font-size:13.5px;font-weight:800;color:#CBD5E1;letter-spacing:-.03em;text-transform:uppercase;transition:color .2s}
.lp-logo-item:hover{color:#2563EB}

/* RATINGS BAND */
.lp-ratings-row{display:flex;align-items:center;justify-content:center;gap:48px;flex-wrap:wrap;padding:20px;border-bottom:1px solid #E2E8F0;background:#fff}
.lp-rating-item{text-align:center;font-size:12.5px;color:#475569;font-weight:600}
.lp-rating-stars{color:#FF7A00;font-size:14px;margin-bottom:4px;letter-spacing:1px}

/* STATS */
.lp-stats-wrap{border-bottom:1px solid #E2E8F0}
.lp-stats{display:grid;grid-template-columns:repeat(4,1fr);max-width:1100px;margin:0 auto;padding:48px 60px}
.lp-stat-cell{text-align:center;padding:0 24px;position:relative}
.lp-stat-cell:not(:last-child)::after{content:'';position:absolute;right:0;top:15%;bottom:15%;width:1px;background:#E2E8F0}
.lp-stat-num{font-size:44px;font-weight:900;color:#0F172A;letter-spacing:-.05em;line-height:1;margin-bottom:6px}
.lp-stat-num .a{color:#2563EB}
.lp-stat-desc{font-size:12.5px;color:#94A3B8;font-weight:500}

/* SECTION */
.lp-sec{padding:52px 60px;max-width:1200px;margin:0 auto}
.lp-eyebrow{font-size:10.5px;font-weight:800;letter-spacing:.2em;text-transform:uppercase;color:#2563EB;margin-bottom:12px;display:flex;align-items:center;gap:10px}
.lp-eyebrow-cnt{width:20px;height:20px;border-radius:50%;background:#2563EB;color:#fff;font-size:10px;font-weight:800;display:inline-flex;align-items:center;justify-content:center}
.lp-h2{font-size:clamp(28px,4.5vw,48px)!important;font-weight:900!important;color:#0F172A!important;letter-spacing:-.04em!important;line-height:1.05!important;margin-bottom:12px!important;font-family:'Inter',sans-serif!important;text-transform:uppercase}
.lp-h2-accent{color:#2563EB}
.lp-sec-desc{font-size:15px;color:#64748B;line-height:1.6;max-width:480px}

/* CARDS */
.lp-cards{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:36px}
.lp-card{border-radius:12px;overflow:hidden;border:1.5px solid #E2E8F0;background:#fff;cursor:pointer;transition:all .28s ease;text-decoration:none;display:block}
.lp-card:hover{border-color:#2563EB;transform:translateY(-4px);box-shadow:0 12px 30px rgba(37,99,235,.08)}
.lp-card-top{background:linear-gradient(135deg,#EFF6FF 0%,#ECFDF5 100%);padding:20px;min-height:130px;display:flex;flex-direction:column;justify-content:space-between}
.lp-card-eyebrow{font-size:9px;font-weight:800;letter-spacing:.2em;text-transform:uppercase;color:#94A3B8;margin-bottom:8px}
.lp-card-title{font-size:17px;font-weight:800;color:#0F172A;letter-spacing:-.03em;line-height:1.2}
.lp-card-plus{width:28px;height:28px;border-radius:50%;border:1.5px solid #0F172A;display:flex;align-items:center;justify-content:center;font-size:16px;color:#0F172A;align-self:flex-end;transition:all .2s}
.lp-card-plus:hover{background:#2563EB;border-color:#2563EB;color:#fff}
.lp-card-img{background:#FAFAFE;min-height:80px;display:flex;align-items:center;justify-content:center;font-size:36px;border-top:1px solid #E2E8F0}
.lp-card-bottom{padding:10px 20px;display:flex;align-items:center;justify-content:space-between;border-top:1px solid #E2E8F0}
.lp-card-tag{font-size:9.5px;font-weight:700;letter-spacing:.1em;color:#2563EB;text-transform:uppercase}

/* SPLIT */
.lp-split{display:grid;grid-template-columns:1fr 1fr;gap:48px;align-items:center}
.lp-panel{background:#fff;border-radius:12px;border:1.5px solid #E2E8F0;box-shadow:0 8px 30px rgba(37,99,235,.04);overflow:hidden}
.lp-panel-head{padding:14px 18px;border-bottom:1px solid #E2E8F0;font-size:12.5px;font-weight:700;color:#0F172A;display:flex;align-items:center;gap:8px}
.lp-panel-body{padding:14px 18px}
.lp-bar-row{display:flex;align-items:center;gap:12px;margin-bottom:10px}
.lp-bar-lbl{font-size:11.5px;font-weight:600;color:#475569;width:100px;flex-shrink:0}
.lp-bar-track{flex:1;height:7px;background:#EFF6FF;border-radius:99px;overflow:hidden}
.lp-bar-fill{height:100%;border-radius:99px;background:linear-gradient(90deg,#2563EB,#10B981)}
.lp-bar-val{font-size:11.5px;font-weight:700;color:#0F172A;width:40px;text-align:right;flex-shrink:0}
.lp-comp-row{display:flex;align-items:center;gap:12px;padding:8px 0;border-bottom:1px solid #F1F5F9}
.lp-comp-row:last-child{border-bottom:none}
.lp-comp-av{width:28px;height:28px;border-radius:6px;flex-shrink:0;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:800;color:#fff}
.lp-comp-name{flex:1;font-size:12.5px;font-weight:600;color:#0F172A}
.lp-comp-score{font-size:12px;font-weight:700;padding:2px 8px;border-radius:99px;background:#EFF6FF;color:#1E40AF}
.lp-outline-btn{display:inline-block;margin-top:20px;padding:10px 24px;border-radius:999px;border:2px solid #0F172A;font-size:13.5px;font-weight:700;color:#0F172A;cursor:pointer;text-decoration:none;transition:all .2s;font-family:'Inter',sans-serif}
.lp-outline-btn:hover{background:#0F172A;color:#fff}

/* HOW IT WORKS */
.lp-steps{display:grid;grid-template-columns:repeat(3,1fr);gap:0;margin-top:48px;position:relative}
.lp-steps::before{content:'';position:absolute;top:30px;left:22%;right:22%;height:1.5px;background:linear-gradient(90deg,#2563EB,#10B981)}
.lp-step{text-align:center;padding:0 24px;cursor:pointer;text-decoration:none;display:block}
.lp-step-num{width:60px;height:60px;border-radius:50%;margin:0 auto 16px;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:900;color:#0F172A;background:#fff;border:2.5px solid #0F172A;position:relative;z-index:1;transition:all .25s}
.lp-step:hover .lp-step-num{background:#2563EB;border-color:#2563EB;color:#fff}
.lp-step-title{font-size:16px;font-weight:800;color:#0F172A;margin-bottom:8px;letter-spacing:-.03em}
.lp-step-desc{font-size:13px;color:#64748B;line-height:1.6}

/* TESTIMONIALS Ahrefs style */
.lp-testi-showcase{background:#2563EB;border-radius:20px;padding:48px 48px;color:#fff;margin-bottom:20px;display:grid;grid-template-columns:3fr 1fr;gap:40px;align-items:center;text-align:left}
.lp-testi-showcase-q{font-size:20px;line-height:1.6;font-weight:400;margin-bottom:24px;font-family:'Inter',sans-serif}
.lp-testi-showcase-auth{display:flex;align-items:center;gap:12px}
.lp-testi-showcase-av{width:48px;height:48px;border-radius:50%;border:2px solid rgba(255,255,255,0.4)}
.lp-testi-showcase-meta{font-size:13px;color:rgba(255,255,255,0.85)}
.lp-testi-showcase-meta b{color:#fff}
.lp-testi-showcase-right{border-left:1px solid rgba(255,255,255,0.25);padding-left:40px}
.lp-testi-showcase-stat{font-size:32px;font-weight:900;line-height:1.1;margin-bottom:6px;color:#fff}
.lp-testi-showcase-stat-lbl{font-size:11.5px;color:rgba(255,255,255,0.75);margin-bottom:20px}
.lp-testi-showcase-btn{display:inline-block;border:1.5px solid #fff;color:#fff;background:transparent;padding:10px 24px;border-radius:6px;font-size:13.5px;font-weight:700;transition:all 0.15s;text-decoration:none}
.lp-testi-showcase-btn:hover{background:#fff;color:#2563EB}

.lp-testi-split{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.lp-testi-card{border-radius:16px;padding:28px;text-align:left;display:flex;flex-direction:column;justify-content:space-between;min-height:220px}
.lp-testi-card.dark{background:#1E293B;color:#fff}
.lp-testi-card.light-blue{background:#3B82F6;color:#fff}
.lp-testi-card-q{font-size:14.5px;line-height:1.65;font-weight:400;margin-bottom:20px;font-style:italic}
.lp-testi-card-auth{display:flex;align-items:center;gap:10px}
.lp-testi-card-av{width:36px;height:36px;border-radius:50%}
.lp-testi-card-meta{font-size:12px;color:rgba(255,255,255,0.8)}

/* PRICING */
.lp-pricing-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:40px;align-items:start}
.lp-price{background:#fff;border:1.5px solid #E2E8F0;border-radius:12px;padding:24px 20px;position:relative;transition:all .25s;text-align:left}
.lp-price:hover{border-color:#2563EB;box-shadow:0 8px 30px rgba(37,99,235,.06)}
.lp-price.featured{background:#0F172A;border-color:#0F172A;box-shadow:0 12px 40px rgba(15,23,42,.15)}
.lp-price-pill{position:absolute;top:-11px;left:50%;transform:translateX(-50%);background:#FF7A00;color:#fff;padding:3px 12px;border-radius:999px;font-size:10px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;white-space:nowrap}
.lp-price-tier{font-size:10.5px;font-weight:800;letter-spacing:.18em;text-transform:uppercase;color:#94A3B8;margin-bottom:10px}
.lp-price.featured .lp-price-tier{color:rgba(255,255,255,.4)}
.lp-price-amt{font-size:44px;font-weight:900;color:#0F172A;letter-spacing:-.05em;line-height:1;margin-bottom:6px}
.lp-price.featured .lp-price-amt{color:#fff}
.lp-price-amt sup{font-size:18px;vertical-align:super}
.lp-price-amt .per{font-size:13px;font-weight:400;color:#94A3B8}
.lp-price.featured .lp-price-amt .per{color:rgba(255,255,255,.4)}
.lp-price-desc{font-size:12.5px;color:#64748B;line-height:1.5;margin-bottom:18px}
.lp-price.featured .lp-price-desc{color:rgba(255,255,255,.5)}
.lp-price-div{height:1px;background:#E2E8F0;margin:16px 0}
.lp-price.featured .lp-price-div{background:rgba(255,255,255,.1)}
.lp-price-feat{display:flex;align-items:center;gap:9px;font-size:12.5px;color:#475569;margin-bottom:8px}
.lp-price.featured .lp-price-feat{color:rgba(255,255,255,.65)}
.lp-price-check{color:#10B981;font-size:12px;flex-shrink:0;font-weight:800}
.lp-price-btn{display:block;width:100%;margin-top:20px;padding:11px;border-radius:999px;font-size:13.5px;font-weight:700;text-align:center;cursor:pointer;transition:all .2s;font-family:'Inter',sans-serif;text-decoration:none}
.lp-btn-out{background:transparent;border:2px solid #0F172A;color:#0F172A}
.lp-btn-out:hover{background:#0F172A;color:#fff}
.lp-btn-fill{background:#2563EB;color:#fff!important;box-shadow:0 4px 18px rgba(37,99,235,.2)}
.lp-btn-fill:hover{background:#1D4ED8;transform:translateY(-1px)}

/* FAQ */
.lp-faq-list{margin-top:36px;display:flex;flex-direction:column;gap:8px}
.lp-faq-item{background:#fff;border:1.5px solid #E2E8F0;border-radius:10px;overflow:hidden;transition:border-color .2s}
.lp-faq-item.open{border-color:#2563EB}
.lp-faq-q{padding:16px 20px;font-size:14.5px;font-weight:700;color:#0F172A;display:flex;justify-content:space-between;align-items:center;cursor:pointer;user-select:none;transition:background .15s;letter-spacing:-.02em}
.lp-faq-q:hover{background:#FAFAFC}
.lp-faq-icon{width:24px;height:24px;border-radius:50%;border:2px solid #0F172A;display:flex;align-items:center;justify-content:center;font-size:14px;color:#0F172A;flex-shrink:0;margin-left:16px;transition:all .25s}
.lp-faq-item.open .lp-faq-icon{transform:rotate(45deg);background:#2563EB;border-color:#2563EB;color:#fff}
.lp-faq-a{max-height:0;overflow:hidden;font-size:13.5px;color:#64748B;line-height:1.65;transition:max-height .35s ease,padding .25s ease;padding:0 20px}
.lp-faq-item.open .lp-faq-a{max-height:300px;padding:0 20px 16px}

/* CTA */
.lp-cta-outer{padding:0 60px 48px}
.lp-cta-band{background:linear-gradient(135deg, #1E3A8A 0%, #4C1D95 60%, #EA580C 100%);border-radius:20px;padding:64px 48px;text-align:center;position:relative;overflow:hidden}
.lp-cta-stripes{position:absolute;inset:0;z-index:0;background-image:repeating-linear-gradient(90deg,rgba(255,255,255,.03) 0px,rgba(255,255,255,.03) 1px,transparent 1px,transparent 10px)}
.lp-cta-blob{position:absolute;width:400px;height:400px;border-radius:50%;background:rgba(37,99,235,.15);filter:blur(80px);top:-150px;left:50%;transform:translateX(-50%);z-index:0}
.lp-cta-inner{position:relative;z-index:1}
.lp-cta-h2{font-size:clamp(30px,5vw,52px);font-weight:900;color:#fff;letter-spacing:-.05em;line-height:1.0;text-transform:uppercase;margin-bottom:12px}
.lp-cta-sub{font-size:15px;color:rgba(255,255,255,.6);margin-bottom:32px}
.lp-cta-btn{display:inline-block;background:#FF7A00;color:#fff!important;text-decoration:none;border-radius:999px;font-size:15px;font-weight:800;padding:14px 44px;box-shadow:0 4px 18px rgba(255,122,0,.3);font-family:'Inter',sans-serif;transition:all .22s;margin-top:8px}
.lp-cta-btn:hover{background:#EA580C;box-shadow:0 8px 30px rgba(255,122,0,.5);transform:translateY(-2px)}

/* LANDING FOOTER directory multi-column */
.lp-footer{background:#0E0E1A;border-top:1px solid #1E1E36;padding:64px 60px 32px}
.lp-footer-grid{display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:48px;margin-bottom:40px}
.lp-footer-logo{font-size:24px;font-weight:900;color:#F0F0FF;letter-spacing:-.05em;margin-bottom:12px}
.lp-footer-logo em{font-style:normal;color:#93C5FD}
.lp-footer-desc{font-size:13px;color:#5A5A7A;line-height:1.7;max-width:280px;margin-bottom:18px}
.lp-footer-tags{display:flex;flex-wrap:wrap;gap:6px}
.lp-footer-tag{font-size:9.5px;font-weight:700;letter-spacing:.08em;padding:3px 8px;border-radius:4px;text-transform:uppercase;background:rgba(37,99,235,.12);border:1px solid rgba(37,99,235,.2);color:#93C5FD}
.lp-footer-col-h{font-size:9.5px;font-weight:800;letter-spacing:.2em;text-transform:uppercase;color:#3A3A5A;margin-bottom:16px}
.lp-footer-link{display:block;font-size:13px;color:#5A5A7A;margin-bottom:10px;text-decoration:none;transition:color .15s}
.lp-footer-link:hover{color:#F0F0FF}
.lp-footer-bottom{display:flex;align-items:center;justify-content:space-between;padding-top:20px;border-top:1px solid #1E1E36;flex-wrap:wrap;gap:14px}
.lp-footer-copy{font-size:12px;color:#3A3A5A}
.lp-footer-copy b{color:#93C5FD;font-weight:700}
.lp-footer-status{display:flex;align-items:center;gap:7px;font-size:12px;color:#3A3A5A}
.lp-footer-dot{width:7px;height:7px;border-radius:50%;background:#10B981;box-shadow:0 0 6px #10B981}
.lp-footer-legal{display:flex;gap:20px}
.lp-footer-legal a{font-size:12px;color:#3A3A5A;text-decoration:none;transition:color .15s}
.lp-footer-legal a:hover{color:#F0F0FF}

/* Toast */
#lp-toast{position:fixed;bottom:32px;left:50%;transform:translateX(-50%) translateY(20px);background:#1A1A2E;border:1px solid rgba(37,99,235,.4);color:#fff;font-size:13.5px;font-weight:600;font-family:'Inter',sans-serif;padding:12px 28px;border-radius:999px;z-index:9999;opacity:0;transition:opacity .3s,transform .3s;pointer-events:none;white-space:nowrap}
#lp-toast.show{opacity:1;transform:translateX(-50%) translateY(0)}
</style>

<div class="lp-marquee"><div class="lp-marquee-track">
<span>🚀 All-in-one SEO platform — keyword research, site audit, rank tracking &amp; competitor intelligence</span>
<span>🔍 Discover exactly what people search for — and how hard it is to rank</span>
<span>📈 See what competitors rank for that you don't — then go capture it</span>
<span>🕷️ Scan your website for 150+ technical issues in seconds</span>
<span>📍 Monitor your Google positions every single day</span>
<span>📄 Export polished PDF reports for clients with one click</span>
<span>🚀 All-in-one SEO platform — keyword research, site audit, rank tracking &amp; competitor intelligence</span>
<span>🔍 Discover exactly what people search for — and how hard it is to rank</span>
<span>📈 See what competitors rank for that you don't — then go capture it</span>
<span>🕷️ Scan your website for 150+ technical issues in seconds</span>
<span>📍 Monitor your Google positions every single day</span>
<span>📄 Export polished PDF reports for clients with one click</span>
</div></div>

<div id="lp-nav">
  <a class="lp-logo" href="/?go=dashboard" target="_self">
    <div class="lp-logo-mark">RP</div>
    <div class="lp-logo-text">Rank<em>Pilot</em></div>
  </a>
  <nav class="lp-nav-links">
    <a href="#s-features" onclick="event.preventDefault();document.getElementById('s-features')?.scrollIntoView({behavior:'smooth'})">Features</a>
    <a href="#s-howitworks" onclick="event.preventDefault();document.getElementById('s-howitworks')?.scrollIntoView({behavior:'smooth'})">How It Works</a>
    <a href="#s-pricing" onclick="event.preventDefault();document.getElementById('s-pricing')?.scrollIntoView({behavior:'smooth'})">Pricing</a>
    <a href="#s-faq" onclick="event.preventDefault();document.getElementById('s-faq')?.scrollIntoView({behavior:'smooth'})">FAQ</a>
  </nav>
  <a class="lp-nav-cta" href="/?go=dashboard" target="_self">Start Free →</a>
</div>
<div id="lp-nav-spacer" style="height:96px"></div>

<section class="lp-hero">
  <div class="lp-hero-stripes"></div>
  <div class="lp-hero-inner">
    <div class="lp-hero-badge"><div class="lp-hero-badge-dot">✦</div>AI-Powered SEO Intelligence</div>
    <h1 class="lp-h1">Be found <em>everywhere</em><br>search happens.</h1>
    <p class="lp-hero-sub">The complete platform to grow and measure your search presence — keyword research, site auditing, rank tracking &amp; competitor intelligence in one place.</p>
    <div class="lp-trust">
      <span class="lp-trust-item">✅ Free to start</span>
      <span class="lp-trust-item">🔒 SOC 2 Compliant</span>
      <span class="lp-trust-item">⚡ Live in 60 seconds</span>
      <span class="lp-trust-item">🌍 50K+ domains analyzed</span>
    </div>
    <div class="lp-hero-btns" style="margin-top:20px;">
      <a class="lp-btn-primary" href="/?go=dashboard" target="_self">🚀 Launch Dashboard →</a>
      <a class="lp-btn-ghost" href="#s-features" onclick="event.preventDefault();document.getElementById('s-features')?.scrollIntoView({behavior:'smooth'})">▶ See Features</a>
    </div>
  </div>
</section>

<div style="background:#F8FAFC;padding:0 60px;">
<div class="lp-screen-wrap">
  <div class="lp-screen-bar">
    <div class="lp-screen-dot" style="background:#ff5f57"></div>
    <div class="lp-screen-dot" style="background:#febc2e"></div>
    <div class="lp-screen-dot" style="background:#28c840"></div>
    <div class="lp-screen-url">rankpilot.app › keyword-research</div>
  </div>
  <div style="background:#fff">
    <div class="lp-screen-header">
      <span style="font-size:15px">🔍</span>
      <span class="lp-screen-title">Keyword Research Dashboard</span>
      <span class="lp-screen-chip">LIVE DATA</span>
    </div>
    <div class="lp-screen-stats">
      <div class="lp-screen-stat"><div class="lp-stat-val">STAT_KW</div><div class="lp-stat-lbl">Keywords Tracked</div></div>
      <div class="lp-screen-stat"><div class="lp-stat-val"><span class="up">▲</span> STAT_TRAFFIC</div><div class="lp-stat-lbl">Organic Traffic</div></div>
      <div class="lp-screen-stat"><div class="lp-stat-val">STAT_DA</div><div class="lp-stat-lbl">Domain Rating</div></div>
      <div class="lp-screen-stat"><div class="lp-stat-val"><span class="up">STAT_HEALTH%</span></div><div class="lp-stat-lbl">Site Health</div></div>
    </div>
    <div class="lp-table-row head">
      <div class="lp-col-pos">#</div><div class="lp-col-kw">Keyword</div>
      <div class="lp-col-vol">Volume</div><div class="lp-col-diff">Difficulty</div><div class="lp-col-trend">Trend</div>
    </div>
    <div class="lp-table-row">
      <div class="lp-col-pos"><div class="lp-rank-badge lp-r1">1</div></div>
      <div class="lp-col-kw"><div class="lp-kw-name">best seo tools 2026</div><div class="lp-kw-url">rankpilot.app/features</div></div>
      <div class="lp-col-vol" style="font-size:13px;font-weight:600;color:#1A1A2E">74K</div>
      <div class="lp-col-diff"><span class="lp-diff lp-easy">Easy</span></div>
      <div class="lp-col-trend"><span class="lp-up">▲ +6</span></div>
    </div>
    <div class="lp-table-row">
      <div class="lp-col-pos"><div class="lp-rank-badge lp-r2">3</div></div>
      <div class="lp-col-kw"><div class="lp-kw-name">keyword rank tracker</div><div class="lp-kw-url">rankpilot.app/rank-tracker</div></div>
      <div class="lp-col-vol" style="font-size:13px;font-weight:600;color:#1A1A2E">33K</div>
      <div class="lp-col-diff"><span class="lp-diff lp-med">Medium</span></div>
      <div class="lp-col-trend"><span class="lp-up">▲ +2</span></div>
    </div>
    <div class="lp-table-row">
      <div class="lp-col-pos"><div class="lp-rank-badge lp-rn">7</div></div>
      <div class="lp-col-kw"><div class="lp-kw-name">site audit seo checker</div><div class="lp-kw-url">rankpilot.app/site-audit</div></div>
      <div class="lp-col-vol" style="font-size:13px;font-weight:600;color:#1A1A2E">18K</div>
      <div class="lp-col-diff"><span class="lp-diff lp-hard">Hard</span></div>
      <div class="lp-col-trend"><span class="lp-fl">→ 0</span></div>
    </div>
  </div>
</div></div>

<div class="lp-logos">
  <div class="lp-logos-label">Trusted by teams at leading companies</div>
  <div class="lp-logos-row">
    <div class="lp-logo-item">TECHFLOW</div><div class="lp-logo-item">GrowthStack</div>
    <div class="lp-logo-item">NEXUS DIGITAL</div><div class="lp-logo-item">DataBridge</div>
    <div class="lp-logo-item">VELOCITI</div><div class="lp-logo-item">OmniRank</div>
  </div>
</div>

<div class="lp-ratings-row">
  <div class="lp-rating-item">
    <div class="lp-rating-stars">★★★★★</div>
    Capterra · 4.7 / 5
  </div>
  <div class="lp-rating-item">
    <div class="lp-rating-stars">★★★★★</div>
    G2 Crowd · 4.5 / 5
  </div>
  <div class="lp-rating-item">
    <div class="lp-rating-stars">★★★★★</div>
    TrustRadius · 9.2 / 10
  </div>
  <div class="lp-rating-item">
    <div class="lp-rating-stars">★★★★★</div>
    Crozdesk · 4.6 / 5
  </div>
</div>

<div class="lp-stats-wrap"><div class="lp-stats">
  <div class="lp-stat-cell"><div class="lp-stat-num">STAT_SITES</div><div class="lp-stat-desc">Domains Analyzed</div></div>
  <div class="lp-stat-cell"><div class="lp-stat-num">STAT_KWTOTAL</div><div class="lp-stat-desc">Keywords Tracked</div></div>
  <div class="lp-stat-cell"><div class="lp-stat-num">STAT_PAGES</div><div class="lp-stat-desc">Pages Audited</div></div>
  <div class="lp-stat-cell"><div class="lp-stat-num">STAT_GAPS</div><div class="lp-stat-desc">Content Gaps Found</div></div>
</div></div>
"""
    for _lp_k, _lp_v in _LPS.items():
        _lp_html_p1 = _lp_html_p1.replace(_lp_k, _lp_v)
    st.markdown(_lp_html_p1, unsafe_allow_html=True)

    # Part 2: Features Section
    st.markdown("""
<div id="s-features" style="background:#F8FAFC;"><div class="lp-sec">
  <div class="lp-eyebrow"><span class="lp-eyebrow-cnt">6</span> SOLUTIONS</div>
  <h2 class="lp-h2">GET SEEN. GET RANKED.<br><span class="lp-h2-accent">BE THE ANSWER.</span></h2>
  <p class="lp-sec-desc">Stop duct-taping six tools together. RankPilot consolidates your entire SEO operation in one intelligent platform.</p>
  <div class="lp-cards">
    <a class="lp-card" href="/?go=keyword-research" target="_self">
      <div class="lp-card-top"><div><div class="lp-card-eyebrow">Keyword Research</div><div class="lp-card-title">Find keywords that actually convert</div></div><div class="lp-card-plus">+</div></div>
      <div class="lp-card-img">🔍</div>
      <div class="lp-card-bottom"><span class="lp-card-tag">NLTK + NLP</span><span style="font-size:11.5px;color:#94A3B8;font-weight:600">Explore →</span></div>
    </a>
    <a class="lp-card" href="/?go=content-gap" target="_self">
      <div class="lp-card-top"><div><div class="lp-card-eyebrow">Content Gap Analysis</div><div class="lp-card-title">Capture traffic your competitors own</div></div><div class="lp-card-plus">+</div></div>
      <div class="lp-card-img">📈</div>
      <div class="lp-card-bottom"><span class="lp-card-tag">Competitor Intel</span><span style="font-size:11.5px;color:#94A3B8;font-weight:600">Explore →</span></div>
    </a>
    <a class="lp-card" href="/?go=rank-tracker" target="_self">
      <div class="lp-card-top"><div><div class="lp-card-eyebrow">Rank Tracker</div><div class="lp-card-title">Monitor every position, every day</div></div><div class="lp-card-plus">+</div></div>
      <div class="lp-card-img">📍</div>
      <div class="lp-card-bottom"><span class="lp-card-tag">Real-time</span><span style="font-size:11.5px;color:#94A3B8;font-weight:600">Explore →</span></div>
    </a>
    <a class="lp-card" href="/?go=site-audit" target="_self">
      <div class="lp-card-top"><div><div class="lp-card-eyebrow">Site Audit</div><div class="lp-card-title">Fix 150+ technical issues instantly</div></div><div class="lp-card-plus">+</div></div>
      <div class="lp-card-img">🕷️</div>
      <div class="lp-card-bottom"><span class="lp-card-tag">BeautifulSoup</span><span style="font-size:11.5px;color:#94A3B8;font-weight:600">Explore →</span></div>
    </a>
    <a class="lp-card" href="/?go=backlink-analysis" target="_self">
      <div class="lp-card-top"><div><div class="lp-card-eyebrow">Backlink Analysis</div><div class="lp-card-title">Explore your full link profile</div></div><div class="lp-card-plus">+</div></div>
      <div class="lp-card-img">🔗</div>
      <div class="lp-card-bottom"><span class="lp-card-tag">Link Intelligence</span><span style="font-size:11.5px;color:#94A3B8;font-weight:600">Explore →</span></div>
    </a>
    <a class="lp-card" href="/?go=competitor-analysis" target="_self">
      <div class="lp-card-top"><div><div class="lp-card-eyebrow">Competitor Analysis</div><div class="lp-card-title">Outrank anyone with market intel</div></div><div class="lp-card-plus">+</div></div>
      <div class="lp-card-img">🏆</div>
      <div class="lp-card-bottom"><span class="lp-card-tag">Market Intel</span><span style="font-size:11.5px;color:#94A3B8;font-weight:600">Explore →</span></div>
    </a>
  </div>
</div></div>
""", unsafe_allow_html=True)

    # Part 3: Testimonials (Ahrefs Showcase)
    st.markdown("""
<div style="background:#ffffff;"><div class="lp-sec" style="padding-top:40px;padding-bottom:40px;">
  <div class="lp-eyebrow">CUSTOMER STORIES</div>
  <h2 class="lp-h2">LOVED BY SEO PROFESSIONALS</h2>
  
  <div class="lp-testi-showcase">
    <div>
      <div class="lp-stars">★★★★★</div>
      <p class="lp-testi-showcase-q">"From our content writers and account managers to our sales staff and SEO specialists - every member of our team uses RankPilot every day. It is, and has been our go-to SEO tool for almost a decade."</p>
      <div class="lp-testi-showcase-auth">
        <img class="lp-testi-showcase-av" src="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&q=80&w=100&h=100" />
        <div class="lp-testi-showcase-meta">
          <b>Sara Ahmed</b><br>Managing Director, TechFlow Agency (United Kingdom 🇬🇧)
        </div>
      </div>
    </div>
    <div class="lp-testi-showcase-right">
      <div class="lp-testi-showcase-stat">21,000+</div>
      <div class="lp-testi-showcase-stat-lbl">monthly clicks in business relevant keywords</div>
      <a class="lp-testi-showcase-btn" href="/?go=dashboard" target="_self">Read Case Study →</a>
    </div>
  </div>
  
  <div class="lp-testi-split">
    <div class="lp-testi-card dark">
      <p class="lp-testi-card-q">"Since our founding in 2018, we have grown with RankPilot as our enterprise tool of choice. It's now integrated across all of our SEO SOPs. RankPilot is more than a tool for us; it's our growth partner."</p>
      <div class="lp-testi-card-auth">
        <img class="lp-testi-card-av" src="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&q=80&w=100&h=100" />
        <div class="lp-testi-card-meta">
          <b>Jon Clark</b><br>Managing Partner, Moving Traffic Media (United States 🇺🇸)
        </div>
      </div>
    </div>
    <div class="lp-testi-card light-blue">
      <p class="lp-testi-card-q">"We use RankPilot daily. It's not exactly our secret weapon anymore but it's still a primary SEO tool that helps us get our clients millions of visits every month from search."</p>
      <div class="lp-testi-card-auth">
        <img class="lp-testi-card-av" src="https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&q=80&w=100&h=100" />
        <div class="lp-testi-card-meta">
          <b>Ross Simmonds</b><br>CEO, Foundation Marketing (United States 🇺🇸)
        </div>
      </div>
    </div>
  </div>
</div></div>
""", unsafe_allow_html=True)

    # Part 4: Interactive Role Checklist
    st.markdown("""
<div style="background:#F8FAFC;"><div class="lp-sec" style="padding-top:40px;padding-bottom:16px;">
  <div class="lp-eyebrow" style="justify-content:center;">TAILORED SOLUTIONS</div>
  <h2 class="lp-h2" style="text-align:center;">WHATEVER YOUR ROLE, RANKPILOT GIVES YOU AN EDGE</h2>
</div></div>
""", unsafe_allow_html=True)

    col_role_l, col_role_r = st.columns([1, 2])
    with col_role_l:
        st.markdown("""
        <style>
        div[data-testid="stRadio"] label {
            font-size: 15px !important;
            font-weight: 600 !important;
            color: #0F172A !important;
            padding: 8px 12px !important;
            border-radius: 8px !important;
            transition: all 0.15s !important;
        }
        div[data-testid="stRadio"] label:hover {
            background: #EFF6FF !important;
        }
        </style>
        """, unsafe_allow_html=True)
        role = st.radio(
            "Select your role:",
            ["Content Marketer", "SEO & Link Builder", "PPC Specialist", "Product & Brand Manager"],
            index=0,
            label_visibility="collapsed",
            key="landing_role"
        )
    with col_role_r:
        if role == "Content Marketer":
            st.markdown("""
            <div style="padding:24px;background:#ffffff;border:1.5px solid #E2E8F0;border-radius:12px;min-height:220px;box-shadow:0 4px 12px rgba(15,23,42,0.02);">
                <div style="font-size:16px;font-weight:700;color:#0F172A;margin-bottom:12px;font-family:'Plus Jakarta Sans',sans-serif;">📊 Optimize content for high search intent</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Plan high-impact content</b>: Uncover keyword difficulty and organic volume signals.</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Optimize with AI-powered workflows</b>: Leverage TF-IDF metrics to structure content correctly.</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Uncover content gap insights</b>: Discover exactly what topics competitors write about that you miss.</div>
                <div style="font-size:13px;font-weight:700;color:#2563EB;margin-top:12px;"><a href="/?go=content-gap" target="_self">Learn more about Content Gap →</a></div>
            </div>
            """, unsafe_allow_html=True)
        elif role == "SEO & Link Builder":
            st.markdown("""
            <div style="padding:24px;background:#ffffff;border:1.5px solid #E2E8F0;border-radius:12px;min-height:220px;box-shadow:0 4px 12px rgba(15,23,42,0.02);">
                <div style="font-size:16px;font-weight:700;color:#0F172A;margin-bottom:12px;font-family:'Plus Jakarta Sans',sans-serif;">🔗 Maximize domain authority & profile health</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Discover referring domains</b>: Map out internal vs external link counts.</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Evaluate authority</b>: Deterministic Domain Authority (DA) scoring tells you what links pass value.</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Audit link health</b>: Scan profiles for broken links and HTTP error redirects.</div>
                <div style="font-size:13px;font-weight:700;color:#2563EB;margin-top:12px;"><a href="/?go=backlink-analysis" target="_self">Learn more about Link Profile →</a></div>
            </div>
            """, unsafe_allow_html=True)
        elif role == "PPC Specialist":
            st.markdown("""
            <div style="padding:24px;background:#ffffff;border:1.5px solid #E2E8F0;border-radius:12px;min-height:220px;box-shadow:0 4px 12px rgba(15,23,42,0.02);">
                <div style="font-size:16px;font-weight:700;color:#0F172A;margin-bottom:12px;font-family:'Plus Jakarta Sans',sans-serif;">🎯 Target search terms with high purchase intent</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Filter profitable keywords</b>: Extract top keywords with high transactional and commercial intent.</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Check search volumes</b>: Get estimated click and impressions volume.</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Analyze ad landing copy</b>: Benchmark rival keywords to write better headlines.</div>
                <div style="font-size:13px;font-weight:700;color:#2563EB;margin-top:12px;"><a href="/?go=keyword-research" target="_self">Learn more about Keyword Research →</a></div>
            </div>
            """, unsafe_allow_html=True)
        elif role == "Product & Brand Manager":
            st.markdown("""
            <div style="padding:24px;background:#ffffff;border:1.5px solid #E2E8F0;border-radius:12px;min-height:220px;box-shadow:0 4px 12px rgba(15,23,42,0.02);">
                <div style="font-size:16px;font-weight:700;color:#0F172A;margin-bottom:12px;font-family:'Plus Jakarta Sans',sans-serif;">🏆 Monitor market landscape & site vitals</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Run technical health audits</b>: Spot missing metadata, H1 heading issues, and redirects.</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>Competitor benchmarking</b>: Run side-by-side SEO health score and authority checks.</div>
                <div style="font-size:13.5px;color:#475569;line-height:1.75;margin-bottom:8px;">✔️ <b>White-label exports</b>: Compile findings into client-ready PDF reports with one click.</div>
                <div style="font-size:13px;font-weight:700;color:#2563EB;margin-top:12px;"><a href="/?go=site-audit" target="_self">Learn more about Site Audit →</a></div>
            </div>
            """, unsafe_allow_html=True)

    # Part 5: Workflow, FAQ, CTA Band, Footer (no watermark)
    st.markdown("""
<div style="background:#ffffff;"><div class="lp-sec" style="padding-top:48px;">
  <div class="lp-split">
    <div>
      <div class="lp-eyebrow">STATS AND FACTS</div>
      <h2 class="lp-h2">THE DATA YOU NEED<br>TO OUTRANK THE<br><span class="lp-h2-accent">COMPETITION</span></h2>
      <p class="lp-sec-desc" style="margin-top:16px">More keywords, deeper backlink data, and real-time rank signals — all the intelligence you need.</p>
      <a class="lp-outline-btn" href="/?go=dashboard" target="_self">Explore dashboard →</a>
    </div>
    <div class="lp-panel">
      <div class="lp-panel-head">📊 Keyword Strength by Search Intent</div>
      <div class="lp-panel-body">
        <div class="lp-bar-row"><div class="lp-bar-lbl">Informational</div><div class="lp-bar-track"><div class="lp-bar-fill" style="width:88%"></div></div><div class="lp-bar-val">88%</div></div>
        <div class="lp-bar-row"><div class="lp-bar-lbl">Navigational</div><div class="lp-bar-track"><div class="lp-bar-fill" style="width:72%"></div></div><div class="lp-bar-val">72%</div></div>
        <div class="lp-bar-row"><div class="lp-bar-lbl">Transactional</div><div class="lp-bar-track"><div class="lp-bar-fill" style="width:64%"></div></div><div class="lp-bar-val">64%</div></div>
        <div class="lp-bar-row"><div class="lp-bar-lbl">Commercial</div><div class="lp-bar-track"><div class="lp-bar-fill" style="width:51%"></div></div><div class="lp-bar-val">51%</div></div>
        <div class="lp-bar-row" style="margin-bottom:0"><div class="lp-bar-lbl">Local Intent</div><div class="lp-bar-track"><div class="lp-bar-fill" style="width:39%"></div></div><div class="lp-bar-val">39%</div></div>
      </div>
    </div>
  </div>
  <div class="lp-split" style="margin-top:48px">
    <div class="lp-panel">
      <div class="lp-panel-head">🏆 Competitor Landscape</div>
      <div class="lp-panel-body">
        <div class="lp-comp-row"><div class="lp-comp-av" style="background:#2563EB">YO</div><div class="lp-comp-name">Your Domain</div><div class="lp-comp-score">87 DR</div></div>
        <div class="lp-comp-row"><div class="lp-comp-av" style="background:#3B82F6">C1</div><div class="lp-comp-name">competitor-one.com</div><div class="lp-comp-score">79 DR</div></div>
        <div class="lp-comp-row"><div class="lp-comp-av" style="background:#10B981">C2</div><div class="lp-comp-name">another-seo.io</div><div class="lp-comp-score">71 DR</div></div>
        <div class="lp-comp-row"><div class="lp-comp-av" style="background:#FF7A00">C3</div><div class="lp-comp-name">seo-rival.com</div><div class="lp-comp-score">65 DR</div></div>
      </div>
    </div>
    <div>
      <div class="lp-eyebrow">BIGGER SCALE</div>
      <h2 class="lp-h2">BIGGER<br><span class="lp-h2-accent">ADVANTAGE</span></h2>
      <p class="lp-sec-desc" style="margin-top:16px">Multi-domain tracking, deep competitor benchmarking, and white-label reports — built for agencies.</p>
      <a class="lp-outline-btn" href="/?go=competitor-analysis" target="_self">View competitor tools →</a>
    </div>
  </div>
</div></div>

<div id="s-howitworks" style="background:#F8FAFC;"><div class="lp-sec" style="text-align:center">
  <div class="lp-eyebrow" style="justify-content:center">SIMPLE WORKFLOW</div>
  <h2 class="lp-h2">FROM DOMAIN TO INSIGHTS<br><span class="lp-h2-accent">IN THREE STEPS</span></h2>
  <p class="lp-sec-desc" style="margin:12px auto 0">No learning curve. No complexity. Just results that move the needle.</p>
  <div class="lp-steps">
    <a class="lp-step" href="/?go=site-audit" target="_self">
      <div class="lp-step-num">1</div>
      <div class="lp-step-title">Enter Your Domain</div>
      <div class="lp-step-desc">Paste your website URL and RankPilot automatically crawls and analyzes your entire SEO footprint in seconds.</div>
    </a>
    <a class="lp-step" href="/?go=keyword-research" target="_self">
      <div class="lp-step-num">2</div>
      <div class="lp-step-title">Get AI-Powered Insights</div>
      <div class="lp-step-desc">Our engine surfaces prioritized opportunities — from quick wins to long-term strategies — ranked by expected impact.</div>
    </a>
    <a class="lp-step" href="/?go=pdf-report" target="_self">
      <div class="lp-step-num">3</div>
      <div class="lp-step-title">Track &amp; Export Reports</div>
      <div class="lp-step-desc">Monitor progress over time and generate polished PDF reports to share with clients in one click.</div>
    </a>
  </div>
</div></div>

<div id="s-pricing" style="background:#ffffff;"><div class="lp-sec" style="text-align:center">
  <div class="lp-eyebrow" style="justify-content:center">PRICING</div>
  <h2 class="lp-h2">SIMPLE PLANS,<br><span class="lp-h2-accent">NO SURPRISES</span></h2>
  <p class="lp-sec-desc" style="margin:12px auto 0">Start free. Scale as you grow. Cancel anytime.</p>
  <div class="lp-pricing-grid">
    <div class="lp-price">
      <div class="lp-price-tier">Starter</div>
      <div class="lp-price-amt"><sup>$</sup>0<span class="per"> /mo</span></div>
      <div class="lp-price-desc">Perfect for individuals and small projects exploring SEO.</div>
      <div class="lp-price-div"></div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> 1 Domain</div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> 500 Keywords</div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> Basic Site Audit</div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> 5 PDF Reports/mo</div>
      <a class="lp-price-btn lp-btn-out" href="/?go=dashboard" target="_self">Get Started Free</a>
    </div>
    <div class="lp-price featured">
      <div class="lp-price-pill">Most Popular</div>
      <div class="lp-price-tier">Professional</div>
      <div class="lp-price-amt"><sup>$</sup>49<span class="per"> /mo</span></div>
      <div class="lp-price-desc">Built for agencies and growing businesses serious about SEO.</div>
      <div class="lp-price-div"></div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> 10 Domains</div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> 10,000 Keywords</div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> Full Site Audit</div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> Competitor Analysis</div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> Unlimited Reports</div>
      <a class="lp-price-btn lp-btn-fill" href="/?go=dashboard" target="_self">Start Pro Trial</a>
    </div>
    <div class="lp-price">
      <div class="lp-price-tier">Enterprise</div>
      <div class="lp-price-amt" style="font-size:36px;padding-top:8px">Custom</div>
      <div class="lp-price-desc">Tailored for large teams with dedicated support and custom SLAs.</div>
      <div class="lp-price-div"></div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> Unlimited Domains</div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> Unlimited Keywords</div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> API Access</div>
      <div class="lp-price-feat"><span class="lp-price-check">✓</span> Dedicated Account Manager</div>
      <a class="lp-price-btn lp-btn-out" onclick="rpToast('📬 Sales team notified! We will reach out within 24 hours.')">Contact Sales</a>
    </div>
  </div>
</div></div>

<div id="s-faq" style="background:#F8FAFC;"><div class="lp-sec" style="max-width:800px;padding-bottom:64px;">
  <div class="lp-eyebrow">FAQ</div>
  <h2 class="lp-h2">COMMON QUESTIONS,<br><span class="lp-h2-accent">PLAINLY ANSWERED</span></h2>
  <div class="lp-faq-list">
    <div class="lp-faq-item"><div class="lp-faq-q" onclick="rpFaq(this)">What makes RankPilot different from Semrush or Ahrefs?<div class="lp-faq-icon">+</div></div><div class="lp-faq-a">RankPilot is a self-contained Python-powered platform with no third-party API dependencies. It combines keyword research, site auditing, rank tracking, backlink analysis, content gap detection and competitor intelligence in one place — without the enterprise price tag.</div></div>
    <div class="lp-faq-item"><div class="lp-faq-q" onclick="rpFaq(this)">How is site crawling performed?<div class="lp-faq-icon">+</div></div><div class="lp-faq-a">Our custom crawler built with BeautifulSoup and Python's requests library respects robots.txt and performs polite, rate-limited crawls to audit every page without overloading your server.</div></div>
    <div class="lp-faq-item"><div class="lp-faq-q" onclick="rpFaq(this)">Can I export data and generate client reports?<div class="lp-faq-icon">+</div></div><div class="lp-faq-a">Yes — every module supports one-click PDF report generation, formatted for client delivery. You can also export raw data as CSV for further analysis in Excel or Google Sheets.</div></div>
    <div class="lp-faq-item"><div class="lp-faq-q" onclick="rpFaq(this)">Is RankPilot suitable for agencies managing multiple clients?<div class="lp-faq-icon">+</div></div><div class="lp-faq-a">Absolutely. Multi-domain support, white-label PDF reports, and competitor comparison features are built specifically for agency workflows managing multiple client sites simultaneously.</div></div>
    <div class="lp-faq-item"><div class="lp-faq-q" onclick="rpFaq(this)">What technology stack powers RankPilot?<div class="lp-faq-icon">+</div></div><div class="lp-faq-a">Built entirely in Python using Streamlit, NLTK for NLP-powered keyword analysis, BeautifulSoup for crawling, Plotly for visualizations, and custom algorithms for ranking and scoring.</div></div>
  </div>
</div></div>

<div class="lp-cta-outer"><div class="lp-cta-band">
  <div class="lp-cta-stripes"></div><div class="lp-cta-blob"></div>
  <div class="lp-cta-inner">
    <h2 class="lp-cta-h2">READY TO DOMINATE<br>YOUR SEARCH RANKINGS?</h2>
    <p class="lp-cta-sub">Join thousands of SEO professionals using RankPilot to grow organic traffic.</p>
    <a class="lp-cta-btn" href="/?go=dashboard" target="_self">🚀 Get Started Free — No Credit Card</a>
  </div>
</div></div>

<div class="lp-footer">
  <div class="lp-footer-grid">
    <div>
      <a class="lp-footer-logo" href="/?go=dashboard" target="_self">Rank<em>Pilot</em></a>
      <div class="lp-footer-desc">A full-stack SEO intelligence platform for keyword research, site auditing, backlink analysis and competitor tracking. Final Year Project 2026.</div>
      <div class="lp-footer-tags">
        <span class="lp-footer-tag">Python</span><span class="lp-footer-tag">Streamlit</span>
        <span class="lp-footer-tag">NLTK</span><span class="lp-footer-tag">BeautifulSoup</span><span class="lp-footer-tag">Plotly</span>
      </div>
    </div>
    <div>
      <div class="lp-footer-col-h">Tools</div>
      <a class="lp-footer-link" href="/?go=dashboard" target="_self">📊 Dashboard</a>
      <a class="lp-footer-link" href="/?go=keyword-research" target="_self">🔍 Keyword Research</a>
      <a class="lp-footer-link" href="/?go=content-gap" target="_self">📈 Content Gap</a>
      <a class="lp-footer-link" href="/?go=rank-tracker" target="_self">📍 Rank Tracker</a>
    </div>
    <div>
      <div class="lp-footer-col-h">Analysis</div>
      <a class="lp-footer-link" href="/?go=site-audit" target="_self">🕷️ Site Audit</a>
      <a class="lp-footer-link" href="/?go=backlink-analysis" target="_self">🔗 Backlink Analysis</a>
      <a class="lp-footer-link" href="/?go=competitor-analysis" target="_self">🏆 Competitor Analysis</a>
      <a class="lp-footer-link" href="/?go=pdf-report" target="_self">📄 PDF Report</a>
    </div>
    <div>
      <div class="lp-footer-col-h">Project</div>
      <span class="lp-footer-link" onclick="rpToast('🎓 Final Year Project — RankPilot 2026')">🎓 Final Year Project</span>
      <span class="lp-footer-link" onclick="rpToast('📘 Documentation coming soon!')">📘 Documentation</span>
      <span class="lp-footer-link" onclick="rpToast('⚙️ GitHub repo is private during submission.')">⚙️ GitHub Repo</span>
      <span class="lp-footer-link" onclick="rpToast('📬 Contact: rankpilot@project.dev')">📬 Contact</span>
    </div>
  </div>
  <div class="lp-footer-bottom">
    <div class="lp-footer-copy">© 2026 <b>RankPilot</b> · Built with ❤️ using Python &amp; Streamlit</div>
    <div class="lp-footer-status"><div class="lp-footer-dot"></div> All systems operational</div>
    <div class="lp-footer-legal">
      <a onclick="rpToast('📄 Privacy Policy — RankPilot does not sell your data.')">Privacy</a>
      <a onclick="rpToast('📋 Terms of Service — Free for academic use.')">Terms</a>
      <a onclick="rpToast('📝 Changelog: v1.0 — Initial release, June 2026.')">Changelog</a>
    </div>
  </div>
</div>

<div id="lp-toast"></div>
<script>
function rpFaq(q){var i=q.closest('.lp-faq-item'),o=i.classList.contains('open');document.querySelectorAll('.lp-faq-item').forEach(function(e){e.classList.remove('open')});if(!o)i.classList.add('open')}
function rpToast(m){var t=document.getElementById('lp-toast');if(!t)return;t.textContent=m;t.classList.add('show');clearTimeout(t._t);t._t=setTimeout(function(){t.classList.remove('show')},3200)}
</script>
""", unsafe_allow_html=True)


def render_sidebar():
    current = st.session_state.page
    with st.sidebar:
        st.markdown("""<div style="padding:18px 0 8px;display:flex;justify-content:center;">
  <div style="width:36px;height:36px;border-radius:9px;background:#2563EB;display:flex;align-items:center;justify-content:center;font-family:'Plus Jakarta Sans',sans-serif;font-weight:800;font-size:14px;color:#fff;">RP</div>
</div>
<div style="height:1px;background:#21262D;margin:4px 12px 10px;"></div>""", unsafe_allow_html=True)
        slug_map = {
            "Dashboard": "dashboard",
            "Keyword Research": "keywords",
            "Content Gap Analysis": "content-gap",
            "Rank Tracker": "rank-tracker",
            "Site Audit": "site-audit",
            "Backlink Analysis": "backlinks",
            "Competitor Analysis": "competitors",
            "PDF Report": "reports"
        }
        for icon, tooltip, key in SIDEBAR_ICONS:
            if current == key:
                st.markdown(f"""<div style="display:flex;justify-content:center;margin:3px 0;position:relative;">
  <div style="position:absolute;left:0;top:50%;transform:translateY(-50%);width:3px;height:28px;background:#2563EB;border-radius:0 3px 3px 0;"></div>
  <div style="width:44px;height:44px;border-radius:10px;background:#161B22;display:flex;align-items:center;justify-content:center;font-size:19px;" title="{tooltip}">{icon}</div>
</div>""", unsafe_allow_html=True)
            else:
                if st.button(icon, key=f"sb_{key}", help=tooltip):
                    st.session_state.page = key
                    st.rerun()

        st.markdown("""<div style="height:1px;background:#21262D;margin:10px 12px 6px;"></div>""", unsafe_allow_html=True)
        if st.button("🏠", key="sb_home", help="Back to Landing Page"):
            st.query_params.clear()
            st.session_state.show_landing = True
            st.rerun()
        st.markdown("""<div style="position:absolute;bottom:20px;left:0;right:0;display:flex;flex-direction:column;align-items:center;">
  <div style="font-size:9px;font-weight:700;letter-spacing:0.1em;color:#484F58;text-transform:uppercase;">v1.0</div>
</div>""", unsafe_allow_html=True)


def render_topnav():
    """ONE top navigation bar for dashboard — consistent across all pages."""
    current = st.session_state.page
    
    slug_map = {
        "Dashboard": "dashboard",
        "Keyword Research": "keywords",
        "Content Gap Analysis": "content-gap",
        "Rank Tracker": "rank-tracker",
        "Site Audit": "site-audit",
        "Backlink Analysis": "backlinks",
        "Competitor Analysis": "competitors",
        "PDF Report": "reports"
    }

    # Render top nav and sub nav as ONE single HTML block to prevent whitespace/layout breakage
    subnav_html = '<div class="rp-subnav">'
    for label, key in NAV_LINKS:
        slug = slug_map.get(key, "dashboard")
        active_cls = " active" if current == key else ""
        subnav_html += f'<a class="rp-subnav-link{active_cls}" href="/?go={slug}" target="_self">{label}</a>'
    subnav_html += '</div>'

    st.markdown(f"""<div class="rp-topnav">
  <a class="rp-topnav-logo" href="/?go=dashboard" style="text-decoration:none;" target="_self">
    <div class="rp-topnav-logo-icon">RP</div>
    <div>
      <div class="rp-topnav-logo-name">Rank<em>Pilot</em></div>
      <div class="rp-topnav-logo-tag">SEO Intelligence Platform</div>
    </div>
  </a>
  <div class="rp-topnav-right">
    <div class="rp-live-chip"><div class="rp-live-dot"></div>Live</div>
    <div class="rp-topnav-avatar">U</div>
  </div>
</div>
{subnav_html}
<div style='height:16px'></div>""", unsafe_allow_html=True)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def load_page(filename: str):
    filepath = os.path.join(BASE_DIR, "pages_modules", f"{filename}.py")
    if not os.path.exists(filepath):
        st.error(f"❌ Page not found: `pages_modules/{filename}.py`")
        return
    try:
        spec = importlib.util.spec_from_file_location(filename, filepath)
        mod  = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.show()
    except Exception as e:
        st.error(f"❌ Error loading `{filename}`: {e}")
        st.exception(e)


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN ROUTER
# ══════════════════════════════════════════════════════════════════════════════
_handle_query()   # check ?go= params first

# ── Compute live landing page stats from DB ──────────────────────────────────
try:
    from database import db as _lp_db
    _lp_all_urls  = _lp_db.get_all_tracked_urls()
    _lp_db_stats  = _lp_db.get_db_stats()
    _lp_sites_n   = len(_lp_all_urls) if _lp_all_urls else 0

    def _lp_fmt(n):
        n = int(n) if n else 0
        if n >= 1_000_000: return f"{n/1_000_000:.1f}M"
        if n >= 1_000:     return f"{n/1_000:.1f}K"
        return str(n) if n > 0 else "0"

    _lp_audit_score = st.session_state.get("audit_score", 0)
    _lp_kw_n  = 0; _lp_gap_n = 0; _lp_bl_n = 0
    _lp_da_n  = 0; _lp_pages_n = 0

    if _lp_all_urls:
        _lp_focus = (st.session_state.get("audit_url") or
                     st.session_state.get("kw_url") or _lp_all_urls[0])
        _lp_s = _lp_db.get_site_summary(_lp_focus)
        if not _lp_audit_score:
            _lp_audit_score = _lp_s.get("last_audit_score") or 0
        _lp_gap_n = _lp_s.get("gap_keyword_count", 0)
        _lp_bl_n  = _lp_s.get("backlink_count", 0)
        try:
            from pages_modules.analyzer import domain_authority_score as _lp_da_fn
            _lp_da_n = _lp_da_fn(_lp_focus)
        except Exception:
            _lp_da_n = 0
        try:
            _lp_ah = _lp_db.get_audit_history(_lp_focus)
            if not _lp_ah.empty and "pages_audited" in _lp_ah.columns:
                _lp_pages_n = int(_lp_ah["pages_audited"].sum())
        except Exception:
            _lp_pages_n = 0
        try:
            _lp_kh = _lp_db.get_keyword_history(_lp_focus)
            if not _lp_kh.empty and "keyword_count" in _lp_kh.columns:
                _lp_kw_n = int(_lp_kh["keyword_count"].sum())
        except Exception:
            _lp_kw_n = 0

    _LPS = {
        "STAT_KW":     _lp_fmt(_lp_kw_n) if _lp_kw_n else _lp_fmt(_lp_db_stats.get("total_rows",0)),
        "STAT_HEALTH": str(_lp_audit_score) if _lp_audit_score else "—",
        "STAT_DA":     str(_lp_da_n) if _lp_da_n else "—",
        "STAT_TRAFFIC":_lp_fmt(_lp_bl_n * 80) if _lp_bl_n else "—",
        "STAT_SITES":  _lp_fmt(_lp_sites_n) if _lp_sites_n else "0",
        "STAT_KWTOTAL":  _lp_fmt(_lp_kw_n + _lp_gap_n),
        "STAT_PAGES":  _lp_fmt(_lp_pages_n) if _lp_pages_n else "0",
        "STAT_GAPS":   _lp_fmt(_lp_gap_n) if _lp_gap_n else "0",
    }
except Exception:
    _LPS = {
        "STAT_KW":"0","STAT_HEALTH":"—","STAT_DA":"—","STAT_TRAFFIC":"—",
        "STAT_SITES":"0","STAT_KWTOTAL":"0","STAT_PAGES":"0","STAT_GAPS":"0",
    }

if st.session_state.show_landing:
    render_landing()
else:
    inject_global_styles()    # ONE CSS block for the entire dashboard
    render_sidebar()          # ONE sidebar
    render_topnav()           # ONE top navigation bar

    page     = st.session_state.get("page", "Dashboard")
    filename = PAGE_MAP.get(page)
    if filename:
        load_page(filename)
    else:
        st.error(f"Unknown page: {page}")
        st.session_state.page = "Dashboard"
        st.rerun()

    render_footer()           # ONE footer