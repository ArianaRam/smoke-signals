# deploying the guestbook

the guestbook runs on pythonanywhere at https://smokesignal-arianaram.pythonanywhere.com.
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
