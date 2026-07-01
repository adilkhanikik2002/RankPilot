"""
database.py  —  RankPilot Persistent Storage Layer
====================================================
SQLite-backed database for all 8 modules.

WHY SQLITE (not CSV files):
  • CSV files in data/ get overwritten on every run — you lose history
  • session_state disappears when the browser tab closes
  • SQLite is a single .db file, zero configuration, ships with Python,
    works perfectly for a local Streamlit project with no server needed

DATABASE FILE:  rankpilot_data/rankpilot.db   (auto-created on first run)

TABLES:
  ┌─────────────────────┬──────────────────────────────────────────────────┐
  │ Table               │ Module that writes to it                         │
  ├─────────────────────┼──────────────────────────────────────────────────┤
  │ keyword_research    │ Keywordresearch.py                               │
  │ content_gaps        │ Contentgap.py                                    │
  │ rank_tracking       │ rankTracker.py                                   │
  │ site_audit          │ siteAudit.py                                     │
  │ backlinks           │ Backlink.py                                      │
  │ competitors         │ Competitor.py                                    │
  │ pdf_reports         │ pdfReport.py  (log of generated reports)         │
  │ crawl_cache         │ shared  (avoids re-crawling same URL twice)      │
  └─────────────────────┴──────────────────────────────────────────────────┘

HOW TO USE IN ANY MODULE:
  from database import db
  db.save_keywords("https://mysite.com", df)      # save results
  df = db.load_keywords("https://mysite.com")     # load them back
  history = db.get_keyword_history("https://mysite.com")  # all past runs
"""

import sqlite3
import os
import json
import hashlib
from datetime import datetime
import pandas as pd
from typing import Optional

# ── Database file location ────────────────────────────────────────────────────
_DB_DIR  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rankpilot_data")
_DB_PATH = os.path.join(_DB_DIR, "rankpilot.db")


# ══════════════════════════════════════════════════════════════════════════════
#  CONNECTION MANAGER
# ══════════════════════════════════════════════════════════════════════════════

def _get_conn() -> sqlite3.Connection:
    """Return a connection with row_factory so rows behave like dicts."""
    os.makedirs(_DB_DIR, exist_ok=True)
    conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")   # safe concurrent reads
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


# ══════════════════════════════════════════════════════════════════════════════
#  SCHEMA CREATION  —  runs once, safe to call on every startup
# ══════════════════════════════════════════════════════════════════════════════

_SCHEMA = """

-- ── 1. Keyword Research ──────────────────────────────────────────────────────
-- Stores every keyword + score extracted from a URL.
-- One row = one keyword from one analysis run.
CREATE TABLE IF NOT EXISTS keyword_research (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    url         TEXT    NOT NULL,           -- the page that was analysed
    run_at      TEXT    NOT NULL,           -- ISO timestamp  e.g. 2026-06-29T14:32:00
    keyword     TEXT    NOT NULL,           -- e.g. "seo tools"
    score       REAL    DEFAULT 0,          -- TF-IDF or frequency score
    frequency   INTEGER DEFAULT 0,          -- raw count on the page
    volume      INTEGER DEFAULT 0,          -- estimated monthly search volume
    difficulty  INTEGER DEFAULT 0,          -- KD 0-100
    intent      TEXT    DEFAULT '',         -- Informational / Commercial / etc.
    rank_label  TEXT    DEFAULT '',         -- "High", "Medium", "Low"
    bigram      INTEGER DEFAULT 0           -- 1 if this is a two-word phrase
);
CREATE INDEX IF NOT EXISTS idx_kw_url     ON keyword_research(url);
CREATE INDEX IF NOT EXISTS idx_kw_run_at  ON keyword_research(run_at);


-- ── 2. Content Gap Analysis ───────────────────────────────────────────────────
-- One row = one gap keyword found between your site and a competitor.
CREATE TABLE IF NOT EXISTS content_gaps (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    your_url            TEXT    NOT NULL,
    competitor_url      TEXT    NOT NULL,
    run_at              TEXT    NOT NULL,
    keyword             TEXT    NOT NULL,
    your_score          REAL    DEFAULT 0,
    competitor_score    REAL    DEFAULT 0,
    gap_score           REAL    DEFAULT 0,
    opportunity_score   INTEGER DEFAULT 0,  -- 0-100 composite
    est_volume          INTEGER DEFAULT 0,
    kd                  INTEGER DEFAULT 0,
    intent              TEXT    DEFAULT '',
    content_type        TEXT    DEFAULT '',  -- "Blog Post", "Listicle", etc.
    traffic_potential   INTEGER DEFAULT 0,
    priority            TEXT    DEFAULT ''   -- "Fix First", "Fix Soon", etc.
);
CREATE INDEX IF NOT EXISTS idx_gap_your_url  ON content_gaps(your_url);
CREATE INDEX IF NOT EXISTS idx_gap_run_at    ON content_gaps(run_at);


-- ── 3. Rank Tracking ─────────────────────────────────────────────────────────
-- One row = one keyword tracked on one URL at one point in time.
-- Multiple runs build a history so you can see position changes over time.
CREATE TABLE IF NOT EXISTS rank_tracking (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    url                 TEXT    NOT NULL,
    run_at              TEXT    NOT NULL,
    keyword             TEXT    NOT NULL,
    frequency           INTEGER DEFAULT 0,
    density_pct         REAL    DEFAULT 0,
    estimated_position  TEXT    DEFAULT '',  -- "Top 3", "Top 10", "Top 30", "Not Ranking"
    health_grade        TEXT    DEFAULT '',  -- "A+", "A", "B", "C", "D"
    health_score        INTEGER DEFAULT 0   -- 0-100 page-level score for this run
);
CREATE INDEX IF NOT EXISTS idx_rank_url     ON rank_tracking(url);
CREATE INDEX IF NOT EXISTS idx_rank_run_at  ON rank_tracking(run_at);
CREATE INDEX IF NOT EXISTS idx_rank_kw      ON rank_tracking(keyword);


-- ── 4. Site Audit ─────────────────────────────────────────────────────────────
-- One row per audit run (summary). Issues stored as JSON blob.
CREATE TABLE IF NOT EXISTS site_audit (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    url             TEXT    NOT NULL,
    run_at          TEXT    NOT NULL,
    health_score    INTEGER DEFAULT 0,      -- 0-100
    total_issues    INTEGER DEFAULT 0,
    critical        INTEGER DEFAULT 0,      -- issue count by severity
    warnings        INTEGER DEFAULT 0,
    passed          INTEGER DEFAULT 0,
    word_count      INTEGER DEFAULT 0,
    title           TEXT    DEFAULT '',
    meta_desc       TEXT    DEFAULT '',
    h1_count        INTEGER DEFAULT 0,
    image_count     INTEGER DEFAULT 0,
    issues_json     TEXT    DEFAULT '[]'    -- full issues list as JSON
);
CREATE INDEX IF NOT EXISTS idx_audit_url    ON site_audit(url);
CREATE INDEX IF NOT EXISTS idx_audit_run_at ON site_audit(run_at);


-- ── 5. Backlink Analysis ──────────────────────────────────────────────────────
-- One row per backlink found for a domain.
CREATE TABLE IF NOT EXISTS backlinks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    domain          TEXT    NOT NULL,       -- the domain being analysed
    run_at          TEXT    NOT NULL,
    source_url      TEXT    DEFAULT '',     -- the page that links to the domain
    anchor_text     TEXT    DEFAULT '',
    link_type       TEXT    DEFAULT '',     -- "dofollow", "nofollow", "internal"
    domain_authority INTEGER DEFAULT 0,    -- estimated DA score
    is_broken       INTEGER DEFAULT 0      -- 1 if the link returns an error
);
CREATE INDEX IF NOT EXISTS idx_bl_domain  ON backlinks(domain);
CREATE INDEX IF NOT EXISTS idx_bl_run_at  ON backlinks(run_at);


-- ── 6. Competitor Analysis ────────────────────────────────────────────────────
-- One row per competitor per analysis run (summary stats).
CREATE TABLE IF NOT EXISTS competitors (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    your_url        TEXT    NOT NULL,
    competitor_url  TEXT    NOT NULL,
    run_at          TEXT    NOT NULL,
    domain_rating   INTEGER DEFAULT 0,
    word_count      INTEGER DEFAULT 0,
    keyword_overlap INTEGER DEFAULT 0,     -- number of shared keywords
    unique_kws      INTEGER DEFAULT 0,     -- keywords only competitor has
    health_score    INTEGER DEFAULT 0,
    title           TEXT    DEFAULT '',
    top_keywords    TEXT    DEFAULT '[]'   -- JSON list of their top 5 keywords
);
CREATE INDEX IF NOT EXISTS idx_comp_your_url ON competitors(your_url);
CREATE INDEX IF NOT EXISTS idx_comp_run_at   ON competitors(run_at);


-- ── 7. PDF Reports Log ────────────────────────────────────────────────────────
-- Tracks every report generated — useful for a "report history" UI.
CREATE TABLE IF NOT EXISTS pdf_reports (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    url         TEXT    NOT NULL,
    run_at      TEXT    NOT NULL,
    report_type TEXT    DEFAULT 'full',    -- "full", "keywords", "audit", etc.
    file_path   TEXT    DEFAULT '',        -- where the PDF was saved on disk
    file_size   INTEGER DEFAULT 0,         -- bytes
    modules     TEXT    DEFAULT '[]'       -- JSON list of modules included
);
CREATE INDEX IF NOT EXISTS idx_pdf_url    ON pdf_reports(url);
CREATE INDEX IF NOT EXISTS idx_pdf_run_at ON pdf_reports(run_at);


-- ── 8. Crawl Cache ────────────────────────────────────────────────────────────
-- Caches raw crawled text per URL to avoid re-crawling the same page
-- within a short time window (default: 30 minutes).
CREATE TABLE IF NOT EXISTS crawl_cache (
    url         TEXT    PRIMARY KEY,
    crawled_at  TEXT    NOT NULL,
    raw_text    TEXT    DEFAULT '',         -- the full page text
    word_count  INTEGER DEFAULT 0,
    status_code INTEGER DEFAULT 200
);
"""

def _init_db():
    """Create all tables if they don't exist yet."""
    with _get_conn() as conn:
        conn.executescript(_SCHEMA)


# ══════════════════════════════════════════════════════════════════════════════
#  HELPER UTILITIES
# ══════════════════════════════════════════════════════════════════════════════

def _now() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

def _norm_url(url: str) -> str:
    """Normalise URL — strip trailing slash, lowercase scheme."""
    url = url.strip().rstrip("/")
    if not url.startswith("http"):
        url = "https://" + url
    return url


# ══════════════════════════════════════════════════════════════════════════════
#  DATABASE CLASS  —  one public instance imported by all modules
# ══════════════════════════════════════════════════════════════════════════════

class RankPilotDB:
    """
    Single entry-point for all database operations.
    Import and use like:

        from database import db

        db.save_keywords("https://mysite.com", df)
        df = db.load_keywords("https://mysite.com")
    """

    def __init__(self):
        _init_db()

    # ── CRAWL CACHE ───────────────────────────────────────────────────────────

    def cache_crawl(self, url: str, raw_text: str, status_code: int = 200):
        """
        Store crawled page text so it's not re-fetched for 30 minutes.
        Call this right after fetch_text() returns content.
        """
        url = _norm_url(url)
        with _get_conn() as conn:
            conn.execute("""
                INSERT INTO crawl_cache (url, crawled_at, raw_text, word_count, status_code)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    crawled_at  = excluded.crawled_at,
                    raw_text    = excluded.raw_text,
                    word_count  = excluded.word_count,
                    status_code = excluded.status_code
            """, (url, _now(), raw_text, len(raw_text.split()), status_code))

    def get_cached_crawl(self, url: str, max_age_minutes: int = 30) -> Optional[str]:
        """
        Return cached page text if crawled within max_age_minutes, else None.
        Usage in crawler.py:
            cached = db.get_cached_crawl(url)
            if cached:
                return cached
            text = requests.get(url).text
            db.cache_crawl(url, text)
            return text
        """
        url = _norm_url(url)
        with _get_conn() as conn:
            row = conn.execute(
                "SELECT raw_text, crawled_at FROM crawl_cache WHERE url = ?", (url,)
            ).fetchone()
        if not row:
            return None
        crawled_dt = datetime.fromisoformat(row["crawled_at"])
        age_mins   = (datetime.now() - crawled_dt).total_seconds() / 60
        return row["raw_text"] if age_mins <= max_age_minutes else None

    # ── KEYWORD RESEARCH ──────────────────────────────────────────────────────

    def save_keywords(self, url: str, df: pd.DataFrame):
        """
        Save a keyword research results DataFrame to the database.
        Expected columns (any extras are ignored):
            keyword, score, frequency, volume, difficulty, intent, rank_label, bigram
        """
        url    = _norm_url(url)
        run_at = _now()
        rows   = []
        for _, r in df.iterrows():
            rows.append((
                url, run_at,
                str(r.get("Keyword",    r.get("keyword",    ""))),
                float(r.get("Score",    r.get("score",      0))),
                int(r.get("Frequency",  r.get("frequency",  0))),
                int(r.get("Volume",     r.get("volume",     0))),
                int(r.get("Difficulty", r.get("difficulty", 0))),
                str(r.get("Intent",     r.get("intent",     ""))),
                str(r.get("Rank",       r.get("rank_label", ""))),
                int(r.get("Bigram",     r.get("bigram",     0))),
            ))
        with _get_conn() as conn:
            conn.executemany("""
                INSERT INTO keyword_research
                    (url, run_at, keyword, score, frequency, volume,
                     difficulty, intent, rank_label, bigram)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, rows)
        return run_at

    def load_keywords(self, url: str, run_at: str = None) -> pd.DataFrame:
        """
        Load keyword research results for a URL.
        If run_at is None, returns the most recent run.
        """
        url = _norm_url(url)
        with _get_conn() as conn:
            if run_at:
                rows = conn.execute(
                    "SELECT * FROM keyword_research WHERE url=? AND run_at=? ORDER BY score DESC",
                    (url, run_at)
                ).fetchall()
            else:
                # Get the latest run_at for this URL
                latest = conn.execute(
                    "SELECT MAX(run_at) as mr FROM keyword_research WHERE url=?", (url,)
                ).fetchone()
                if not latest or not latest["mr"]:
                    return pd.DataFrame()
                rows = conn.execute(
                    "SELECT * FROM keyword_research WHERE url=? AND run_at=? ORDER BY score DESC",
                    (url, latest["mr"])
                ).fetchall()
        return pd.DataFrame([dict(r) for r in rows])

    def get_keyword_history(self, url: str) -> pd.DataFrame:
        """
        Return a summary of all past keyword research runs for a URL.
        Useful for showing 'You last analysed this site on 2026-06-28'.
        """
        url = _norm_url(url)
        with _get_conn() as conn:
            rows = conn.execute("""
                SELECT run_at,
                       COUNT(*)          AS total_keywords,
                       AVG(score)        AS avg_score,
                       MAX(frequency)    AS max_freq
                FROM keyword_research
                WHERE url = ?
                GROUP BY run_at
                ORDER BY run_at DESC
            """, (url,)).fetchall()
        return pd.DataFrame([dict(r) for r in rows])

    # ── CONTENT GAP ───────────────────────────────────────────────────────────

    def save_content_gaps(self, your_url: str, competitor_url: str, df: pd.DataFrame):
        """Save content gap analysis results."""
        your_url       = _norm_url(your_url)
        competitor_url = _norm_url(competitor_url)
        run_at         = _now()
        rows = []
        for _, r in df.iterrows():
            rows.append((
                your_url, competitor_url, run_at,
                str(r.get("Keyword",          "")),
                float(r.get("Your Score",     0)),
                float(r.get("Competitor Score",0)),
                float(r.get("Gap Score",      0)),
                int(r.get("Opp. Score",       0)),
                int(r.get("Est. Volume",      0)),
                int(r.get("KD",               0)),
                str(r.get("Intent",           "")),
                str(r.get("What to Create",   "")),
                int(r.get("Traffic Potential",0)),
                str(r.get("Priority",         "")),
            ))
        with _get_conn() as conn:
            conn.executemany("""
                INSERT INTO content_gaps
                    (your_url, competitor_url, run_at, keyword,
                     your_score, competitor_score, gap_score,
                     opportunity_score, est_volume, kd, intent,
                     content_type, traffic_potential, priority)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, rows)
        return run_at

    def load_content_gaps(self, your_url: str, competitor_url: str = None) -> pd.DataFrame:
        """Load most recent content gap results for a URL pair."""
        your_url = _norm_url(your_url)
        with _get_conn() as conn:
            if competitor_url:
                competitor_url = _norm_url(competitor_url)
                latest = conn.execute("""
                    SELECT MAX(run_at) as mr FROM content_gaps
                    WHERE your_url=? AND competitor_url=?
                """, (your_url, competitor_url)).fetchone()
            else:
                latest = conn.execute(
                    "SELECT MAX(run_at) as mr FROM content_gaps WHERE your_url=?",
                    (your_url,)
                ).fetchone()
            if not latest or not latest["mr"]:
                return pd.DataFrame()
            if competitor_url:
                rows = conn.execute("""
                    SELECT * FROM content_gaps
                    WHERE your_url=? AND competitor_url=? AND run_at=?
                    ORDER BY opportunity_score DESC
                """, (your_url, competitor_url, latest["mr"])).fetchall()
            else:
                rows = conn.execute("""
                    SELECT * FROM content_gaps
                    WHERE your_url=? AND run_at=?
                    ORDER BY opportunity_score DESC
                """, (your_url, latest["mr"])).fetchall()
        return pd.DataFrame([dict(r) for r in rows])

    def get_gap_history(self, your_url: str) -> pd.DataFrame:
        """All past content gap runs for this URL with summary stats."""
        your_url = _norm_url(your_url)
        with _get_conn() as conn:
            rows = conn.execute("""
                SELECT run_at, competitor_url,
                       COUNT(*)             AS total_gaps,
                       SUM(CASE WHEN gap_score > 2.0 THEN 1 ELSE 0 END) AS high_priority,
                       AVG(opportunity_score) AS avg_opp_score,
                       SUM(traffic_potential) AS total_traffic_pot
                FROM content_gaps
                WHERE your_url = ?
                GROUP BY run_at, competitor_url
                ORDER BY run_at DESC
            """, (your_url,)).fetchall()
        return pd.DataFrame([dict(r) for r in rows])

    # ── RANK TRACKING ─────────────────────────────────────────────────────────

    def save_rank_results(self, url: str, df: pd.DataFrame, health_score: int = 0):
        """
        Save rank tracking results.
        Each save creates a new snapshot — history is preserved for trend tracking.
        """
        url    = _norm_url(url)
        run_at = _now()
        rows   = []
        for _, r in df.iterrows():
            rows.append((
                url, run_at,
                str(r.get("Keyword",            "")),
                int(r.get("Frequency",          0)),
                float(r.get("Density %",        0)),
                str(r.get("Estimated Position", "")),
                str(r.get("Grade",              "")),
                health_score,
            ))
        with _get_conn() as conn:
            conn.executemany("""
                INSERT INTO rank_tracking
                    (url, run_at, keyword, frequency,
                     density_pct, estimated_position, health_grade, health_score)
                VALUES (?,?,?,?,?,?,?,?)
            """, rows)
        return run_at

    def load_rank_results(self, url: str, run_at: str = None) -> pd.DataFrame:
        """Load rank tracking results — most recent run if run_at not specified."""
        url = _norm_url(url)
        with _get_conn() as conn:
            if not run_at:
                latest = conn.execute(
                    "SELECT MAX(run_at) as mr FROM rank_tracking WHERE url=?", (url,)
                ).fetchone()
                if not latest or not latest["mr"]:
                    return pd.DataFrame()
                run_at = latest["mr"]
            rows = conn.execute(
                "SELECT * FROM rank_tracking WHERE url=? AND run_at=? ORDER BY density_pct DESC",
                (url, run_at)
            ).fetchall()
        return pd.DataFrame([dict(r) for r in rows])

    def get_rank_history(self, url: str, keyword: str = None) -> pd.DataFrame:
        """
        Return position history for a URL (optionally filtered to one keyword).
        This powers a 'how has my ranking changed over time?' trend chart.
        """
        url = _norm_url(url)
        with _get_conn() as conn:
            if keyword:
                rows = conn.execute("""
                    SELECT run_at, keyword, estimated_position,
                           density_pct, health_grade, health_score
                    FROM rank_tracking
                    WHERE url=? AND keyword=?
                    ORDER BY run_at ASC
                """, (url, keyword.lower())).fetchall()
            else:
                rows = conn.execute("""
                    SELECT run_at,
                           COUNT(*)  AS keywords_tracked,
                           AVG(health_score) AS avg_health,
                           SUM(CASE WHEN estimated_position='Top 3'       THEN 1 ELSE 0 END) AS top3,
                           SUM(CASE WHEN estimated_position='Top 10'      THEN 1 ELSE 0 END) AS top10,
                           SUM(CASE WHEN estimated_position='Top 30'      THEN 1 ELSE 0 END) AS top30,
                           SUM(CASE WHEN estimated_position='Not Ranking' THEN 1 ELSE 0 END) AS not_ranking
                    FROM rank_tracking
                    WHERE url=?
                    GROUP BY run_at
                    ORDER BY run_at ASC
                """, (url,)).fetchall()
        return pd.DataFrame([dict(r) for r in rows])

    # ── SITE AUDIT ────────────────────────────────────────────────────────────

    def save_audit(self, url: str, summary: dict, issues: list):
        """
        Save site audit results.
        summary dict keys: health_score, total_issues, critical, warnings,
                           passed, word_count, title, meta_desc, h1_count, image_count
        issues: list of dicts with keys: type, severity, message, fix
        """
        url = _norm_url(url)
        with _get_conn() as conn:
            conn.execute("""
                INSERT INTO site_audit
                    (url, run_at, health_score, total_issues, critical,
                     warnings, passed, word_count, title, meta_desc,
                     h1_count, image_count, issues_json)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                url, _now(),
                int(summary.get("health_score",   0)),
                int(summary.get("total_issues",   0)),
                int(summary.get("critical",        0)),
                int(summary.get("warnings",        0)),
                int(summary.get("passed",          0)),
                int(summary.get("word_count",      0)),
                str(summary.get("title",           "")),
                str(summary.get("meta_desc",       "")),
                int(summary.get("h1_count",        0)),
                int(summary.get("image_count",     0)),
                json.dumps(issues),
            ))

    def load_audit(self, url: str) -> dict:
        """Load most recent audit for a URL. Returns dict with 'summary' and 'issues'."""
        url = _norm_url(url)
        with _get_conn() as conn:
            row = conn.execute("""
                SELECT * FROM site_audit WHERE url=? ORDER BY run_at DESC LIMIT 1
            """, (url,)).fetchone()
        if not row:
            return {}
        d = dict(row)
        d["issues"] = json.loads(d.pop("issues_json", "[]"))
        return d

    def get_audit_history(self, url: str) -> pd.DataFrame:
        """Health score trend over time for the audit dashboard."""
        url = _norm_url(url)
        with _get_conn() as conn:
            rows = conn.execute("""
                SELECT run_at, health_score, total_issues, critical, warnings, passed
                FROM site_audit WHERE url=? ORDER BY run_at ASC
            """, (url,)).fetchall()
        return pd.DataFrame([dict(r) for r in rows])

    # ── BACKLINKS ─────────────────────────────────────────────────────────────

    def save_backlinks(self, domain: str, df: pd.DataFrame):
        """Save backlink analysis results for a domain."""
        domain = _norm_url(domain)
        run_at = _now()
        rows   = []
        for _, r in df.iterrows():
            rows.append((
                domain, run_at,
                str(r.get("Source URL",    r.get("source_url",    ""))),
                str(r.get("Anchor Text",   r.get("anchor_text",   ""))),
                str(r.get("Link Type",     r.get("link_type",     ""))),
                int(r.get("Domain Auth",   r.get("domain_authority", 0))),
                int(r.get("Broken",        r.get("is_broken",     0))),
            ))
        with _get_conn() as conn:
            conn.executemany("""
                INSERT INTO backlinks
                    (domain, run_at, source_url, anchor_text,
                     link_type, domain_authority, is_broken)
                VALUES (?,?,?,?,?,?,?)
            """, rows)
        return run_at

    def load_backlinks(self, domain: str) -> pd.DataFrame:
        """Load most recent backlink results for a domain."""
        domain = _norm_url(domain)
        with _get_conn() as conn:
            latest = conn.execute(
                "SELECT MAX(run_at) as mr FROM backlinks WHERE domain=?", (domain,)
            ).fetchone()
            if not latest or not latest["mr"]:
                return pd.DataFrame()
            rows = conn.execute(
                "SELECT * FROM backlinks WHERE domain=? AND run_at=? ORDER BY domain_authority DESC",
                (domain, latest["mr"])
            ).fetchall()
        return pd.DataFrame([dict(r) for r in rows])

    # ── COMPETITORS ───────────────────────────────────────────────────────────

    def save_competitor(self, your_url: str, competitor_url: str, stats: dict):
        """
        Save competitor analysis summary.
        stats dict keys: domain_rating, word_count, keyword_overlap,
                         unique_kws, health_score, title, top_keywords (list)
        """
        with _get_conn() as conn:
            conn.execute("""
                INSERT INTO competitors
                    (your_url, competitor_url, run_at, domain_rating,
                     word_count, keyword_overlap, unique_kws,
                     health_score, title, top_keywords)
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (
                _norm_url(your_url), _norm_url(competitor_url), _now(),
                int(stats.get("domain_rating",    0)),
                int(stats.get("word_count",        0)),
                int(stats.get("keyword_overlap",   0)),
                int(stats.get("unique_kws",        0)),
                int(stats.get("health_score",      0)),
                str(stats.get("title",             "")),
                json.dumps(stats.get("top_keywords", [])),
            ))

    def load_competitors(self, your_url: str) -> pd.DataFrame:
        """Load all competitor snapshots for your URL, most recent first."""
        your_url = _norm_url(your_url)
        with _get_conn() as conn:
            rows = conn.execute("""
                SELECT * FROM competitors WHERE your_url=? ORDER BY run_at DESC
            """, (your_url,)).fetchall()
        df = pd.DataFrame([dict(r) for r in rows])
        if not df.empty and "top_keywords" in df.columns:
            df["top_keywords"] = df["top_keywords"].apply(
                lambda x: json.loads(x) if isinstance(x, str) else x
            )
        return df

    # ── PDF REPORTS LOG ───────────────────────────────────────────────────────

    def log_pdf_report(self, url: str, report_type: str,
                       file_path: str, file_size: int, modules: list):
        """Log every generated PDF report for the report history screen."""
        with _get_conn() as conn:
            conn.execute("""
                INSERT INTO pdf_reports
                    (url, run_at, report_type, file_path, file_size, modules)
                VALUES (?,?,?,?,?,?)
            """, (
                _norm_url(url), _now(), report_type,
                file_path, file_size, json.dumps(modules),
            ))

    def get_report_history(self, url: str = None) -> pd.DataFrame:
        """Return PDF report log — all URLs if url is None."""
        with _get_conn() as conn:
            if url:
                rows = conn.execute(
                    "SELECT * FROM pdf_reports WHERE url=? ORDER BY run_at DESC",
                    (_norm_url(url),)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM pdf_reports ORDER BY run_at DESC"
                ).fetchall()
        df = pd.DataFrame([dict(r) for r in rows])
        if not df.empty and "modules" in df.columns:
            df["modules"] = df["modules"].apply(
                lambda x: json.loads(x) if isinstance(x, str) else x
            )
        return df

    # ── CROSS-MODULE UTILITIES ────────────────────────────────────────────────

    def get_all_tracked_urls(self) -> list:
        """
        Return every unique URL ever analysed across all modules.
        Useful for a 'Recent Sites' dropdown on the Dashboard.
        """
        with _get_conn() as conn:
            tables_cols = [
                ("keyword_research", "url"),
                ("content_gaps",     "your_url"),
                ("rank_tracking",    "url"),
                ("site_audit",       "url"),
                ("backlinks",        "domain"),
                ("competitors",      "your_url"),
            ]
            urls = set()
            for table, col in tables_cols:
                rows = conn.execute(f"SELECT DISTINCT {col} FROM {table}").fetchall()
                urls.update(r[0] for r in rows)
        return sorted(urls)

    def get_site_summary(self, url: str) -> dict:
        """
        One-call summary of everything RankPilot knows about a URL.
        Used by the Dashboard home page to show a site health overview.
        Returns dict with keys: last_audit, last_rank_score, gap_count,
                                 keyword_count, backlink_count, report_count
        """
        url = _norm_url(url)
        with _get_conn() as conn:
            audit = conn.execute("""
                SELECT health_score, total_issues, run_at
                FROM site_audit WHERE url=? ORDER BY run_at DESC LIMIT 1
            """, (url,)).fetchone()

            rank = conn.execute("""
                SELECT AVG(health_score) as avg_hs, MAX(run_at) as last_run
                FROM rank_tracking WHERE url=?
            """, (url,)).fetchone()

            gap_count = conn.execute(
                "SELECT COUNT(*) as c FROM content_gaps WHERE your_url=?", (url,)
            ).fetchone()

            kw_count = conn.execute(
                "SELECT COUNT(*) as c FROM keyword_research WHERE url=?", (url,)
            ).fetchone()

            bl_count = conn.execute(
                "SELECT COUNT(*) as c FROM backlinks WHERE domain=?", (url,)
            ).fetchone()

            rpt_count = conn.execute(
                "SELECT COUNT(*) as c FROM pdf_reports WHERE url=?", (url,)
            ).fetchone()

        return {
            "last_audit_score":   dict(audit)["health_score"] if audit else None,
            "last_audit_issues":  dict(audit)["total_issues"] if audit else None,
            "last_audit_date":    dict(audit)["run_at"]       if audit else None,
            "rank_health_score":  round(dict(rank)["avg_hs"] or 0) if rank else 0,
            "last_rank_date":     dict(rank)["last_run"]      if rank else None,
            "gap_keyword_count":  dict(gap_count)["c"]        if gap_count else 0,
            "keyword_count":      dict(kw_count)["c"]         if kw_count else 0,
            "backlink_count":     dict(bl_count)["c"]         if bl_count else 0,
            "report_count":       dict(rpt_count)["c"]        if rpt_count else 0,
        }

    def get_db_stats(self) -> dict:
        """
        Admin stats about the database itself.
        Shows on the Dashboard settings panel.
        """
        with _get_conn() as conn:
            tables = ["keyword_research","content_gaps","rank_tracking",
                      "site_audit","backlinks","competitors",
                      "pdf_reports","crawl_cache"]
            counts = {}
            for t in tables:
                row = conn.execute(f"SELECT COUNT(*) as c FROM {t}").fetchone()
                counts[t] = row["c"]
        db_size = os.path.getsize(_DB_PATH) if os.path.exists(_DB_PATH) else 0
        return {
            "table_counts": counts,
            "total_rows":   sum(counts.values()),
            "db_size_kb":   round(db_size / 1024, 1),
            "db_path":      _DB_PATH,
        }

    def clear_table(self, table: str):
        """Delete all rows from a specific table. Used by the reset button."""
        allowed = {"keyword_research","content_gaps","rank_tracking",
                   "site_audit","backlinks","competitors",
                   "pdf_reports","crawl_cache"}
        if table not in allowed:
            raise ValueError(f"Unknown table: {table}")
        with _get_conn() as conn:
            conn.execute(f"DELETE FROM {table}")

    def clear_all(self):
        """Wipe all data. Used by 'Reset RankPilot' in settings."""
        with _get_conn() as conn:
            conn.executescript("""
                DELETE FROM keyword_research;
                DELETE FROM content_gaps;
                DELETE FROM rank_tracking;
                DELETE FROM site_audit;
                DELETE FROM backlinks;
                DELETE FROM competitors;
                DELETE FROM pdf_reports;
                DELETE FROM crawl_cache;
            """)


# ── Singleton instance — import this everywhere ───────────────────────────────
db = RankPilotDB()