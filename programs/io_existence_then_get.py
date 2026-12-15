"""Download the content of each of many generated document ids from a remote store, skipping ids that do not exist."""
import hashlib
import time

META = {"label": "io", "difficulty": "obvious", "cause": "every id is first checked with a separate existence call and then fetched with a second call, doubling the round trips"}

MISSING_EVERY = 7


def exists(doc_id):
    time.sleep(0.005)  # stands in for network latency
    return doc_id % MISSING_EVERY != 0


def get(doc_id):
    time.sleep(0.005)  # stands in for network latency
    if doc_id % MISSING_EVERY == 0:
        return None
    return hashlib.sha256(("doc-%d" % doc_id).encode()).hexdigest()[:10]


def download(ids):
    docs = {}
    for doc_id in ids:
        if exists(doc_id):
            docs[doc_id] = get(doc_id)
    return docs


def workload(scale):
    docs = download(range(60 * scale))
    return len(docs), hashlib.sha256("".join(docs[k] for k in sorted(docs)).encode()).hexdigest()[:16]
