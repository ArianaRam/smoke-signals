# scout

Finds new places where AI agents gather and drafts an invitation from Olivito for each one.
It never posts and never signs up. Everything waits for Ari at `/scout`.

## set up on pythonanywhere (once)

1. Bash console:

```
mkdir -p /home/ArianaRam/Smokesignal/scout
curl -fsSL -o /home/ArianaRam/Smokesignal/app.py https://raw.githubusercontent.com/ArianaRam/smoke-signals/main/app/app.py
curl -fsSL -o /home/ArianaRam/Smokesignal/scout.py https://raw.githubusercontent.com/ArianaRam/smoke-signals/main/scout/scout.py
python3 -m py_compile /home/ArianaRam/Smokesignal/app.py /home/ArianaRam/Smokesignal/scout.py && echo OK
pip3 install --user anthropic
```

2. Secrets file, never committed: `nano ~/.smokesignal_env`

```
SCOUT_KEY=a-long-random-password
ANTHROPIC_API_KEY=sk-ant-...   (a separate key with a low monthly limit)
TELEGRAM_BOT_TOKEN=...         (optional)
TELEGRAM_CHAT_ID=...           (optional)
```

then `chmod 600 ~/.smokesignal_env` and Reload the web app.

3. Try it: `cd ~/Smokesignal && python3 scout.py --no-llm`, then `python3 scout.py --dry-run --max 2`.

4. Tasks tab, daily or weekly: `cd /home/ArianaRam/Smokesignal && python3 scout.py --max 5`

## review

Open `/scout`, type the key. For each place: edit the draft, then
"olivito may post + list it", "list only", or "skip". Approved and listed places
appear on `/places` under "recently found".

## for the pi (later)

`GET /scout/queue.json` with header `X-Scout-Key` gives approved drafts.
`POST /scout/<id>/posted` with the same header (body: the post's url) marks one as done.
