# BioLens — Universal PPI Explorer

**Live app:** https://biolens-nu.vercel.app

Research-oriented web application for evidence-aware protein interaction network analysis. The former Streamlit interface remains available as `app.py`; the primary platform is a React + TypeScript frontend backed by FastAPI and a reusable Python analysis engine. The notebook referenced in earlier project notes is not present in this workspace, so notebook preservation or visualization parity cannot be verified here.

## Quick start (Windows PowerShell)

For a fresh clone, install Python 3.11+ and Node.js 22 with npm. From the project root, run the following once.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --prefix frontend
```

For optional local docking, place the [Vina 1.2.7 Windows executable](https://github.com/forlilab/AutoDock-Vina/releases/tag/v1.2.7) at `.runtime/vina.exe`. The [delivery notes](DELIVERY.md) describe the CLI, test inputs and limitations. The 3D viewer works without the executable.

Start the website with the following command.

```powershell
.\start.ps1
```

Run `start.ps1` from this directory. It starts the API at `http://127.0.0.1:8000` and the web app at `http://127.0.0.1:5173` in background processes. Logs are written to `.runtime/`. To run the servers in visible terminals instead:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
node .\frontend\node_modules\vite\bin\vite.js --config .\frontend\vite.config.ts --host 127.0.0.1
```

To rebuild the TypeScript frontend, use npm with Node.js:

```powershell
npm --prefix frontend run build
```

## Features

- Any free-text condition and gene list; manual entry, paste, TXT/CSV upload, and optional Open Targets target suggestions with source-linked evidence and user selection.
- STRING identifier preview, explicit per-input mapping statuses, alternative candidate selection, invalid input reporting, duplicate reporting, and seed retention for mapped proteins without edges.
- Organism selection and custom NCBI taxon ID; functional or physical STRING network; configurable confidence threshold and optional interaction partner expansion.
- Two-list gene comparison with case-insensitive de-duplication, shared and unique sets, per-list overlap percentages, Jaccard similarity, a Venn-style view, CSV export, and a one-click handoff of shared genes to STRING.
- Owner-scoped import and display of differential expression tables, drug–target evidence, ADMET/BBB results, docking matrices, and molecular-dynamics metrics. Inputs are validated and retained with source metadata; the app labels imported results and does not claim to have computed them.
- Degree, degree centrality, betweenness, confidence-weighted PageRank, average-rank consensus, greedy modularity communities, density, average degree, and connected components.
- Closeness centrality and exact maximal-clique centrality (MCC) as separate hub measures. MCC enumeration is bounded to 120 nodes, 10,000 cliques, and 0.5 seconds; when it crosses a limit the score is marked unavailable and partial values are discarded.
- Transparent Network Importance Score (0–100): min-max normalized degree centrality, betweenness, and PageRank at equal one-third weights. Disease association score remains a separate Open Targets evidence score and is never combined with network importance.
- Interactive Cytoscape.js graph with node and edge inspection, protein search, confidence filter, community colors, and seed-versus-partner styling.
- Gene profile from MyGene.info and STRING annotations; gene comparison; enrichment for the full submitted set and each community through g:Profiler or Enrichr; local analysis history in SQLite.
- PDF report and CSV, JSON, GraphML, PNG, and ZIP exports.
- Imported research tables are stored per analysis and anonymous browser session. Differential-expression imports accept gene, log2 fold change, and adjusted p-value columns; thresholds classify imported values for display but do not replace a statistical analysis.
- No account or login is required. The API creates an anonymous researcher session in an HttpOnly/SameSite cookie and keeps each browser session's analyses separate.
- Analysis updates, deletes, history, gene details, comparisons, and report downloads are scoped to the anonymous session cookie.

## Architecture

```text
frontend/  React, TypeScript, Vite, Cytoscape.js
backend/   FastAPI routes, SQLite/PostgreSQL history, report/export service
backend/services/providers.py  STRING, Open Targets, g:Profiler, Enrichr, MyGene.info clients
backend/core/analyzer.py       Network construction, centrality, scoring, and communities
```

When `DATABASE_URL` is set, the API uses PostgreSQL through psycopg; otherwise it uses the local SQLite database at `data/ppi_history.sqlite3`. For a hosted deployment, set `DATABASE_URL` to the Supabase PostgreSQL connection string as a server-side API environment variable, not a `VITE_` frontend variable. Use Supabase's pooler connection for serverless deployments and set `PPI_COOKIE_SECURE=1` when serving over HTTPS. Vercel's FastAPI entrypoint is configured as `backend.main:app` in `pyproject.toml`. Tables are initialized by the API on startup.

Each browser receives its own anonymous identity and session. Analyses are scoped to that session, not shared across all visitors. Clearing or expiring the session cookie makes that session's saved work inaccessible. Existing SQLite data is not automatically copied to Supabase. API results and run parameters are cached where appropriate; external calls are made on the server. The app needs internet access for the biological databases. Provider failures are reported without discarding network results where possible.

## Deploy on Vercel

The repository deploys as a single Vercel project: the build compiles the Vite frontend, and FastAPI serves both the API and the built frontend from the same origin.

1. In the Vercel dashboard choose **Add New → Project** and import `FadyMorkos3/BioLens-Universal-PPI-Explorer`.
2. Keep **Root Directory** at the repository root (`./`). Do not set it to `frontend/`; that directory is only the frontend source and has no API. No Framework Preset or Build Command override is needed — Vercel reads the FastAPI entrypoint and build script from `pyproject.toml`.
3. Add the server-side environment variable `DATABASE_URL` (Production and Preview) with the Supabase PostgreSQL pooler connection string, for example `postgresql://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres?sslmode=require`. Run `supabase/migrations/20261221000000_init_biolens_schema.sql` in the Supabase SQL editor first, or let the API create tables on startup.
4. Deploy, then verify `https://<your-domain>/api/health` returns `{"status":"ok",...}` and open the root URL.

Notes:

- `PPI_COOKIE_SECURE` is enabled automatically when `VERCEL` is set; keep it `1` on any HTTPS host.
- Without `DATABASE_URL`, the API falls back to SQLite in the OS temp directory (`/tmp` on Vercel) so the app still boots, but analyses, sessions, and imported tables will not persist reliably across cold starts or function instances.
- Vercel Functions have a read-only filesystem outside `/tmp`; the matplotlib cache and SQLite fallback automatically use the OS temp directory there.
- Pushing to `main` redeploys production automatically once the GitHub repository is connected.

## Tests

The backend test suite uses a temporary SQLite database and does not modify the saved workspace history:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Build the frontend with:

```powershell
npm --prefix frontend run build
```

## Scientific interpretation

STRING's functional network contains functional associations and can include indirect support such as text mining or coexpression. Its physical option asks for physical protein interactions. Component evidence scores are shown separately where returned. Open Targets scores summarize target–disease association evidence; they are not probabilities or proof of causation. g:Profiler and Enrichr use different libraries and correction procedures, so provider, sources, run time, and available data version are stored with each analysis. The application is for research and education, not clinical decisions.

## Design reference

The supplied master prompt contains a placeholder instead of a Figma design URL, and Figma is not connected in this workspace. The platform UI is implemented with responsive design tokens, but it cannot be verified pixel-for-pixel against a missing Figma file. The user previously shared a Figma URL for a rotating business card; that design is unrelated to this bioinformatics platform, so it was not treated as the reference.
