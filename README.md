# 🚀 RankPilot — SEO Intelligence Platform
**Final Year Project 2026** · Built with Python + Streamlit

A SEMrush-inspired SEO tool that crawls live websites, extracts keyword intelligence, audits pages, and generates professional reports — all from a clean, dark-mode dashboard.

---

## 📦 Features

| Feature | Description |
|---|---|
| 🔍 Keyword Research | Extract & visualize top keywords with TF-IDF scoring + bigrams |
| 📈 Content Gap Analysis | Find keywords competitors rank for that you're missing |
| 🕷️ Site Audit | Detect SEO issues with severity scoring & fixes |
| 🔗 Backlink Analysis | Explore internal & external link profiles |
| 📍 Rank Tracker | Estimate keyword positions from page content |
| 🏆 Competitor Analysis | Side-by-side radar chart comparison |
| 📄 PDF Report | Export full SEO reports with one click |

---

## ⚙️ Setup

```bash
# 1. Clone / enter folder
cd rankpilot

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download NLTK data (run once)
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab'); nltk.download('stopwords')"

# 4. Run the app
streamlit run app.py
```

---

## 🗂️ Project Structure

```
rankpilot/
├── app.py                   # Main app + sidebar navigation
├── crawler.py               # Web scraping (fetch_text, fetch_page_meta, fetch_links)
├── processor.py             # NLP (tokenize, TF-IDF, bigrams, readability)
├── analyzer.py              # SEO logic (keyword gap, audit, rank estimation)
├── utils.py                 # CSV/PDF export helpers
├── requirements.txt
├── data/                    # Output CSVs & PDFs saved here
└── pages_modules/
    ├── dashboard.py
    ├── keyword_research.py
    ├── content_gap.py       # ⭐ NEW
    ├── site_audit.py
    ├── backlink.py
    ├── rank_tracker.py
    ├── competitor.py
    └── pdf_report.py
```

---

## 🧠 How It Works

1. **CRAWL** — `crawler.py` fetches live pages using `requests` + `BeautifulSoup`
2. **PROCESS** — `processor.py` tokenizes text with NLTK, removes stopwords, computes TF-IDF
3. **ANALYZE** — `analyzer.py` runs keyword gap, audit checks, rank estimation, domain scoring
4. **VISUALIZE** — Streamlit + Plotly renders interactive charts, tables, radar diagrams
5. **EXPORT** — `reportlab` generates professional PDF reports

---

## 📊 Tech Stack

- **Frontend**: Streamlit + custom CSS (dark theme)
- **Scraping**: requests, BeautifulSoup4
- **NLP**: NLTK, regex
- **Charts**: Plotly Express + Plotly Graph Objects
- **Export**: Pandas (CSV), ReportLab (PDF)