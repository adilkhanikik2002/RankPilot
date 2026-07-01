# =============================================================================
# RankPilot — crawler.py
# Full web crawler using Requests + BeautifulSoup
# =============================================================================

import re
import time
import requests
from bs4           import BeautifulSoup
from urllib.parse  import urljoin, urlparse

# ── Default Headers ────────────────────────────────────────────────────────────
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept":          "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate",
    "Connection":      "keep-alive",
}

TIMEOUT     = 12
CRAWL_DELAY = 0.5   # seconds between requests


# ── URL Helpers ────────────────────────────────────────────────────────────────

def normalise_url(url: str) -> str:
    """Ensure URL has https:// scheme."""
    url = url.strip()
    if url and not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def is_valid_url(url: str) -> bool:
    """Check if URL has a valid scheme and netloc."""
    try:
        p = urlparse(url)
        return p.scheme in ("http", "https") and bool(p.netloc)
    except Exception:
        return False


def get_domain(url: str) -> str:
    """Extract bare domain from URL."""
    try:
        return urlparse(normalise_url(url)).netloc
    except Exception:
        return url


# ── Fetch Raw HTML ─────────────────────────────────────────────────────────────

def fetch_html(url: str) -> tuple:
    """
    Fetch raw HTML from a URL.
    Returns (html_string, status_code, final_url).
    Returns ("", 0, url) on failure.
    """
    url = normalise_url(url)
    try:
        resp = requests.get(
            url, headers=HEADERS,
            timeout=TIMEOUT,
            allow_redirects=True,
        )
        return resp.text, resp.status_code, resp.url
    except requests.exceptions.Timeout:
        return "", 408, url
    except requests.exceptions.ConnectionError:
        return "", 0, url
    except Exception:
        return "", 0, url


# ── Fetch Clean Text ───────────────────────────────────────────────────────────

def fetch_text(url: str) -> str:
    """
    Fetch and return clean visible text from a URL.
    Strips script, style, nav, footer, header, aside tags.
    Returns empty string on failure.
    Uses RankPilot DB cache — same URL is only crawled once per 30 minutes.
    """
    try:
        from database import db as _db
        _cached = _db.get_cached_crawl(url)
        if _cached:
            return _cached
    except Exception:
        pass

    html, status, _ = fetch_html(url)
    if not html:
        return ""

    try:
        soup = BeautifulSoup(html, "html.parser")

        # Remove non-content tags
        for tag in soup(["script", "style", "nav", "footer",
                          "header", "aside", "noscript", "iframe",
                          "form", "button", "meta", "link"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)

        # Normalise whitespace
        text = re.sub(r"\s+", " ", text).strip()

        # Cache in DB for reuse by other modules
        try:
            from database import db as _db
            if text:
                _db.cache_crawl(url, text)
        except Exception:
            pass

        return text

    except Exception:
        return ""


# ── Fetch Page Metadata ────────────────────────────────────────────────────────

def fetch_page_meta(url: str) -> dict:
    """
    Fetch and parse full SEO metadata from a URL using BeautifulSoup.

    Returns dict with:
        url, status_code, load_ok,
        title, description, canonical, robots,
        h1, h2, h3, links, images,
        word_count, og_title, og_description, og_image,
        schema_count, lang
    """
    url = normalise_url(url)
    meta = {
        "url":            url,
        "status_code":    0,
        "load_ok":        False,
        "title":          "",
        "description":    "",
        "canonical":      "",
        "robots":         "index, follow",
        "h1":             [],
        "h2":             [],
        "h3":             [],
        "links":          [],
        "images":         0,
        "images_no_alt":  0,
        "word_count":     0,
        "og_title":       "",
        "og_description": "",
        "og_image":       "",
        "schema_count":   0,
        "lang":           "",
    }

    html, status, final_url = fetch_html(url)
    meta["status_code"] = status
    meta["url"]         = final_url

    if not html or status != 200:
        return meta

    try:
        soup = BeautifulSoup(html, "html.parser")

        # ── Title ──────────────────────────────────────────────────────────────
        title_tag    = soup.find("title")
        meta["title"]= title_tag.get_text(strip=True) if title_tag else ""

        # ── Meta Description ───────────────────────────────────────────────────
        desc_tag = (
            soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)}) or
            soup.find("meta", attrs={"property": "og:description"})
        )
        meta["description"] = desc_tag.get("content", "").strip() if desc_tag else ""

        # ── Canonical ──────────────────────────────────────────────────────────
        can_tag = soup.find("link", rel=re.compile(r"canonical", re.I))
        meta["canonical"] = can_tag.get("href", "").strip() if can_tag else ""

        # ── Robots Meta ────────────────────────────────────────────────────────
        robots_tag = soup.find("meta", attrs={"name": re.compile(r"^robots$", re.I)})
        meta["robots"] = robots_tag.get("content", "index, follow").strip() if robots_tag else "index, follow"

        # ── Language ───────────────────────────────────────────────────────────
        html_tag = soup.find("html")
        meta["lang"] = html_tag.get("lang", "") if html_tag else ""

        # ── Headings ───────────────────────────────────────────────────────────
        meta["h1"] = [h.get_text(strip=True) for h in soup.find_all("h1")]
        meta["h2"] = [h.get_text(strip=True) for h in soup.find_all("h2")]
        meta["h3"] = [h.get_text(strip=True) for h in soup.find_all("h3")]

        # ── Links ──────────────────────────────────────────────────────────────
        meta["links"] = [
            a.get("href", "") for a in soup.find_all("a", href=True)
            if a.get("href", "").strip()
        ]

        # ── Images ─────────────────────────────────────────────────────────────
        all_imgs         = soup.find_all("img")
        meta["images"]   = len(all_imgs)
        meta["images_no_alt"] = sum(
            1 for img in all_imgs
            if not img.get("alt", "").strip()
        )

        # ── Open Graph ─────────────────────────────────────────────────────────
        og_title = soup.find("meta", property="og:title")
        og_desc  = soup.find("meta", property="og:description")
        og_img   = soup.find("meta", property="og:image")
        meta["og_title"]       = og_title.get("content","").strip() if og_title else ""
        meta["og_description"] = og_desc.get("content", "").strip() if og_desc  else ""
        meta["og_image"]       = og_img.get("content",  "").strip() if og_img   else ""

        # ── Schema Markup ──────────────────────────────────────────────────────
        meta["schema_count"] = len(
            soup.find_all("script", type="application/ld+json")
        )

        # ── Word Count ─────────────────────────────────────────────────────────
        for tag in soup(["script", "style", "nav",
                          "footer", "header", "noscript"]):
            tag.decompose()
        body_text        = soup.get_text(separator=" ", strip=True)
        meta["word_count"] = len(body_text.split())

        meta["load_ok"] = True

    except Exception as e:
        meta["load_ok"] = False

    return meta


# ── Fetch Links (Internal + External) ─────────────────────────────────────────

def fetch_links(url: str, limit: int = 50) -> tuple:
    """
    Extract internal and external links from a page.

    Returns (internal_links, external_links) as two lists of strings.
    Deduped and limited to `limit` per category.
    """
    url  = normalise_url(url)
    base = urlparse(url).netloc

    internal, external = set(), set()

    html, status, _ = fetch_html(url)
    if not html:
        return [], []

    try:
        soup = BeautifulSoup(html, "html.parser")

        for a in soup.find_all("a", href=True):
            href   = a["href"].strip()
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue

            full   = urljoin(url, href)
            parsed = urlparse(full)

            if not parsed.scheme in ("http", "https"):
                continue
            if parsed.netloc == base:
                internal.add(full)
            else:
                external.add(full)

    except Exception:
        pass

    return list(internal)[:limit], list(external)[:limit]


# ── Crawl Entire Site (BFS) ────────────────────────────────────────────────────

def crawl_site(start_url: str, max_pages: int = 20,
               progress_cb=None) -> list:
    """
    BFS site crawler — crawls pages within the same domain.

    Parameters
    ----------
    start_url   : seed URL
    max_pages   : maximum pages to crawl
    progress_cb : optional callable(current, total, current_url)

    Returns
    -------
    list of page meta dicts from fetch_page_meta()
    """
    start_url = normalise_url(start_url)
    domain    = urlparse(start_url).netloc

    visited = set()
    queue   = [start_url]
    results = []

    # File extensions to skip
    SKIP_EXT = {
        ".jpg",".jpeg",".png",".gif",".svg",".webp",".ico",
        ".pdf",".zip",".tar",".gz",".mp4",".mp3",".avi",
        ".css",".js",".json",".xml",".txt",".woff",".ttf",
    }

    while queue and len(visited) < max_pages:
        url = queue.pop(0)

        if url in visited:
            continue

        # Skip binary file extensions
        path = urlparse(url).path.lower()
        if any(path.endswith(ext) for ext in SKIP_EXT):
            continue

        visited.add(url)

        if progress_cb:
            progress_cb(len(visited), max_pages, url)

        meta = fetch_page_meta(url)
        results.append(meta)

        # Discover new internal links
        if meta.get("load_ok"):
            for link in meta.get("links", []):
                full   = urljoin(url, link)
                parsed = urlparse(full)

                if (parsed.netloc == domain
                        and full not in visited
                        and full not in queue
                        and parsed.scheme in ("http", "https")):
                    queue.append(full)

        time.sleep(CRAWL_DELAY)

    return results


# ── Check Broken Links ─────────────────────────────────────────────────────────

def check_broken_links(links: list, limit: int = 20) -> list:
    """
    Check a list of URLs for broken status (4xx / 5xx).

    Returns list of dicts: {url, status_code, broken, reason}.
    """
    results = []
    for url in links[:limit]:
        url = normalise_url(url)
        status_code = 0
        broken = True
        reason = "Unknown Error"
        try:
            resp   = requests.head(
                url, headers=HEADERS,
                timeout=8, allow_redirects=True,
            )
            status_code = resp.status_code
            broken = status_code >= 400
            reason = f"HTTP {status_code}"
        except requests.exceptions.Timeout:
            reason = "Timeout"
        except requests.exceptions.ConnectionError:
            reason = "Connection Error"
        except Exception as e:
            reason = str(e)[:50]

        results.append({
            "url":         url,
            "status_code": status_code,
            "broken":      broken,
            "reason":      reason,
        })

        time.sleep(0.2)

    return results


# ── Page Speed Estimate ────────────────────────────────────────────────────────

def estimate_page_speed(url: str) -> dict:
    """
    Estimate page load speed by measuring actual response time.
    Returns {load_time_ms, size_kb, rating, color}.
    """
    url = normalise_url(url)
    try:
        import time as _time
        start  = _time.time()
        resp   = requests.get(url, headers=HEADERS, timeout=15, stream=True)
        content = resp.content
        elapsed = round((_time.time() - start) * 1000, 0)   # ms
        size_kb = round(len(content) / 1024, 1)

        if elapsed < 1000:
            rating, color = "Fast",   "#22c55e"
        elif elapsed < 2500:
            rating, color = "Average","#f59e0b"
        else:
            rating, color = "Slow",   "#ef4444"

        return {
            "load_time_ms": int(elapsed),
            "size_kb":      size_kb,
            "rating":       rating,
            "color":        color,
        }
    except Exception:
        return {
            "load_time_ms": 0,
            "size_kb":      0,
            "rating":       "Unknown",
            "color":        "#6b7280",
        }