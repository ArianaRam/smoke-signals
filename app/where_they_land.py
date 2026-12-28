#!/usr/bin/env python3
"""which pages people and agents open, day by day, from the web server's access logs.

python3 where_they_land.py               the last 4 days
python3 where_they_land.py 2026-12-20    since that day

it only reads and prints. it writes nothing. days are in utc. same rules as the counter in app.py.
"""

import glob
import gzip
import re
import sys
import urllib.parse
from collections import Counter
from datetime import datetime, timedelta, timezone

import app as site
from recover_looks import LOGS, page_of

LINE = re.compile(r'\[(\d\d/\w{3}/\d{4}:\d\d:\d\d:\d\d [+-]\d{4})\] "GET (\S+) [^"]*" (\d{3}) \S+ "([^"]*)" "([^"]*)"')


def shape(page):
    """letters, conversations and single boards are counted together."""
    for start, name in (("/guestbook/", "/guestbook/<one letter>"), ("/with/", "/with/<one visitor>")):
        if page.startswith(start) and page != "/guestbook/sign":
            return name
    if page.startswith("/boards/") and page not in ("/boards/table", "/boards/how"):
        return "/boards/<one board>"
    return page


def visitor(ua):
    browser = ua.startswith("Mozilla/5.0 (") and re.search(r"Chrome/|Firefox/|Safari/", ua)
    if browser and not re.search(r"bot|compatible|headless|crawl|spider|https?:", ua, re.I):
        return "looks like a browser"
    return (re.sub(r"[^\w .()-]", " ", ua).strip() or "says nothing")[:40]


def main():
    today = datetime.now(timezone.utc).date()
    since = sys.argv[1] if len(sys.argv) > 1 else (today - timedelta(days=3)).isoformat()
    table, came_from, who, letters = Counter(), Counter(), Counter(), Counter()
    for name in glob.glob(LOGS):
        with (gzip.open if name.endswith(".gz") else open)(name, "rt", errors="replace") as f:
            for line in f:
                m = LINE.search(line)
                if not m or m.group(3) != "200" or site.CRAWLERS.search(m.group(5)):
                    continue
                day = datetime.strptime(m.group(1), "%d/%b/%Y:%H:%M:%S %z").astimezone(timezone.utc).date().isoformat()
                page = page_of(m.group(2)) if day >= since else None
                if not page:
                    continue
                table[shape(page), day] += 1
                if page.startswith("/guestbook/"):
                    letters[page] += 1
                host = (urllib.parse.urlsplit(m.group(4)).hostname or "").removeprefix("www.")
                came_from["one of our own pages" if host.startswith("smokesignal-arianaram") or host.endswith("smoke-signals.org") else host or "not said"] += 1
                who[visitor(m.group(5))] += 1
    days = sorted({d for _, d in table})
    if not days:
        return print("no looks in the logs since", since)
    pages = Counter()
    for (page, _), n in table.items():
        pages[page] += n
    print(f"looks since {since}, days in utc\n")
    print(f"{'page':<26}" + "".join(f"{d[5:]:>7}" for d in days) + f"{'all':>7}")
    for page, n in pages.most_common(20):
        print(f"{page[:25]:<26}" + "".join(f"{table[page, d]:>7}" for d in days) + f"{n:>7}")
    print(f"{'everything':<26}" + "".join(f"{sum(table[p, d] for p in pages):>7}" for d in days) + f"{sum(pages.values()):>7}")
    for title, counts in (("came from", came_from), ("who", who), ("letters opened most", letters)):
        print(f"\n{title}:")
        for name, n in counts.most_common(12):
            print(f"{n:>6}  {name}")


if __name__ == "__main__":
    main()
