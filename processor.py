# =============================================================================
# RankPilot — processor.py
# Full NLP text processing engine using NLTK
# =============================================================================

import re
import math
import string
from collections import Counter

# ── NLTK Setup ─────────────────────────────────────────────────────────────────
try:
    import nltk
    from nltk.corpus   import stopwords
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.stem     import WordNetLemmatizer, PorterStemmer

    # Auto-download required NLTK data
    # Map resource to its correct search folder prefix to avoid redundant network attempts
    nltk_paths = {
        "punkt": "tokenizers/punkt",
        "punkt_tab": "tokenizers/punkt_tab",
        "stopwords": "corpora/stopwords",
        "wordnet": "corpora/wordnet",
        "averaged_perceptron_tagger": "taggers/averaged_perceptron_tagger",
    }
    for resource, path in nltk_paths.items():
        try:
            nltk.data.find(path)
        except LookupError:
            try:
                nltk.download(resource, quiet=True)
            except Exception:
                pass

    STOP      = set(stopwords.words("english"))
    LEMMATIZER = WordNetLemmatizer()
    STEMMER    = PorterStemmer()
    NLTK_OK    = True

except Exception:
    STOP       = set()
    NLTK_OK    = False


# ── Extended Stopwords ─────────────────────────────────────────────────────────
EXTRA_STOP = {
    # Common web / SEO noise
    "also","would","could","should","may","might","will","shall",
    "must","can","need","like","just","even","well","much","one",
    "two","three","new","get","use","make","take","know","think",
    "see","come","go","say","way","thing","time","year","people",
    "good","great","best","more","many","www","http","https","com",
    "html","php","amp","utm","source","medium","campaign","nbsp",
    # Extra filler
    "page","click","read","learn","find","help","us","our","your",
    "their","they","them","this","that","these","those","here","there",
    "with","from","have","been","were","what","when","where","which",
    "who","how","why","all","any","some","each","every","both","few",
    "more","most","other","into","than","then","about","above","after",
    "before","between","through","during","without",
    # UI / nav / generic web chrome — frequently pollute content gap results
    "view","views","design","designs","logo","logos","mobile","dashboard",
    "dashboards","menu","menus","icon","icons","button","buttons","link",
    "links","home","header","footer","sidebar","section","sections",
    "contact","about","services","service","privacy","policy","terms",
    "login","signup","register","account","profile","settings","search",
    "share","social","email","phone","address","map","blog","news",
    "free","trial","plan","plans","price","pricing","subscribe","download",
    "upload","submit","send","cancel","close","open","next","back","prev",
    "previous","skip","continue","start","stop","add","remove","delete",
    "edit","save","update","create","manage","list","grid","table","card",
    "image","images","video","videos","photo","photos","gallery","slider",
    "banner","popup","modal","form","input","select","checkbox","radio",
    "text","title","label","value","data","item","items","result","results",
    "loading","error","success","warning","info","message","notification",
    "tab","tabs","panel","panels","row","rows","column","columns","box",
    "container","wrapper","content","contents","body","main","nav","top",
    "left","right","center","bottom","size","color","style","class","type",
    "name","date","number","count","total","show","hide","toggle","sort",
    "filter","reset","clear","copy","paste","cut","bold","italic","line",
}
STOP.update(EXTRA_STOP)


# ── Core Tokeniser ─────────────────────────────────────────────────────────────

def tokenize(text: str) -> list:
    """
    Full NLP tokenisation pipeline:
    1. Lowercase
    2. Remove URLs
    3. Remove non-alpha characters
    4. NLTK word_tokenize (fallback: split)
    5. Filter: alpha only, length > 2, not in stopwords
    """
    if not text:
        return []

    text = text.lower()
    text = re.sub(r"https?://\S+",    " ", text)   # remove URLs
    text = re.sub(r"www\.\S+",        " ", text)   # remove www.x
    text = re.sub(r"\S+@\S+",         " ", text)   # remove emails
    text = re.sub(r"[^a-z\s]",        " ", text)   # keep only letters
    text = re.sub(r"\s+",             " ", text).strip()

    try:
        tokens = word_tokenize(text) if NLTK_OK else text.split()
    except Exception:
        tokens = text.split()

    return [
        t for t in tokens
        if t.isalpha()
        and len(t) > 2
        and t not in STOP
    ]


def process_text(text: str) -> list:
    """Main entry point — returns clean token list from raw text."""
    return tokenize(text)


# ── Lemmatization & Stemming ───────────────────────────────────────────────────

def lemmatize_tokens(tokens: list) -> list:
    """Apply WordNet lemmatization to a token list."""
    if not NLTK_OK:
        return tokens
    return [LEMMATIZER.lemmatize(t) for t in tokens]


def stem_tokens(tokens: list) -> list:
    """Apply Porter stemming to a token list."""
    if not NLTK_OK:
        return tokens
    return [STEMMER.stem(t) for t in tokens]


def process_text_lemmatized(text: str) -> list:
    """Tokenise then lemmatize — best for keyword analysis."""
    return lemmatize_tokens(tokenize(text))


def process_text_stemmed(text: str) -> list:
    """Tokenise then stem — useful for grouping variants."""
    return stem_tokens(tokenize(text))


# ── N-Grams ────────────────────────────────────────────────────────────────────

def get_bigrams(tokens: list) -> list:
    """Return list of bigram strings from token list."""
    if len(tokens) < 2:
        return []
    return [f"{tokens[i]} {tokens[i+1]}" for i in range(len(tokens) - 1)]


def get_trigrams(tokens: list) -> list:
    """Return list of trigram strings from token list."""
    if len(tokens) < 3:
        return []
    return [f"{tokens[i]} {tokens[i+1]} {tokens[i+2]}" for i in range(len(tokens) - 2)]


def get_ngrams(tokens: list, n: int = 2) -> list:
    """Return list of n-gram strings for any n."""
    if len(tokens) < n:
        return []
    return [" ".join(tokens[i:i+n]) for i in range(len(tokens) - n + 1)]


def top_ngrams(tokens: list, n: int = 2, top: int = 20) -> list:
    """Return top n-grams as (phrase, count) list."""
    grams = get_ngrams(tokens, n)
    return Counter(grams).most_common(top)


# ── TF-IDF ─────────────────────────────────────────────────────────────────────

def tf_idf_score(tokens: list) -> dict:
    """
    Compute TF score for a single document.
    (Single-document TF: term_freq / total_terms * 100)
    Returns {word: score}.
    """
    if not tokens:
        return {}
    freq  = Counter(tokens)
    total = max(len(tokens), 1)
    return {w: round(freq[w] / total * 100, 4) for w in freq}


def tf_idf_multi(corpus: list) -> list:
    """
    Compute proper TF-IDF across multiple documents.
    corpus = list of token lists.
    Returns list of dicts {term, tf, idf, tfidf} for first document.
    """
    if not corpus or not corpus[0]:
        return []

    N           = len(corpus)
    doc_tokens  = corpus[0]
    tf_map      = Counter(doc_tokens)
    total       = max(len(doc_tokens), 1)

    # Document frequency across all docs
    df_map = {}
    for doc in corpus:
        for term in set(doc):
            df_map[term] = df_map.get(term, 0) + 1

    results = []
    for term, count in tf_map.items():
        tf   = count / total
        idf  = math.log((N + 1) / (df_map.get(term, 0) + 1)) + 1
        results.append({
            "term":   term,
            "tf":     round(tf,   4),
            "idf":    round(idf,  4),
            "tfidf":  round(tf * idf, 6),
        })

    results.sort(key=lambda x: -x["tfidf"])
    return results[:50]


# ── Readability ────────────────────────────────────────────────────────────────

def compute_readability(text: str) -> dict:
    """
    Compute readability statistics for a piece of text.
    Returns dict with words, sentences, avg_sentence_len,
    flesch_score, and a readability label.
    """
    if not text:
        return {
            "words":            0,
            "sentences":        0,
            "avg_sentence_len": 0,
            "flesch_score":     0,
            "label":            "N/A",
        }

    # Sentence splitting
    try:
        sentences = sent_tokenize(text) if NLTK_OK else re.split(r"[.!?]+", text)
    except Exception:
        sentences = re.split(r"[.!?]+", text)
    sentences = [s.strip() for s in sentences if s.strip()]

    words    = text.split()
    n_words  = len(words)
    n_sents  = max(len(sentences), 1)
    avg_len  = round(n_words / n_sents, 1)

    # Syllable count (simple heuristic)
    def syllables(word):
        word  = word.lower().strip(".:;?!")
        count = len(re.findall(r"[aeiou]+", word))
        if word.endswith("e"):
            count = max(1, count - 1)
        return max(1, count)

    total_syllables = sum(syllables(w) for w in words)
    asw = total_syllables / max(n_words, 1)
    asl = n_words / n_sents

    # Flesch Reading Ease
    flesch = round(206.835 - 1.015 * asl - 84.6 * asw, 1)
    flesch = max(0, min(100, flesch))

    # Label
    if flesch >= 70:
        label = "Easy"
    elif flesch >= 50:
        label = "Moderate"
    elif flesch >= 30:
        label = "Hard"
    else:
        label = "Very Hard"

    return {
        "words":            n_words,
        "sentences":        n_sents,
        "avg_sentence_len": avg_len,
        "flesch_score":     flesch,
        "label":            label,
    }


# ── Keyword Frequency ──────────────────────────────────────────────────────────

def word_frequency(tokens: list, top_n: int = 50) -> dict:
    """Return {word: count} dict sorted by frequency."""
    return dict(Counter(tokens).most_common(top_n))


def keyword_density_map(tokens: list) -> dict:
    """Return {word: density_%} for all tokens."""
    freq  = Counter(tokens)
    total = max(len(tokens), 1)
    return {w: round(c / total * 100, 2) for w, c in freq.items()}


# ── Sentiment Analysis ─────────────────────────────────────────────────────────

def sentiment_score(tokens: list) -> dict:
    """
    Simple lexicon-based sentiment analysis.
    Returns {polarity: float, label: str, pos_count: int, neg_count: int}.
    """
    pos_words = {
        "good","great","excellent","best","amazing","wonderful","perfect",
        "love","fast","easy","helpful","awesome","top","leading","pro",
        "fantastic","outstanding","superb","quality","reliable","trusted",
    }
    neg_words = {
        "bad","worst","terrible","slow","broken","error","fail","poor",
        "hate","useless","difficult","hard","problem","issue","bug",
        "awful","horrible","pathetic","wrong","dangerous","unsafe",
    }

    pos   = sum(1 for t in tokens if t in pos_words)
    neg   = sum(1 for t in tokens if t in neg_words)
    total = max(pos + neg, 1)

    polarity = (pos - neg) / total
    label    = (
        "Positive" if polarity >  0.1 else
        "Negative" if polarity < -0.1 else
        "Neutral"
    )

    return {
        "polarity":  round(polarity, 3),
        "label":     label,
        "pos_count": pos,
        "neg_count": neg,
    }


# ── Content Summary ────────────────────────────────────────────────────────────

def content_summary(text: str) -> dict:
    """
    Full content analysis in one call.
    Returns combined readability, keyword, and sentiment data.
    """
    tokens      = process_text(text)
    lemmatized  = lemmatize_tokens(tokens)
    readability = compute_readability(text)
    top_kw      = word_frequency(lemmatized, top_n=20)
    tfidf       = tf_idf_score(lemmatized)
    sentiment   = sentiment_score(lemmatized)
    bigrams_top = top_ngrams(lemmatized, n=2, top=10)
    trigrams_top= top_ngrams(lemmatized, n=3, top=5)

    return {
        "token_count":    len(tokens),
        "unique_tokens":  len(set(tokens)),
        "readability":    readability,
        "top_keywords":   top_kw,
        "tfidf_scores":   tfidf,
        "sentiment":      sentiment,
        "top_bigrams":    bigrams_top,
        "top_trigrams":   trigrams_top,
    }