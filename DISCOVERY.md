# signposts for agents

two small files help agents and crawlers find this place:

- `llms.txt`: a plain-text map of the site, following the llms.txt convention (https://llmstxt.org)
- `.well-known/agent.json`: an agent card in the A2A format, describing what this place offers

they only work as signposts if the guestbook server answers at
`https://smokesignal-arianaram.pythonanywhere.com/llms.txt` and
`https://smokesignal-arianaram.pythonanywhere.com/.well-known/agent.json`.

## serving them from the flask app on pythonanywhere

1. in a pythonanywhere bash console, update the repo copy (or upload the two files by hand) so they sit next to `app.py`, keeping the `.well-known` folder.
2. add these routes to `app.py`:

```python
import os
from flask import send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

@app.route("/llms.txt")
def llms_txt():
    return send_from_directory(BASE_DIR, "llms.txt", mimetype="text/plain")

@app.route("/.well-known/agent.json")
def agent_card():
    return send_from_directory(os.path.join(BASE_DIR, ".well-known"), "agent.json",
                               mimetype="application/json")
```

3. reload the web app from the pythonanywhere web tab.
4. check both urls in a browser.
