"""Download every page of several feeds and combine the page contents into one checksum."""
import hashlib
import time

META = {"label": "io", "difficulty": "subtle", "cause": "feeds are fetched strictly one after another although they are independent; each page waits on network latency"}


def fetch_page(feed, page):
    time.sleep(0.006)  # stands in for network latency
    digest = hashlib.sha256(("%s/%d" % (feed, page)).encode()).digest()
    return list(digest[:8]), digest[8] % 8 != 0


def crawl(feed):
    page = 0
    collected = []
    while True:
        items, more = fetch_page(feed, page)
        collected.extend(items)
        if not more:
            break
        page += 1
    return collected


def workload(scale):
    total = 0
    pages = 0
    for k in range(24 * scale):
        items = crawl("feed-%d" % k)
        total += sum(items) * (k + 1)
        pages += len(items) // 8
    return total, pages
