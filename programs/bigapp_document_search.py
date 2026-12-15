"""Document search service: fetch article metadata remotely, tokenise, build an index, answer ranked queries and report."""
import hashlib
import random
import re
import time

META = {"label": "mixed", "difficulty": "subtle", "cause": "article metadata is fetched one document at a time (waiting on latency), and every query then scores every document by re-counting terms in its text instead of using the index (CPU)"}

VOCAB = ["alpha", "bravo", "cargo", "delta", "echo", "forest", "garden", "harbor", "island", "jungle",
         "kernel", "lantern", "marble", "nectar", "orchid", "pepper", "quartz", "river", "saddle", "timber",
         "umber", "velvet", "walnut", "xenon", "yonder", "zephyr"]
STOP = {"the", "and", "of", "to", "in"}


# ---------------------------------------------------------------- corpus
def make_corpus(n_docs, seed=13):
    rnd = random.Random(seed)
    words = VOCAB + ["%s%d" % (w, k) for w in VOCAB[:10] for k in range(12)]
    corpus = []
    for d in range(n_docs):
        n = rnd.randrange(60, 140)
        text = " ".join(rnd.choice(words) if rnd.random() > 0.15 else rnd.choice(sorted(STOP)) for _ in range(n))
        corpus.append({"id": d, "text": text})
    return corpus


def make_queries(n_queries, seed=14):
    rnd = random.Random(seed)
    words = VOCAB + ["%s%d" % (w, k) for w in VOCAB[:10] for k in range(12)]
    return [[rnd.choice(words) for _ in range(rnd.randrange(1, 4))] for _ in range(n_queries)]


# ---------------------------------------------------------------- remote metadata
def fetch_metadata(doc_id):
    time.sleep(0.003)  # stands in for the metadata service round trip
    h = hashlib.sha256(("meta-%d" % doc_id).encode()).digest()
    return {"author": "a%d" % (h[0] % 40), "year": 1990 + h[1] % 35, "boost": 1 + h[2] % 3}


def fetch_all_metadata(corpus):
    return {doc["id"]: fetch_metadata(doc["id"]) for doc in corpus}


# ---------------------------------------------------------------- text processing
def tokenize(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


def build_index(corpus):
    index = {}
    for doc in corpus:
        for pos, tok in enumerate(tokenize(doc["text"])):
            index.setdefault(tok, {}).setdefault(doc["id"], []).append(pos)
    return index


def index_stats(index):
    terms = len(index)
    postings = sum(len(p) for p in index.values())
    longest = max(len(p) for p in index.values())
    return terms, postings, longest


# ---------------------------------------------------------------- ranking
def score_document(doc, terms, meta):
    tokens = tokenize(doc["text"])
    score = 0
    for term in terms:
        score += tokens.count(term)
    return score * meta["boost"]


def search(corpus, metadata, terms, k=5):
    scored = []
    for doc in corpus:
        s = score_document(doc, terms, metadata[doc["id"]])
        if s > 0:
            scored.append((-s, doc["id"]))
    scored.sort()
    return [doc_id for _s, doc_id in scored[:k]]


def author_counts(metadata, doc_ids):
    counts = {}
    for d in doc_ids:
        a = metadata[d]["author"]
        counts[a] = counts.get(a, 0) + 1
    return counts


def year_span(metadata, doc_ids):
    years = [metadata[d]["year"] for d in doc_ids]
    return (min(years), max(years)) if years else (0, 0)


# ---------------------------------------------------------------- report
def run_queries(corpus, metadata, queries):
    results = []
    for terms in queries:
        results.append(search(corpus, metadata, terms))
    return results


def summarise(results, metadata):
    hits = sum(len(r) for r in results)
    empty = sum(1 for r in results if not r)
    top = {}
    for r in results:
        if r:
            top[r[0]] = top.get(r[0], 0) + 1
    best = sorted(top.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    authors = {}
    for r in results:
        for a, c in author_counts(metadata, r).items():
            authors[a] = authors.get(a, 0) + c
    return hits, empty, best, sorted(authors.items(), key=lambda kv: (-kv[1], kv[0]))[:3]


def workload(scale):
    corpus = make_corpus(90 * scale)
    queries = make_queries(420 * scale)
    metadata = fetch_all_metadata(corpus)
    index = build_index(corpus)
    stats = index_stats(index)
    results = run_queries(corpus, metadata, queries)
    summary = summarise(results, metadata)
    digest = hashlib.sha256(repr(results).encode()).hexdigest()[:12]
    return digest, stats, summary, year_span(metadata, list(metadata))
