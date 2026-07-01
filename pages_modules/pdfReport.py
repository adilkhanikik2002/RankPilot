import streamlit as st
import pandas as pd
from collections import Counter
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import db
from utils import export_pdf_report

def show():
    # ── Header ─────────────────────────────────────────────────────────────────
    st.markdown("""
    <div style="margin-bottom:28px;">
        <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:32px;
                    font-weight:800;color:#0D1117;letter-spacing:-0.03em;line-height:1.2;">
            📄 PDF Report
        </div>
        <div style="color:#57606A;font-size:15px;margin-top:6px;line-height:1.5;">
            Export your full SEO analysis as a professional branded PDF
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Session Data Check ─────────────────────────────────────────────────────
    has_kw    = "kw_tokens"    in st.session_state
    has_audit = "audit_issues" in st.session_state
    has_rank  = "rank_df"      in st.session_state
    has_gap   = "gap_df"       in st.session_state
    has_bl    = "bl_internal"  in st.session_state

    any_data  = any([has_kw, has_audit, has_rank, has_gap, has_bl])

    # ── Sections Status ────────────────────────────────────────────────────────
    st.markdown("""
    <div style="font-size:12px;font-weight:700;color:#8C959F;
                text-transform:uppercase;letter-spacing:0.12em;
                margin-bottom:16px;">📋 &nbsp;Available Report Sections</div>
    """, unsafe_allow_html=True)

    sections_status = [
        ("🔍 Keyword Research",     has_kw,    "Keyword Research",     "kw_url"),
        ("📈 Content Gap Analysis", has_gap,   "Content Gap Analysis", None),
        ("🕷️ Site Audit",           has_audit, "Site Audit",           "audit_url"),
        ("📍 Rank Tracker",         has_rank,  "Rank Tracker",         "rank_url"),
        ("🔗 Backlink Analysis",    has_bl,    "Backlink Analysis",    "bl_url"),
    ]

    col_a, col_b = st.columns(2)
    for i, (name, available, page, url_key) in enumerate(sections_status):
        col = col_a if i % 2 == 0 else col_b
        with col:
            if available:
                url_val = st.session_state.get(url_key, "") if url_key else ""
                url_str = f'<div style="font-size:12px;color:#57606A;margin-top:3px;">{url_val[:40]}{"…" if len(url_val)>40 else ""}</div>' if url_val else ""
                st.markdown(f"""
                <div style="background:#DAFBE1;border:1.5px solid #ACEEBB;
                            border-radius:10px;padding:14px 16px;
                            margin-bottom:10px;
                            display:flex;align-items:center;gap:12px;">
                    <div style="font-size:22px;">✅</div>
                    <div>
                        <div style="font-weight:600;color:#1A7F37;font-size:14px;">{name}</div>
                        <div style="font-size:12px;color:#57606A;margin-top:2px;">Ready for export</div>
                        {url_str}
                    </div>
                </div>""", unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style="background:#F6F8FA;border:1.5px solid #E1E4E8;
                            border-radius:10px;padding:14px 16px;
                            margin-bottom:10px;
                            display:flex;align-items:center;gap:12px;">
                    <div style="font-size:22px;">⚪</div>
                    <div>
                        <div style="font-weight:600;color:#8C959F;font-size:14px;">{name}</div>
                        <div style="font-size:12px;color:#8C959F;margin-top:2px;">
                            Run the tool first to include this section
                        </div>
                    </div>
                </div>""", unsafe_allow_html=True)

    # ── No Data State ──────────────────────────────────────────────────────────
    if not any_data:
        st.markdown("""
        <div style="background:#DDF4FF;border:1.5px solid #B6E3FF;
                    border-left:4px solid #1A73E8;
                    border-radius:0 14px 14px 0;padding:32px;
                    text-align:center;margin-top:16px;">
            <div style="font-size:40px;margin-bottom:12px;">📊</div>
            <div style="color:#0A3069;font-weight:700;
                        font-size:17px;margin-bottom:8px;">No Data Yet</div>
            <div style="color:#24292F;font-size:14px;max-width:420px;
                        margin:0 auto;line-height:1.75;">
                Run at least one tool —
                <strong>Keyword Research</strong>,
                <strong>Site Audit</strong>,
                <strong>Rank Tracker</strong> etc. —
                then come back here to generate your PDF report.
            </div>
        </div>""", unsafe_allow_html=True)
        return

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # ── Report Settings ────────────────────────────────────────────────────────
    st.markdown("""
    <div style="font-size:12px;font-weight:700;color:#8C959F;
                text-transform:uppercase;letter-spacing:0.12em;
                margin:20px 0 14px;">⚙️ &nbsp;Report Settings</div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div style="background:#ffffff;border:1.5px solid #E1E4E8;
                border-radius:12px;padding:24px;margin-bottom:24px;
                box-shadow:0 1px 4px rgba(13,17,23,0.05);">
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([3, 2])
    with col1:
        report_title = st.text_input(
            "Report Title",
            value="RankPilot SEO Report",
            placeholder="e.g. SEO Audit Report — yourwebsite.com — June 2026",
        )
        notes = st.text_area(
            "Additional Notes (optional)",
            placeholder="e.g. Client: XYZ Company · Analyst: John Doe · Date: June 2026 · Scope: Full SEO Audit",
            height=80,
        )
    with col2:
        st.markdown("""
        <div style="font-size:12px;font-weight:700;color:#8C959F;
                    text-transform:uppercase;letter-spacing:0.1em;
                    margin-bottom:12px;">Include Sections</div>
        """, unsafe_allow_html=True)
        include_kw    = st.checkbox("🔍 Keyword Research",  value=has_kw,    disabled=not has_kw)
        include_gap   = st.checkbox("📈 Content Gap",        value=has_gap,   disabled=not has_gap)
        include_audit = st.checkbox("🕷️ Site Audit",         value=has_audit, disabled=not has_audit)
        include_rank  = st.checkbox("📍 Rank Tracker",       value=has_rank,  disabled=not has_rank)
        include_bl    = st.checkbox("🔗 Backlink Analysis",  value=has_bl,    disabled=not has_bl)

    st.markdown("</div>", unsafe_allow_html=True)

    # ── Generate Button ────────────────────────────────────────────────────────
    btn = st.button("🚀 Generate PDF Report", use_container_width=True)

    if btn:
        sections = {}

        kw_url      = st.session_state.get("kw_url", "")
        audit_url   = st.session_state.get("audit_url", "")
        rank_url    = st.session_state.get("rank_url", "")
        primary_url = audit_url or kw_url or rank_url or "N/A"

        sections["📋 Report Info"] = (
            f"Title: {report_title}\n"
            f"Primary URL: {primary_url}\n"
            f"Generated by: RankPilot SEO Intelligence Platform\n"
            f"Final Year Project 2026"
        )

        if notes.strip():
            sections["📝 Notes"] = notes.strip()

        if has_kw and include_kw:
            tokens = st.session_state["kw_tokens"]
            top_kw = Counter(tokens).most_common(30)
            df_kw  = pd.DataFrame(top_kw, columns=["Keyword", "Frequency"])
            df_kw["Density %"] = (
                df_kw["Frequency"] / max(len(tokens), 1) * 100
            ).round(2)
            sections["📊 Keyword Summary"] = (
                f"URL: {st.session_state.get('kw_url','N/A')} | "
                f"Total Tokens: {len(tokens):,} | "
                f"Unique Keywords: {len(set(tokens)):,}"
            )
            sections["🔍 Top Keywords"] = df_kw

        if has_gap and include_gap:
            sections["📈 Content Gap Analysis"] = st.session_state["gap_df"].head(30)

        if has_audit and include_audit:
            issues    = st.session_state["audit_issues"]
            score     = st.session_state.get("audit_score", "N/A")
            audit_url = st.session_state.get("audit_url", "N/A")
            errors    = sum(1 for i in issues if i["severity"] == "error")
            warnings  = sum(1 for i in issues if i["severity"] == "warning")
            passes    = sum(1 for i in issues if i["severity"] == "pass")
            sections["🕷️ Site Audit Summary"] = (
                f"URL: {audit_url} | SEO Score: {score}/100 | "
                f"Errors: {errors} | Warnings: {warnings} | Passed: {passes}"
            )
            sections["🕷️ Site Audit Issues"] = pd.DataFrame(issues)[["severity", "category", "message", "fix"]]

        if has_rank and include_rank:
            rank_df  = st.session_state["rank_df"]
            rank_url = st.session_state.get("rank_url", "N/A")
            sections["📍 Rank Tracker Summary"] = (
                f"URL: {rank_url} | Keywords Tracked: {len(rank_df)}"
            )
            sections["📍 Rank Tracker Results"] = rank_df

        if has_bl and include_bl:
            internal = st.session_state.get("bl_internal", [])
            external = st.session_state.get("bl_external", [])
            sections["🔗 Backlink Summary"] = (
                f"URL: {st.session_state.get('bl_url','N/A')} | "
                f"Internal Links: {len(internal)} | External Links: {len(external)}"
            )
            if external:
                from urllib.parse import urlparse
                from pages_modules.analyzer import domain_authority_score, spam_score
                rows = []
                for lnk in external[:20]:
                    domain = urlparse(lnk).netloc
                    rows.append({
                        "Domain":   domain,
                        "DA Score": domain_authority_score(domain),
                        "Spam %":   spam_score(domain),
                    })
                sections["🔗 Top External Domains"] = pd.DataFrame(rows)

        # ── Build PDF ──────────────────────────────────────────────────────────
        with st.spinner("Building your PDF report…"):
            os.makedirs("data", exist_ok=True)
            path = export_pdf_report(sections, "data/rankpilot_report.pdf")

        if path and os.path.exists(path):
            with open(path, "rb") as f:
                pdf_bytes = f.read()

            st.success("✅ PDF generated successfully!")
            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

            st.download_button(
                label="⬇️  Download PDF Report",
                data=pdf_bytes,
                file_name="rankpilot_report.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

            # ── Log report to DB ───────────────────────────────────────────────
            try:
                _modules_used = [k for k,v in {
                    "keywords":   has_kw and include_kw,
                    "content_gap":has_gap and include_gap,
                    "audit":      has_audit and include_audit,
                    "rank_tracker":has_rank and include_rank,
                    "backlinks":  has_bl and include_bl,
                }.items() if v]
                db.log_pdf_report(
                    url=primary_url,
                    report_type="full",
                    file_path=path,
                    file_size=os.path.getsize(path) if os.path.exists(path) else 0,
                    modules=_modules_used,
                )
            except Exception:
                pass

            # ── Report History ────────────────────────────────────────────────
            try:
                _rpt_hist = db.get_report_history(primary_url)
                if not _rpt_hist.empty and len(_rpt_hist) > 1:
                    st.markdown("""<div style="font-size:12px;font-weight:700;color:#8C959F;
text-transform:uppercase;letter-spacing:.12em;margin:24px 0 10px;">
📅 Report Generation History</div>""", unsafe_allow_html=True)
                    st.dataframe(_rpt_hist, use_container_width=True, hide_index=True)
            except Exception:
                pass

            # ── Preview Summary ────────────────────────────────────────────────
            st.markdown("""
            <div style="font-size:12px;font-weight:700;color:#8C959F;
                        text-transform:uppercase;letter-spacing:0.12em;
                        margin:24px 0 14px;">📋 &nbsp;Report Preview Summary</div>
            """, unsafe_allow_html=True)

            for sec_title, content in sections.items():
                rows_count = len(content) if isinstance(content, pd.DataFrame) else "–"
                icon = "📊" if isinstance(content, pd.DataFrame) else "📝"
                st.markdown(f"""
                <div style="display:flex;align-items:center;gap:12px;
                            padding:11px 16px;margin-bottom:6px;
                            background:#F6F8FA;border:1px solid #E1E4E8;
                            border-radius:8px;">
                    <span style="font-size:16px;">{icon}</span>
                    <div style="font-size:14px;color:#0D1117;font-weight:600;">
                        {sec_title}
                    </div>
                    <div style="margin-left:auto;font-size:12px;color:#57606A;">
                        {f"{rows_count} rows" if isinstance(content, pd.DataFrame) else "text section"}
                    </div>
                </div>""", unsafe_allow_html=True)

        else:
            st.error("❌ PDF generation failed. Make sure `reportlab` is installed.")
            st.code("pip install reportlab", language="bash")

            # ── CSV Fallback ───────────────────────────────────────────────────
            st.markdown("""
            <div style="font-size:12px;font-weight:700;color:#8C959F;
                        text-transform:uppercase;letter-spacing:0.12em;
                        margin:24px 0 14px;">📋 &nbsp;CSV Fallback Export</div>
            """, unsafe_allow_html=True)

            dl_cols = st.columns(3)
            idx = 0
            if has_kw and include_kw:
                tokens = st.session_state["kw_tokens"]
                df_kw  = pd.DataFrame(
                    Counter(tokens).most_common(50), columns=["Keyword", "Freq"]
                )
                with dl_cols[idx % 3]:
                    st.download_button(
                        "⬇️ Keywords CSV",
                        df_kw.to_csv(index=False).encode(),
                        "keywords.csv", "text/csv",
                        use_container_width=True,
                    )
                idx += 1

            if has_gap and include_gap:
                with dl_cols[idx % 3]:
                    st.download_button(
                        "⬇️ Content Gap CSV",
                        st.session_state["gap_df"].to_csv(index=False).encode(),
                        "content_gap.csv", "text/csv",
                        use_container_width=True,
                    )
                idx += 1

            if has_audit and include_audit:
                df_iss = pd.DataFrame(st.session_state["audit_issues"])
                with dl_cols[idx % 3]:
                    st.download_button(
                        "⬇️ Audit Issues CSV",
                        df_iss.to_csv(index=False).encode(),
                        "audit_issues.csv", "text/csv",
                        use_container_width=True,
                    )
                idx += 1

            if has_rank and include_rank:
                with dl_cols[idx % 3]:
                    st.download_button(
                        "⬇️ Rank Tracker CSV",
                        st.session_state["rank_df"].to_csv(index=False).encode(),
                        "rank_tracker.csv", "text/csv",
                        use_container_width=True,
                    )
                idx += 1