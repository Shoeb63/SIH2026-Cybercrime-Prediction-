# SIH26184 — Withdrawal Prediction Console (Frontend)

A live dashboard for the ML Prediction Engine — built to demo the model to
judges without needing curl or `/docs`. Talks directly to the FastAPI
backend in `../api`.

## What's in it

- **Prediction console** — a complaint intake form on the left; submitting
  it calls `/predict` on the backend and renders the live result: a
  ticking Golden Hour countdown, the top-3 ranked withdrawal locations on
  a map, the mule-network risk card, and the SHAP-based explanation.
- **Model insights** — static charts of the honest evaluation metrics
  (location accuracy vs. baseline, Golden Hour MAE vs. baseline, feature
  importance, mule detection rate) — the same numbers from the PPT/PDF,
  for backing up the pitch with visuals.

## Running it

You need the backend running first (see `../api` / the main project
`README.md`) — the dashboard is just a client for it.

```bash
# 1. Start the backend (in a separate terminal)
cd ../api
uvicorn main:app --reload --port 8000

# 2. Install and run the frontend
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`). The header
shows a live "API connected" / "API offline" indicator — if it says
offline, check that the backend is actually running on port 8000.

To point the frontend at a different backend URL (e.g. if you deploy the
API somewhere), set `VITE_API_BASE` before running:

```bash
VITE_API_BASE=http://your-api-host:8000 npm run dev
```

## Building for deployment / demo day

```bash
npm run build
npm run preview   # serves the production build locally to sanity-check it
```

`npm run build` outputs static files to `dist/` — deployable to any static
host (Vercel, Netlify, GitHub Pages) as long as the backend is reachable
from wherever it's hosted, and CORS on the backend allows that origin
(currently wide open — `allow_origins=["*"]` in `api/main.py` — tighten
this before a real deployment).

## Notes on the map

The map uses free CARTO dark tiles over the internet — it needs a live
internet connection to render the basemap. If tiles don't load, the
marker and tooltip still work; only the background map imagery is
missing (this happens in fully offline/sandboxed environments).

## Tech stack

React 19 + Vite, Tailwind CSS v4, Leaflet / react-leaflet for the map,
Recharts for the insights charts. No router library — the two views are
a simple state toggle in `App.jsx`, since there are only two.
