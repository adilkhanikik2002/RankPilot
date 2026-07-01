import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from crawler import fetch_text
from processor import process_text
from pages_modules.analyzer import estimate_rank
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import db

# ══════════════════════════════════════════════════════════════════════════════
#  AUTO KEYWORD EXTRACTOR  — pulls top keywords directly from the crawled page
#  so the user never has to guess what to type
# ══════════════════════════════════════════════════════════════════════════════

def _auto_extract_keywords(tokens: list, top_n: int = 15) -> list:
    """
    Extract the most meaningful single and two-word phrases from page tokens.
    Filters out stopwords and very short words.
    Returns a ranked list of up to top_n keyword strings.
    """
    import collections, re

    STOPWORDS = {
        "the","a","an","and","or","but","in","on","at","to","for","of","with",
        "by","from","is","was","are","were","be","been","being","have","has",
        "had","do","does","did","will","would","could","should","may","might",
        "shall","can","that","this","these","those","it","its","we","our","you",
        "your","they","their","he","she","his","her","not","as","if","so","than",
        "then","when","where","which","who","how","what","all","each","both",
        "more","also","just","about","up","out","into","over","after","only",
        "page","click","read","home","here","there","www","http","https","com",
        "get","use","new","one","two","like","ve","re","ll","us","my","me","i",
    }

    clean = [t for t in tokens
             if isinstance(t, str)
             and len(t) > 2
             and t.isalpha()
             and t.lower() not in STOPWORDS]

    # Single-word frequency
    single_freq = collections.Counter(clean)

    # Bigrams from clean tokens
    bigrams = []
    for i in range(len(clean) - 1):
        bigrams.append(clean[i].lower() + " " + clean[i+1].lower())
    bigram_freq = collections.Counter(bigrams)

    # Score: bigrams need freq >= 2, singles need freq >= 2
    candidates = {}
    for kw, freq in bigram_freq.items():
        if freq >= 2:
            candidates[kw] = freq * 1.8   # boost bigrams (more specific)
    for kw, freq in single_freq.items():
        kw_l = kw.lower()
        if freq >= 2 and kw_l not in candidates:
            candidates[kw_l] = freq

    # Sort by score descending, return top_n
    ranked = sorted(candidates, key=lambda k: candidates[k], reverse=True)
    return ranked[:top_n]



# ══════════════════════════════════════════════════════════════════════════════
#  INTELLIGENCE LAYER  —  enriches raw estimate_rank output with plain signals
# ══════════════════════════════════════════════════════════════════════════════

def _position_score(pos: str) -> int:
    """Numeric sort key for position label."""
    return {"Top 3": 1, "Top 10": 2, "Top 30": 3, "Not Ranking": 4}.get(pos, 5)

def _health_grade(pos: str, density: float) -> tuple:
    """Return (grade_letter, grade_label, color, bg, border)."""
    if pos == "Top 3" and density >= 1.0:
        return "A+", "Excellent",   "#1A7F37", "#DAFBE1", "#ACEEBB"
    if pos == "Top 3":
        return "A",  "Very Good",   "#1A7F37", "#DAFBE1", "#ACEEBB"
    if pos == "Top 10":
        return "B",  "Good",        "#7C3AED", "#F5F3FF", "#DDD6FE"
    if pos == "Top 30":
        return "C",  "Needs Work",  "#9A6700", "#FFF8C5", "#FAE17D"
    return     "D",  "Poor",        "#CF222E", "#FFEBE9", "#FFCECB"

def _plain_tip(kw: str, pos: str, density: float) -> str:
    """One plain-English sentence telling the user exactly what to do."""
    if pos == "Not Ranking":
        return (f"Your page barely mentions \"{kw}\". Add it to your page title, "
                f"first paragraph, and at least 2–3 headings.")
    if pos == "Top 30":
        return (f"\"{kw}\" appears on your page but not enough. "
                f"Add it to a subheading and repeat it naturally 2–3 more times.")
    if pos == "Top 10":
        return (f"\"{kw}\" has solid coverage. Focus on getting other websites "
                f"to link to this page to push it into the top 3.")
    if density > 3.0:
        return (f"\"{kw}\" is mentioned too many times ({density:.1f}%). "
                f"Reduce to 1–2% to avoid Google penalising you for over-optimisation.")
    return (f"\"{kw}\" is well optimised. Keep the page fresh by updating it "
            f"every 3–6 months and monitor its position.")

def _what_it_means(pos: str) -> str:
    """Plain explanation of what the position label means for a non-expert."""
    return {
        "Top 3":       "Your page likely appears in the first 3 Google results for this keyword — maximum visibility.",
        "Top 10":      "Your page likely appears on Google's first page — good, but room to reach the top 3.",
        "Top 30":      "Your page probably appears on page 2 or 3 of Google — most people never scroll this far.",
        "Not Ranking": "Your page is unlikely to appear for this keyword at all — content needs improvement.",
    }.get(pos, "")

def _effort_label(pos: str) -> tuple:
    """(effort_text, effort_color) to display next to the tip."""
    return {
        "Not Ranking": ("High effort needed",   "#CF222E"),
        "Top 30":      ("Medium effort needed", "#9A6700"),
        "Top 10":      ("Low effort needed",    "#7C3AED"),
        "Top 3":       ("Just maintain",        "#1A7F37"),
    }.get(pos, ("—", "#8C959F"))

def _density_label(density: float) -> tuple:
    """(label, color) for density reading."""
    if density == 0:      return "Not mentioned",  "#CF222E"
    if density < 0.5:     return "Too low",        "#9A6700"
    if density <= 2.0:    return "Ideal range",    "#1A7F37"
    if density <= 3.0:    return "Slightly high",  "#9A6700"
    return                       "Too high — reduce", "#CF222E"

def _overall_health(df: pd.DataFrame) -> tuple:
    """Compute 0–100 overall site health score for this keyword set."""
    if df.empty: return 0, "No Data", "#8C959F", "#F6F8FA", "#E1E4E8"
    score_map = {"Top 3": 100, "Top 10": 70, "Top 30": 35, "Not Ranking": 0}
    avg = df["Estimated Position"].map(score_map).mean()
    score = int(avg)
    if score >= 70: return score, "Good",       "#1A7F37", "#DAFBE1", "#ACEEBB"
    if score >= 40: return score, "Needs Work", "#9A6700", "#FFF8C5", "#FAE17D"
    return              score, "Poor",       "#CF222E", "#FFEBE9", "#FFCECB"


# ══════════════════════════════════════════════════════════════════════════════
#  CSS
# ══════════════════════════════════════════════════════════════════════════════

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800;900&display=swap');

.sec-label{font-size:11px;font-weight:700;color:#8C959F;text-transform:uppercase;
           letter-spacing:.14em;margin:28px 0 14px;display:block;}

/* rank card */
.rank-card{background:#fff;border:1.5px solid #E1E4E8;border-radius:14px;
           padding:18px 20px;margin-bottom:12px;transition:all .2s;
           box-shadow:0 1px 4px rgba(13,17,23,.05);}
.rank-card:hover{box-shadow:0 6px 20px rgba(13,17,23,.08);}
.rank-card-kw{font-size:16px;font-weight:800;color:#0D1117;margin-bottom:8px;
              font-family:'Plus Jakarta Sans',sans-serif;}
.rank-card-meaning{font-size:13px;color:#475569;line-height:1.65;
                   background:#F8FAFC;border-radius:8px;padding:10px 14px;margin-bottom:10px;}
.rank-card-tip{font-size:13.5px;color:#1E40AF;font-weight:500;
               background:#EFF6FF;border-radius:8px;padding:10px 14px;}

/* grade badge */
.grade-badge{display:inline-flex;align-items:center;justify-content:center;
             width:44px;height:44px;border-radius:50%;font-size:16px;
             font-weight:900;color:#fff;flex-shrink:0;font-family:'Plus Jakarta Sans',sans-serif;}

/* density bar */
.density-track{height:8px;background:#E1E4E8;border-radius:99px;overflow:hidden;flex:1;}
.density-fill{height:100%;border-radius:99px;}

/* mini kpi */
.mini-kpi{background:#fff;border:1.5px solid #E1E4E8;border-radius:12px;
          padding:16px 18px;box-shadow:0 1px 4px rgba(13,17,23,.05);}
.mini-kpi-val{font-size:30px;font-weight:900;font-family:'Plus Jakarta Sans',sans-serif;
              letter-spacing:-.03em;line-height:1.1;}
.mini-kpi-lbl{font-size:11px;font-weight:700;color:#57606A;text-transform:uppercase;
              letter-spacing:.1em;margin-top:3px;}
.mini-kpi-sub{font-size:12px;color:#8C959F;margin-top:4px;line-height:1.5;}

/* position pill */
.pos-pill{display:inline-block;padding:4px 12px;border-radius:999px;
          font-size:12px;font-weight:700;}

/* health ring */
.health-num{font-size:48px;font-weight:900;font-family:'Plus Jakarta Sans',sans-serif;line-height:1;}
</style>
"""


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════════════

def show():
    st.markdown(_CSS, unsafe_allow_html=True)

    # ── Page Header ────────────────────────────────────────────────────────────
    st.markdown("""
<div style="margin-bottom:28px;padding-bottom:20px;border-bottom:1px solid #E1E4E8;">
  <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:30px;
              font-weight:800;color:#0D1117;letter-spacing:-.03em;">
    📍 Rank Tracker
  </div>
  <div style="color:#57606A;font-size:15px;margin-top:6px;line-height:1.6;max-width:680px;">
    Check how well your page is optimised for any keyword —
    get a clear position estimate, health grade, and a plain-English fix for every keyword.
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Plain-English explainer ────────────────────────────────────────────────
    st.markdown("""
<div style="background:linear-gradient(135deg,#F5F3FF,#EFF6FF);
            border:1px solid #DDD6FE;border-left:4px solid #7C3AED;
            border-radius:0 14px 14px 0;padding:18px 22px;margin-bottom:24px;">
  <div style="font-weight:800;color:#5B21B6;margin-bottom:12px;font-size:14.5px;">
    🤔 What does Rank Tracker do?
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;">
    <div style="background:rgba(255,255,255,0.7);border-radius:10px;padding:12px 14px;">
      <div style="font-size:12px;font-weight:700;color:#0D1117;margin-bottom:5px;">🕷️ Step 1 — Crawl</div>
      <div style="font-size:12.5px;color:#475569;line-height:1.6;">
        RankPilot reads every word on your page using our crawler.
      </div>
    </div>
    <div style="background:rgba(255,255,255,0.7);border-radius:10px;padding:12px 14px;">
      <div style="font-size:12px;font-weight:700;color:#0D1117;margin-bottom:5px;">🔬 Step 2 — Measure</div>
      <div style="font-size:12.5px;color:#475569;line-height:1.6;">
        It counts how often each keyword appears and calculates the density percentage.
      </div>
    </div>
    <div style="background:rgba(255,255,255,0.7);border-radius:10px;padding:12px 14px;">
      <div style="font-size:12px;font-weight:700;color:#0D1117;margin-bottom:5px;">🎯 Step 3 — Score</div>
      <div style="font-size:12.5px;color:#475569;line-height:1.6;">
        Each keyword gets a position estimate and an exact fix so you know what to improve.
      </div>
    </div>
  </div>
  <div style="margin-top:12px;font-size:12.5px;color:#6D28D9;line-height:1.6;">
    <strong>Note:</strong> Position estimates are based on on-page keyword density — a strong
    signal of how well your content targets each keyword. The ideal density is
    <strong>1–2%</strong> per keyword.
  </div>
</div>
""", unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    #  STEP 1 — Enter URL and auto-extract keywords from the page
    #  The user never has to guess what keywords to enter
    # ══════════════════════════════════════════════════════════════════════════

    st.markdown("""
<div style="font-size:13.5px;color:#57606A;margin-bottom:8px;line-height:1.6;">
  👇 <strong>Step 1:</strong> Enter your page URL and click
  <strong>"Extract Keywords From My Page"</strong> —
  RankPilot will read your page and automatically find the keywords it already targets.
  You can then confirm or edit them before running the full analysis.
</div>
""", unsafe_allow_html=True)

    # ── URL input + extract button (outside main form so it can trigger a rerun) ──
    url_input = st.text_input(
        "🌐 Your Page URL",
        value=st.session_state.get("rank_url", st.session_state.get("kw_url", "")),
        placeholder="https://yoursite.com/your-page",
        help="The specific page you want to check — paste the full URL including https://",
        key="rt_url_input",
    )

    # ── Inline CSS to prevent black hover on this button ──────────────────────
    st.markdown("""
<style>
button[data-testid="stBaseButton-secondary"]:hover,
div[data-testid="stButton"] button:hover {
    background: #6D28D9 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
</style>
""", unsafe_allow_html=True)

    extract_btn = st.button(
        "Extract Keywords From My Page",
        use_container_width=True,
        key="rt_extract_btn",
        help="Click to let RankPilot crawl your page and suggest the keywords it already uses",
    )

    # ── Auto-extract on button click ────────────────────────────────────────────
    if extract_btn and url_input:
        raw_url = url_input.strip()
        if not raw_url.startswith("http"):
            raw_url = "https://" + raw_url

        with st.spinner("🕷️ Reading your page and finding its keywords…"):
            _cr = db.get_cached_crawl(raw_url)
            if _cr:
                _text = _cr
            else:
                _text = fetch_text(raw_url)
                if _text:
                    db.cache_crawl(raw_url, _text)
            _tokens = process_text(_text)

        if not _tokens:
            st.error("❌ Could not read that page. Check the URL and try again.")
        else:
            extracted = _auto_extract_keywords(_tokens, top_n=15)
            st.session_state["rt_extracted_kws"] = extracted
            st.session_state["rt_tokens_preview"] = _tokens
            st.session_state["rt_url_confirmed"]  = raw_url
            st.session_state["rank_url"]           = raw_url
            st.session_state["kw_url"]             = raw_url

    elif extract_btn and not url_input:
        st.warning("⚠️ Please enter a page URL first.")

    # ── Step 2 — Show extracted keywords for review ─────────────────────────────
    if "rt_extracted_kws" in st.session_state and st.session_state["rt_extracted_kws"]:
        extracted_kws = st.session_state["rt_extracted_kws"]

        st.markdown(f"""
<div style="background:#DAFBE1;border:1px solid #ACEEBB;border-left:4px solid #1A7F37;
            border-radius:0 12px 12px 0;padding:14px 20px;margin:16px 0 8px;">
  <div style="font-size:14px;font-weight:700;color:#1A7F37;margin-bottom:4px;">
    ✅ Found {len(extracted_kws)} keywords your page already uses!
  </div>
  <div style="font-size:13px;color:#374151;line-height:1.65;">
    These are the topics your page talks about most.
    <strong>Step 2:</strong> Review the list below — remove any that don't apply
    to your business, or add your own. Then click <strong>"Run Ranking Analysis"</strong>.
  </div>
</div>
""", unsafe_allow_html=True)

        # Show extracted keywords as removable chips + editable text area
        default_kw_text = "\n".join(extracted_kws)

        st.markdown("""
<div style="font-size:13px;font-weight:700;color:#0D1117;margin-bottom:6px;">
  ✏️ Edit keywords below — one per line.
  Remove ones that don't apply. Add your own at the bottom.
</div>
""", unsafe_allow_html=True)

        keywords_raw = st.text_area(
            "Keywords to analyse",
            value=st.session_state.get("track_kws", default_kw_text),
            height=220,
            label_visibility="collapsed",
            key="rt_kw_area",
            help="One keyword per line. These were automatically found on your page.",
        )

        st.markdown("""
<div style="font-size:12px;color:#8C959F;margin-top:4px;margin-bottom:16px;line-height:1.5;">
  💡 <strong>Tip:</strong> Keep 5–15 keywords for the clearest results.
  Focus on words that describe what your page is actually about.
</div>
""", unsafe_allow_html=True)

        run_btn = st.button(
            "📍 Run Ranking Analysis",
            use_container_width=True,
            key="rt_run_btn",
            type="primary",
        )

        if run_btn:
            confirmed_url = st.session_state.get("rt_url_confirmed", "")
            tokens        = st.session_state.get("rt_tokens_preview", [])

            if not confirmed_url or not tokens:
                st.error("❌ Please extract keywords first by clicking the button above.")
            else:
                kws = [k.strip().lower() for k in keywords_raw.split("\n") if k.strip()]
                if not kws:
                    st.warning("⚠️ Please keep at least one keyword in the list.")
                else:
                    st.session_state.track_kws         = keywords_raw
                    st.session_state.last_tracker_url  = confirmed_url
                    st.session_state.last_tracker_kws  = keywords_raw

                    results = [estimate_rank(kw, tokens) for kw in kws]
                    df_res  = pd.DataFrame(results)
                    df_res.columns = ["Keyword","Frequency","Density %","Estimated Position"]

                    df_res["Frequency"] = pd.to_numeric(df_res["Frequency"], errors="coerce").fillna(0).astype(int)
                    df_res["Density %"] = pd.to_numeric(df_res["Density %"], errors="coerce").fillna(0.0).round(2)
                    df_res["Sort Order"]= df_res["Estimated Position"].apply(_position_score)
                    df_res = df_res.sort_values("Sort Order").drop(columns="Sort Order").reset_index(drop=True)

                    st.session_state["rank_df"]     = df_res
                    st.session_state["rank_url"]    = confirmed_url
                    st.session_state["rank_tokens"] = len(tokens)
                    # ── Auto-save to DB ────────────────────────────────────
                    try:
                        _hs = _overall_health(df_res)[0]
                        db.save_rank_results(confirmed_url, df_res, _hs)
                    except Exception:
                        pass
                    st.rerun()

    elif "rt_extracted_kws" not in st.session_state:
        # No extraction done yet — show helper hint below URL box
        st.markdown("""
<div style="background:#F8FAFC;border:1.5px dashed #D0D7DE;border-radius:10px;
            padding:16px 20px;margin-top:8px;text-align:center;">
  <div style="font-size:14px;font-weight:700;color:#0D1117;margin-bottom:6px;">
    👆 Enter your URL above and click Extract
  </div>
  <div style="font-size:13px;color:#57606A;line-height:1.65;">
    RankPilot will read your page and automatically find every keyword it already targets —
    no guessing required. You just confirm the list and hit analyse.
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Load from DB if nothing in session ─────────────────────────────────
    if "rank_df" not in st.session_state and url_input.strip():
        try:
            _norm_url = url_input.strip() if url_input.strip().startswith("http") else "https://"+url_input.strip()
            _prev_rank = db.load_rank_results(_norm_url)
            if not _prev_rank.empty:
                st.session_state["rank_df"]     = _prev_rank
                st.session_state["rank_url"]    = _norm_url
                st.session_state["rank_tokens"] = int(_prev_rank["Frequency"].sum()) if "Frequency" in _prev_rank.columns else 0
                st.info("📂 Showing saved results. Extract keywords and run analysis to refresh.")
        except Exception:
            pass

    # ── No results yet — show empty state ────────────────────────────────────
    if "rank_df" not in st.session_state:
        st.markdown("""
<div style="background:#F8FAFC;border:2px dashed #D0D7DE;border-radius:16px;
            padding:52px 32px;text-align:center;margin-top:16px;">
  <div style="font-size:48px;margin-bottom:16px;">📍</div>
  <div style="font-size:20px;font-weight:800;color:#0D1117;margin-bottom:10px;
              font-family:'Plus Jakarta Sans',sans-serif;">
    Enter a URL and keywords above to start tracking
  </div>
  <div style="font-size:14px;color:#57606A;line-height:1.75;max-width:480px;margin:0 auto;">
    RankPilot will read your page, measure how well it covers each keyword,
    and tell you exactly what to fix — in plain English.
  </div>
</div>
""", unsafe_allow_html=True)
        return

    # ── Load persisted results ─────────────────────────────────────────────────
    df       = st.session_state["rank_df"]
    url      = st.session_state["rank_url"]
    n_tokens = st.session_state["rank_tokens"]

    top3  = df[df["Estimated Position"] == "Top 3"]
    top10 = df[df["Estimated Position"] == "Top 10"]
    top30 = df[df["Estimated Position"] == "Top 30"]
    none_ = df[df["Estimated Position"] == "Not Ranking"]

    overall_score, overall_label, o_clr, o_bg, o_border = _overall_health(df)

    st.success(f"✅ Tracked **{len(df)}** keywords on `{url}` · **{n_tokens:,}** words analysed")

    # ══════════════════════════════════════════════════════════════════════════
    #  BLOCK 1 — OVERALL HEALTH SCORE
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<span class="sec-label">📋 Your Page\'s Ranking Health Report</span>',
                unsafe_allow_html=True)

    import math
    ring_size = 150
    stroke    = 13
    r         = (ring_size - stroke) // 2
    circ      = 2 * math.pi * r
    dash      = circ * overall_score / 100

    h_left, h_right = st.columns([1, 2], gap="large")

    with h_left:
        st.markdown(f"""
<div style="background:{o_bg};border:1.5px solid {o_border};border-radius:16px;
            padding:24px 16px;text-align:center;">
  <svg width="{ring_size}" height="{ring_size}" style="transform:rotate(-90deg);">
    <circle cx="{ring_size//2}" cy="{ring_size//2}" r="{r}"
            fill="none" stroke="#E1E4E8" stroke-width="{stroke}"/>
    <circle cx="{ring_size//2}" cy="{ring_size//2}" r="{r}"
            fill="none" stroke="{o_clr}" stroke-width="{stroke}"
            stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="round"/>
  </svg>
  <div style="margin-top:-{ring_size//2 + 14}px;position:relative;">
    <div class="health-num" style="color:{o_clr};">{overall_score}</div>
    <div style="font-size:13px;font-weight:700;color:{o_clr};
                text-transform:uppercase;letter-spacing:.06em;">{overall_label}</div>
  </div>
  <div style="margin-top:{ring_size//2 + 14}px;font-size:12px;color:#57606A;
              margin-top:16px;line-height:1.6;">
    Overall Ranking Health<br>
    <strong style="color:#0D1117;">out of 100</strong>
  </div>
</div>
""", unsafe_allow_html=True)

    with h_right:
        if overall_score >= 70:
            explain = ("Your page is well optimised for most of the keywords you're tracking. "
                       "Focus on the remaining gaps below and build backlinks to push borderline "
                       "keywords from page 1 into the top 3.")
        elif overall_score >= 40:
            explain = ("Your page covers some keywords but misses others completely. "
                       "Google rewards pages that thoroughly address the topics they target. "
                       "Work through the fixes below — even fixing 2–3 keywords can "
                       "noticeably improve your traffic.")
        else:
            explain = ("Your page is not well optimised for most of these keywords. "
                       "This means people searching for these terms are unlikely to find you. "
                       "Start with the 'Fix First' keywords below — "
                       "small content changes can make a big difference quickly.")

        st.markdown(f"""
<div style="background:#fff;border:1.5px solid #E1E4E8;border-radius:14px;
            padding:22px 24px;box-shadow:0 1px 4px rgba(13,17,23,.05);">
  <div style="font-size:15px;font-weight:700;color:#0D1117;margin-bottom:10px;
              font-family:'Plus Jakarta Sans',sans-serif;">
    What this score means for your website
  </div>
  <div style="font-size:14px;color:#374151;line-height:1.75;margin-bottom:18px;">
    {explain}
  </div>
  <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;">
    <div style="text-align:center;background:#DAFBE1;border-radius:10px;padding:12px 6px;">
      <div style="font-size:24px;font-weight:900;color:#1A7F37;
                  font-family:'Plus Jakarta Sans',sans-serif;">{len(top3)}</div>
      <div style="font-size:10.5px;font-weight:700;color:#1A7F37;margin-top:2px;">🥇 Top 3</div>
      <div style="font-size:10px;color:#57606A;margin-top:2px;line-height:1.4;">Best visibility</div>
    </div>
    <div style="text-align:center;background:#F5F3FF;border-radius:10px;padding:12px 6px;">
      <div style="font-size:24px;font-weight:900;color:#7C3AED;
                  font-family:'Plus Jakarta Sans',sans-serif;">{len(top10)}</div>
      <div style="font-size:10.5px;font-weight:700;color:#7C3AED;margin-top:2px;">🥈 Top 10</div>
      <div style="font-size:10px;color:#57606A;margin-top:2px;line-height:1.4;">Page 1 likely</div>
    </div>
    <div style="text-align:center;background:#FFF8C5;border-radius:10px;padding:12px 6px;">
      <div style="font-size:24px;font-weight:900;color:#9A6700;
                  font-family:'Plus Jakarta Sans',sans-serif;">{len(top30)}</div>
      <div style="font-size:10.5px;font-weight:700;color:#9A6700;margin-top:2px;">🥉 Top 30</div>
      <div style="font-size:10px;color:#57606A;margin-top:2px;line-height:1.4;">Pages 2–3</div>
    </div>
    <div style="text-align:center;background:#FFEBE9;border-radius:10px;padding:12px 6px;">
      <div style="font-size:24px;font-weight:900;color:#CF222E;
                  font-family:'Plus Jakarta Sans',sans-serif;">{len(none_)}</div>
      <div style="font-size:10.5px;font-weight:700;color:#CF222E;margin-top:2px;">❌ Not Ranking</div>
      <div style="font-size:10px;color:#57606A;margin-top:2px;line-height:1.4;">Not visible</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    #  BLOCK 2 — KEYWORD CARDS  (one per keyword, plain English throughout)
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<span class="sec-label">🔍 Keyword-by-Keyword Analysis</span>',
                unsafe_allow_html=True)

    st.markdown("""
<div style="font-size:14px;color:#57606A;margin-bottom:16px;line-height:1.7;
            background:#F8FAFC;border:1px solid #E1E4E8;border-radius:10px;
            padding:12px 16px;">
  Every keyword your page should be ranking for is shown below.
  Each card explains <strong>where you currently stand</strong>,
  <strong>what it means</strong>, and <strong>exactly what to do</strong> to improve.
</div>
""", unsafe_allow_html=True)

    color_map = {
        "Top 3":       ("#1A7F37", "#DAFBE1", "#ACEEBB"),
        "Top 10":      ("#7C3AED", "#F5F3FF", "#DDD6FE"),
        "Top 30":      ("#9A6700", "#FFF8C5", "#FAE17D"),
        "Not Ranking": ("#CF222E", "#FFEBE9", "#FFCECB"),
    }
    pos_icons = {"Top 3": "🥇", "Top 10": "🥈", "Top 30": "🥉", "Not Ranking": "❌"}

    for _, row in df.iterrows():
        kw      = str(row["Keyword"])
        pos     = str(row["Estimated Position"])
        density = float(row["Density %"])
        freq    = int(row["Frequency"])
        clr, bg, border = color_map.get(pos, ("#2563EB", "#EFF6FF", "#BFDBFE"))
        grade, grade_label, g_clr, g_bg, g_border = _health_grade(pos, density)
        tip     = _plain_tip(kw, pos, density)
        meaning = _what_it_means(pos)
        effort, e_clr = _effort_label(pos)
        d_label, d_clr = _density_label(density)

        # Density bar fill % — cap at 100, ideal = 50% bar at 2%
        bar_pct = min(int((density / 4.0) * 100), 100)
        bar_clr = d_clr

        st.markdown(f"""
<div class="rank-card" style="border-left:4px solid {clr};">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
    <div style="display:flex;align-items:center;gap:12px;">
      <div class="grade-badge" style="background:{g_clr};">{grade}</div>
      <div>
        <div class="rank-card-kw" style="margin-bottom:2px;">"{kw}"</div>
        <div style="font-size:12px;color:#8C959F;font-weight:600;">
          {grade_label} · {effort}
        </div>
      </div>
    </div>
    <div style="text-align:right;">
      <div style="font-size:11px;color:#8C959F;font-weight:600;margin-bottom:3px;">
        ESTIMATED POSITION
      </div>
      <span class="pos-pill" style="background:{bg};color:{clr};border:1px solid {border};">
        {pos_icons.get(pos,"")} {pos}
      </span>
    </div>
  </div>
  <div class="rank-card-meaning">{meaning}</div>
  <div style="display:flex;align-items:center;gap:12px;margin-bottom:12px;">
    <div style="font-size:12px;font-weight:700;color:#57606A;
                white-space:nowrap;min-width:110px;">Keyword Density</div>
    <div class="density-track">
      <div class="density-fill" style="width:{bar_pct}%;background:{bar_clr};"></div>
    </div>
    <div style="font-size:12.5px;font-weight:700;color:{d_clr};
                white-space:nowrap;min-width:90px;text-align:right;">
      {density:.2f}% — {d_label}
    </div>
  </div>
  <div style="display:flex;gap:20px;margin-bottom:12px;font-size:12.5px;color:#57606A;">
    <span>Found <strong style="color:#0D1117;">{freq} time{"s" if freq!=1 else ""}</strong> on page</span>
    <span>Ideal range: <strong style="color:#1A7F37;">1.0% – 2.0%</strong></span>
    <span>Your page: <strong style="color:#0D1117;">{n_tokens:,} words total</strong></span>
  </div>
  <div class="rank-card-tip">
    <strong style="color:#1E40AF;">✅ What to do:</strong> {tip}
  </div>

</div>
""", unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    #  BLOCK 3 — CHARTS
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<span class="sec-label">📊 Visual Breakdown</span>', unsafe_allow_html=True)

    chart_col_l, chart_col_r = st.columns([1, 2])

    with chart_col_l:
        st.markdown("""
<div style="font-size:13px;color:#57606A;margin-bottom:10px;line-height:1.6;">
  How your keywords are distributed across ranking positions.
  <strong>More green = better.</strong>
</div>
""", unsafe_allow_html=True)
        pos_counts = df["Estimated Position"].value_counts()
        chart_colors = [color_map.get(l, ("#8C959F","",""))[0] for l in pos_counts.index]
        fig_pie = go.Figure(go.Pie(
            labels=pos_counts.index.tolist(),
            values=pos_counts.values.tolist(),
            hole=0.58,
            marker=dict(colors=chart_colors, line=dict(color="#fff", width=2)),
            textfont=dict(color="#0D1117", size=12),
            hovertemplate="<b>%{label}</b><br>%{value} keyword(s) — %{percent}<extra></extra>",
        ))
        fig_pie.update_layout(
            title=dict(text="Position Distribution",
                       font=dict(color="#0D1117", size=13, family="Plus Jakarta Sans")),
            paper_bgcolor="rgba(0,0,0,0)", height=260,
            legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#57606A", size=12)),
            margin=dict(t=40, b=10, l=0, r=0),
            annotations=[dict(text=f"<b>{len(df)}</b><br>keywords",
                              x=0.5, y=0.5, font_size=13, showarrow=False,
                              font_color="#57606A")]
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with chart_col_r:
        st.markdown("""
<div style="font-size:13px;color:#57606A;margin-bottom:10px;line-height:1.6;">
  Keyword density for each tracked keyword. The <span style="color:#1A7F37;font-weight:700;">
  green zone (1–2%)</span> is ideal. Below it = too little. Above it = over-optimised.
</div>
""", unsafe_allow_html=True)

        df_sorted = df.sort_values("Density %", ascending=False)
        bar_colors = [color_map.get(p, ("#8C959F","",""))[0]
                      for p in df_sorted["Estimated Position"]]

        fig_bar = go.Figure()
        # Ideal zone shading
        fig_bar.add_hrect(y0=1.0, y1=2.0, fillcolor="#DAFBE1",
                          opacity=0.3, layer="below", line_width=0,
                          annotation_text="Ideal 1–2%",
                          annotation_position="top right",
                          annotation_font_color="#1A7F37",
                          annotation_font_size=11)
        fig_bar.add_trace(go.Bar(
            x=df_sorted["Keyword"], y=df_sorted["Density %"],
            marker_color=bar_colors,
            text=[f"{d:.2f}%" for d in df_sorted["Density %"]],
            textposition="outside",
            textfont=dict(size=11, color="#57606A"),
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Density: %{y:.2f}%<br>"
                "Position: %{customdata}<extra></extra>"
            ),
            customdata=df_sorted["Estimated Position"],
        ))
        fig_bar.update_layout(
            title=dict(text="Keyword Density per Keyword",
                       font=dict(color="#0D1117", size=13, family="Plus Jakarta Sans")),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#ffffff",
            font_color="#24292F", height=260,
            xaxis=dict(tickangle=-35, gridcolor="#F6F8FA",
                       tickfont=dict(size=11, color="#57606A"), linecolor="#E1E4E8"),
            yaxis=dict(gridcolor="#F6F8FA", tickfont=dict(size=11, color="#57606A"),
                       linecolor="#E1E4E8", title="Density %"),
            margin=dict(l=0, r=0, t=44, b=70), showlegend=False,
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # ══════════════════════════════════════════════════════════════════════════
    #  BLOCK 4 — PRIORITY FIX LIST  (what to do, in what order)
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<span class="sec-label">🎯 Your Fix List — In Order of Priority</span>',
                unsafe_allow_html=True)

    st.markdown("""
<div style="font-size:14px;color:#57606A;margin-bottom:16px;line-height:1.7;
            background:#F8FAFC;border:1px solid #E1E4E8;border-radius:10px;padding:12px 16px;">
  Work through this list <strong>from top to bottom</strong>.
  Fixing items at the top gives you the fastest improvement in Google rankings.
</div>
""", unsafe_allow_html=True)

    # Order: Not Ranking first (biggest gain), then Top 30, Top 10, Top 3
    priority_groups = [
        (none_,  "🔴 Fix These First — Not Ranking At All",
         "#CF222E", "#FFEBE9", "#FFCECB",
         "These keywords are barely on your page. Adding them properly is the fastest way to start ranking."),
        (top30,  "🟡 Fix These Next — Ranking But Too Low",
         "#9A6700", "#FFF8C5", "#FAE17D",
         "You mention these keywords but not enough. Small additions can jump you from page 3 to page 1."),
        (top10,  "🔵 Strengthen These — Almost There",
         "#7C3AED", "#F5F3FF", "#DDD6FE",
         "Good coverage already. Focus on quality backlinks and page speed to reach the top 3."),
        (top3,   "✅ Maintain These — Already Ranking Well",
         "#1A7F37", "#DAFBE1", "#ACEEBB",
         "These are working well. Keep the content fresh and monitor them monthly."),
    ]

    for group_df, group_title, clr, bg, border, group_tip in priority_groups:
        if group_df.empty:
            continue
        st.markdown(f"""
<div style="background:{bg};border:1.5px solid {border};border-top:3px solid {clr};
            border-radius:12px;padding:16px 20px;margin-bottom:8px;">
  <div style="font-size:14px;font-weight:700;color:{clr};margin-bottom:4px;">{group_title}</div>
  <div style="font-size:13px;color:#57606A;margin-bottom:14px;">{group_tip}</div>
""", unsafe_allow_html=True)

        for i, (_, row) in enumerate(group_df.iterrows(), 1):
            kw      = str(row["Keyword"])
            pos     = str(row["Estimated Position"])
            density = float(row["Density %"])
            freq    = int(row["Frequency"])
            tip     = _plain_tip(kw, pos, density)
            effort, e_clr = _effort_label(pos)

            st.markdown(f"""
<div style="display:flex;align-items:flex-start;gap:14px;
            padding:14px 16px;background:#fff;border:1px solid {border};
            border-radius:10px;margin-bottom:8px;">
  <div style="width:28px;height:28px;border-radius:50%;background:{clr};
              color:#fff;font-size:12px;font-weight:800;
              display:flex;align-items:center;justify-content:center;
              flex-shrink:0;margin-top:2px;">{i}</div>
  <div style="flex:1;">
    <div style="font-size:14.5px;font-weight:700;color:#0D1117;margin-bottom:4px;
                font-family:'Plus Jakarta Sans',sans-serif;">"{kw}"</div>
    <div style="display:flex;flex-wrap:wrap;gap:10px;margin-bottom:8px;font-size:12px;color:#57606A;">
      <span>Found <strong style="color:#0D1117;">{freq}×</strong> on page</span>
      <span>Density: <strong style="color:#0D1117;">{density:.2f}%</strong></span>
      <span style="color:{e_clr};font-weight:700;">{effort}</span>
    </div>
    <div style="font-size:13.5px;color:#374151;background:#F8FAFC;
                border-radius:8px;padding:10px 14px;line-height:1.65;">
      <strong style="color:#2563EB;">What to do:</strong> {tip}
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    #  BLOCK 5 — FULL TABLE + EXPORT
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<span class="sec-label">📋 Full Results Table</span>', unsafe_allow_html=True)

    # Add plain-English columns for the table
    df_display = df.copy()
    df_display["Density Reading"]   = df_display["Density %"].apply(lambda d: _density_label(d)[0])
    df_display["Grade"]             = df_display.apply(
        lambda r: _health_grade(r["Estimated Position"], r["Density %"])[0], axis=1)
    df_display["What To Do"]        = df_display.apply(
        lambda r: _plain_tip(r["Keyword"], r["Estimated Position"], r["Density %"]), axis=1)

    show_cols = ["Keyword", "Grade", "Estimated Position",
                 "Density %", "Density Reading", "Frequency", "What To Do"]

    def style_table(row):
        styles = [""] * len(row)
        idx = list(row.index)
        pos = row.get("Estimated Position", "")
        clr_map = {
            "Top 3":       "background:#DAFBE1;color:#1A7F37;font-weight:700",
            "Top 10":      "background:#F5F3FF;color:#7C3AED;font-weight:700",
            "Top 30":      "background:#FFF8C5;color:#9A6700;font-weight:700",
            "Not Ranking": "background:#FFEBE9;color:#CF222E;font-weight:700",
        }
        if "Estimated Position" in idx:
            styles[idx.index("Estimated Position")] = clr_map.get(pos, "")
        if "Grade" in idx:
            grade = row.get("Grade", "")
            g_styles = {"A+":"background:#DAFBE1;color:#1A7F37;font-weight:800",
                        "A": "background:#DAFBE1;color:#1A7F37;font-weight:800",
                        "B": "background:#F5F3FF;color:#7C3AED;font-weight:800",
                        "C": "background:#FFF8C5;color:#9A6700;font-weight:800",
                        "D": "background:#FFEBE9;color:#CF222E;font-weight:800"}
            styles[idx.index("Grade")] = g_styles.get(grade, "")
        return styles

    st.dataframe(
        df_display[show_cols].style.apply(style_table, axis=1),
        use_container_width=True, hide_index=True,
    )

    col_dl, col_tip = st.columns([1, 2])
    with col_dl:
        st.download_button(
            "⬇️ Download Full Report (CSV)",
            df_display[show_cols].to_csv(index=False).encode(),
            "rank_tracker_report.csv", "text/csv",
            use_container_width=True,
        )
    with col_tip:
        st.markdown("""
<div style="background:#FFF8C5;border:1px solid #FAE17D;border-left:4px solid #9A6700;
            border-radius:0 10px 10px 0;padding:12px 16px;font-size:13px;color:#4B2900;
            line-height:1.65;">
  💡 <strong>The golden rule:</strong>
  Aim for <strong>1–2% keyword density</strong> per keyword.
  Below 1% and Google may not associate your page with that topic.
  Above 3% and Google may penalise you for keyword stuffing.
  <strong>Natural, helpful writing always wins.</strong>
</div>
""", unsafe_allow_html=True)


    # ── Rank Tracking History ────────────────────────────────────────────────
    try:
        _rh_url = st.session_state.get("rank_url", "")
        if _rh_url:
            _rh = db.get_rank_history(_rh_url)
            if len(_rh) > 1:
                st.markdown("""<div style="font-size:12px;font-weight:700;color:#8C959F;
text-transform:uppercase;letter-spacing:.12em;margin:28px 0 10px;">
📅 Rank Tracking History</div>
<div style="font-size:13px;color:#57606A;margin-bottom:10px;line-height:1.6;">
All past tracking runs for this page — auto-saved every time you run an analysis.
Use this to see how keyword positions improve over time.</div>""",
                    unsafe_allow_html=True)
                _rh.columns = [c.replace("_"," ").title() for c in _rh.columns]
                st.dataframe(_rh, use_container_width=True, hide_index=True)
    except Exception:
        pass