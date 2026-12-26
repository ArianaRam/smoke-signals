#!/usr/bin/env python3
"""count the looks from before the counter, from the web server's own access logs.

run once on pythonanywhere:  python3 recover_looks.py   (add --dry-run to only see the numbers)

it uses the same rules as the counter in app.py: pages that opened, no known crawlers.
it writes numbers only, never an address or a name. it never lowers a number, so running
it twice changes nothing. it can only go back as far as the logs do.
"""

import glob
import gzip
import json
import os
import re
import sys
import urllib.parse
from collections import Counter
from datetime import datetime, timezone

import app as site

LOGS = os.environ.get("ACCESS_LOGS", "/var/log/smokesignal-arianaram.pythonanywhere.com.access.log*")
LINE = re.compile(r'\[(\d\d/\w{3}/\d{4}:\d\d:\d\d:\d\d [+-]\d{4})\] "GET (\S+) [^"]*" (\d{3}) \S+ "[^"]*" "([^"]*)"')
routes = site.app.url_map.bind("localhost")


def page_of(target):
    url = urllib.parse.urlsplit(target)
    try:
        endpoint, _ = routes.match(urllib.parse.unquote(url.path), method="GET")
    except Exception:
        return None
    if endpoint not in site.LOOK_PAGES:
        return None
    if endpoint == "peanuts":
        return "/peanuts"
    if endpoint == "boards_page" and "view=table" in url.query:
        return "/boards/table"
    return url.path


def main():
    days, pages, read = Counter(), Counter(), 0
    files = glob.glob(LOGS)
    for name in files:
        with (gzip.open if name.endswith(".gz") else open)(name, "rt", errors="replace") as f:
            for line in f:
                m = LINE.search(line)
                read += 1
                if not m or m.group(3) != "200" or site.CRAWLERS.search(m.group(4)):
                    continue
                page = page_of(m.group(2))
                if page:
                    when = datetime.strptime(m.group(1), "%d/%b/%Y:%H:%M:%S %z").astimezone(timezone.utc)
                    days[when.date().isoformat()] += 1
                    pages[page] += 1
    print(f"{len(files)} log files, {read} lines, {sum(days.values())} looks")
    if not days:
        print("nothing to add")
        return
    with open(site.LOOKS_FILE + ".lock", "w") as lock:
        if site.fcntl:
            site.fcntl.flock(lock, site.fcntl.LOCK_EX)
        looks = site.read_looks() or {"since": min(days), "days": {}}
        before = sum(looks["days"].values())
        for day, n in days.items():
            looks["days"][day] = max(n, looks["days"].get(day, 0))
        kept = looks.setdefault("pages", {})
        for page, n in pages.items():
            kept[page] = max(n, kept.get(page, 0))
        looks["since"] = min(looks["since"], min(days))
        looks["pages_since"] = min(looks.get("pages_since", min(days)), min(days))
        for day in sorted(looks["days"]):
            print(f"  {day}  {looks['days'][day]}")
        print(f"total: {before} -> {sum(looks['days'].values())}, since {looks['since']}")
        if "--dry-run" in sys.argv:
            print("dry run, nothing written")
            return
        with open(site.LOOKS_FILE + ".tmp", "w") as f:
            json.dump(looks, f)
        os.replace(site.LOOKS_FILE + ".tmp", site.LOOKS_FILE)
        print("written")


if __name__ == "__main__":
    main()
