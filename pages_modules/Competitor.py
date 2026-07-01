import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from urllib.parse import urlparse
from collections import Counter
from crawler import fetch_text, fetch_page_meta
from processor import process_text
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

from pages_modules.analyzer import (
    get_keywords,
    domain_authority_score,
    spam_score
)

def show():
    # ── Header ─────────────────────────────────────────────────────────────────
    st.markdown("""
    <div style="margin-bottom:28px;">
        <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:32px;
                    font-weight:800;color:#0D1117;letter-spacing:-0.03em;line-height:1.2;">
            🏆 Competitor Analysis
        </div>
        <div style="color:#57606A;font-size:15px;margin-top:6px;line-height:1.5;">
            Side-by-side SEO comparison with up to 3 competitors
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Input Card ─────────────────────────────────────────────────────────────
    with st.form("competitor_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            your_url  = st.text_input("🟢 Your Site",
                value=st.session_state.get("comp_url", st.session_state.get("kw_url", "")),
                placeholder="e.g. https://yourwebsite.com")
            comp2_url = st.text_input("🟡 Competitor 2",
                value=st.session_state.get("comp2_url", ""),
                placeholder="e.g. https://moz.com  (optional)")
        with c2:
            comp1_url = st.text_input("🔴 Competitor 1",
                value=st.session_state.get("comp1_url", ""),
                placeholder="e.g. https://ahrefs.com")
            comp3_url = st.text_input("🔵 Competitor 3",
                value=st.session_state.get("comp3_url", ""),
                placeholder="e.g. https://backlinko.com  (optional)")
        btn = st.form_submit_button("🏆 Compare Now", use_container_width=True)

    # Trigger logic
    auto_trigger = (your_url and comp1_url and (your_url != st.session_state.get("last_analyzed_comp_your") or comp1_url != st.session_state.get("last_analyzed_comp1")))

    if (btn or auto_trigger) and your_url and comp1_url:
        st.session_state.last_analyzed_comp_your = your_url
        st.session_state.last_analyzed_comp1 = comp1_url
        st.session_state.comp_url = your_url
        st.session_state.comp1_url = comp1_url
        st.session_state.comp2_url = comp2_url
        st.session_state.comp3_url = comp3_url
        st.session_state.kw_url = your_url
        urls        = [u.strip() for u in [your_url, comp1_url, comp2_url, comp3_url] if u.strip()]
        labels      = ["Your Site", "Competitor 1", "Competitor 2", "Competitor 3"][:len(urls)]
        colors_list = ["#1A7F37", "#CF222E", "#9A6700", "#7C3AED"]
        bgs_list    = ["#DAFBE1", "#FFEBE9", "#FFF8C5", "#f0eeff"]
        borders_list= ["#ACEEBB", "#FFCECB", "#FAE17D", "#ddd6fe"]

        data     = {}
        progress = st.progress(0, "Crawling sites…")

        for i, u in enumerate(urls):
            if not u.startswith("http"):
                u = "https://" + u
            progress.progress((i + 1) / len(urls), f"Crawling {labels[i]}…")
            meta   = fetch_page_meta(u)
            _cr = db.get_cached_crawl(u)
            if _cr:
                text = _cr
            else:
                text = fetch_text(u)
                if text:
                    db.cache_crawl(u, text)
            tokens = process_text(text)
            domain = urlparse(u).netloc
            data[u] = {
                "label":         labels[i],
                "color":         colors_list[i],
                "bg":            bgs_list[i],
                "border":        borders_list[i],
                "meta":          meta,
                "tokens":        tokens,
                "keywords":      Counter(tokens),
                "da":            domain_authority_score(domain),
                "spam":          spam_score(domain),
                "word_count":    meta.get("word_count", 0),
                "h1_count":      len(meta.get("h1", [])),
                "h2_count":      len(meta.get("h2", [])),
                "images":        meta.get("images", 0),
                "title_len":     len(meta.get("title", "")),
                "desc_len":      len(meta.get("description", "")),
                "has_canonical": bool(meta.get("canonical", "")),
                "has_h1":        len(meta.get("h1", [])) > 0,
                "title":         meta.get("title", "N/A"),
                "description":   meta.get("description", "N/A"),
            }
        progress.empty()

        st.success(f"✅ Successfully compared **{len(urls)}** sites")

        # ── Side-by-side Cards ─────────────────────────────────────────────────
        st.markdown("""
        <div style="font-size:12px;font-weight:700;color:#8C959F;
                    text-transform:uppercase;letter-spacing:0.12em;
                    margin:20px 0 16px;">📊 &nbsp;Side-by-Side Comparison</div>
        """, unsafe_allow_html=True)

        cols = st.columns(len(urls))
        metrics_keys = [
            ("🏅 Domain Authority", "da"),
            ("⚠️ Spam Score",       "spam"),
            ("📝 Word Count",       "word_count"),
            ("🔠 H1 Tags",          "h1_count"),
            ("🔠 H2 Tags",          "h2_count"),
            ("🖼️ Images",           "images"),
            ("📌 Title Length",     "title_len"),
            ("📋 Desc Length",      "desc_len"),
        ]

        for col, (u, info) in zip(cols, data.items()):
            with col:
                st.markdown(f"""
                <div style="background:{info['bg']};
                            border:1.5px solid {info['border']};
                            border-top:4px solid {info['color']};
                            border-radius:12px;padding:16px;
                            text-align:center;margin-bottom:16px;">
                    <div style="font-weight:800;font-size:15px;color:{info['color']};">
                        {info['label']}
                    </div>
                    <div style="font-size:11px;color:#57606A;margin-top:5px;
                                word-break:break-all;">{u[:32]}…</div>
                </div>
                """, unsafe_allow_html=True)
                for label, key in metrics_keys:
                    val = info.get(key, 0)
                    st.metric(label, val)

        # ── Radar Chart ────────────────────────────────────────────────────────
        st.markdown("""
        <div style="font-size:12px;font-weight:700;color:#8C959F;
                    text-transform:uppercase;letter-spacing:0.12em;
                    margin:28px 0 14px;">🕸️ &nbsp;SEO Radar Comparison</div>
        """, unsafe_allow_html=True)

        radar_labels = ["Domain Auth", "Word Count", "H1 Tags",
                        "H2 Tags",     "Images",     "Title Len"]

        fig_radar = go.Figure()
        for u, info in data.items():
            vals = [
                min(info.get("da",         0),        100),
                min(info.get("word_count", 0) / 30,   100),
                min(info.get("h1_count",   0) * 25,   100),
                min(info.get("h2_count",   0) * 10,   100),
                min(info.get("images",     0) * 5,    100),
                min(info.get("title_len",  0) * 1.5,  100),
            ]
            c = info["color"]
            r_val = int(c[1:3], 16)
            g_val = int(c[3:5], 16)
            b_val = int(c[5:7], 16)
            fill_rgba = f"rgba({r_val},{g_val},{b_val},0.12)"
            fig_radar.add_trace(go.Scatterpolar(
                r=vals + [vals[0]],
                theta=radar_labels + [radar_labels[0]],
                fill="toself",
                name=info["label"],
                line=dict(color=c, width=2.5),
                fillcolor=fill_rgba,
                hovertemplate="<b>%{theta}</b>: %{r:.0f}<extra></extra>",
            ))
        fig_radar.update_layout(
            polar=dict(
                bgcolor="#ffffff",
                radialaxis=dict(
                    visible=True, range=[0, 100],
                    gridcolor="#E1E4E8",
                    color="#57606A",
                    tickfont=dict(size=10, color="#57606A"),
                ),
                angularaxis=dict(
                    gridcolor="#E1E4E8",
                    color="#24292F",
                    tickfont=dict(size=12, color="#24292F"),
                ),
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="#24292F",
            legend=dict(bgcolor="#F6F8FA", font=dict(color="#24292F", size=13),
                        bordercolor="#E1E4E8", borderwidth=1),
            margin=dict(t=20, b=20),
            height=400,
        )
        st.plotly_chart(fig_radar, use_container_width=True)

        # ── Bar Charts ─────────────────────────────────────────────────────────
        st.markdown("""
        <div style="font-size:12px;font-weight:700;color:#8C959F;
                    text-transform:uppercase;letter-spacing:0.12em;
                    margin:24px 0 14px;">📊 &nbsp;Metric Bar Charts</div>
        """, unsafe_allow_html=True)

        bar_metrics = [
            ("da",         "Domain Authority"),
            ("word_count", "Word Count"),
            ("h1_count",   "H1 Tags"),
            ("images",     "Images"),
        ]
        bar_cols = st.columns(2)
        for idx, (key, lbl) in enumerate(bar_metrics):
            with bar_cols[idx % 2]:
                df_bar = pd.DataFrame({
                    "Site":  [info["label"] for info in data.values()],
                    "Value": [info.get(key, 0) for info in data.values()],
                    "Color": [info["color"]   for info in data.values()],
                })
                fig_b = go.Figure(go.Bar(
                    x=df_bar["Site"],
                    y=df_bar["Value"],
                    marker_color=df_bar["Color"],
                    text=df_bar["Value"],
                    textposition="outside",
                    textfont=dict(color="#57606A", size=12),
                    hovertemplate="<b>%{x}</b>: %{y}<extra></extra>",
                ))
                fig_b.update_layout(
                    title=dict(text=lbl,
                               font=dict(color="#0D1117", size=14,
                                         family="Plus Jakarta Sans")),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="#ffffff",
                    font_color="#24292F",
                    height=240,
                    margin=dict(l=0, r=0, t=40, b=0),
                    xaxis=dict(gridcolor="#F6F8FA",
                               tickfont=dict(size=12, color="#57606A"),
                               linecolor="#E1E4E8"),
                    yaxis=dict(gridcolor="#F6F8FA",
                               tickfont=dict(size=11, color="#57606A"),
                               linecolor="#E1E4E8"),
                    showlegend=False,
                )
                st.plotly_chart(fig_b, use_container_width=True)

        # ── Keyword Overlap ────────────────────────────────────────────────────
        st.markdown("""
        <div style="font-size:12px;font-weight:700;color:#8C959F;
                    text-transform:uppercase;letter-spacing:0.12em;
                    margin:24px 0 14px;">🔑 &nbsp;Keyword Analysis</div>
        """, unsafe_allow_html=True)

        all_kw_sets = [set(info["keywords"].keys()) for info in data.values()]
        common      = all_kw_sets[0]
        for s in all_kw_sets[1:]:
            common &= s
        your_unique = all_kw_sets[0] - set().union(*all_kw_sets[1:])
        comp_only   = all_kw_sets[1] - all_kw_sets[0]

        col_a, col_b, col_c = st.columns(3)

        with col_a:
            st.markdown(f"""
            <div style="background:#f0eeff;border:1.5px solid #ddd6fe;
                        border-radius:12px;padding:14px 16px;margin-bottom:12px;">
                <div style="font-weight:700;color:#3b0764;font-size:14px;">
                    ✅ Shared Keywords
                </div>
                <div style="font-size:13px;color:#57606A;margin-top:3px;">
                    {len(common)} keywords all sites share
                </div>
            </div>""", unsafe_allow_html=True)
            st.dataframe(
                pd.DataFrame({"Shared Keyword": list(common)[:20]}),
                use_container_width=True, hide_index=True,
            )

        with col_b:
            st.markdown(f"""
            <div style="background:#DAFBE1;border:1.5px solid #ACEEBB;
                        border-radius:12px;padding:14px 16px;margin-bottom:12px;">
                <div style="font-weight:700;color:#1A4731;font-size:14px;">
                    🟢 Only YOUR Site Has
                </div>
                <div style="font-size:13px;color:#57606A;margin-top:3px;">
                    {len(your_unique)} keywords unique to you
                </div>
            </div>""", unsafe_allow_html=True)
            st.dataframe(
                pd.DataFrame({"Your Unique Keyword": list(your_unique)[:20]}),
                use_container_width=True, hide_index=True,
            )

        with col_c:
            st.markdown(f"""
            <div style="background:#FFEBE9;border:1.5px solid #FFCECB;
                        border-radius:12px;padding:14px 16px;margin-bottom:12px;">
                <div style="font-weight:700;color:#82071E;font-size:14px;">
                    🔴 Competitor 1 Has (You Don't)
                </div>
                <div style="font-size:13px;color:#57606A;margin-top:3px;">
                    {len(comp_only)} gap keywords
                </div>
            </div>""", unsafe_allow_html=True)
            st.dataframe(
                pd.DataFrame({"Gap Keyword": list(comp_only)[:20]}),
                use_container_width=True, hide_index=True,
            )

        # ── Meta Comparison Table ──────────────────────────────────────────────
        st.markdown("""
        <div style="font-size:12px;font-weight:700;color:#8C959F;
                    text-transform:uppercase;letter-spacing:0.12em;
                    margin:24px 0 14px;">📋 &nbsp;Meta Data Comparison</div>
        """, unsafe_allow_html=True)

        meta_rows = []
        for u, info in data.items():
            meta_rows.append({
                "Site":      info["label"],
                "Title":     info["title"][:60] + "…" if len(info["title"]) > 60 else info["title"],
                "Title Len": info["title_len"],
                "Desc Len":  info["desc_len"],
                "H1":        "✅" if info["has_h1"]        else "❌",
                "Canonical": "✅" if info["has_canonical"] else "❌",
                "DA":        info["da"],
                "Spam":      info["spam"],
            })
        df_meta = pd.DataFrame(meta_rows)

        def score_style(val):
            if isinstance(val, int):
                if val > 60: return "background:#DAFBE1;color:#1A7F37;font-weight:700"
                if val > 30: return "background:#FFF8C5;color:#9A6700;font-weight:600"
                return "background:#FFEBE9;color:#CF222E"
            return ""

        st.dataframe(
            df_meta.style.map(score_style, subset=["DA"]),
            use_container_width=True, hide_index=True,
        )
        st.download_button(
            "⬇️ Export Comparison CSV",
            df_meta.to_csv(index=False).encode(),
            "competitor_comparison.csv", "text/csv",
            use_container_width=True,
        )

        # ── Auto-save each site's stats + show history ────────────────────────
        try:
            _your_u = list(data.keys())[0]
            for _cu, _info in list(data.items())[1:]:
                _stats = {
                    "domain_rating": _info.get("da", 0),
                    "word_count":    _info.get("word_count", 0),
                    "h1_count":      _info.get("h1_count", 0),
                    "h2_count":      _info.get("h2_count", 0),
                    "images":        _info.get("images", 0),
                    "title_len":     _info.get("title_len", 0),
                    "desc_len":      _info.get("desc_len", 0),
                    "spam_score":    _info.get("spam", 0),
                    "title":         _info.get("title", ""),
                    "has_canonical": _info.get("has_canonical", False),
                }
                db.save_competitor(_your_u, _cu, _stats)
        except Exception:
            pass

        try:
            _prev_comps = db.load_competitors(list(data.keys())[0])
            if not _prev_comps.empty and len(_prev_comps) > 1:
                st.markdown("""<div style="font-size:12px;font-weight:700;color:#8C959F;
text-transform:uppercase;letter-spacing:.12em;margin:28px 0 10px;">
📅 Competitor Analysis History</div>
<div style="font-size:13px;color:#57606A;margin-bottom:10px;">
All past competitor snapshots — auto-saved every time you run a comparison.</div>""",
                    unsafe_allow_html=True)
                st.dataframe(_prev_comps, use_container_width=True, hide_index=True)
        except Exception:
            pass

    elif btn and (not your_url or not comp1_url):
        st.warning("⚠️ Please enter at least Your Site URL and Competitor 1 URL.")