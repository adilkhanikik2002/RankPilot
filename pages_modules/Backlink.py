import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from urllib.parse import urlparse
from crawler import fetch_links
from pages_modules.analyzer import domain_authority_score, spam_score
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
                    font-weight:800;color:#0D1117;letter-spacing:-0.03em;line-height:1.2;">
            🔗 Backlink Analysis
        </div>
        <div style="color:#57606A;font-size:15px;margin-top:6px;line-height:1.5;">
            Explore internal & external link profiles with domain authority scores
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Input Card ─────────────────────────────────────────────────────────────
    with st.form("backlink_form", clear_on_submit=False):
        url = st.text_input(
            "🌐 Enter URL",
            value=st.session_state.get("backlink_url", st.session_state.get("kw_url", "")),
            placeholder="e.g. https://ahrefs.com — we'll extract all internal & external links and score each domain",
        )
        col_btn, col_tip = st.columns([1, 4])
        with col_btn:
            btn = st.form_submit_button("🔗 Analyse Links", use_container_width=True)
        with col_tip:
            st.markdown("""
            <div style="font-size:13px;color:#57606A;padding:10px 0;line-height:1.55;">
                💡 RankPilot uses <strong style="color:#0D1117;">BeautifulSoup</strong>
                to extract all internal & external links, then scores each domain
                for Domain Authority and Spam Score.
            </div>""", unsafe_allow_html=True)

    # Trigger logic
    auto_trigger = (url and (url != st.session_state.get("last_analyzed_backlink_url")))

    if (btn or auto_trigger) and url:
        st.session_state.last_analyzed_backlink_url = url
        st.session_state.backlink_url = url
        st.session_state.kw_url = url

        if not url.startswith("http"):
            url = "https://" + url

        # ── Check DB for previous results ────────────────────────────────────
        _prev_bl = db.load_backlinks(url)
        _cache_raw = db.get_cached_crawl(url)
        if not _cache_raw:
            # prime the cache so future modules skip the crawl
            pass
        with st.spinner("Extracting and scoring links…"):
            internal, external = fetch_links(url, limit=50)
        # ── Auto-save ─────────────────────────────────────────────────────────
        try:
            import pandas as _pd
            from urllib.parse import urlparse as _up
            _rows = [{"URL": l, "Domain": _up(l).netloc,
                      "Type": "external",
                      "DA": domain_authority_score(_up(l).netloc),
                      "Spam": spam_score(_up(l).netloc)} for l in external]
            _rows += [{"URL": l, "Domain": _up(l).netloc,
                       "Type": "internal", "DA": 0, "Spam": 0} for l in internal]
            if _rows:
                db.save_backlinks(url, _pd.DataFrame(_rows))
        except Exception:
            pass

        base = urlparse(url).netloc
        da   = domain_authority_score(base)
        sp   = spam_score(base)

        # ── Previous results notice ───────────────────────────────────────────
        if not _prev_bl.empty:
            st.info(f"📂 {len(_prev_bl)} backlink records previously saved for this domain. Showing fresh crawl below.")

        st.success(f"✅ Found **{len(internal)}** internal · **{len(external)}** external links on `{url}`")

        # ── KPI Row ────────────────────────────────────────────────────────────
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("🔵 Internal Links",   len(internal))
        k2.metric("🔴 External Links",   len(external))
        k3.metric("🏆 Domain Authority", f"{da}/100",
                  delta="Strong" if da > 50 else "Moderate")
        k4.metric("⚠️ Spam Score",       f"{sp}%",
                  delta="Clean" if sp < 5 else "Review",
                  delta_color="normal" if sp < 5 else "inverse")
        k5.metric("🔗 Total Links",      len(internal) + len(external))

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

        # ── DA Gauge + Spam Gauge + Pie ────────────────────────────────────────
        col_da, col_sp, col_pie = st.columns(3)

        with col_da:
            da_color = "#1A7F37" if da > 60 else "#9A6700" if da > 30 else "#CF222E"
            da_steps = [
                {"range": [0,  30],  "color": "#FFEBE9"},
                {"range": [30, 60],  "color": "#FFF8C5"},
                {"range": [60, 100], "color": "#DAFBE1"},
            ]
            fig_da = go.Figure(go.Indicator(
                mode="gauge+number",
                value=da,
                gauge={
                    "axis": {"range": [0, 100],
                             "tickfont": {"size": 10, "color": "#57606A"},
                             "tickcolor": "#E1E4E8"},
                    "bar":  {"color": da_color, "thickness": 0.28},
                    "bgcolor": "#ffffff",
                    "bordercolor": "#E1E4E8",
                    "steps": da_steps,
                },
                title={"text": "Domain Authority",
                       "font": {"color": "#57606A", "size": 13,
                                "family": "Plus Jakarta Sans"}},
                number={"font": {"color": da_color, "size": 38}},
            ))
            fig_da.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", height=200,
                margin=dict(t=30, b=5, l=10, r=10),
                font=dict(color="#24292F"),
            )
            st.plotly_chart(fig_da, use_container_width=True)

        with col_sp:
            sp_color = "#1A7F37" if sp < 5 else "#9A6700" if sp < 10 else "#CF222E"
            sp_steps = [
                {"range": [0,  5],  "color": "#DAFBE1"},
                {"range": [5,  10], "color": "#FFF8C5"},
                {"range": [10, 15], "color": "#FFEBE9"},
            ]
            fig_sp = go.Figure(go.Indicator(
                mode="gauge+number",
                value=sp,
                gauge={
                    "axis": {"range": [0, 15],
                             "tickfont": {"size": 10, "color": "#57606A"},
                             "tickcolor": "#E1E4E8"},
                    "bar":  {"color": sp_color, "thickness": 0.28},
                    "bgcolor": "#ffffff",
                    "bordercolor": "#E1E4E8",
                    "steps": sp_steps,
                },
                title={"text": "Spam Score %",
                       "font": {"color": "#57606A", "size": 13,
                                "family": "Plus Jakarta Sans"}},
                number={"font": {"color": sp_color, "size": 38}, "suffix": "%"},
            ))
            fig_sp.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", height=200,
                margin=dict(t=30, b=5, l=10, r=10),
                font=dict(color="#24292F"),
            )
            st.plotly_chart(fig_sp, use_container_width=True)

        with col_pie:
            fig_pie = go.Figure(go.Pie(
                labels=["Internal", "External"],
                values=[len(internal), len(external)],
                hole=0.6,
                marker=dict(
                    colors=["#7C3AED", "#FF642D"],
                    line=dict(color="#ffffff", width=2),
                ),
                textfont=dict(color="#0D1117", size=12),
                hovertemplate="<b>%{label}</b>: %{value} links<extra></extra>",
            ))
            fig_pie.update_layout(
                title=dict(text="Link Distribution",
                           font=dict(color="#0D1117", size=14,
                                     family="Plus Jakarta Sans")),
                paper_bgcolor="rgba(0,0,0,0)", height=200,
                legend=dict(bgcolor="rgba(0,0,0,0)",
                            font=dict(color="#57606A", size=12)),
                margin=dict(t=30, b=10, l=0, r=0),
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        # ── Tabs ───────────────────────────────────────────────────────────────
        tab1, tab2, tab3 = st.tabs([
            "🔵 Internal Links",
            "🔴 External Links",
            "📊 Domain Authority Chart",
        ])

        # ── Tab 1 : Internal Links ─────────────────────────────────────────────
        with tab1:
            if internal:
                df_int = pd.DataFrame({"Internal URL": internal})
                df_int["Path"]  = df_int["Internal URL"].apply(
                    lambda x: urlparse(x).path or "/")
                df_int["Depth"] = df_int["Path"].apply(
                    lambda x: len([p for p in x.split("/") if p]))
                df_int = df_int.sort_values("Depth")

                st.markdown(f"""
                <div style="font-size:13px;color:#57606A;margin-bottom:12px;line-height:1.5;">
                    <strong style="color:#0D1117;">{len(internal)}</strong> internal links found — sorted by depth
                </div>""", unsafe_allow_html=True)

                st.dataframe(df_int, use_container_width=True, hide_index=True)
                st.download_button(
                    "⬇️ Export Internal Links CSV",
                    df_int.to_csv(index=False).encode(),
                    "internal_links.csv", "text/csv",
                    use_container_width=True,
                )
            else:
                st.info("ℹ️ No internal links found on this page.")

        # ── Tab 2 : External Links ─────────────────────────────────────────────
        with tab2:
            if external:
                rows = []
                for lnk in external:
                    p      = urlparse(lnk)
                    domain = p.netloc
                    da_ext = domain_authority_score(domain)
                    sp_ext = spam_score(domain)
                    quality = (
                        "🟢 Good"    if da_ext > 50 and sp_ext < 5  else
                        "🟡 Average" if da_ext > 25                  else
                        "🔴 Weak"
                    )
                    rows.append({
                        "URL":      lnk,
                        "Domain":   domain,
                        "DA Score": da_ext,
                        "Spam %":   sp_ext,
                        "Quality":  quality,
                    })
                df_ext = pd.DataFrame(rows).sort_values("DA Score", ascending=False)

                st.markdown(f"""
                <div style="font-size:13px;color:#57606A;margin-bottom:12px;line-height:1.5;">
                    <strong style="color:#0D1117;">{len(external)}</strong> external links found — sorted by Domain Authority
                </div>""", unsafe_allow_html=True)

                def da_style(val):
                    if isinstance(val, int):
                        if val > 60: return "background:#DAFBE1;color:#1A7F37;font-weight:700"
                        if val > 30: return "background:#FFF8C5;color:#9A6700;font-weight:600"
                        return "background:#FFEBE9;color:#CF222E"
                    return ""

                st.dataframe(
                    df_ext.style.map(da_style, subset=["DA Score"]),
                    use_container_width=True, hide_index=True,
                )
                st.download_button(
                    "⬇️ Export External Links CSV",
                    df_ext.to_csv(index=False).encode(),
                    "external_links.csv", "text/csv",
                    use_container_width=True,
                )
            else:
                st.info("ℹ️ No external links found on this page.")

        # ── Tab 3 : Domain Authority Chart ────────────────────────────────────
        with tab3:
            if external:
                rows_c = []
                for lnk in external:
                    domain = urlparse(lnk).netloc
                    rows_c.append({
                        "Domain": domain,
                        "DA":     domain_authority_score(domain),
                        "Spam":   spam_score(domain),
                    })
                df_c = (
                    pd.DataFrame(rows_c)
                    .drop_duplicates("Domain")
                    .sort_values("DA", ascending=False)
                    .head(20)
                )

                col_bar, col_scatter = st.columns(2)

                with col_bar:
                    fig_bar = go.Figure(go.Bar(
                        x=df_c["Domain"], y=df_c["DA"],
                        marker=dict(
                            color=df_c["DA"],
                            colorscale=[[0, "#f0eeff"],
                                        [0.5, "#7C3AED"],
                                        [1,   "#5B21B6"]],
                            line=dict(width=0),
                        ),
                        text=df_c["DA"],
                        textposition="outside",
                        textfont=dict(color="#57606A", size=12),
                        hovertemplate="<b>%{x}</b><br>DA: %{y}<extra></extra>",
                    ))
                    fig_bar.update_layout(
                        title=dict(text="Top 20 External Domains by DA",
                                   font=dict(color="#0D1117", size=14,
                                             family="Plus Jakarta Sans")),
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="#ffffff",
                        font_color="#24292F",
                        xaxis=dict(tickangle=-45,
                                   gridcolor="#F6F8FA",
                                   tickfont=dict(size=11, color="#57606A"),
                                   linecolor="#E1E4E8"),
                        yaxis=dict(gridcolor="#F6F8FA",
                                   range=[0, 105],
                                   tickfont=dict(size=11, color="#57606A"),
                                   linecolor="#E1E4E8"),
                        margin=dict(l=0, r=0, t=44, b=80),
                    )
                    st.plotly_chart(fig_bar, use_container_width=True)

                with col_scatter:
                    fig_sc = go.Figure(go.Scatter(
                        x=df_c["DA"], y=df_c["Spam"],
                        mode="markers+text",
                        marker=dict(
                            size=14,
                            color=df_c["DA"],
                            colorscale=[[0, "#CF222E"],
                                        [0.5, "#9A6700"],
                                        [1,   "#1A7F37"]],
                            line=dict(color="#ffffff", width=1),
                            opacity=0.85,
                        ),
                        text=df_c["Domain"],
                        textposition="top center",
                        textfont=dict(size=10, color="#57606A"),
                        hovertemplate=(
                            "<b>%{text}</b><br>"
                            "DA: %{x}<br>"
                            "Spam: %{y}%<extra></extra>"
                        ),
                    ))
                    fig_sc.update_layout(
                        title=dict(text="DA vs Spam Score",
                                   font=dict(color="#0D1117", size=14,
                                             family="Plus Jakarta Sans")),
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="#ffffff",
                        font_color="#24292F",
                        xaxis=dict(title="Domain Authority",
                                   gridcolor="#F6F8FA",
                                   tickfont=dict(size=11, color="#57606A"),
                                   linecolor="#E1E4E8"),
                        yaxis=dict(title="Spam Score %",
                                   gridcolor="#F6F8FA",
                                   tickfont=dict(size=11, color="#57606A"),
                                   linecolor="#E1E4E8"),
                        margin=dict(l=0, r=0, t=44, b=0),
                    )
                    st.plotly_chart(fig_sc, use_container_width=True)

                # ── Domain quality summary ─────────────────────────────────────
                st.markdown("""
                <div style="font-size:12px;font-weight:700;color:#8C959F;
                            text-transform:uppercase;letter-spacing:0.12em;
                            margin:20px 0 14px;">🏅 &nbsp;Domain Quality Summary</div>
                """, unsafe_allow_html=True)

                good    = df_c[(df_c["DA"] > 50) & (df_c["Spam"] < 5)]
                average = df_c[(df_c["DA"] > 25) & ~((df_c["DA"] > 50) & (df_c["Spam"] < 5))]
                weak    = df_c[df_c["DA"] <= 25]

                q1, q2, q3 = st.columns(3)
                q1.metric("🟢 Good Domains",    len(good))
                q2.metric("🟡 Average Domains", len(average))
                q3.metric("🔴 Weak Domains",    len(weak))

            else:
                st.info("ℹ️ No external links to chart.")

        # ── Save to session ────────────────────────────────────────────────────
        # ── Backlink history ──────────────────────────────────────────────────
        try:
            _bl_prev = db.load_backlinks(url)
            if not _bl_prev.empty:
                st.markdown("""<div style="font-size:12px;font-weight:700;color:#8C959F;
text-transform:uppercase;letter-spacing:.12em;margin:28px 0 10px;">
📅 Previously Saved Backlink Data</div>""", unsafe_allow_html=True)
                st.dataframe(_bl_prev, use_container_width=True, hide_index=True)
        except Exception:
            pass

        st.session_state["bl_internal"] = internal
        st.session_state["bl_external"] = external
        st.session_state["bl_url"]      = url

    elif btn and not url:
        st.warning("⚠️ Please enter a URL first.")