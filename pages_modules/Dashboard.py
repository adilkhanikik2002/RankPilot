import streamlit as st
import plotly.graph_objects as go
import numpy as np
from datetime import datetime, timedelta
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import db

# ── Inline design helpers (no external theme.py needed) ──────────────────────
def page_header(icon, title, subtitle):
    import streamlit as _st
    _st.markdown(f'''<div style="margin-bottom:24px;padding-bottom:20px;border-bottom:1px solid #E1E4E8;">
    <div style="font-family:Plus Jakarta Sans,sans-serif;font-size:26px;font-weight:800;color:#0D1117;letter-spacing:-.03em;line-height:1.25;margin:0 0 6px 0;">{icon} {title}</div>
    <p style="color:#57606A;font-size:14px;font-weight:400;margin:0;line-height:1.5;">{subtitle}</p>
</div>''', unsafe_allow_html=True)

def info_banner(text, kind="info"):
    import streamlit as _st
    colours = {
        "info":    ("background:#EDE9FE", "border:1px solid #C4B5FD", "border-left:4px solid #7C3AED"),
        "success": ("background:#DAFBE1", "border:1px solid #ACEEBB", "border-left:4px solid #1A7F37"),
        "warn":    ("background:#FFF8C5", "border:1px solid #FAE17D", "border-left:4px solid #9A6700"),
    }
    bg, bdr, bl = colours.get(kind, colours["info"])
    _st.markdown(f'''<div style="{bg};{bdr};{bl};border-radius:0 12px 12px 0;padding:14px 20px;margin-bottom:24px;">
    <div style="font-size:13px;color:#24292F;line-height:1.7;">{text}</div>
</div>''', unsafe_allow_html=True)

def section_label(text):
    import streamlit as _st
    _st.markdown(f'<div style="font-size:11px;font-weight:700;color:#57606A;text-transform:uppercase;letter-spacing:.12em;margin-bottom:14px;">{text}</div>',
                 unsafe_allow_html=True)
# ─────────────────────────────────────────────────────────────────────────────




def show():

    page_header("📊", "Dashboard", "Your all-in-one SEO intelligence platform · Final Year Project 2026")

    # Search bar removed — navigation happens via sidebar/topnav
    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # ── Tool Cards ─────────────────────────────────────────────────────────────
    st.markdown("""
    <div style='font-size:11px;font-weight:700;color:#8C959F;
                text-transform:uppercase;letter-spacing:0.12em;
                margin-bottom:16px;'>🛠️ &nbsp;Your SEO Tools</div>
    """, unsafe_allow_html=True)

    tools = [
        ("🔍", "Keyword Research",    "Extract TF-IDF keywords from any URL",          "Keyword Research"),
        ("📈", "Content Gap",         "Find what competitors rank for that you don't",  "Content Gap Analysis"),
        ("🕷️", "Site Audit",          "Detect SEO issues — titles, H1s, meta tags",    "Site Audit"),
        ("🔗", "Backlink Analysis",   "Explore link profiles with DA scores",           "Backlink Analysis"),
        ("🏆", "Competitor Analysis", "Side-by-side SEO comparison",                   "Competitor Analysis"),
        ("📍", "Rank Tracker",        "Estimate keyword positions by density",          "Rank Tracker"),
        ("📄", "PDF Report",          "Export full SEO report as branded PDF",          "PDF Report"),
    ]

    # Row 1 — 4 tools
    cols1 = st.columns(4)
    for i, col in enumerate(cols1):
        if i < len(tools):
            icon, name, desc, page_key = tools[i]
            with col:
                st.markdown(f"""
                <div style="background:#ffffff;
                            border:1.5px solid #E1E4E8;
                            border-radius:12px;padding:20px;
                            min-height:120px;margin-bottom:8px;
                            transition:all 0.2s ease;
                            box-shadow:0 1px 4px rgba(13,17,23,0.05);">
                    <div style="font-size:26px;margin-bottom:10px;">{icon}</div>
                    <div style="font-size:15px;font-weight:700;color:#0D1117;
                                margin-bottom:6px;font-family:'Plus Jakarta Sans',sans-serif;">{name}</div>
                    <div style="font-size:13px;color:#57606A;line-height:1.55;">{desc}</div>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"Open {name}", key=f"tool_{i}", use_container_width=True):
                    st.session_state.page = page_key
                    st.rerun()

    # Row 2 — 3 tools
    cols2 = st.columns(4)
    for i, col in enumerate(cols2):
        idx = i + 4
        if idx < len(tools):
            icon, name, desc, page_key = tools[idx]
            with col:
                st.markdown(f"""
                <div style="background:#ffffff;
                            border:1.5px solid #E1E4E8;
                            border-radius:12px;padding:20px;
                            min-height:120px;margin-bottom:8px;
                            box-shadow:0 1px 4px rgba(13,17,23,0.05);">
                    <div style="font-size:26px;margin-bottom:10px;">{icon}</div>
                    <div style="font-size:15px;font-weight:700;color:#0D1117;
                                margin-bottom:6px;font-family:'Plus Jakarta Sans',sans-serif;">{name}</div>
                    <div style="font-size:13px;color:#57606A;line-height:1.55;">{desc}</div>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"Open {name}", key=f"tool_{idx}", use_container_width=True):
                    st.session_state.page = page_key
                    st.rerun()

    st.markdown("<hr style='border:none;border-top:1.5px solid #E1E4E8;margin:28px 0;'>", unsafe_allow_html=True)

    # ── Domain Overview — DYNAMIC from DB ──────────────────────────────────────
    st.markdown("""
    <div style='font-size:18px;font-weight:700;color:#0D1117;margin-bottom:16px;
                font-family:"Plus Jakarta Sans",sans-serif;'>
        📊 &nbsp;Domain Overview
    </div>
    """, unsafe_allow_html=True)

    # Pull live stats from DB
    try:
        _db_stats   = db.get_db_stats()
        _all_urls   = db.get_all_tracked_urls()
        _audit_score = st.session_state.get("audit_score", None)
        _kw_count    = 0
        _bl_count    = 0
        _gap_count   = 0
        _audit_trend = None

        if _all_urls:
            # Use most recently analysed URL for summary
            _focus_url = st.session_state.get("audit_url") or st.session_state.get("kw_url") or _all_urls[0]
            _summ = db.get_site_summary(_focus_url)
            if _audit_score is None:
                _audit_score = _summ.get("last_audit_score") or 0
            _kw_count  = _summ.get("gap_keyword_count", 0)
            _bl_count  = _summ.get("backlink_count", 0)
            _rh_score  = _summ.get("rank_health_score") or 0
            # Audit trend: compare last two audits
            _ah = db.get_audit_history(_focus_url)
            if len(_ah) >= 2:
                _audit_trend = int(_ah["health_score"].iloc[0]) - int(_ah["health_score"].iloc[1])
        else:
            _rh_score = 0

        if _audit_score is None:
            _audit_score = 0

        # Format helpers
        def _fmt(n):
            n = int(n) if n else 0
            if n >= 1_000_000: return f"{n/1_000_000:.1f}M"
            if n >= 1_000:     return f"{n/1_000:.1f}K"
            return str(n)

        def _delta_str(v, suffix="pts"):
            if v is None: return "—", "#8C959F", "#F6F8FA", "→"
            if v > 0:     return f"+{v} {suffix}", "#1A7F37", "#DAFBE1", "↑"
            if v < 0:     return f"{v} {suffix}", "#CF222E", "#FFEBE9", "↓"
            return f"0 {suffix}", "#8C959F", "#F6F8FA", "→"

        _score_delta_str, _score_dc, _score_db, _score_arrow = _delta_str(_audit_trend)
        _total_rows = _db_stats.get("total_rows", 0)
        _sites_analysed = len(_all_urls) if _all_urls else 0

        metrics = [
            (m1_col := None, "SEO Score",        f"{_audit_score}/100",    _score_delta_str, _score_dc, _score_db, _score_arrow),
            (None,            "Rank Health",       f"{_rh_score}/100",       "from rank tracker", "#7C3AED", "#F5F3FF", "📍"),
            (None,            "Gap Keywords",      _fmt(_kw_count),          "content gaps found", "#9A6700", "#FFF8C5", "📈"),
            (None,            "Backlinks Saved",   _fmt(_bl_count),          "in database", "#2563EB", "#EFF6FF", "🔗"),
            (None,            "Sites Analysed",    str(_sites_analysed),     "unique URLs tracked", "#1A7F37", "#DAFBE1", "🌐"),
            (None,            "DB Records",         _fmt(_total_rows),        "total rows saved", "#57606A", "#F6F8FA", "🗄️"),
        ]

        cols6 = st.columns(6)
        for i, (_, label, val, delta, dc, db_bg, arrow) in enumerate(metrics):
            with cols6[i]:
                st.markdown(f"""
            <div style="background:#ffffff;border:1.5px solid #E1E4E8;
                        border-left:4px solid #7C3AED;border-radius:12px;
                        padding:18px 14px;text-align:center;
                        box-shadow:0 1px 4px rgba(13,17,23,0.05);">
                <div style="font-size:11px;font-weight:700;color:#8C959F;
                            text-transform:uppercase;letter-spacing:.1em;
                            margin-bottom:10px;">{label}</div>
                <div style="font-size:28px;font-weight:800;color:#7C3AED;
                            line-height:1;margin-bottom:8px;
                            font-family:'Plus Jakarta Sans',sans-serif;">{val}</div>
                <div style="display:inline-block;font-size:11px;font-weight:600;
                            color:{dc};background:{db_bg};
                            padding:2px 8px;border-radius:20px;">
                    {arrow} {delta}
                </div>
            </div>
                """, unsafe_allow_html=True)

    except Exception:
        # Graceful fallback to session_state values if DB not ready yet
        audit_score = st.session_state.get("audit_score", 0)
        cols6 = st.columns(6)
        _fb = [
            ("SEO Score",       f"{audit_score}/100"),
            ("Rank Health",     "—"),
            ("Gap Keywords",    "—"),
            ("Backlinks",       "—"),
            ("Sites Analysed",  "—"),
            ("DB Records",      "—"),
        ]
        for i, (lbl, val) in enumerate(_fb):
            with cols6[i]:
                st.metric(lbl, val)

    st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)

    # ── Charts Row ─────────────────────────────────────────────────────────────
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("""
        <div style='font-size:15px;font-weight:700;color:#0D1117;margin-bottom:12px;
                    font-family:"Plus Jakarta Sans",sans-serif;'>
            📈 &nbsp;Organic Traffic — Last 90 Days
        </div>
        """, unsafe_allow_html=True)
        dates = [datetime.today() - timedelta(days=89 - i) for i in range(90)]
        traf  = np.cumsum(np.random.default_rng(42).normal(0, 300, 90)) + 12000
        traf  = np.clip(traf, 5000, None).astype(int)
        fig   = go.Figure()
        fig.add_trace(go.Scatter(
            x=dates, y=traf, mode="lines",
            line=dict(color="#7C3AED", width=2.5, shape="spline", smoothing=0.8),
            fill="tozeroy", fillcolor="rgba(124,58,237,0.08)",
        ))
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,1)",
            margin=dict(l=0, r=0, t=8, b=0), height=200,
            xaxis=dict(showgrid=False, tickfont=dict(size=11, color="#57606A"),
                       linecolor="#E1E4E8"),
            yaxis=dict(gridcolor="#F6F8FA", tickfont=dict(size=11, color="#57606A"),
                       linecolor="#E1E4E8"),
            showlegend=False,
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_right:
        st.markdown("""
        <div style='font-size:15px;font-weight:700;color:#0D1117;margin-bottom:12px;
                    font-family:"Plus Jakarta Sans",sans-serif;'>
            🔑 &nbsp;Keyword Position Groups
        </div>
        """, unsafe_allow_html=True)
        # Dynamic keyword position groups from rank tracker results
        try:
            _rdf = st.session_state.get("rank_df")
            if _rdf is not None and not _rdf.empty and "Estimated Position" in _rdf.columns:
                _pos_counts = _rdf["Estimated Position"].value_counts()
                _x_labels = ["Top 3", "Top 10", "Top 30", "Not Ranking"]
                _y_vals   = [int(_pos_counts.get(l, 0)) for l in _x_labels]
                _colors   = ["#1A7F37", "#7C3AED", "#9A6700", "#CF222E"]
                _chart_title = "Keyword Positions — Live Data"
            else:
                raise ValueError("no data")
        except Exception:
            _x_labels = ["Top 3", "Top 10", "Top 30", "Not Ranking"]
            _y_vals   = [0, 0, 0, 0]
            _colors   = ["#1A7F37", "#7C3AED", "#9A6700", "#CF222E"]
            _chart_title = "Keyword Positions (run Rank Tracker to populate)"

        fig2 = go.Figure(go.Bar(
            x=_x_labels,
            y=_y_vals,
            marker_color=_colors,
            text=_y_vals, textposition="outside",
            textfont=dict(color="#57606A", size=12),
        ))
        fig2.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(255,255,255,1)",
            margin=dict(l=0, r=0, t=8, b=0), height=200,
            xaxis=dict(gridcolor="#F6F8FA", tickfont=dict(size=12, color="#57606A"),
                       linecolor="#E1E4E8"),
            yaxis=dict(gridcolor="#F6F8FA", tickfont=dict(size=11, color="#57606A"),
                       linecolor="#E1E4E8"),
            showlegend=False,
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("<hr style='border:none;border-top:1.5px solid #E1E4E8;margin:28px 0;'>", unsafe_allow_html=True)

    # ── Competitor Monitoring Table ─────────────────────────────────────────────
    st.markdown("""
    <div style='font-size:18px;font-weight:700;color:#0D1117;margin-bottom:16px;
                font-family:"Plus Jakarta Sans",sans-serif;'>
        🌐 &nbsp;Competitor Monitoring
    </div>
    """, unsafe_allow_html=True)

    import pandas as pd
    # ── Dynamic competitor table from DB ──────────────────────────────────────
    try:
        _focus = st.session_state.get("comp_url") or st.session_state.get("kw_url") or ""
        _comp_hist = db.load_competitors(_focus) if _focus else pd.DataFrame()
        if not _comp_hist.empty:
            # Show real saved competitor data
            _display_cols = [c for c in ["competitor_url","run_at","domain_rating","word_count","health_score","spam_score"] if c in _comp_hist.columns]
            _comp_hist_disp = _comp_hist[_display_cols].copy()
            _comp_hist_disp.columns = [c.replace("_"," ").title() for c in _display_cols]
            st.dataframe(_comp_hist_disp, use_container_width=True, hide_index=True)
            st.caption("📊 Live data from your Competitor Analysis runs — run Competitor Analysis to populate this table.")
        else:
            # Friendly empty state — no fake data
            st.markdown("""
<div style="background:#F8FAFC;border:2px dashed #D0D7DE;border-radius:12px;
            padding:32px;text-align:center;">
  <div style="font-size:32px;margin-bottom:10px;">🌐</div>
  <div style="font-size:15px;font-weight:700;color:#0D1117;margin-bottom:6px;">
    No competitor data yet
  </div>
  <div style="font-size:13px;color:#57606A;line-height:1.7;">
    Run <strong>Competitor Analysis</strong> on any two sites and the results
    will appear here automatically — saved to your database.
  </div>
</div>
""", unsafe_allow_html=True)
    except Exception:
        st.info("Run Competitor Analysis to see live competitor data here.")

    st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)

    # ── How It Works ───────────────────────────────────────────────────────────
    st.markdown("""
    <div style='font-size:18px;font-weight:700;color:#0D1117;margin-bottom:16px;
                font-family:"Plus Jakarta Sans",sans-serif;'>
        ⚡ &nbsp;How RankPilot Works
    </div>
    """, unsafe_allow_html=True)

    h1, h2, h3 = st.columns(3)
    steps = [
        (h1, "01 · CRAWL",   "#7C3AED",
         "Enter any URL. BeautifulSoup + Requests fetches and parses the live page in real time."),
        (h2, "02 · ANALYSE", "#7C3AED",
         "NLTK processes text — tokenisation, stopword removal, TF-IDF scoring and keyword extraction."),
        (h3, "03 · REPORT",  "#1A7F37",
         "Get actionable insights and export a full branded PDF SEO report with one click."),
    ]
    for col, title, accent, desc in steps:
        with col:
            st.markdown(f"""
            <div style="background:#ffffff;
                        border:1.5px solid #E1E4E8;
                        border-top:4px solid {accent};
                        border-radius:12px;padding:24px;
                        box-shadow:0 1px 4px rgba(13,17,23,0.05);">
                <div style="font-size:12px;font-weight:800;color:{accent};
                            letter-spacing:0.14em;margin-bottom:12px;
                            text-transform:uppercase;">{title}</div>
                <div style="font-size:14px;color:#24292F;line-height:1.7;">{desc}</div>
            </div>
            """, unsafe_allow_html=True)