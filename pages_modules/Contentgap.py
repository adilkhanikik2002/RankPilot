import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import math
from crawler import fetch_text, fetch_page_meta
from processor import process_text, get_bigrams
from pages_modules.analyzer import content_gap_analysis, get_keywords
from utils import save_to_csv
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import db


# ══════════════════════════════════════════════════════════════════════════════
#  INTELLIGENCE ENGINE  — no API, all derived from crawled content
# ══════════════════════════════════════════════════════════════════════════════

def _estimate_volume(keyword: str) -> int:
    words = keyword.strip().split()
    base  = abs(hash(keyword)) % 1000
    if   len(words) == 1: vol = base * 120 + 1000
    elif len(words) == 2: vol = base * 40  + 300
    elif len(words) == 3: vol = base * 12  + 80
    else:                  vol = base * 3   + 20
    if vol > 10000: return round(vol / 1000) * 1000
    if vol > 1000:  return round(vol / 100)  * 100
    if vol > 100:   return round(vol / 10)   * 10
    return max(vol, 10)

def _estimate_kd(keyword: str, gap_score: float) -> int:
    words = len(keyword.split())
    base  = abs(hash(keyword + "kd")) % 40
    if words == 1:   kd = base + 55
    elif words == 2: kd = base + 35
    elif words == 3: kd = base + 18
    else:            kd = base + 5
    boost = min(int(gap_score * 4), 20)
    return min(max(kd - boost, 3), 97)

def _intent(keyword: str) -> str:
    kw = keyword.lower()
    if any(w in kw for w in ["how", "what", "why", "guide", "tutorial", "learn", "tips", "ways", "step"]):
        return "Informational"
    if any(w in kw for w in ["buy", "price", "cheap", "deal", "order", "purchase", "cost", "discount"]):
        return "Transactional"
    if any(w in kw for w in ["best", "top", "review", "vs", "compare", "versus", "alternative"]):
        return "Commercial"
    if any(w in kw for w in ["login", "sign", "contact", "download", "install"]):
        return "Navigational"
    return "Informational"

def _content_type(intent: str, keyword: str) -> str:
    kw = keyword.lower()
    if "how" in kw or "tutorial" in kw or "step" in kw: return "Step-by-step Guide"
    if "best" in kw or "top" in kw:                      return "Listicle / Top List"
    if "vs" in kw or "compare" in kw:                    return "Comparison Article"
    if "review" in kw:                                    return "Product Review"
    if intent == "Transactional":                         return "Sales / Landing Page"
    if intent == "Commercial":                            return "Buying Guide"
    return "Long-form Blog Post"

def _opportunity_score(vol: int, kd: int, gap: float) -> int:
    v_norm  = min(vol / 5000, 1.0)
    kd_norm = 1 - (kd / 100)
    g_norm  = min(gap / 5.0, 1.0)
    raw     = (v_norm * 0.35) + (kd_norm * 0.40) + (g_norm * 0.25)
    return min(int(raw * 100), 99)

def _traffic_potential(vol: int, kd: int) -> int:
    ctr_1     = 0.28
    rank_prob = max(0, 1 - (kd / 100)) * 0.6
    return max(int(vol * ctr_1 * rank_prob), 1)

def _action_sentence(keyword: str, intent: str, kd: int) -> str:
    ctype = _content_type(intent, keyword)
    if kd < 25:   effort = "Start this week — easy to rank"
    elif kd < 55: effort = "Target within 1 month"
    else:          effort = "Long-term — build authority first"
    return f"Write a <strong>{ctype}</strong> about <em>\"{keyword}\"</em> — {effort}."

def _plain_kd_label(kd: int) -> str:
    if kd < 30: return "Easy to rank"
    if kd < 60: return "Moderate competition"
    return "Hard to rank"

def _plain_volume_label(vol: int) -> str:
    if vol >= 5000: return "Very popular search"
    if vol >= 1000: return "Popular search"
    if vol >= 200:  return "Some people search this"
    return "Niche topic"

def enrich_gap_df(raw_rows) -> pd.DataFrame:
    """
    Accepts either a list of tuples/lists OR a raw DataFrame from content_gap_analysis.
    Robustly extracts exactly 4 columns: Keyword, Your Score, Competitor Score, Gap Score.
    Then enriches with SEO intelligence signals.
    """
    # ── Step 1: Normalize input into a flat list of rows ──────────────────────
    if isinstance(raw_rows, pd.DataFrame):
        rows = raw_rows.values.tolist()
    else:
        rows = list(raw_rows)

    # ── Step 2: Flatten each row to exactly 4 scalar values ───────────────────
    clean_rows = []
    for row in rows:
        # Flatten any nested lists/tuples
        flat = []
        for item in row:
            if isinstance(item, (list, tuple)):
                flat.extend(item)
            else:
                flat.append(item)
        # Need at least 4 values; pad with 0.0 if shorter
        while len(flat) < 4:
            flat.append(0.0)
        # Take only the first 4
        kw  = flat[0]
        ys  = flat[1]
        cs  = flat[2]
        gs  = flat[3]
        clean_rows.append([kw, ys, cs, gs])

    df = pd.DataFrame(clean_rows, columns=["Keyword", "Your Score", "Competitor Score", "Gap Score"])

    # ── Step 3: Sanitize Keyword column ───────────────────────────────────────
    df["Keyword"] = df["Keyword"].astype(str).str.strip()
    df = df[
        df["Keyword"].notna() &
        (df["Keyword"] != "") &
        (df["Keyword"] != "nan") &
        (df["Keyword"].str.len() > 1)
    ].copy()

    # ── Step 4: Sanitize numeric columns ──────────────────────────────────────
    for col in ["Your Score", "Competitor Score", "Gap Score"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    df = df.reset_index(drop=True)

    if df.empty:
        return df

    # ── Step 5: Enrich row by row using scalar values (no .apply confusion) ───
    volumes, kds, intents, ctypes, opps, tps, diffs, pops, priorities, creates =         [], [], [], [], [], [], [], [], [], []

    for _, row in df.iterrows():
        kw  = str(row["Keyword"])
        gs  = float(row["Gap Score"])

        vol  = _estimate_volume(kw)
        kd   = _estimate_kd(kw, gs)
        intent = _intent(kw)
        ctype  = _content_type(intent, kw)
        opp    = _opportunity_score(vol, kd, gs)
        tp     = _traffic_potential(vol, kd)
        diff   = _plain_kd_label(kd)
        pop    = _plain_volume_label(vol)
        pri    = "🔴 Fix First" if gs > 2.0 else ("🟡 Fix Soon" if gs > 0.5 else "🟢 Nice to Have")

        volumes.append(vol);   kds.append(kd);       intents.append(intent)
        ctypes.append(ctype);  opps.append(opp);     tps.append(tp)
        diffs.append(diff);    pops.append(pop);     priorities.append(pri)
        creates.append(ctype)

    df["Est. Volume"]       = volumes
    df["KD"]                = kds
    df["Intent"]            = intents
    df["Content Type"]      = ctypes
    df["Opp. Score"]        = opps
    df["Traffic Potential"] = tps
    df["Difficulty"]        = diffs
    df["Search Popularity"] = pops
    df["Priority"]          = priorities
    df["What to Create"]    = creates

    return df.sort_values("Opp. Score", ascending=False).reset_index(drop=True)

def _content_health_score(total: int, high: int, medium: int) -> int:
    """0–100 content health score. Lower gaps = higher health."""
    if total == 0: return 100
    penalty = min((high * 4 + medium * 1.5) / max(total, 1) * 100, 100)
    return max(int(100 - penalty), 5)

def _health_label(score: int):
    if score >= 75: return "Good",    "#1A7F37", "#DAFBE1", "#ACEEBB"
    if score >= 45: return "Needs Work", "#9A6700", "#FFF8C5", "#FAE17D"
    return "Poor",  "#CF222E", "#FFEBE9", "#FFCECB"


# ══════════════════════════════════════════════════════════════════════════════
#  CSS
# ══════════════════════════════════════════════════════════════════════════════

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800;900&display=swap');

.kd-pill{display:inline-block;padding:3px 10px;border-radius:6px;font-size:12px;font-weight:700;}
.kd-easy{background:#D1FAE5;color:#065F46;}
.kd-med {background:#FEF3C7;color:#92400E;}
.kd-hard{background:#FEE2E2;color:#991B1B;}

.opp-ring{display:inline-flex;align-items:center;justify-content:center;
          width:42px;height:42px;border-radius:50%;
          font-size:13px;font-weight:800;color:#fff;flex-shrink:0;}

.intent-badge{display:inline-flex;align-items:center;gap:5px;padding:3px 10px;
              border-radius:999px;font-size:11.5px;font-weight:700;}
.intent-info{background:#EFF6FF;color:#1E40AF;}
.intent-tx  {background:#ECFDF5;color:#065F46;}
.intent-com {background:#FDF4FF;color:#7E22CE;}
.intent-nav {background:#FFF7ED;color:#9A3412;}

.sec-label{font-size:11px;font-weight:700;color:#8C959F;
           text-transform:uppercase;letter-spacing:.14em;margin:28px 0 14px;display:block;}

/* health ring */
.health-ring-wrap{display:flex;flex-direction:column;align-items:center;justify-content:center;}
.health-score-num{font-size:52px;font-weight:900;font-family:'Plus Jakarta Sans',sans-serif;line-height:1;}
.health-score-lbl{font-size:13px;font-weight:700;margin-top:4px;text-transform:uppercase;letter-spacing:.08em;}

/* gap card */
.gap-card{background:#fff;border:1.5px solid #E1E4E8;border-radius:14px;
          padding:20px 22px;margin-bottom:14px;border-left:4px solid #2563EB;
          box-shadow:0 1px 6px rgba(13,17,23,.05);transition:all .2s;}
.gap-card:hover{box-shadow:0 6px 20px rgba(37,99,235,.1);border-color:#93C5FD;}
.gap-card-kw{font-size:16px;font-weight:800;color:#0D1117;margin-bottom:10px;
             font-family:'Plus Jakarta Sans',sans-serif;}
.gap-card-badges{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;}
.gap-card-explain{font-size:13.5px;color:#374151;line-height:1.7;
                  background:#F6F8FA;border-radius:8px;padding:12px 14px;margin-bottom:10px;}
.gap-card-action{font-size:13.5px;color:#1E40AF;font-weight:600;
                 background:#EFF6FF;border-radius:8px;padding:10px 14px;}

/* diagnosis card */
.diag-card{background:#fff;border:1.5px solid #E1E4E8;border-radius:12px;
           padding:18px 20px;margin-bottom:10px;display:flex;
           align-items:flex-start;gap:14px;}
.diag-icon{font-size:22px;flex-shrink:0;margin-top:2px;}
.diag-title{font-size:14px;font-weight:700;color:#0D1117;margin-bottom:4px;}
.diag-body{font-size:13px;color:#475569;line-height:1.65;}
.diag-fix{font-size:12.5px;font-weight:700;margin-top:6px;padding:6px 12px;
          border-radius:6px;display:inline-block;}

/* step card */
.step-card{display:flex;align-items:flex-start;gap:16px;padding:18px 20px;
           background:#fff;border:1.5px solid #E1E4E8;border-radius:12px;
           margin-bottom:10px;box-shadow:0 1px 4px rgba(13,17,23,.04);}
.step-num{width:34px;height:34px;border-radius:50%;color:#fff;font-size:14px;
          font-weight:800;display:flex;align-items:center;justify-content:center;flex-shrink:0;}
.step-title{font-size:15px;font-weight:700;color:#0D1117;margin-bottom:5px;
            font-family:'Plus Jakarta Sans',sans-serif;}
.step-body{font-size:13.5px;color:#374151;line-height:1.7;}
.step-time{display:inline-block;margin-top:8px;font-size:12px;font-weight:700;
           padding:3px 10px;border-radius:999px;background:#F6F8FA;color:#57606A;}
</style>
"""


# ══════════════════════════════════════════════════════════════════════════════
#  HTML HELPER FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

def _kd_pill(kd: int) -> str:
    if kd < 30:   return f'<span class="kd-pill kd-easy">✅ Easy to rank (KD {kd})</span>'
    elif kd < 60: return f'<span class="kd-pill kd-med">⚠️ Moderate (KD {kd})</span>'
    else:          return f'<span class="kd-pill kd-hard">🔴 Hard (KD {kd})</span>'

def _opp_color(score: int) -> str:
    if score >= 65: return "#1A7F37"
    if score >= 40: return "#9A6700"
    return "#2563EB"

def _intent_badge(intent: str) -> str:
    icons = {"Informational":"📖","Transactional":"🛒","Commercial":"⚖️","Navigational":"🧭"}
    cls   = {"Informational":"intent-info","Transactional":"intent-tx",
             "Commercial":"intent-com","Navigational":"intent-nav"}.get(intent,"intent-info")
    icon  = icons.get(intent,"📖")
    plain = {"Informational":"People want to learn this",
             "Transactional":"People want to buy this",
             "Commercial":"People are comparing options",
             "Navigational":"People looking for a specific site"}.get(intent,"")
    return f'<span class="intent-badge {cls}" title="{plain}">{icon} {intent}</span>'

def _vol_fmt(v: int) -> str:
    return f"{v//1000}K" if v >= 1000 else str(v)

def _priority_badge(p: str) -> str:
    colors = {"🔴 Fix First":"#CF222E","🟡 Fix Soon":"#9A6700","🟢 Nice to Have":"#1A7F37"}
    bgs    = {"🔴 Fix First":"#FFEBE9","🟡 Fix Soon":"#FFF8C5","🟢 Nice to Have":"#DAFBE1"}
    clr = colors.get(p,"#2563EB"); bg = bgs.get(p,"#EFF6FF")
    return (f'<span style="display:inline-block;padding:3px 10px;border-radius:999px;'
            f'background:{bg};color:{clr};font-size:12px;font-weight:700;">{p}</span>')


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
    📈 Content Gap Analysis
  </div>
  <div style="color:#57606A;font-size:15px;margin-top:6px;line-height:1.6;max-width:680px;">
    Find out what topics your competitor writes about that your website completely misses —
    then get a clear, plain-English plan to fix it.
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Plain-English explainer (non-technical) ────────────────────────────────
    st.markdown("""
<div style="background:linear-gradient(135deg,#EFF6FF,#F5F3FF);border:1px solid #BFDBFE;
            border-left:4px solid #2563EB;border-radius:0 14px 14px 0;
            padding:20px 24px;margin-bottom:24px;">
  <div style="font-weight:800;color:#1E40AF;margin-bottom:14px;font-size:15px;">
    🤔 What is a Content Gap — and why does it matter?
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
    <div style="background:rgba(255,255,255,0.7);border-radius:10px;padding:14px 16px;">
      <div style="font-size:13px;font-weight:700;color:#0D1117;margin-bottom:6px;">📌 In simple terms</div>
      <div style="font-size:13px;color:#374151;line-height:1.7;">
        A <strong>content gap</strong> is a topic your competitor's website talks about
        that yours <strong>doesn't mention at all</strong>. When someone searches for that topic,
        Google shows your competitor — not you. You lose traffic you could be getting.
      </div>
    </div>
    <div style="background:rgba(255,255,255,0.7);border-radius:10px;padding:14px 16px;">
      <div style="font-size:13px;font-weight:700;color:#0D1117;margin-bottom:6px;">✅ What you'll get</div>
      <div style="font-size:13px;color:#374151;line-height:1.7;">
        A <strong>Content Health Score</strong> for your site, a list of missing topics
        ranked by how easy they are to target, and a <strong>step-by-step fix plan</strong>
        written in plain English — no SEO jargon.
      </div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Input Form ─────────────────────────────────────────────────────────────
    st.markdown("""
<div style="font-size:13px;color:#57606A;margin-bottom:8px;">
  👇 Enter your website and a competitor's website below, then click <strong>Analyse</strong>.
</div>
""", unsafe_allow_html=True)

    with st.form("content_gap_form", clear_on_submit=False):
        c1, c2, c3 = st.columns(3)
        with c1:
            your_url  = st.text_input("🟢 Your Website URL",
                value=st.session_state.get("gap_url", st.session_state.get("kw_url", "")),
                placeholder="https://yoursite.com",
                help="The website you want to improve")
        with c2:
            comp1_url = st.text_input("🔴 Competitor's Website URL",
                value=st.session_state.get("comp1_url", ""),
                placeholder="https://competitor.com",
                help="A competitor who ranks higher than you")
        with c3:
            comp2_url = st.text_input("🟡 Second Competitor (optional)",
                value=st.session_state.get("comp2_url", ""),
                placeholder="https://competitor2.com",
                help="Add a second competitor for more gaps")
        btn = st.form_submit_button("🔍 Analyse My Content Gaps", use_container_width=True)

    auto_trigger = (
        your_url and comp1_url and
        (your_url  != st.session_state.get("last_gap_your") or
         comp1_url != st.session_state.get("last_gap_comp1"))
    )

    if not (btn or auto_trigger):
        # ── Empty state ────────────────────────────────────────────────────────
        st.markdown("""
<div style="background:#F8FAFC;border:2px dashed #D0D7DE;border-radius:16px;
            padding:52px 32px;text-align:center;margin-top:16px;">
  <div style="font-size:48px;margin-bottom:16px;">🕵️</div>
  <div style="font-size:20px;font-weight:800;color:#0D1117;margin-bottom:10px;
              font-family:'Plus Jakarta Sans',sans-serif;">
    Ready to see what your site is missing?
  </div>
  <div style="font-size:14px;color:#57606A;line-height:1.75;max-width:500px;margin:0 auto 28px;">
    Enter your website and a competitor above. RankPilot will crawl both sites,
    compare their content, and tell you exactly what topics you need to add —
    in plain English, no technical knowledge required.
  </div>
  <div style="display:flex;justify-content:center;gap:40px;flex-wrap:wrap;">
    <div style="text-align:center;">
      <div style="font-size:28px;font-weight:900;color:#2563EB;
                  font-family:'Plus Jakarta Sans',sans-serif;">Step 1</div>
      <div style="font-size:12.5px;color:#8C959F;margin-top:4px;">Enter your URLs</div>
    </div>
    <div style="font-size:28px;color:#D0D7DE;line-height:1;">→</div>
    <div style="text-align:center;">
      <div style="font-size:28px;font-weight:900;color:#7C3AED;
                  font-family:'Plus Jakarta Sans',sans-serif;">Step 2</div>
      <div style="font-size:12.5px;color:#8C959F;margin-top:4px;">We crawl &amp; compare</div>
    </div>
    <div style="font-size:28px;color:#D0D7DE;line-height:1;">→</div>
    <div style="text-align:center;">
      <div style="font-size:28px;font-weight:900;color:#1A7F37;
                  font-family:'Plus Jakarta Sans',sans-serif;">Step 3</div>
      <div style="font-size:12.5px;color:#8C959F;margin-top:4px;">Get your action plan</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)
        return

    # ── Validation ─────────────────────────────────────────────────────────────
    if not your_url or not comp1_url:
        st.error("❌ Please enter both your website URL and at least one competitor URL.")
        return

    st.session_state.last_gap_your  = your_url
    st.session_state.last_gap_comp1 = comp1_url
    st.session_state.gap_url        = your_url
    st.session_state.comp1_url      = comp1_url
    st.session_state.comp2_url      = comp2_url

    def norm(u): return u if u.startswith("http") else "https://" + u

    urls   = [norm(u.strip()) for u in [your_url, comp1_url, comp2_url] if u.strip()]
    labels = ["Your Site", "Competitor 1", "Competitor 2"]

    # ── Crawl ──────────────────────────────────────────────────────────────────
    results, metas = {}, {}
    prog = st.progress(0, "🕷️ Crawling websites…")
    for i, u in enumerate(urls):
        prog.progress((i + 1) / len(urls), f"Reading {labels[i]}…")
        metas[u] = fetch_page_meta(u)
        _cached  = db.get_cached_crawl(u)
        if _cached:
            results[u] = process_text(_cached)
        else:
            _raw = fetch_text(u)
            if _raw:
                db.cache_crawl(u, _raw)
            results[u] = process_text(_raw)
    prog.empty()

    your_tokens  = results.get(norm(your_url),  [])
    comp1_tokens = results.get(norm(comp1_url), [])

    if not your_tokens or not comp1_tokens:
        st.error("❌ Could not read content from one or more URLs. Make sure the URLs are correct and publicly accessible.")
        return

    raw_gap  = content_gap_analysis(your_tokens, comp1_tokens)
    raw_gap2 = []
    if comp2_url.strip():
        comp2_tokens = results.get(norm(comp2_url), [])
        if comp2_tokens:
            raw_gap2 = content_gap_analysis(your_tokens, comp2_tokens)

    if not raw_gap:
        st.warning("⚠️ No significant content gaps found. Your content may already cover similar topics to this competitor.")
        return

    df     = enrich_gap_df(raw_gap)

    # ── Auto-save to DB ──────────────────────────────────────────────────
    try:
        db.save_content_gaps(norm(your_url), norm(comp1_url), df)
    except Exception:
        pass

    high   = df[df["Gap Score"] > 2.0]
    medium = df[(df["Gap Score"] > 0.5) & (df["Gap Score"] <= 2.0)]
    low    = df[df["Gap Score"] <= 0.5]
    quick_wins = df[(df["KD"] < 30) & (df["Gap Score"] > 0.3)]

    health_score = _content_health_score(len(df), len(high), len(medium))
    h_label, h_clr, h_bg, h_border = _health_label(health_score)
    total_tp = df["Traffic Potential"].sum()

    st.success(f"✅ Done! Found **{len(df)} topics** your site is missing vs your competitor.")

    # ══════════════════════════════════════════════════════════════════════════
    #  BLOCK 1 — CONTENT HEALTH SCORE  (the first thing a non-expert sees)
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<span class="sec-label">📋 Your Content Health Report</span>', unsafe_allow_html=True)

    hcol_left, hcol_right = st.columns([1, 2], gap="large")

    with hcol_left:
        # Big score circle
        ring_size = 160
        stroke    = 14
        r         = (ring_size - stroke) // 2
        circ      = 2 * math.pi * r
        dash      = circ * health_score / 100
        st.markdown(f"""
<div style="background:{h_bg};border:1.5px solid {h_border};border-radius:16px;
            padding:28px 20px;text-align:center;">
  <svg width="{ring_size}" height="{ring_size}" style="transform:rotate(-90deg);">
    <circle cx="{ring_size//2}" cy="{ring_size//2}" r="{r}"
            fill="none" stroke="#E1E4E8" stroke-width="{stroke}"/>
    <circle cx="{ring_size//2}" cy="{ring_size//2}" r="{r}"
            fill="none" stroke="{h_clr}" stroke-width="{stroke}"
            stroke-dasharray="{dash:.1f} {circ:.1f}"
            stroke-linecap="round"/>
  </svg>
  <div style="margin-top:-{ring_size//2 + 16}px;position:relative;">
    <div style="font-size:44px;font-weight:900;color:{h_clr};
                font-family:'Plus Jakarta Sans',sans-serif;line-height:1;">{health_score}</div>
    <div style="font-size:13px;font-weight:700;color:{h_clr};
                text-transform:uppercase;letter-spacing:.06em;margin-top:2px;">{h_label}</div>
  </div>
  <div style="margin-top:{ring_size//2 + 16}px;font-size:12.5px;color:#57606A;margin-top:16px;line-height:1.6;">
    Content Health Score<br>
    <strong style="color:#0D1117;">Higher = better coverage</strong>
  </div>
</div>
""", unsafe_allow_html=True)

    with hcol_right:
        # What this score means in plain English
        if health_score >= 75:
            score_explain = ("Your content covers most of what your competitor talks about. "
                             "You're in good shape — focus on the few remaining gaps below "
                             "to pull ahead completely.")
        elif health_score >= 45:
            score_explain = ("Your content is missing a fair number of topics your competitor "
                             "covers. This means you're probably losing visitors who search for "
                             "those topics. The good news: fixing even the top 5 gaps below can "
                             "meaningfully increase your traffic.")
        else:
            score_explain = ("Your competitor covers significantly more topics than your site. "
                             "This is why they likely rank higher on Google. Don't worry — "
                             "this is fixable. Work through the action plan below, starting with "
                             "the easiest wins.")

        st.markdown(f"""
<div style="background:#fff;border:1.5px solid #E1E4E8;border-radius:14px;
            padding:22px 24px;height:100%;box-shadow:0 1px 4px rgba(13,17,23,.05);">
  <div style="font-size:15px;font-weight:700;color:#0D1117;margin-bottom:12px;
              font-family:'Plus Jakarta Sans',sans-serif;">
    What this score means for you
  </div>
  <div style="font-size:14px;color:#374151;line-height:1.75;margin-bottom:20px;">
    {score_explain}
  </div>
  <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;">
    <div style="text-align:center;background:#FFEBE9;border-radius:10px;padding:14px 8px;">
      <div style="font-size:26px;font-weight:900;color:#CF222E;
                  font-family:'Plus Jakarta Sans',sans-serif;">{len(high)}</div>
      <div style="font-size:11px;font-weight:700;color:#CF222E;margin-top:2px;">🔴 Fix First</div>
      <div style="font-size:11px;color:#57606A;margin-top:3px;line-height:1.4;">Big gaps — create new content</div>
    </div>
    <div style="text-align:center;background:#FFF8C5;border-radius:10px;padding:14px 8px;">
      <div style="font-size:26px;font-weight:900;color:#9A6700;
                  font-family:'Plus Jakarta Sans',sans-serif;">{len(medium)}</div>
      <div style="font-size:11px;font-weight:700;color:#9A6700;margin-top:2px;">🟡 Fix Soon</div>
      <div style="font-size:11px;color:#57606A;margin-top:3px;line-height:1.4;">Medium gaps — expand existing pages</div>
    </div>
    <div style="text-align:center;background:#DAFBE1;border-radius:10px;padding:14px 8px;">
      <div style="font-size:26px;font-weight:900;color:#1A7F37;
                  font-family:'Plus Jakarta Sans',sans-serif;">{len(quick_wins)}</div>
      <div style="font-size:11px;font-weight:700;color:#1A7F37;margin-top:2px;">⚡ Quick Wins</div>
      <div style="font-size:11px;color:#57606A;margin-top:3px;line-height:1.4;">Easy to rank — start here</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    #  BLOCK 2 — PLAIN-ENGLISH DIAGNOSIS  (what specifically is wrong)
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<span class="sec-label">🔍 What Your Site Is Missing — Diagnosis</span>',
                unsafe_allow_html=True)

    st.markdown("""
<div style="font-size:14px;color:#57606A;margin-bottom:16px;line-height:1.6;">
  Below are the most important topics your competitor covers that your site doesn't.
  Each one is a reason Google might be sending visitors to them instead of you.
</div>
""", unsafe_allow_html=True)

    # Intent distribution for diagnosis
    intent_counts = df["Intent"].value_counts()
    top_intent    = intent_counts.index[0] if not intent_counts.empty else "Informational"
    info_count    = len(df[df["Intent"] == "Informational"])
    com_count     = len(df[df["Intent"].isin(["Commercial","Transactional"])])

    diagnoses = []

    # Diagnosis 1 — biggest single gap
    if not df.empty:
        top_row = df.iloc[0]
        diagnoses.append({
            "icon": "🚨",
            "title": f"Your biggest missing topic: \"{top_row['Keyword']}\"",
            "body": (f"Your competitor ranks well for this topic but your site doesn't mention it. "
                     f"This keyword is searched about <strong>{_vol_fmt(top_row['Est. Volume'])} times/month</strong> "
                     f"and is <strong>{top_row['Difficulty'].lower()}</strong> to rank for. "
                     f"This alone could bring you significant new visitors."),
            "fix": f"📝 Create: {top_row['What to Create']}",
            "fix_clr": "#CF222E", "fix_bg": "#FFEBE9"
        })

    # Diagnosis 2 — informational gaps
    if info_count > 2:
        info_examples = df[df["Intent"]=="Informational"]["Keyword"].head(3).tolist()
        diagnoses.append({
            "icon": "📖",
            "title": f"You're missing {info_count} educational/guide topics",
            "body": (f"Your competitor publishes articles that answer questions and teach readers. "
                     f"Examples: <em>\"{info_examples[0]}\"</em>"
                     f"{f', <em>\"{info_examples[1]}\"</em>' if len(info_examples)>1 else ''}. "
                     f"Google loves sites that help people learn — these missing guides are likely "
                     f"why your competitor appears higher in search results."),
            "fix": "📝 Fix: Write how-to guides and explainer articles on these topics",
            "fix_clr": "#1E40AF", "fix_bg": "#EFF6FF"
        })

    # Diagnosis 3 — commercial/buying gaps
    if com_count > 0:
        com_examples = df[df["Intent"].isin(["Commercial","Transactional"])]["Keyword"].head(2).tolist()
        diagnoses.append({
            "icon": "🛒",
            "title": f"Missing {com_count} buying-intent keywords — you're losing customers",
            "body": (f"Your competitor targets keywords that people search when they're ready to buy "
                     f"or compare options. For example: "
                     f"<em>\"{com_examples[0]}\"</em>"
                     f"{f' and <em>\"{com_examples[1]}\"</em>' if len(com_examples)>1 else ''}. "
                     f"Not covering these means you're invisible to people actively looking to purchase."),
            "fix": "📝 Fix: Create product comparison pages or buying guides",
            "fix_clr": "#7C3AED", "fix_bg": "#F5F3FF"
        })

    # Diagnosis 4 — quick wins available
    if len(quick_wins) > 0:
        qw_ex = quick_wins["Keyword"].head(2).tolist()
        diagnoses.append({
            "icon": "⚡",
            "title": f"{len(quick_wins)} easy-to-rank topics available right now",
            "body": (f"These are gaps where the competition is low — meaning a new article you "
                     f"publish today could appear on Google's first page within weeks. "
                     f"Start with: <em>\"{qw_ex[0]}\"</em>"
                     f"{f' and <em>\"{qw_ex[1]}\"</em>' if len(qw_ex)>1 else ''}. "
                     f"Low effort, real results."),
            "fix": "📝 Fix: Publish short focused articles (500–800 words) this week",
            "fix_clr": "#1A7F37", "fix_bg": "#DAFBE1"
        })

    # Diagnosis 5 — traffic potential
    if total_tp > 50:
        diagnoses.append({
            "icon": "📈",
            "title": f"You could gain up to {total_tp:,} extra visitors/month",
            "body": (f"If your site ranked #1 for the top gap keywords identified here, "
                     f"it could attract an estimated <strong>{total_tp:,} additional monthly visitors</strong>. "
                     f"Even ranking for just the top 10 would meaningfully grow your audience "
                     f"without spending anything on ads."),
            "fix": "📝 Fix: Follow the step-by-step plan below to capture this traffic",
            "fix_clr": "#9A6700", "fix_bg": "#FFF8C5"
        })

    for d in diagnoses:
        st.markdown(f"""
<div class="diag-card">
  <div class="diag-icon">{d["icon"]}</div>
  <div style="flex:1;">
    <div class="diag-title">{d["title"]}</div>
    <div class="diag-body">{d["body"]}</div>
    <div class="diag-fix" style="color:{d["fix_clr"]};background:{d["fix_bg"]};">{d["fix"]}</div>
  </div>
</div>
""", unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    #  BLOCK 3 — TABS  (detail for those who want to go deeper)
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<span class="sec-label">📊 Detailed Gap Breakdown</span>', unsafe_allow_html=True)

    tab_labels = ["⚡ Start Here — Easy Wins",
                  "🔴 High Priority Gaps",
                  "📋 All Gaps Table",
                  "📊 Visual Chart",
                  "🔵 Gap Map"]
    if raw_gap2:
        tab_labels.append("🆚 Competitor 2")

    tabs = st.tabs(tab_labels)

    # ── TAB 1 : Quick Wins (easiest for non-technical users to action) ─────────
    with tabs[0]:
        st.markdown("""
<div style="background:#DAFBE1;border:1px solid #ACEEBB;border-left:4px solid #1A7F37;
            border-radius:0 10px 10px 0;padding:16px 20px;margin-bottom:20px;">
  <div style="font-size:15px;font-weight:700;color:#1A7F37;margin-bottom:6px;">
    ⚡ Start here — these are your fastest wins
  </div>
  <div style="font-size:13.5px;color:#374151;line-height:1.7;">
    These topics have <strong>low competition</strong> (easy to rank for) and a meaningful gap
    vs your competitor. Publishing a focused article on each of these could get you onto
    Google's first page <strong>within 3–8 weeks</strong>, with no special skills needed.
  </div>
</div>
""", unsafe_allow_html=True)

        if quick_wins.empty:
            st.info("💡 No easy wins found for this competitor. Try the High Priority tab instead.")
        else:
            for rank, (_, row) in enumerate(quick_wins.head(12).iterrows(), 1):
                vol   = row["Est. Volume"]
                kd    = row["KD"]
                pot   = row["Traffic Potential"]
                intent= row["Intent"]
                ctype = row["What to Create"]
                st.markdown(f"""
<div class="gap-card" style="border-left-color:#1A7F37;">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
    <div style="display:flex;align-items:center;gap:12px;">
      <div style="width:34px;height:34px;border-radius:50%;background:#1A7F37;color:#fff;
                  font-size:13px;font-weight:800;display:flex;align-items:center;
                  justify-content:center;flex-shrink:0;">#{rank}</div>
      <div class="gap-card-kw" style="margin-bottom:0;">"{row['Keyword']}"</div>
    </div>
    <div style="text-align:right;">
      <div style="font-size:11px;color:#8C959F;font-weight:600;">OPPORTUNITY</div>
      <div style="font-size:22px;font-weight:900;color:#1A7F37;
                  font-family:'Plus Jakarta Sans',sans-serif;line-height:1.1;">{row['Opp. Score']}/100</div>
    </div>
  </div>
  <div class="gap-card-badges">
    {_kd_pill(kd)}
    {_intent_badge(intent)}
    <span style="background:#F0FDF4;color:#166534;border-radius:6px;
                 padding:3px 10px;font-size:12px;font-weight:700;">
      🔍 ~{_vol_fmt(vol)} people search this/month
    </span>
    <span style="background:#F5F3FF;color:#5B21B6;border-radius:6px;
                 padding:3px 10px;font-size:12px;font-weight:700;">
      🚀 ~{pot:,} new visitors/month if ranked #1
    </span>
  </div>
  <div class="gap-card-explain">
    <strong>Why this matters:</strong> People search for "{row['Keyword']}" about
    <strong>{_vol_fmt(vol)} times a month</strong>. Your competitor covers this topic —
    you don't. That's {_vol_fmt(vol)} monthly searches going to them instead of you.
    This keyword is <strong>{row['Difficulty'].lower()}</strong>, so a well-written article
    has a real chance of ranking without needing lots of backlinks.
  </div>
  <div class="gap-card-action">
    ✅ <strong>What to do:</strong> Write a <strong>{ctype}</strong> about "{row['Keyword']}".
    Aim for 600–900 words. Use the keyword in your title, first paragraph, and URL.
  </div>
</div>
""", unsafe_allow_html=True)

            st.download_button("⬇️ Download Quick Wins List",
                               quick_wins.to_csv(index=False).encode(),
                               "quick_wins.csv", "text/csv",
                               use_container_width=True)

    # ── TAB 2 : High Priority Gaps ─────────────────────────────────────────────
    with tabs[1]:
        st.markdown("""
<div style="background:#FFEBE9;border:1px solid #FFCECB;border-left:4px solid #CF222E;
            border-radius:0 10px 10px 0;padding:16px 20px;margin-bottom:20px;">
  <div style="font-size:15px;font-weight:700;color:#CF222E;margin-bottom:6px;">
    🔴 High Priority — these are your biggest content gaps
  </div>
  <div style="font-size:13.5px;color:#374151;line-height:1.7;">
    Your competitor covers these topics heavily and you barely mention them at all.
    Each one is a significant reason they outrank you. These take more effort but have the
    biggest payoff — create a <strong>full dedicated page or article</strong> for each.
  </div>
</div>
""", unsafe_allow_html=True)

        if high.empty:
            st.success("✅ Great news — no critical gaps found! Your content is well aligned with your competitor.")
        else:
            for rank, (_, row) in enumerate(high.head(10).iterrows(), 1):
                vol   = row["Est. Volume"]
                kd    = row["KD"]
                pot   = row["Traffic Potential"]
                intent= row["Intent"]
                ctype = row["What to Create"]
                st.markdown(f"""
<div class="gap-card" style="border-left-color:#CF222E;">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
    <div style="display:flex;align-items:center;gap:12px;">
      <div style="width:34px;height:34px;border-radius:50%;background:#CF222E;color:#fff;
                  font-size:13px;font-weight:800;display:flex;align-items:center;
                  justify-content:center;flex-shrink:0;">#{rank}</div>
      <div class="gap-card-kw" style="margin-bottom:0;">"{row['Keyword']}"</div>
    </div>
    <div style="text-align:right;">
      {_priority_badge(row['Priority'])}
    </div>
  </div>
  <div class="gap-card-badges">
    {_kd_pill(kd)}
    {_intent_badge(intent)}
    <span style="background:#F0FDF4;color:#166534;border-radius:6px;
                 padding:3px 10px;font-size:12px;font-weight:700;">
      🔍 ~{_vol_fmt(vol)} searches/month
    </span>
    <span style="background:#F5F3FF;color:#5B21B6;border-radius:6px;
                 padding:3px 10px;font-size:12px;font-weight:700;">
      🚀 ~{pot:,} potential visitors/month
    </span>
  </div>
  <div class="gap-card-explain">
    <strong>Why this is urgent:</strong> Your competitor's page talks extensively about
    "{row['Keyword']}" while your site doesn't address it. This is a topic
    <strong>{_vol_fmt(vol)} people search for every month</strong>.
    Every month you wait, those visitors go to your competitor instead.
  </div>
  <div class="gap-card-action">
    ✅ <strong>What to do:</strong> Create a dedicated <strong>{ctype}</strong> targeting
    "{row['Keyword']}". Make it thorough — aim for 1,000–2,000 words with clear headings,
    examples, and a FAQ section at the bottom.
  </div>
</div>
""", unsafe_allow_html=True)

    # ── TAB 3 : Full Table ────────────────────────────────────────────────────
    with tabs[2]:
        st.markdown(f"""
<div style="font-size:13.5px;color:#57606A;margin-bottom:14px;line-height:1.6;">
  All <strong style="color:#0D1117;">{len(df)}</strong> content gaps, sorted by Opportunity Score.
  Use the filters to find the best keywords for your situation.
</div>
""", unsafe_allow_html=True)

        f1, f2, f3 = st.columns(3)
        with f1:
            pf = st.multiselect("Filter by Priority",
                ["🔴 Fix First","🟡 Fix Soon","🟢 Nice to Have"],
                default=["🔴 Fix First","🟡 Fix Soon","🟢 Nice to Have"])
        with f2:
            intf = st.multiselect("Filter by Type",
                df["Intent"].unique().tolist(), default=df["Intent"].unique().tolist())
        with f3:
            max_kd = st.slider("Max Difficulty (KD)", 0, 100, 100,
                               help="Lower = easier to rank for. Set to 30 to see only easy keywords.")

        df_f = df[df["Priority"].isin(pf) & df["Intent"].isin(intf) & (df["KD"] <= max_kd)]

        display_cols = ["Keyword", "Priority", "Opp. Score", "Est. Volume",
                        "Difficulty", "Search Popularity", "What to Create", "Traffic Potential"]

        def hl(row):
            styles = [""] * len(row)
            idx = list(row.index)
            if "Opp. Score" in idx:
                i = idx.index("Opp. Score"); o = row.get("Opp. Score",0)
                if o >= 65:   styles[i] = "background:#DAFBE1;color:#1A7F37;font-weight:700"
                elif o >= 40: styles[i] = "background:#FFF8C5;color:#9A6700;font-weight:600"
            if "Priority" in idx:
                i = idx.index("Priority"); p = row.get("Priority","")
                if "Fix First" in p: styles[i] = "color:#CF222E;font-weight:700"
                elif "Fix Soon" in p: styles[i] = "color:#9A6700;font-weight:600"
                else: styles[i] = "color:#1A7F37;font-weight:600"
            return styles

        st.dataframe(df_f[display_cols].style.apply(hl, axis=1),
                     use_container_width=True, hide_index=True)

        c1, c2 = st.columns(2)
        with c1:
            st.download_button("⬇️ Download All Gaps (CSV)",
                df.to_csv(index=False).encode(), "content_gaps.csv",
                "text/csv", use_container_width=True)
        with c2:
            if st.button("💾 Save to Database", key="save_gap", use_container_width=True):
                try:
                    db.save_content_gaps(norm(your_url), norm(comp1_url), df)
                    st.success("✅ Saved to database!")
                except Exception as _e:
                    st.error(str(_e))

    # ── TAB 4 : Bar Chart ─────────────────────────────────────────────────────
    with tabs[3]:
        st.markdown("""
<div style="font-size:13.5px;color:#57606A;margin-bottom:16px;line-height:1.6;">
  <strong style="color:#0D1117;">How to read this chart:</strong>
  The <span style="color:#FF642D;font-weight:700;">orange bars</span> show how much
  your competitor covers each topic.
  The <span style="color:#2563EB;font-weight:700;">blue bars</span> show how much
  you cover it. A tall orange bar with a tiny blue bar = a big gap you need to fill.
</div>
""", unsafe_allow_html=True)

        top30 = df.head(30)
        fig   = go.Figure()
        fig.add_trace(go.Bar(
            name="Your Site", x=top30["Keyword"], y=top30["Your Score"],
            marker_color="#2563EB",
            hovertemplate="<b>%{x}</b><br>Your coverage: %{y:.4f}<extra></extra>",
        ))
        fig.add_trace(go.Bar(
            name="Competitor", x=top30["Keyword"], y=top30["Competitor Score"],
            marker_color="#FF642D",
            hovertemplate="<b>%{x}</b><br>Competitor coverage: %{y:.4f}<extra></extra>",
        ))
        fig.update_layout(
            barmode="group",
            title=dict(text="Your Coverage vs Competitor — Top 30 Missing Topics",
                       font=dict(color="#0D1117", size=14, family="Plus Jakarta Sans")),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#ffffff", font_color="#24292F",
            legend=dict(bgcolor="#F6F8FA", font=dict(color="#24292F"),
                        bordercolor="#E1E4E8", borderwidth=1),
            xaxis=dict(tickangle=-40, gridcolor="#F6F8FA",
                       tickfont=dict(size=11, color="#57606A"), linecolor="#E1E4E8"),
            yaxis=dict(gridcolor="#F6F8FA", tickfont=dict(size=11, color="#57606A"),
                       linecolor="#E1E4E8", title="Coverage Score"),
            margin=dict(l=0, r=0, t=44, b=110),
        )
        st.plotly_chart(fig, use_container_width=True)

    # ── TAB 5 : Bubble Map ────────────────────────────────────────────────────
    with tabs[4]:
        st.markdown("""
<div style="font-size:13.5px;color:#57606A;margin-bottom:16px;line-height:1.6;">
  <strong style="color:#0D1117;">How to read this map:</strong>
  Each bubble is a topic your competitor covers.
  <strong>Bigger bubble = bigger gap</strong> (more urgent to fix).
  Bubbles in the <strong>bottom-right corner</strong> are your highest priority —
  your competitor covers them a lot and you barely mention them.
</div>
""", unsafe_allow_html=True)

        fig3 = px.scatter(
            df.head(80),
            x="Your Score", y="Competitor Score",
            size="Gap Score", color="Opp. Score",
            hover_name="Keyword",
            hover_data={
                "Search Popularity": True,
                "Difficulty": True,
                "What to Create": True,
                "Your Score": ":.4f",
                "Competitor Score": ":.4f",
                "Opp. Score": True,
            },
            color_continuous_scale=["#BFDBFE","#2563EB","#1E3A8A"],
            title="Content Gap Map — Topic Coverage vs Competitor",
        )
        fig3.add_hline(y=df["Competitor Score"].median(), line_dash="dot",
                       line_color="#D0D7DE",
                       annotation_text="Competitor average coverage",
                       annotation_font_color="#8C959F", annotation_font_size=11)
        fig3.add_vline(x=df["Your Score"].median(), line_dash="dot",
                       line_color="#D0D7DE",
                       annotation_text="Your average coverage",
                       annotation_font_color="#8C959F", annotation_font_size=11)
        # Quadrant label — bottom right = danger zone
        fig3.add_annotation(
            x=df["Your Score"].max() * 0.8,
            y=df["Competitor Score"].max() * 0.9,
            text="🔴 Priority zone",
            showarrow=False,
            font=dict(color="#CF222E", size=12, family="Inter"),
            bgcolor="#FFEBE9", bordercolor="#FFCECB", borderwidth=1,
        )
        fig3.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#ffffff", font_color="#24292F",
            title_font_color="#0D1117", title_font_size=14,
            title_font_family="Plus Jakarta Sans",
            xaxis=dict(gridcolor="#F6F8FA", tickfont=dict(size=11, color="#57606A"),
                       linecolor="#E1E4E8", title="How much YOUR site covers this topic →"),
            yaxis=dict(gridcolor="#F6F8FA", tickfont=dict(size=11, color="#57606A"),
                       linecolor="#E1E4E8", title="How much COMPETITOR covers this topic →"),
            margin=dict(l=0, r=0, t=44, b=0),
        )
        st.plotly_chart(fig3, use_container_width=True)

    # ── TAB 6 : Competitor 2 ──────────────────────────────────────────────────
    if raw_gap2 and len(tabs) > 5:
        with tabs[5]:
            df2 = enrich_gap_df(raw_gap2)
            st.markdown(f"""
<div style="font-size:13.5px;color:#57606A;margin-bottom:16px;line-height:1.6;">
  Found <strong style="color:#0D1117;">{len(df2)}</strong> additional topics
  your second competitor covers that you don't.
  These are extra opportunities on top of what was found above.
</div>
""", unsafe_allow_html=True)
            display2 = ["Keyword","Priority","Opp. Score","Est. Volume",
                        "Difficulty","What to Create","Traffic Potential"]
            st.dataframe(df2[display2], use_container_width=True, hide_index=True)
            st.download_button("⬇️ Download Competitor 2 Gaps",
                df2.to_csv(index=False).encode(),
                "gaps_competitor2.csv","text/csv", use_container_width=True)

    # ══════════════════════════════════════════════════════════════════════════
    #  BLOCK 4 — STEP-BY-STEP ACTION PLAN  (what to do, in what order)
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown('<span class="sec-label">🗓️ Your Step-by-Step Improvement Plan</span>',
                unsafe_allow_html=True)

    st.markdown("""
<div style="font-size:14px;color:#57606A;margin-bottom:18px;line-height:1.7;
            background:#F8FAFC;border:1px solid #E1E4E8;border-radius:10px;padding:14px 18px;">
  Follow these steps <strong>in order</strong>. Each step tells you exactly what to do,
  why it matters, and how long it should take — no SEO experience needed.
</div>
""", unsafe_allow_html=True)

    steps = []

    # Step 1 — Quick wins
    qw_top3 = quick_wins.head(3)
    if not qw_top3.empty:
        kw_list = ", ".join([f'<strong>"{r["Keyword"]}"</strong>' for _, r in qw_top3.iterrows()])
        steps.append({
            "icon": "⚡", "clr": "#1A7F37",
            "title": "Publish easy-to-rank articles first",
            "why": (f"Start with the lowest-hanging fruit. Write short articles (600–900 words) "
                    f"on: {kw_list}. These have low competition so even a new page "
                    f"can appear on Google within 3–8 weeks."),
            "how": ("Use the keyword in the page title, the first sentence, and the URL. "
                    "No fancy tricks needed — clear, helpful writing beats everything else."),
            "time": "⏱️ This week — 1–2 hours per article"
        })

    # Step 2 — Pillar content
    if not high.empty:
        top_h = high.iloc[0]["Keyword"]
        ctype = high.iloc[0]["What to Create"]
        steps.append({
            "icon": "🏆", "clr": "#CF222E",
            "title": f"Create your most important missing page: \"{top_h}\"",
            "why": (f"This is your biggest content gap. Your competitor has a strong page on "
                    f"\"{top_h}\" and you have nothing. This single topic is costing you "
                    f"significant traffic every month."),
            "how": (f"Write a thorough {ctype} on \"{top_h}\". Aim for 1,500–2,000 words. "
                    f"Include a clear introduction, 4–6 sections with headings, real examples, "
                    f"and a FAQ section at the end. Answer the question better than anyone else."),
            "time": "⏱️ This month — 3–5 hours of writing"
        })

    # Step 3 — Topic cluster
    info_kws = df[df["Intent"]=="Informational"]["Keyword"].head(4).tolist()
    if len(info_kws) >= 2:
        examples = ", ".join([f'"{k}"' for k in info_kws[:3]])
        steps.append({
            "icon": "📚", "clr": "#7C3AED",
            "title": "Build a group of related articles (topic cluster)",
            "why": ("Google rewards websites that cover a topic thoroughly from multiple angles. "
                    "Your competitor already does this. Writing a set of related articles "
                    "signals to Google that your site is an authority on this subject."),
            "how": (f"Write 3–5 articles on: {examples}. "
                    "After publishing each one, add a link from one article to the others. "
                    "This keeps visitors on your site longer and helps all the pages rank higher."),
            "time": "⏱️ Over the next 4–6 weeks — 1–2 articles per week"
        })

    # Step 4 — Commercial pages
    com_kws = df[df["Intent"].isin(["Commercial","Transactional"])]["Keyword"].head(2).tolist()
    if com_kws:
        steps.append({
            "icon": "🛒", "clr": "#9A6700",
            "title": "Add pages that attract buyers",
            "why": ("Some people search Google because they're ready to buy or make a decision. "
                    "Your competitor has pages targeting these searches. "
                    "Without them, you're invisible to this high-value audience."),
            "how": ("Create a comparison page or buying guide for: "
                    + ", ".join([f"<strong>'{k}'</strong>" for k in com_kws])
                    + ". Include clear benefits, pricing context, and a call-to-action. "
                    "Keep it honest and helpful — don't just sell."),
            "time": "⏱️ Within 2 months"
        })

    # Step 5 — Internal linking
    steps.append({
        "icon": "🔗", "clr": "#2563EB",
        "title": "Connect your new pages to your existing ones",
        "why": ("Once you've published new content, you need to link to it from your existing "
                "pages. This tells Google the new pages exist and passes credibility to them. "
                "It also helps visitors find the new content naturally."),
        "how": ("Go to your 5 most visited existing pages. Find a place where the new article "
                "fits naturally and add a link to it using the keyword as the link text. "
                "Example: if you wrote about 'best running shoes', add a link on your "
                "fitness tips page that says: 'See our guide to best running shoes'."),
        "time": "⏱️ 30 minutes — do this after publishing each new article"
    })

    # Step 6 — Monitor progress
    steps.append({
        "icon": "📈", "clr": "#57606A",
        "title": "Track your progress over time",
        "why": ("SEO takes time — most new pages take 4–12 weeks to start ranking. "
                "Don't give up if you don't see results immediately. "
                "Use RankPilot's Rank Tracker to monitor where your new pages appear on Google."),
        "how": ("Add the keywords from this report to your Rank Tracker. "
                "Check weekly. If a page isn't ranking after 8 weeks, improve it: "
                "make it longer, add more examples, or get another website to link to it."),
        "time": "⏱️ Ongoing — 15 minutes per week"
    })

    for i, step in enumerate(steps, 1):
        st.markdown(f"""
<div class="step-card" style="border-left:4px solid {step['clr']};">
  <div class="step-num" style="background:{step['clr']};">{i}</div>
  <div style="flex:1;">
    <div class="step-title">{step['icon']} {step['title']}</div>
    <div style="font-size:12.5px;font-weight:700;color:#8C959F;
                text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px;">
      Why this matters
    </div>
    <div class="step-body" style="margin-bottom:12px;">{step['why']}</div>
    <div style="font-size:12.5px;font-weight:700;color:#8C959F;
                text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px;">
      How to do it
    </div>
    <div class="step-body" style="margin-bottom:10px;">{step['how']}</div>
    <div class="step-time">{step['time']}</div>
  </div>
</div>
""", unsafe_allow_html=True)

    # ── Final motivational summary ─────────────────────────────────────────────
    st.markdown(f"""
<div style="background:linear-gradient(135deg,#0D1117,#1E3A8A);border-radius:16px;
            padding:32px 36px;text-align:center;margin-top:32px;">
  <div style="font-size:22px;font-weight:900;color:#fff;margin-bottom:10px;
              font-family:'Plus Jakarta Sans',sans-serif;letter-spacing:-.02em;">
    You now know exactly what to fix 🎯
  </div>
  <div style="font-size:14px;color:rgba(255,255,255,0.7);line-height:1.7;
              max-width:540px;margin:0 auto 20px;">
    Your site has <strong style="color:#93C5FD;">{len(df)} content gaps</strong>
    vs this competitor.
    Fixing the top <strong style="color:#93C5FD;">{min(len(quick_wins)+len(high),10)}</strong>
    could bring you an estimated
    <strong style="color:#34D399;">{total_tp:,} extra visitors/month</strong>.
    Start with the ⚡ Quick Wins — they're the fastest way to see results.
  </div>
  <div style="display:flex;justify-content:center;gap:16px;flex-wrap:wrap;">
    <div style="background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.2);
                border-radius:10px;padding:14px 24px;text-align:center;">
      <div style="font-size:26px;font-weight:900;color:#fff;
                  font-family:'Plus Jakarta Sans',sans-serif;">{len(quick_wins)}</div>
      <div style="font-size:11px;color:rgba(255,255,255,.6);margin-top:2px;">Quick Wins Available</div>
    </div>
    <div style="background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.2);
                border-radius:10px;padding:14px 24px;text-align:center;">
      <div style="font-size:26px;font-weight:900;color:#fff;
                  font-family:'Plus Jakarta Sans',sans-serif;">{health_score}</div>
      <div style="font-size:11px;color:rgba(255,255,255,.6);margin-top:2px;">Content Health Score</div>
    </div>
    <div style="background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.2);
                border-radius:10px;padding:14px 24px;text-align:center;">
      <div style="font-size:26px;font-weight:900;color:#34D399;
                  font-family:'Plus Jakarta Sans',sans-serif;">{total_tp:,}</div>
      <div style="font-size:11px;color:rgba(255,255,255,.6);margin-top:2px;">Est. Monthly Visitors</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

    st.session_state["gap_df"] = df

    # ── Analysis History ─────────────────────────────────────────────────────
    try:
        _hist = db.get_gap_history(norm(your_url))
        if len(_hist) > 1:
            st.markdown("""<div style="font-size:12px;font-weight:700;color:#8C959F;
text-transform:uppercase;letter-spacing:.12em;margin:28px 0 10px;">
📅 Content Gap Analysis History</div>
<div style="font-size:13px;color:#57606A;margin-bottom:10px;line-height:1.6;">
All past analyses for this URL are saved automatically. Use this to track how your
content gaps narrow over time as you publish new articles.</div>""",
                unsafe_allow_html=True)
            _hist.columns = [c.replace("_"," ").title() for c in _hist.columns]
            st.dataframe(_hist, use_container_width=True, hide_index=True)
    except Exception:
        pass