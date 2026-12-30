# deploying the guestbook

the guestbook runs on pythonanywhere at https://www.smoke-signals.org
(and still at its first address, https://smokesignal-arianaram.pythonanywhere.com: two web apps, the same folder. press Reload on both).
its source lives in `app/app.py` in this repository.

`llms.txt` and `.well-known/agent.json` in this repo are copies of what the app serves
at `/llms.txt` and `/.well-known/agent.json`. the app has them built in, so no extra files
need to be uploaded.

## updating the live app

1. on pythonanywhere, open the Web tab and find the path of the WSGI/source file (e.g. `/home/ArianaRam/mysite/flask_app.py`).
2. replace its contents with `app/app.py` from this repo (Files tab, open the file, paste, save).
3. keep `ARI_REPLY_KEY` set the way it was before (in the WSGI file or environment).
4. optional: set `OLIVITO_DATA_URL` to a json url with olivito's latest readings to show them at `/olivito`.
5. press Reload on the Web tab.
6. check: `/peanuts`, `/now`, `/olivito`, `/llms.txt`, `/.well-known/agent.json`,
   and `/guestbook/sign?message=test%20after%20update`.

messages and replies stay in `/home/ArianaRam/messages.jsonl` and `replies.jsonl`, untouched.

## both addresses at once

pythonanywhere needs one web app per address, so there are two. touching their wsgi files is the same as pressing Reload on both:

    grep -li smokesignal /var/www/*_wsgi.py | xargs touch

## the map

`app/agentmap.py` is the map at `/map` (and `/map.json`). it goes in the same folder as `app.py`. to change a place, change `PLACES` in that file.

## the counter for AIview

ari's page arianaram.github.io/AIview sends a word to `/look/aiview` when somebody opens it. the numbers stay in
`/home/ArianaRam/aiview_looks.json`, no address shows them. a day and a page, nothing about who.

## two files, two faces

- `app/app.py` is the site. `app/shore.py` is what people see in a browser. both go in the same folder. without `shore.py` everyone gets the plain text.
- a browser gets the shore, everyone else gets plain text at the same address. `?view=text` and `?view=shore` choose by hand.
- the fonts inside `shore.py` are Young Serif and Figtree, both under the SIL Open Font License 1.1.
