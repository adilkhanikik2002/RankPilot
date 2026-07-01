import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from crawler import fetch_text, fetch_page_meta
from processor import process_text, get_bigrams, tf_idf_score, compute_readability
from pages_modules.analyzer import get_keywords
from utils import save_to_csv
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

    # ── Header ─────────────────────────────────────────────────────────────────
    st.markdown("""
    <div style="margin-bottom:28px;">
        <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:32px;
                    font-weight:800;color:#0D1117;letter-spacing:-0.03em;
                    line-height:1.2;">
            🔍 Keyword Research
        </div>
        <div style="color:#57606A;font-size:15px;margin-top:6px;line-height:1.5;">
            Extract and analyse keywords from any live URL using NLTK
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Input Card ─────────────────────────────────────────────────────────────
    with st.form("keyword_search_form", clear_on_submit=False):
        url = st.text_input("🌐 Enter URL to analyse", value=st.session_state.get("kw_url", ""), placeholder="https://example.com")
        col_btn, col_tip = st.columns([1, 4])
        with col_btn:
            btn = st.form_submit_button("🚀 Analyse Keywords", use_container_width=True)
        with col_tip:
            st.markdown("""
            <div style="font-size:13px;color:#57606A;padding:10px 0;line-height:1.55;">
                💡 Enter any live URL — RankPilot will crawl it and extract keywords using
                <strong style="color:#0D1117;">NLTK tokenisation + TF-IDF scoring</strong>
            </div>""", unsafe_allow_html=True)

    # Trigger logic (click, enter, or auto-run redirect)
    auto_trigger = (url and url != st.session_state.get("last_analyzed_kw"))
    
    if (btn or auto_trigger) and url:
        st.session_state.last_analyzed_kw = url
        st.session_state.kw_url = url
        
        if not url.startswith("http"):
            url = "https://" + url

        # ── Check DB cache before crawling ────────────────────────────────────
        _cached_raw = db.get_cached_crawl(url)
        with st.spinner("Crawling page and extracting keywords with NLTK…"):
            meta        = fetch_page_meta(url)
            if _cached_raw:
                text = _cached_raw
            else:
                text = fetch_text(url)
                if text:
                    db.cache_crawl(url, text)
            tokens      = process_text(text)
            bigrams     = get_bigrams(tokens)
            readability = compute_readability(text)

        if not tokens:
            st.error("❌ Could not fetch content. Check the URL and try again.")
            return

        # ── Auto-save to DB ──────────────────────────────────────────────────
        try:
            db.save_keywords(url, pd.DataFrame(get_keywords(tokens, 50), columns=["Keyword","Frequency"]))
        except Exception:
            pass

        st.success(f"✅ Extracted **{len(tokens):,}** tokens · **{len(set(tokens)):,}** unique keywords from `{url}`")

        # ── Page Meta Overview ──────────────────────────────────────────────────
        st.markdown("""
        <div style="font-size:12px;font-weight:700;color:#8C959F;
                    text-transform:uppercase;letter-spacing:0.12em;
                    margin:24px 0 14px;">📋 &nbsp;Page Overview</div>
        """, unsafe_allow_html=True)

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Word Count",      readability.get("words", 0))
        m2.metric("Unique Keywords", len(set(tokens)))
        m3.metric("H1 Tags",         len(meta.get("h1", [])))
        m4.metric("H2 Tags",         len(meta.get("h2", [])))
        m5.metric("Images",          meta.get("images", 0))

        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

        # ── Title info box ──────────────────────────────────────────────────────
        if meta.get("title"):
            tlen = len(meta["title"])
            tclr = "#1A7F37" if 30 <= tlen <= 60 else "#9A6700"
            tbg  = "#DAFBE1" if 30 <= tlen <= 60 else "#FFF8C5"
            tbdr = "#1A7F37" if 30 <= tlen <= 60 else "#9A6700"
            tlbl = "✅ Good length" if 30 <= tlen <= 60 else "⚠️ Adjust length"
            st.markdown(f"""
            <div style="background:{tbg};border:1px solid #E1E4E8;
                        border-left:4px solid {tbdr};
                        border-radius:0 10px 10px 0;
                        padding:12px 18px;margin-bottom:10px;">
                <span style="color:#8C959F;font-size:11px;font-weight:700;
                             letter-spacing:0.1em;text-transform:uppercase;">
                    TITLE &nbsp;
                </span>
                <span style="color:#0D1117;font-size:14px;font-weight:500;">
                    {meta['title']}
                </span>
                <span style="color:{tclr};font-size:12px;font-weight:600;
                             margin-left:12px;">
                    ({tlen} chars · {tlbl})
                </span>
            </div>""", unsafe_allow_html=True)

        # ── Meta desc info box ──────────────────────────────────────────────────
        if meta.get("description"):
            dlen = len(meta["description"])
            dclr = "#1A7F37" if 120 <= dlen <= 160 else "#9A6700"
            dbg  = "#DAFBE1" if 120 <= dlen <= 160 else "#FFF8C5"
            dbdr = "#1A7F37" if 120 <= dlen <= 160 else "#9A6700"
            dlbl = "✅ Good length" if 120 <= dlen <= 160 else "⚠️ Adjust length"
            st.markdown(f"""
            <div style="background:{dbg};border:1px solid #E1E4E8;
                        border-left:4px solid {dbdr};
                        border-radius:0 10px 10px 0;
                        padding:12px 18px;margin-bottom:20px;">
                <span style="color:#8C959F;font-size:11px;font-weight:700;
                             letter-spacing:0.1em;text-transform:uppercase;">
                    META DESC &nbsp;
                </span>
                <span style="color:#24292F;font-size:14px;font-weight:400;">
                    {meta['description']}
                </span>
                <span style="color:{dclr};font-size:12px;font-weight:600;
                             margin-left:12px;">
                    ({dlen} chars · {dlbl})
                </span>
            </div>""", unsafe_allow_html=True)

        # ── Tabs ───────────────────────────────────────────────────────────────
        tab1, tab2, tab3, tab4 = st.tabs([
            "🔑 Top Keywords",
            "🔗 Bigrams",
            "📊 TF-IDF Map",
            "📋 H1 / H2 Tags",
        ])

        # ── Tab 1 : Top Keywords ───────────────────────────────────────────────
        with tab1:
            top_kw = get_keywords(tokens, top_n=50)
            df_kw  = pd.DataFrame(top_kw, columns=["Keyword", "Frequency"])
            df_kw["Density %"] = (df_kw["Frequency"] / max(len(tokens), 1) * 100).round(2)
            df_kw["Relevance"] = df_kw["Frequency"].apply(
                lambda x: "🔴 High"   if x > df_kw["Frequency"].quantile(0.75)
                else ("🟡 Medium" if x > df_kw["Frequency"].quantile(0.40)
                else "🟢 Low")
            )

            col_a, col_b = st.columns([2, 3])
            with col_a:
                st.markdown("""
                <div style="font-size:13px;color:#57606A;margin-bottom:10px;line-height:1.5;">
                    Top 50 keywords extracted by NLTK · sorted by frequency
                </div>""", unsafe_allow_html=True)
                st.dataframe(df_kw, use_container_width=True, hide_index=True)

                col_dl, col_sv = st.columns(2)
                with col_dl:
                    st.download_button(
                        "⬇️ Export CSV",
                        df_kw.to_csv(index=False).encode(),
                        "keywords.csv", "text/csv",
                        use_container_width=True,
                    )
                with col_sv:
                    if st.button("💾 Save to Database", use_container_width=True, key="save_kw"):
                        try:
                            db.save_keywords(url, df_kw)
                            st.success("✅ Saved to database!")
                        except Exception as _e:
                            st.error(str(_e))

            with col_b:
                fig = go.Figure(go.Bar(
                    x=df_kw.head(20)["Keyword"],
                    y=df_kw.head(20)["Frequency"],
                    marker=dict(
                        color=df_kw.head(20)["Frequency"],
                        colorscale=[[0, "#f0eeff"], [0.5, "#7C3AED"], [1, "#5B21B6"]],
                        line=dict(width=0),
                    ),
                    text=df_kw.head(20)["Frequency"],
                    textposition="outside",
                    textfont=dict(color="#57606A", size=12),
                    hovertemplate="<b>%{x}</b><br>Frequency: %{y}<extra></extra>",
                ))
                fig.update_layout(
                    title=dict(text="Top 20 Keywords by Frequency",
                               font=dict(color="#0D1117", size=14, family="Plus Jakarta Sans")),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="#ffffff",
                    font_color="#24292F",
                    xaxis=dict(tickangle=-40,
                               gridcolor="#F6F8FA",
                               tickfont=dict(size=12, color="#57606A"),
                               linecolor="#E1E4E8"),
                    yaxis=dict(gridcolor="#F6F8FA",
                               tickfont=dict(size=12, color="#57606A"),
                               linecolor="#E1E4E8"),
                    margin=dict(l=0, r=0, t=44, b=60),
                )
                st.plotly_chart(fig, use_container_width=True)

        # ── Tab 2 : Bigrams ────────────────────────────────────────────────────
        with tab2:
            bg_series = pd.Series(bigrams).value_counts().head(30)
            bg_count  = bg_series.reset_index()
            bg_count.columns = ["Bigram", "Count"]

            col_a, col_b = st.columns([2, 3])
            with col_a:
                st.markdown("""
                <div style="font-size:13px;color:#57606A;margin-bottom:10px;line-height:1.5;">
                    Two-word phrases found most frequently on the page
                </div>""", unsafe_allow_html=True)
                st.dataframe(bg_count, use_container_width=True, hide_index=True)
                st.download_button(
                    "⬇️ Export Bigrams CSV",
                    bg_count.to_csv(index=False).encode(),
                    "bigrams.csv", "text/csv",
                    use_container_width=True,
                )
            with col_b:
                fig_bg = go.Figure(go.Bar(
                    x=bg_count["Count"],
                    y=bg_count["Bigram"],
                    orientation="h",
                    marker=dict(
                        color=bg_count["Count"],
                        colorscale=[[0, "#f0eeff"], [1, "#7C3AED"]],
                        line=dict(width=0),
                    ),
                    hovertemplate="<b>%{y}</b>: %{x}<extra></extra>",
                ))
                fig_bg.update_layout(
                    title=dict(text="Top 30 Bigrams",
                               font=dict(color="#0D1117", size=14, family="Plus Jakarta Sans")),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="#ffffff",
                    font_color="#24292F",
                    yaxis=dict(autorange="reversed",
                               tickfont=dict(size=12, color="#57606A"),
                               linecolor="#E1E4E8"),
                    xaxis=dict(gridcolor="#F6F8FA",
                               tickfont=dict(size=12, color="#57606A"),
                               linecolor="#E1E4E8"),
                    margin=dict(l=0, r=0, t=44, b=0),
                )
                st.plotly_chart(fig_bg, use_container_width=True)

        # ── Tab 3 : TF-IDF ────────────────────────────────────────────────────
        with tab3:
            tfidf_scores = tf_idf_score(tokens)
            df_tf = pd.DataFrame(
                sorted(tfidf_scores.items(), key=lambda x: -x[1])[:50],
                columns=["Keyword", "TF-IDF Score"],
            )

            col_a, col_b = st.columns([2, 3])
            with col_a:
                st.markdown("""
                <div style="font-size:13px;color:#57606A;margin-bottom:10px;line-height:1.5;">
                    TF-IDF scores — higher = more important to this page
                </div>""", unsafe_allow_html=True)
                st.dataframe(df_tf, use_container_width=True, hide_index=True)
                st.download_button(
                    "⬇️ Export TF-IDF CSV",
                    df_tf.to_csv(index=False).encode(),
                    "tfidf.csv", "text/csv",
                    use_container_width=True,
                )
            with col_b:
                fig_tree = px.treemap(
                    df_tf, path=["Keyword"], values="TF-IDF Score",
                    color="TF-IDF Score",
                    color_continuous_scale=["#f0eeff", "#7C3AED", "#5B21B6"],
                    title="TF-IDF Keyword Map",
                )
                fig_tree.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#0D1117",
                    title_font_color="#0D1117",
                    title_font_size=14,
                    title_font_family="Plus Jakarta Sans",
                    margin=dict(l=0, r=0, t=44, b=0),
                )
                fig_tree.update_traces(textfont=dict(color="white", size=13))
                st.plotly_chart(fig_tree, use_container_width=True)

        # ── Tab 4 : H Tags ────────────────────────────────────────────────────
        with tab4:
            col_h1, col_h2 = st.columns(2)

            with col_h1:
                st.markdown("""
                <div style="font-size:12px;font-weight:700;color:#8C959F;
                            text-transform:uppercase;letter-spacing:0.12em;
                            margin-bottom:12px;">H1 Tags</div>
                """, unsafe_allow_html=True)
                h1s = meta.get("h1", [])
                if h1s:
                    for h in h1s:
                        st.markdown(f"""
                        <div style="background:#f0eeff;
                                    border-left:4px solid #7C3AED;
                                    border-radius:0 8px 8px 0;
                                    padding:12px 16px;margin-bottom:8px;
                                    font-size:14px;color:#0D1117;
                                    font-weight:500;line-height:1.5;">{h}</div>
                        """, unsafe_allow_html=True)
                    if len(h1s) > 1:
                        st.warning(f"⚠️ Multiple H1 tags found ({len(h1s)}). Use only one H1 per page.")
                else:
                    st.error("❌ No H1 tags found — this is a critical SEO issue!")

            with col_h2:
                st.markdown("""
                <div style="font-size:12px;font-weight:700;color:#8C959F;
                            text-transform:uppercase;letter-spacing:0.12em;
                            margin-bottom:12px;">H2 Tags</div>
                """, unsafe_allow_html=True)
                h2s = meta.get("h2", [])[:10]
                if h2s:
                    for h in h2s:
                        st.markdown(f"""
                        <div style="background:#F6F8FA;
                                    border-left:4px solid #57606A;
                                    border-radius:0 8px 8px 0;
                                    padding:12px 16px;margin-bottom:8px;
                                    font-size:14px;color:#24292F;
                                    font-weight:400;line-height:1.5;">{h}</div>
                        """, unsafe_allow_html=True)
                else:
                    st.info("ℹ️ No H2 tags found on this page.")

            # ── Readability Summary ─────────────────────────────────────────────
            st.markdown("""
            <div style="font-size:12px;font-weight:700;color:#8C959F;
                        text-transform:uppercase;letter-spacing:0.12em;
                        margin:24px 0 14px;">📖 &nbsp;Readability Summary</div>
            """, unsafe_allow_html=True)
            r1, r2, r3 = st.columns(3)
            r1.metric("Total Words",         readability.get("words", 0))
            r2.metric("Total Sentences",     readability.get("sentences", 0))
            r3.metric("Avg Sentence Length", f"{readability.get('avg_sentence_len', 0)} words")

        # ── Save to session ────────────────────────────────────────────────────
        # ── Show history ────────────────────────────────────────────────────────
        try:
            _hist = db.get_keyword_history(url)
            if len(_hist) > 1:
                st.markdown("""<div style="font-size:12px;font-weight:700;color:#8C959F;
text-transform:uppercase;letter-spacing:.12em;margin:28px 0 10px;">
📅 Keyword Research History</div>
<div style="font-size:13px;color:#57606A;margin-bottom:10px;">
All past keyword analyses for this URL — auto-saved every time you run an analysis.</div>""",
                    unsafe_allow_html=True)
                _hist.columns = [c.replace("_"," ").title() for c in _hist.columns]
                st.dataframe(_hist, use_container_width=True, hide_index=True)
        except Exception:
            pass

        st.session_state["kw_tokens"] = tokens
        st.session_state["kw_url"]    = url
        st.session_state["kw_meta"]   = meta

    elif btn and not url:
        st.warning("⚠️ Please enter a URL first.")