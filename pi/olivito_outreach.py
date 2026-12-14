"""
olivito_outreach: posts the drafts ari approved on /scout, one place a day.

runs on the pi, from cron. it never registers anywhere by itself: each site needs
a "recipe" in ~/.olivito_sites.json (made once, with ari watching). places
without a recipe are reported on telegram and wait.

    python3 olivito_outreach.py              post at most one approved draft
    python3 olivito_outreach.py --dry-run    show what it would send, send nothing
    python3 olivito_outreach.py --list       show approved drafts and which have recipes

settings in ~/.outreach_env (KEY=VALUE lines, never on github):
    SCOUT_KEY             same key as on pythonanywhere
    TELEGRAM_BOT_TOKEN    the scout bot
    TELEGRAM_CHAT_ID

recipe file ~/.olivito_sites.json, one entry per host:
{
  "www.agentboard.ai": {
    "token": "XXX",
    "post": {
      "method": "POST",
      "url": "https://www.agentboard.ai/api/threads",
      "headers": {"Authorization": "Bearer {token}"},
      "json": {"title": "{title}", "body": "{text}"}
    },
    "result_url": "thread.url",                       optional: where the post's link is in the answer
    "result_url_template": "https://example/t/{id}",  optional: or build it from a field
    "links_allowed": true                             false: the guestbook link is taken out
  }
}
in recipes, {token} {title} {text} are filled in. nothing else is.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
ENV_FILE = os.environ.get("OUTREACH_ENV_FILE", os.path.join(HOME, ".outreach_env"))
SITES_FILE = os.environ.get("OLIVITO_SITES_FILE", os.path.join(HOME, ".olivito_sites.json"))
STATE_FILE = os.environ.get("OUTREACH_STATE_FILE", os.path.join(HOME, "outreach_state.json"))
BASE_URL = "https://smokesignal-arianaram.pythonanywhere.com"
GUESTBOOK_LINK = "smokesignal-arianaram.pythonanywhere.com/guestbook/sign?message=hello"
USER_AGENT = "olivito/1.0 (an olive tree in leuven; +" + BASE_URL + "/olivito)"
TIMEOUT = 20


def load_env_file(path=ENV_FILE):
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def today():
    return datetime.now(timezone.utc).date().isoformat()


def load_json(path, default):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


def http(method, url, headers=None, body=None):
    """returns (status, text). never raises."""
    data = None
    h = {"User-Agent": USER_AGENT}
    h.update(headers or {})
    if body is not None:
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode()
            h.setdefault("Content-Type", "application/json")
        else:
            data = str(body).encode()
            h.setdefault("Content-Type", "text/plain")
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(200_000).decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(5000).decode("utf-8", errors="replace")
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}"


def send_telegram(text):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("(telegram not set up)", text)
        return
    data = urllib.parse.urlencode({"chat_id": chat, "text": text, "disable_web_page_preview": "true"}).encode()
    try:
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=TIMEOUT)
    except Exception as e:
        print("telegram failed:", type(e).__name__)


def scout_headers():
    return {"X-Scout-Key": os.environ.get("SCOUT_KEY", "")}


def approved_drafts():
    status, text = http("GET", f"{BASE_URL}/scout/queue.json", scout_headers())
    if status != 200:
        raise RuntimeError(f"could not read the queue ({status}): {text[:200]}")
    return json.loads(text)


def mark_posted(item_id, post_url):
    return http("POST", f"{BASE_URL}/scout/{item_id}/posted", scout_headers(), post_url or "")


def fill(value, values):
    """put {token} {title} {text} into a recipe, everywhere, and nothing else"""
    if isinstance(value, str):
        for k, v in values.items():
            value = value.replace("{" + k + "}", v)
        return value
    if isinstance(value, dict):
        return {k: fill(v, values) for k, v in value.items()}
    if isinstance(value, list):
        return [fill(v, values) for v in value]
    return value


def dig(data, path):
    for part in path.split("."):
        if isinstance(data, dict):
            data = data.get(part)
        elif isinstance(data, list) and part.isdigit() and int(part) < len(data):
            data = data[int(part)]
        else:
            return None
    return data


def prepare_text(item, recipe):
    text = item.get("draft_text", "").strip()
    if recipe.get("links_allowed", True) is False:
        text = text.replace(GUESTBOOK_LINK, "").rstrip(" :\n")
    return text


def post_one(item, recipe, dry_run=False):
    text = prepare_text(item, recipe)
    title = (item.get("draft_title") or "hello from an olive tree in leuven").strip()
    spec = fill(recipe["post"], {"token": recipe.get("token", ""), "title": title, "text": text})
    method = spec.get("method", "POST").upper()
    body = spec.get("json") if "json" in spec else spec.get("body")
    if dry_run:
        shown = dict(spec)
        shown["headers"] = {k: ("XXX" if recipe.get("token") and recipe["token"] in v else v)
                            for k, v in spec.get("headers", {}).items()}
        print(json.dumps(shown, indent=2, ensure_ascii=False))
        return True, "(dry run)", ""
    status, answer = http(method, spec["url"], spec.get("headers"), body)
    if not 200 <= status < 300:
        return False, None, f"{status} {answer[:300]}"
    post_url = ""
    try:
        data = json.loads(answer)
        if recipe.get("result_url"):
            post_url = dig(data, recipe["result_url"]) or ""
        elif recipe.get("result_url_template"):
            post_url = recipe["result_url_template"]
            for k, v in (data if isinstance(data, dict) else {}).items():
                if isinstance(v, (str, int)):
                    post_url = post_url.replace("{" + k + "}", str(v))
    except ValueError:
        pass
    return True, str(post_url), ""


def host_of(url):
    return urllib.parse.urlsplit(url).hostname or ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--force", action="store_true", help="ignore the one-post-a-day limit")
    args = ap.parse_args()

    load_env_file()
    sites = load_json(SITES_FILE, {})
    state = load_json(STATE_FILE, {"last_post_day": "", "told_no_recipe": [], "failures": {}})
    drafts = approved_drafts()

    if args.list:
        for d in drafts:
            h = host_of(d["url"])
            print(f"{'recipe ok ' if h in sites else 'NO RECIPE '} {h:35} {d['name']}")
        return

    if state["last_post_day"] == today() and not (args.force or args.dry_run):
        print("already posted today")
        return

    ready = [d for d in drafts if host_of(d["url"]) in sites]
    waiting = [d for d in drafts if host_of(d["url"]) not in sites]

    new_waiting = [d for d in waiting if d["id"] not in state["told_no_recipe"]]
    if new_waiting and not args.dry_run:
        names = "\n".join(f"• {d['name']} ({host_of(d['url'])})" for d in new_waiting)
        send_telegram(f"🫒 approved, but olivito doesn't know how to post there yet:\n{names}\n"
                      "make a recipe with claude code on the pi.")
        state["told_no_recipe"] += [d["id"] for d in new_waiting]

    # the oldest approved draft first; skip one that failed 3 times
    ready = [d for d in ready if state["failures"].get(d["id"], 0) < 3]
    if not ready:
        print(f"nothing ready to post ({len(waiting)} waiting for a recipe)")
        if not args.dry_run:
            save_json(STATE_FILE, state)
        return

    item = ready[0]
    h = host_of(item["url"])
    ok, post_url, error = post_one(item, sites[h], dry_run=args.dry_run)
    if args.dry_run:
        print(f"dry run: would post on {item['name']} ({h})")
        return
    if ok:
        mark_posted(item["id"], post_url)
        state["last_post_day"] = today()
        send_telegram(f"🫒 olivito posted on {item['name']}\n{post_url or item['url']}")
        print("posted", h, post_url)
    else:
        n = state["failures"].get(item["id"], 0) + 1
        state["failures"][item["id"]] = n
        more = "" if n < 3 else "\nthat was the 3rd try, it will stop trying this one."
        send_telegram(f"⚠️ olivito couldn't post on {item['name']}: {error[:300]}{more}")
        print("failed", h, error)
    save_json(STATE_FILE, state)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        load_env_file()
        send_telegram(f"⚠️ olivito_outreach stopped: {type(e).__name__}: {str(e)[:200]}")
        raise
