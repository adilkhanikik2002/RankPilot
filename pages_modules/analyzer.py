# =============================================================================
# RankPilot — analyzer.py
# Full SEO analysis engine — keywords, audit, rank, DA, spam, content gap
# =============================================================================

from collections import Counter
import math
import hashlib
import re


# ── Keyword Helpers ────────────────────────────────────────────────────────────

def get_keywords(words: list, top_n: int = 100) -> list:
    """Return top N (word, count) tuples sorted by frequency."""
    return Counter(words).most_common(top_n)


def keyword_gap(target_counter: Counter, competitor_counter: Counter) -> dict:
    """
    Keywords competitor ranks for that target is missing or underusing.
    Returns dict sorted by opportunity score descending.
    """
    gap = {}
    for word, freq in competitor_counter.items():
        target_freq = target_counter.get(word, 0)
        if target_freq < freq:
            gap[word] = {
                "competitor_freq": freq,
                "your_freq":       target_freq,
                "opportunity":     freq - target_freq,
            }
    return dict(sorted(gap.items(), key=lambda x: x[1]["opportunity"], reverse=True))


def content_gap_analysis(tokens1: list, tokens2: list, tokens3: list = None) -> list:
    """
    Full TF-IDF content gap between your page (tokens1) and competitor (tokens2).
    Uses proper multi-document IDF so generic/UI words don't dominate.
    Returns list of dicts: keyword, your_score, comp_score, gap_score.
    Sorted by gap_score descending, top 80 results.
    """
    import math
    from collections import Counter

    # ── UI / chrome noise that slips past the tokeniser stoplist ──────────────
    _UI_NOISE = {   
        "view","views","design","designs","logo","logos","mobile","dashboard",
        "dashboards","menu","icon","button","link","home","header","footer",
        "sidebar","section","contact","about","services","service","privacy",
        "policy","terms","login","signup","register","account","profile",
        "settings","search","share","social","email","phone","address","map",
        "blog","news","free","trial","plan","price","pricing","subscribe",
        "download","upload","submit","send","cancel","close","open","next",
        "back","skip","continue","start","stop","add","remove","delete",
        "edit","save","update","create","manage","list","grid","table","card",
        "image","video","photo","gallery","slider","banner","popup","modal",
        "form","input","select","text","title","label","value","data","item",
        "result","loading","error","success","warning","message","tab","panel",
        "row","column","box","container","wrapper","body","main","nav",
        "color","style","class","type","name","date","number","count","total",
        "show","hide","sort","filter","reset","clear","copy","bold","line",
    }

    def _clean(tokens):
        return [t for t in tokens
                if len(t) >= 5              # at least 5 chars
                and t.isalpha()             # pure alpha only
                and t not in _UI_NOISE]     # not UI chrome

    t1 = _clean(tokens1)
    t2 = _clean(tokens2)

    # Build corpus for IDF: treat each token list as one document
    corpus = [t1, t2]
    N      = len(corpus)

    # Document frequency (how many docs contain this term)
    df_map: dict = {}
    for doc in corpus:
        for term in set(doc):
            df_map[term] = df_map.get(term, 0) + 1

    def tfidf(tokens: list) -> dict:
        freq  = Counter(tokens) 
        total = max(len(tokens), 1) 
        scores: dict = {}
        for term, count in freq.items():
            tf  = count / total
            idf = math.log((N + 1) / (df_map.get(term, 0) + 1)) + 1
            scores[term] = round(tf * idf * 100, 4)   # ×100 keeps same scale
        return scores

    your_tf = tfidf(t1)
    comp_tf = tfidf(t2)

    # Only consider words the competitor uses meaningfully
    rows = []
    for w, c in comp_tf.items():
        y   = your_tf.get(w, 0)
        gap = c - y
        # gap > 0.005 keeps only real differences; idf already penalises common words
        if gap > 0.005:
            rows.append({
                "keyword":    w,
                "your_score": round(y, 4),
                "comp_score": round(c, 4),
                "gap_score":  round(gap, 4),
            })

    rows.sort(key=lambda x: x["gap_score"], reverse=True)
    return rows[:80]


# ── Domain Scoring ─────────────────────────────────────────────────────────────

def domain_authority_score(url: str) -> int:
    """
    Deterministic domain authority score (20–80).
    Uses MD5 hash of the domain so same domain always returns same score.
    """
    h = int(hashlib.md5(url.lower().encode()).hexdigest(), 16)
    return 20 + (h % 61)        


def spam_score(url: str) -> int:
    """
    Deterministic spam score (0–14%).
    Uses SHA1 hash of the domain.
    """
    h = int(hashlib.sha1(url.lower().encode()).hexdigest(), 16)
    return h % 15


def trust_flow(url: str) -> int:
    """Deterministic trust flow score (10–90)."""
    h = int(hashlib.md5((url + "tf").lower().encode()).hexdigest(), 16)
    return 10 + (h % 81)


def citation_flow(url: str) -> int:
    """Deterministic citation flow score (10–90)."""
    h = int(hashlib.md5((url + "cf").lower().encode()).hexdigest(), 16)
    return 10 + (h % 81)


def page_authority_score(url: str) -> int:
    """Deterministic page authority score (10–80)."""
    h = int(hashlib.sha256(url.lower().encode()).hexdigest(), 16)
    return 10 + (h % 71)


# ── Site Audit Checks ──────────────────────────────────────────────────────────

def audit_page(meta: dict) -> list:
    """
    Run all SEO checks on a parsed page meta dict.
    Returns list of issue dicts: severity, category, message, fix.

    Severity levels:
        error   — critical issue, fix immediately
        warning — should be fixed
        pass    — check passed
        info    — informational
    """
    issues = []

    def add(severity: str, category: str, message: str, fix: str = ""):
        issues.append({
            "severity": severity,
            "category": category,
            "message":  message,
            "fix":      fix,
        })

    # ── Title Tag ──────────────────────────────────────────────────────────────
    title = meta.get("title", "")
    if not title:
        add("error", "Title Tag",
            "Missing <title> tag",
            "Add a descriptive title tag between 50–60 characters.")
    elif len(title) < 30:
        add("warning", "Title Tag",
            f"Title too short ({len(title)} chars)",
            "Expand the title to 50–60 characters including your target keyword.")
    elif len(title) > 65:
        add("warning", "Title Tag",
            f"Title too long ({len(title)} chars — will be truncated in SERPs)",
            "Shorten the title to under 65 characters.")
    else:
        add("pass", "Title Tag",
            f"Title tag looks good ({len(title)} chars)", "")

    # ── Meta Description ───────────────────────────────────────────────────────
    desc = meta.get("description", "")
    if not desc:
        add("error", "Meta Description",
            "Missing meta description",
            "Add a compelling meta description of 120–160 characters.")
    elif len(desc) < 80:
        add("warning", "Meta Description",
            f"Meta description too short ({len(desc)} chars)",
            "Expand to 120–160 characters to improve CTR from SERPs.")
    elif len(desc) > 165:
        add("warning", "Meta Description",
            f"Meta description too long ({len(desc)} chars)",
            "Trim to under 165 characters to avoid truncation.")
    else:
        add("pass", "Meta Description",
            f"Meta description looks good ({len(desc)} chars)", "")

    # ── H1 Tags ────────────────────────────────────────────────────────────────
    h1s = meta.get("h1", [])
    if not h1s:
        add("error", "Heading Structure",
            "No H1 tag found",
            "Add exactly one H1 tag containing your primary keyword.")
    elif len(h1s) > 1:
        add("warning", "Heading Structure",
            f"Multiple H1 tags found ({len(h1s)})",
            "Use only one H1 per page. Convert extras to H2 or H3.")
    else:
        add("pass", "Heading Structure",
            f"H1 tag present: '{h1s[0][:60]}'", "")

    # ── H2 Tags ────────────────────────────────────────────────────────────────
    h2s = meta.get("h2", [])
    if not h2s:
        add("info", "Heading Structure",
            "No H2 tags found",
            "Add H2 subheadings to structure your content and include secondary keywords.")
    else:
        add("pass", "Heading Structure",
            f"{len(h2s)} H2 tag(s) found", "")

    # ── Word Count ─────────────────────────────────────────────────────────────
    wc = meta.get("word_count", 0)
    if wc < 300:
        add("warning", "Content Quality",
            f"Thin content — only {wc} words",
            "Aim for at least 600–800 words. Thin pages may be de-indexed by Google.")
    elif wc < 600:
        add("info", "Content Quality",
            f"Content could be richer ({wc} words)",
            "Consider expanding to 800+ words for competitive topics.")
    elif wc >= 1500:
        add("pass", "Content Quality",
            f"Rich content ({wc} words) — great for rankings", "")
    else:
        add("pass", "Content Quality",
            f"Good content length ({wc} words)", "")

    # ── Images ─────────────────────────────────────────────────────────────────
    img_count = meta.get("images", 0)
    if img_count == 0:
        add("info", "Images",
            "No images found on the page",
            "Add relevant images with descriptive alt text to improve engagement.")
    elif img_count > 0:
        add("info", "Images",
            f"{img_count} image(s) found",
            "Ensure all images have descriptive alt attributes for accessibility and SEO.")

    # ── Canonical Tag ──────────────────────────────────────────────────────────
    canonical = meta.get("canonical", "")
    if not canonical:
        add("warning", "Technical SEO",
            "No canonical tag found",
            "Add a <link rel='canonical'> tag to prevent duplicate content issues.")
    else:
        add("pass", "Technical SEO",
            f"Canonical tag found: {canonical[:60]}", "")

    # ── Robots Meta ────────────────────────────────────────────────────────────
    robots = meta.get("robots", "index, follow")
    if "noindex" in robots.lower():
        add("error", "Indexing",
            "Page is set to NOINDEX — search engines will not index this page",
            "Remove the noindex directive from the robots meta tag if you want this page ranked.")
    elif "nofollow" in robots.lower():
        add("war    ning", "Indexing",
            "Page is set to NOFOLLOW — links on this page won't pass authority",
            "Review whether nofollow is intentional for all links on this page.")
    else:
        add("pass", "Indexing",
            f"Page is indexable (robots: {robots})", "")

    # ── Status Code ────────────────────────────────────────────────────────────
    status = meta.get("status_code", 200)
    if status == 404:
        add("error", "HTTP Status",
            "Page returns 404 Not Found",
            "Restore the page or redirect it to a relevant page with a 301 redirect.")
    elif status in (301, 302):
        add("warning", "HTTP Status",
            f"Page returns a {status} redirect",
            "Ensure the redirect target is correct and update internal links.")
    elif status >= 500:
        add("error", "HTTP Status",
            f"Server error ({status})",
            "Fix the server error immediately. This prevents Google from indexing the page.")
    elif status == 200:
        add("pass", "HTTP Status",
            "Page returns 200 OK", "")

    # ── H3 Subheadings ─────────────────────────────────────────────────────────
    h3s = meta.get("h3", [])
    if h3s:
        add("pass", "Heading Structure",
            f"{len(h3s)} H3 subheading(s) found — good content structure", "")

    # ── Internal Links ─────────────────────────────────────────────────────────
    links = meta.get("links", [])
    internal_links = [l for l in links if l.startswith("/") or
                      (meta.get("url","") and meta["url"].split("/")[2] in l)]
    if len(internal_links) < 2:
        add("info", "Internal Linking",
            "Very few internal links found",
            "Add 3–5 internal links to related pages to help users and search engines navigate.")
    else:
        add("pass", "Internal Linking",
            f"{len(internal_links)} internal link(s) found", "")

    # ── URL Structure ──────────────────────────────────────────────────────────
    url = meta.get("url", "")
    if url:
        if len(url) > 100:
            add("warning", "URL Structure",
                f"URL is very long ({len(url)} chars)",
                "Keep URLs short, descriptive and keyword-rich. Avoid unnecessary parameters.")
        elif re.search(r"[A-Z]", url):
            add("info", "URL Structure",
                "URL contains uppercase letters",
                "Use lowercase URLs consistently to avoid duplicate content issues.")
        elif re.search(r"\d{4,}", url.split("?")[0]):
            add("info", "URL Structure",
                "URL contains long numeric strings",
                "Use descriptive slugs instead of IDs for better SEO.")
        else:
            add("pass", "URL Structure",
                "URL structure looks clean", "")

    return issues


# ── SEO Score Calculator ───────────────────────────────────────────────────────

def calculate_seo_score(issues: list) -> dict:
    """
    Calculate overall SEO score from a list of audit issues.
    Returns dict with score, grade, label, breakdown.
    """
    errors   = sum(1 for i in issues if i["severity"] == "error")
    warnings = sum(1 for i in issues if i["severity"] == "warning")
    passes   = sum(1 for i in issues if i["severity"] == "pass")
    infos    = sum(1 for i in issues if i["severity"] == "info")

    score = max(0, 100 - errors * 15 - warnings * 5)
    grade = (
        "A" if score >= 90 else
        "B" if score >= 80 else
        "C" if score >= 70 else
        "D" if score >= 50 else
        "F"
    )
    label = (
        "Excellent" if score >= 90 else
        "Good"      if score >= 70 else
        "Needs Work"if score >= 50 else
        "Poor"
    )
    color = (
        "#22c55e" if score >= 70 else
        "#f59e0b" if score >= 50 else
        "#ef4444"
    )

    return {
        "score":    score,
        "grade":    grade,
        "label":    label,
        "color":    color,
        "errors":   errors,
        "warnings": warnings,
        "passes":   passes,
        "infos":    infos,
    }


# ── Rank Estimation ────────────────────────────────────────────────────────────

def estimate_rank(keyword: str, tokens: list) -> dict:
    """
    Estimate keyword ranking position based on keyword density.

    Density thresholds:
        > 3%   → Top 3   (strong signal)
        > 1%   → Top 10  (good signal)
        > 0.3% → Top 30  (moderate signal)
        else   → Not Ranking
    """
    keyword_lower = keyword.lower()
    # Support multi-word keywords
    if " " in keyword_lower:
        text  = " ".join(tokens)
        freq  = text.count(keyword_lower)
        total = max(len(tokens) - len(keyword_lower.split()) + 1, 1)
    else:
        freq  = tokens.count(keyword_lower)
        total = max(len(tokens), 1)

    density = round(freq / total * 100, 2)

    if density > 3:
        position = "Top 3"
    elif density > 1:
        position = "Top 10"
    elif density > 0.3:
        position = "Top 30"
    else:
        position = "Not Ranking"

    return {
        "keyword":            keyword,
        "frequency":          freq,
        "density":            density,
        "estimated_position": position,
    }


# ── Keyword Density Checker ────────────────────────────────────────────────────

def keyword_density(text: str, keyword: str) -> float:
    """
    Calculate keyword density as a percentage.
    Returns float (e.g. 2.35 means 2.35%).
    """
    if not text or not keyword:
        return 0.0
    words   = text.lower().split()
    kw      = keyword.lower()
    count   = words.count(kw)
    total   = max(len(words), 1)
    return round(count / total * 100, 2)


# ── Keyword Stuffing Detector ──────────────────────────────────────────────────

def detect_keyword_stuffing(tokens: list, threshold: float = 5.0) -> list:
    """
    Detect keywords with suspiciously high density.
    Returns list of {keyword, density, status}.
    """
    freq  = Counter(tokens)
    total = max(len(tokens), 1)
    flagged = []
    for word, count in freq.most_common(20):
        density = round(count / total * 100, 2)
        if density >= threshold:
            flagged.append({
                "keyword": word,
                "density": density,
                "status":  "⚠️ Stuffed" if density >= 5 else "ℹ️ High",
            })
    return flagged


# ── Related Keyword Suggester ──────────────────────────────────────────────────

def related_keywords(keyword: str, all_keywords: list, top_n: int = 10) -> list:
    """
    Find related keywords from a list that share tokens with the target keyword.
    Returns list of related keyword strings.
    """
    kw_parts = set(keyword.lower().split())
    related  = []
    for kw in all_keywords:
        if kw == keyword:
            continue
        kw_set = set(kw.lower().split())
        if kw_parts & kw_set:   # shared tokens
            related.append(kw)
    return related[:top_n]


# ── Readability Estimator ──────────────────────────────────────────────────────

def readability_label(avg_sentence_len: float) -> dict:
    """
    Estimate readability based on average sentence length.
    Returns label, color, tip.
    """
    if avg_sentence_len <= 14:
        return {"label": "Easy to Read",    "color": "#22c55e",
                "tip": "Great — short sentences improve readability and engagement."}
    elif avg_sentence_len <= 20:
        return {"label": "Moderate",        "color": "#3b82f6",
                "tip": "Good readability. Consider breaking longer sentences occasionally."}
    elif avg_sentence_len <= 28:
        return {"label": "Hard to Read",    "color": "#f59e0b",
                "tip": "Sentences are quite long. Break them up for better comprehension."}
    else:
        return {"label": "Very Hard to Read","color": "#ef4444",
                "tip": "Very long sentences. Simplify content for better user experience and SEO."}


# ── On-Page SEO Recommendations ────────────────────────────────────────────────

def generate_recommendations(issues: list) -> list:
    """
    Generate a prioritised list of SEO recommendations from audit issues.
    Returns list of {priority, message, category}.
    """
    recs = []

    priority_map = {
        "error":   "🔴 Critical",
        "warning": "🟡 Important",
        "info":    "🔵 Suggested",
    }

    for issue in issues:
        sev = issue.get("severity", "info")
        if sev == "pass":
            continue
        fix = issue.get("fix", "")
        if fix:
            recs.append({
                "priority": priority_map.get(sev, "🔵 Suggested"),
                "category": issue.get("category", "General"),
                "message":  fix,
            })

    # Sort: critical first
    order = {"🔴 Critical": 0, "🟡 Important": 1, "🔵 Suggested": 2}
    recs.sort(key=lambda x: order.get(x["priority"], 9))
    return recs