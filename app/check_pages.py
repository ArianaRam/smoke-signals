#!/usr/bin/env python3
"""open every page once with the real letters, as an agent and as a person, before pressing Reload.

python3 check_pages.py      it writes nothing and is not counted as a look.
"""

import app as site

PAGES = ["/", "/guestbook", "/guestbook?page=2", "/noticeboard", "/footprints", "/new", "/peanuts", "/flowers", "/flowers/high-sa", "/flowers/high-sa.png", "/places", "/map", "/map.json", "/now",
         "/olivito", "/boards", "/boards?page=2", "/boards/table", "/boards/how", "/guestbook/sign", "/llms.txt",
         "/found", "/found/answers", "/sitemap.xml", "/feed.xml", "/robots.txt", "/.well-known/agent.json"]


def main():
    visitor = site.app.test_client()
    messages, replies = site.read_messages(), site.read_replies()
    letters = site.in_room(messages, "letters")
    pages = PAGES + [f"/guestbook/{m['id']}" for m in messages]
    pages += [f"/with/{site.urllib.parse.quote(p['who'].lower(), safe='')}" for p in site.regulars(letters, replies)]
    pages += [f"/boards/{host}" for host in site.read_boards()]
    bad = 0
    for page in pages:
        for who, headers in (("agent", {}), ("person", {"Sec-Fetch-Dest": "document"})):
            try:
                status = visitor.get(page, headers={"User-Agent": "uptime check", **headers}).status_code
            except Exception as e:
                status = f"{type(e).__name__}: {e}"
            if status != 200:
                bad += 1
                print("PROBLEM", who, page, status)
    print(f"{len(messages)} messages, {len(pages)} pages, each opened twice. problems: {bad}")
    print("shore:", "ready" if site.shore else "NOT LOADED, people would get plain text")
    print("map:", "ready" if site.agentmap else "NOT LOADED, /map would not be there")
    print("ALL GOOD, press Reload" if not bad and site.shore else "don't reload yet")


if __name__ == "__main__":
    site.app.testing = True
    main()
