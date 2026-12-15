# GlycoSense — Flask edition

The same GlycoSense assessment, rebuilt as a Python web app: Flask serving Jinja
templates, with the React build's stylesheet reused byte for byte.

It renders the identical interface and produces the identical numbers, because it
calls the same FastAPI service (`https://glycosense2-api.vercel.app`) with the same
payloads and applies the same band thresholds, factor labels, clinical reference
ranges, guidance copy and disclaimers.

## What is Python here

- `app.py` — routing, form handling, API calls, score banding, all server-side rendering.
- `templates/` — Jinja templates (`base.html`, `input.html`, `results.html`).
- `data.json` — the bilingual copy, demo profiles and inline icon markup, extracted
  from the React source so the wording is identical, not retyped.

## What is not Python

- `static/styles.css` — the same stylesheet the React build ships.
- `static/app.js` — about 150 lines of vanilla JS for the theme toggle, the AR/EN
  switch, the demo-data fill and the choice pills. The results page is rendered on
  the server and needs no JavaScript at all.

## Run it locally

```bash
cd web_flask
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000.

Set `API_BASE_URL` to point at a different backend, and `PORT` to change the port.

## Deploy

`render.yaml` in the repository root describes a Render web service that runs
`gunicorn app:app` from this directory. On Render: New → Blueprint → pick this
repository, or create a Web Service with root directory `web_flask`, build command
`pip install -r requirements.txt`, start command
`gunicorn app:app --bind 0.0.0.0:$PORT`.

The React frontend stays where it is; this app is a separate service so both can be
compared side by side.
