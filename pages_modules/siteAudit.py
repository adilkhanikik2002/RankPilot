import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from urllib.parse import urlparse
import sys, os

# Ensure parent directory is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import db

from crawler import crawl_site, check_broken_links
from pages_modules.analyzer import audit_page, calculate_seo_score, generate_recommendations
from utils import save_to_csv, color_severity, priority_label

# ── Inline design helpers (no external theme.py needed) ──────────────────────
def page_header(icon, title, subtitle):
    st.markdown(f'''<div style="margin-bottom:24px;padding-bottom:20px;border-bottom:1px solid #E1E4E8;">
    <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:26px;font-weight:800;color:#0D1117;letter-spacing:-.03em;line-height:1.25;margin:0 0 6px 0;">{icon} {title}</div>
    <p style="color:#57606A;font-size:14px;font-weight:400;margin:0;line-height:1.5;">{subtitle}</p>
</div>''', unsafe_allow_html=True)

def show():
    # ── Header ─────────────────────────────────────────────────────────────────
    page_header("🕷️", "Site Audit", "Scan your website for technical SEO issues, accessibility faults, and ranking opportunities")

    # ── Explainer Banner ───────────────────────────────────────────────────────
    st.markdown("""
    <div style="background:#EDE9FE;border:1px solid #C4B5FD;
                border-left:4px solid #7C3AED;
                border-radius:0 12px 12px 0;padding:16px 20px;margin-bottom:24px;">
        <div style="font-weight:700;color:#4C1D95;margin-bottom:6px;font-size:14px;">
            💡 Crawler SEO Audit Engine
        </div>
        <div style="font-size:13px;color:#24292F;line-height:1.7;">
            Enter a domain to perform a <strong>Breadth-First Search (BFS) crawl</strong> of your internal pages. 
            RankPilot analyzes on-page factors like <strong>H1 counts, missing titles, meta descriptions, word counts, and indexing tags</strong>, 
            producing a prioritized task feed to boost organic performance.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Input Card ─────────────────────────────────────────────────────────────
    with st.form("site_audit_form", clear_on_submit=False):
        col1, col2 = st.columns([3, 1])
        with col1:
            your_url = st.text_input("🌐 Enter Website URL to Crawl", value=st.session_state.get("audit_url", st.session_state.get("kw_url", "")), placeholder="https://example.com")
        with col2:
            max_pages = st.slider("🕷️ Max Pages", min_value=5, max_value=50, value=15, step=5)
        btn = st.form_submit_button("🚀 Start SEO Site Audit", use_container_width=True)

    # Trigger logic
    auto_trigger = (your_url and (your_url != st.session_state.get("last_analyzed_audit_url") or max_pages != st.session_state.get("last_analyzed_audit_max")))

    # ── Show previously saved audit ─────────────────────────────────────────
    if your_url and not btn and not auto_trigger:
        try:
            _prev_audit = db.load_audit(your_url if your_url.startswith("http") else "https://"+your_url)
            if _prev_audit:
                st.info(f"📂 Saved audit found — Score: **{_prev_audit.get('health_score','?')}/100** · "
                        f"{_prev_audit.get('total_issues','?')} issues · "
                        f"Last run: {str(_prev_audit.get('run_at',''))[:10]}. "
                        f"Click **Start SEO Site Audit** to refresh.")
        except Exception:
            pass

    if (btn or auto_trigger) and your_url:
        st.session_state.last_analyzed_audit_url = your_url
        st.session_state.last_analyzed_audit_max = max_pages
        st.session_state.audit_url = your_url
        st.session_state.kw_url = your_url

        if not your_url.startswith("http"):
            your_url = "https://" + your_url

        progress_bar = st.progress(0, text="Starting crawl...")

        def crawl_progress(current, total, url):
            progress_bar.progress(min(current / total, 1.0), text=f"Crawling ({current}/{total}): {url}")

        with st.spinner("BFS crawler is scanning your website structure..."):
            crawled_metas = crawl_site(your_url, max_pages=max_pages, progress_cb=crawl_progress)

        progress_bar.empty()

        if not crawled_metas:
            st.error("❌ Could not fetch or crawl the site. Check the URL or domain configuration.")
            return

        # Audit each crawled page
        all_issues = []
        crawled_pages_data = []

        for meta in crawled_metas:
            issues = audit_page(meta)
            all_issues.extend(issues)
            
            # Count severity for this specific page
            page_errs = sum(1 for i in issues if i["severity"] == "error")
            page_warns = sum(1 for i in issues if i["severity"] == "warning")
            
            crawled_pages_data.append({
                "URL": meta.get("url", ""),
                "Title": meta.get("title", "Missing"),
                "Word Count": meta.get("word_count", 0),
                "Status": meta.get("status_code", 0),
                "Errors": page_errs,
                "Warnings": page_warns
            })

        # Calculate overall score based on all issues aggregated
        health = calculate_seo_score(all_issues)
        
        # Save results in session state
        st.session_state["audit_issues"] = all_issues
        st.session_state["audit_score"]  = health["score"]
        st.session_state["audit_url"]    = your_url
        # ── Auto-save to DB ───────────────────────────────────────────────────
        try:
            _audit_norm = your_url if your_url.startswith("http") else "https://"+your_url
            _summary = {
                "health_score":  health["score"],
                "total_issues":  len(all_issues),
                "critical":      health["errors"],
                "warnings":      health["warnings"],
                "passed":        health["passes"],
                "infos":         health["infos"],
                "pages_audited": len(crawled_metas),
            }
            db.save_audit(_audit_norm, _summary, all_issues)
        except Exception:
            pass

        st.session_state["audit_results"] = {
            "url": your_url,
            "score": health["score"],
            "grade": health["grade"],
            "label": health["label"],
            "color": health["color"],
            "errors": health["errors"],
            "warnings": health["warnings"],
            "passes": health["passes"],
            "infos": health["infos"],
            "pages_audited": len(crawled_metas),
            "issues": all_issues,
            "crawled_pages": crawled_pages_data,
            "crawled_metas": crawled_metas
        }

    # ── Render Persisted Results ────────────────────────────────────────────────
    if "audit_results" in st.session_state:
        res = st.session_state["audit_results"]
        
        st.success(f"✅ Audit complete: scanned **{res['pages_audited']}** pages from `{res['url']}`")

        # ── KPI Dashboard Columns ──────────────────────────────────────────────
        ov_health, ov_err, ov_warn, ov_pass, ov_info = st.columns(5)
        
        with ov_health:
            st.markdown(f"""
            <div style="background:#fff;border:1.5px solid #E1E4E8;
                        border-left:4px solid {res['color']};
                        border-radius:12px;padding:18px 14px;text-align:center;
                        box-shadow:0 1px 4px rgba(13,17,23,0.05);">
                <div style="font-size:10px;font-weight:700;color:#8C959F;
                            text-transform:uppercase;letter-spacing:0.1em;
                            margin-bottom:8px;">Health Score</div>
                <div style="font-size:26px;font-weight:800;color:{res['color']};
                            line-height:1;margin-bottom:6px;
                            font-family:'Plus Jakarta Sans',sans-serif;">
                    {res['score']}%
                </div>
                <div style="display:inline-block;font-size:11px;font-weight:600;
                            color:#fff;background:{res['color']};
                            padding:2px 8px;border-radius:20px;">
                    Grade {res['grade']}
                </div>
            </div>""", unsafe_allow_html=True)
            
        with ov_err:
            st.markdown(f"""
            <div style="background:#FFEBE9;border:1.5px solid #FFCECB;
                        border-left:4px solid #CF222E;
                        border-radius:12px;padding:18px 14px;text-align:center;">
                <div style="font-size:10px;font-weight:700;color:#CF222E;
                            text-transform:uppercase;letter-spacing:0.1em;
                            margin-bottom:8px;">Critical Errors</div>
                <div style="font-size:26px;font-weight:800;color:#CF222E;
                            line-height:1;margin-bottom:6px;
                            font-family:'Plus Jakarta Sans',sans-serif;">
                    {res['errors']}
                </div>
                <div style="font-size:11px;color:#82071E;">Action Required</div>
            </div>""", unsafe_allow_html=True)

        with ov_warn:
            st.markdown(f"""
            <div style="background:#FFF8C5;border:1.5px solid #FAE17D;
                        border-left:4px solid #9A6700;
                        border-radius:12px;padding:18px 14px;text-align:center;">
                <div style="font-size:10px;font-weight:700;color:#9A6700;
                            text-transform:uppercase;letter-spacing:0.1em;
                            margin-bottom:8px;">Warnings</div>
                <div style="font-size:26px;font-weight:800;color:#9A6700;
                            line-height:1;margin-bottom:6px;
                            font-family:'Plus Jakarta Sans',sans-serif;">
                    {res['warnings']}
                </div>
                <div style="font-size:11px;color:#4B2900;">Optimizations</div>
            </div>""", unsafe_allow_html=True)

        with ov_pass:
            st.markdown(f"""
            <div style="background:#DAFBE1;border:1.5px solid #ACEEBB;
                        border-left:4px solid #1A7F37;
                        border-radius:12px;padding:18px 14px;text-align:center;">
                <div style="font-size:10px;font-weight:700;color:#1A7F37;
                            text-transform:uppercase;letter-spacing:0.1em;
                            margin-bottom:8px;">Signals Passed</div>
                <div style="font-size:26px;font-weight:800;color:#1A7F37;
                            line-height:1;margin-bottom:6px;
                            font-family:'Plus Jakarta Sans',sans-serif;">
                    {res['passes']}
                </div>
                <div style="font-size:11px;color:#1A4731;">Good SEO Setup</div>
            </div>""", unsafe_allow_html=True)

        with ov_info:
            st.markdown(f"""
            <div style="background:#EDE9FE;border:1.5px solid #C4B5FD;
                        border-left:4px solid #7C3AED;
                        border-radius:12px;padding:18px 14px;text-align:center;">
                <div style="font-size:10px;font-weight:700;color:#7C3AED;
                            text-transform:uppercase;letter-spacing:0.1em;
                            margin-bottom:8px;">Suggested</div>
                <div style="font-size:26px;font-weight:800;color:#7C3AED;
                            line-height:1;margin-bottom:6px;
                            font-family:'Plus Jakarta Sans',sans-serif;">
                    {res['infos']}
                </div>
                <div style="font-size:11px;color:#4C1D95;">Best Practices</div>
            </div>""", unsafe_allow_html=True)

        st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

        # ── Tabs Breakdown ─────────────────────────────────────────────────────
        tab1, tab2, tab3, tab4 = st.tabs([
            "📋 Task Recommendations",
            "📊 Issues by Category",
            "📄 Crawled Pages Index",
            "🔗 Link Audit"
        ])

        # Tab 1: Action Recommendations
        with tab1:
            recs = generate_recommendations(res["issues"])
            if not recs:
                st.info("🎉 Excellent! No issues to fix on your site. All signals passed!")
            else:
                st.markdown("""
                <div style="font-size:13.5px;color:#57606A;margin-bottom:12px;">
                    Prioritized action items to optimize search visibility:
                </div>""", unsafe_allow_html=True)
                
                for idx, rec in enumerate(recs):
                    priority = rec["priority"]
                    category = rec["category"]
                    msg      = rec["message"]
                    
                    if "Critical" in priority:
                        clr, bg, bdr = "#CF222E", "#FFEBE9", "#FFCECB"
                    elif "Important" in priority:
                        clr, bg, bdr = "#9A6700", "#FFF8C5", "#FAE17D"
                    else:
                        clr, bg, bdr = "#7C3AED", "#EDE9FE", "#C4B5FD"
                        
                    st.markdown(f"""
                    <div style="display:flex;align-items:flex-start;gap:14px;
                                margin-bottom:8px;padding:12px 16px;
                                background:{bg};border:1.5px solid {bdr};
                                border-left:4px solid {clr};
                                border-radius:0 8px 8px 0;">
                        <div style="color:{clr};font-weight:800;
                                    font-size:13.5px;margin-top:1px;min-width:32px;">{priority.split()[0]}</div>
                        <div>
                            <span style="font-size:11px;font-weight:700;color:{clr};
                                         text-transform:uppercase;letter-spacing:0.08em;">{category}</span>
                            <div style="color:#0D1117;font-size:13.5px;font-weight:600;margin-top:4px;">
                                {msg}
                            </div>
                        </div>
                    </div>""", unsafe_allow_html=True)

        # Tab 2: Category Breakdown
        with tab2:
            issue_cats = [i["category"] for i in res["issues"] if i["severity"] != "pass"]
            if not issue_cats:
                st.info("No issues detected.")
            else:
                cat_counts = pd.Series(issue_cats).value_counts().reset_index()
                cat_counts.columns = ["Category", "Issues"]
                
                fig = px.bar(
                    cat_counts, x="Issues", y="Category",
                    orientation="h",
                    color="Issues",
                    color_continuous_scale=["#C4B5FD", "#7C3AED", "#4C1D95"],
                    title="Outstanding Issues by Category"
                )
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="#ffffff",
                    font_color="#24292F",
                    title_font_color="#0D1117",
                    title_font_size=14,
                    title_font_family="Plus Jakarta Sans",
                    yaxis=dict(autorange="reversed",
                               tickfont=dict(size=12, color="#57606A")),
                    xaxis=dict(gridcolor="#F6F8FA",
                               tickfont=dict(size=12, color="#57606A")),
                    margin=dict(t=40, b=0, l=0, r=0),
                    coloraxis_showscale=False
                )
                st.plotly_chart(fig, use_container_width=True)

        # Tab 3: Crawled Pages Index
        with tab3:
            df_pages = pd.DataFrame(res["crawled_pages"])
            
            def highlight_issues(row):
                style = [""] * len(row)
                if row["Errors"] > 0:
                    style[row.index.get_loc("Errors")] = "background:#FFEBE9;color:#CF222E;font-weight:700"
                if row["Warnings"] > 0:
                    style[row.index.get_loc("Warnings")] = "background:#FFF8C5;color:#9A6700;font-weight:600"
                return style
                
            st.dataframe(
                df_pages.style.apply(highlight_issues, axis=1),
                use_container_width=True, hide_index=True
            )
            
            col_csv, col_save = st.columns(2)
            with col_csv:
                st.download_button(
                    "⬇️ Export Crawl Index CSV",
                    df_pages.to_csv(index=False).encode(),
                    "site_audit_pages.csv", "text/csv",
                    use_container_width=True
                )
            with col_save:
                if st.button("💾 Save Crawl Index to data/", key="save_audit_pages", use_container_width=True):
                    save_to_csv(df_pages, "data/site_audit_pages.csv")
                    st.success("Crawl Index saved successfully!")

        # Tab 4: Link Audit
        with tab4:
            # Extract links from page metas
            all_links = set()
            for meta in res["crawled_metas"]:
                for link in meta.get("links", []):
                    # Resolve relative links
                    if link.startswith("/"):
                        parsed_base = urlparse(res["url"])
                        link = f"{parsed_base.scheme}://{parsed_base.netloc}{link}"
                    if link.startswith("http"):
                        all_links.add(link)
            
            list_links = list(all_links)[:40] # cap for responsiveness
            
            st.markdown(f"""
            <div style="font-size:13.5px;color:#57606A;margin-bottom:12px;line-height:1.6;">
                Discovered <strong>{len(all_links)}</strong> unique links during crawling. 
                Trigger the link health checker to test the first <strong>40 links</strong> for broken HTTP status codes.
            </div>""", unsafe_allow_html=True)
            
            run_link_audit = st.button("🔍 Run Link Health Check", use_container_width=True)
            
            if run_link_audit and list_links:
                with st.spinner("Checking response status codes for extracted URLs..."):
                    broken_results = check_broken_links(list_links, limit=40)
                
                df_broken = pd.DataFrame(broken_results)
                
                # Render summary
                n_broken = sum(1 for r in broken_results if r["broken"])
                if n_broken > 0:
                    st.warning(f"⚠️ Found **{n_broken}** broken links!")
                else:
                    st.success("🎉 All checked links returned successful response statuses!")
                
                def style_broken(val):
                    if val is True:
                        return "background:#FFEBE9;color:#CF222E;font-weight:700"
                    elif val is False:
                        return "background:#DAFBE1;color:#1A7F37"
                    return ""
                    
                st.dataframe(
                    df_broken.style.map(style_broken, subset=["broken"]),
                    use_container_width=True, hide_index=True
                )
                
                st.download_button(
                    "⬇️ Export Link Audit CSV",
                    df_broken.to_csv(index=False).encode(),
                    "link_audit_report.csv", "text/csv",
                    use_container_width=True
                )
            elif run_link_audit and not list_links:
                st.info("No links to check.")
                
        # ── Score Trend Chart ─────────────────────────────────────────────────
        try:
            import plotly.graph_objects as _go
            _audit_norm = res.get("url", "")
            _trend = db.get_audit_history(_audit_norm)
            if len(_trend) > 1:
                st.markdown("""<div style="font-size:12px;font-weight:700;color:#8C959F;
text-transform:uppercase;letter-spacing:.12em;margin:28px 0 10px;">
📈 Site Health Score Trend</div>""", unsafe_allow_html=True)
                _fig_t = _go.Figure(_go.Scatter(
                    x=_trend["run_at"], y=_trend["health_score"],
                    mode="lines+markers",
                    line=dict(color="#7C3AED", width=2.5),
                    marker=dict(size=8, color="#7C3AED"),
                    hovertemplate="<b>%{x}</b><br>Score: %{y}/100<extra></extra>",
                ))
                _fig_t.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#ffffff",
                    yaxis=dict(range=[0,100], title="Health Score",
                               gridcolor="#F6F8FA", tickfont=dict(color="#57606A")),
                    xaxis=dict(tickfont=dict(color="#57606A")),
                    margin=dict(l=0,r=0,t=10,b=0), height=200,
                )
                st.plotly_chart(_fig_t, use_container_width=True)
        except Exception:
            pass

    elif not btn:
        st.info("Enter your website URL above and click start to run the SEO crawler.")